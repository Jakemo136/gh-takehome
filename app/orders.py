import copy
import io
import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_session
from app.extractor import ExtractionFailed, extract
from app.fields import build_fields, failed_fields, needs_review, user_field
from app.models import Order, User, utc_now

router = APIRouter(prefix="/orders", tags=["orders"])

# Vercel refuses request bodies over 4.5 MB at its edge, before the app runs.
MAX_UPLOAD_BYTES = 4_400_000


class OrderOut(BaseModel):
    id: uuid.UUID
    filename: str
    page_count: int
    needs_review: bool
    created_at: datetime
    updated_at: datetime
    fields: dict

    # Postgres hands timestamps back in the session's time zone, so the same
    # instant would read differently on upload and on a later GET without this.
    @field_validator("created_at", "updated_at")
    @classmethod
    def in_utc(cls, moment: datetime) -> datetime:
        return moment.astimezone(timezone.utc)


NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class FieldValues(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{"patient_first_name": "Marie"}]})

    patient_first_name: Optional[NonEmpty] = None
    patient_last_name: Optional[NonEmpty] = None
    patient_dob: Optional[NonEmpty] = None
    ordering_provider_name: Optional[NonEmpty] = None
    ordering_provider_npi: Optional[NonEmpty] = None


def owned_order(
    order_id: uuid.UUID,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> Order:
    """Another User's Order is a 404, not a 403, so ids reveal nothing."""
    order = session.scalar(select(Order).where(Order.id == order_id, Order.owner_id == user.id))
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return order


def count_pages(pdf: bytes) -> int:
    """Open leniently so slightly malformed or empty-password EHR exports still count.

    pypdf's defaults are already non-strict and try the empty password on an
    encrypted file, so a file locked with a real password fails on its pages.
    """
    try:
        return len(PdfReader(io.BytesIO(pdf), strict=False).pages)
    # Malformed input surfaces as KeyError, ValueError and others, not only PdfReadError.
    except Exception:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The PDF's pages can't be read.")


@router.post("/upload", status_code=status.HTTP_201_CREATED, response_model=OrderOut)
def upload(
    request: Request,
    file: UploadFile,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    pdf = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(pdf) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "The file is over 4.4 MB. Upload a smaller PDF."
        )
    if not pdf.startswith(b"%PDF-"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "The file is not a PDF.")
    page_count = count_pages(pdf)
    try:
        fields = build_fields(extract(pdf))
    except ExtractionFailed as failure:
        fields = failed_fields(str(failure))
        request.state.failure_type = "extraction_failed"
    order = Order(
        owner_id=user.id,
        filename=file.filename,
        page_count=page_count,
        needs_review=needs_review(fields),
        fields=fields,
    )
    session.add(order)
    session.commit()
    request.state.needs_review = order.needs_review
    return order


@router.get("", response_model=list[OrderOut])
def list_orders(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    query = (
        select(Order)
        .where(Order.owner_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return session.scalars(query).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order: Order = Depends(owned_order)):
    return order


@router.patch(
    "/{order_id}",
    response_model=OrderOut,
    description="Send only the Fields you change; the rest are left as they are. "
    "Each changed Field becomes user-sourced and its Checks rerun on the new value.",
)
def patch_order(
    patch: FieldValues,
    order: Order = Depends(owned_order),
    session: Session = Depends(get_session),
):
    fields = copy.deepcopy(order.fields)
    for name, value in patch.model_dump(exclude_none=True).items():
        fields[name] = user_field(name, value, fields[name]["occurrences"])
    order.fields = fields
    order.needs_review = needs_review(fields)
    order.updated_at = utc_now()
    session.commit()
    return order


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(order: Order = Depends(owned_order), session: Session = Depends(get_session)):
    session.delete(order)
    session.commit()
