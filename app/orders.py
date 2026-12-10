import io
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, UploadFile, status
from pydantic import BaseModel
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_session
from app.extractor import extract
from app.fields import build_fields, needs_review
from app.models import Order, User

router = APIRouter(prefix="/orders", tags=["orders"])


class OrderOut(BaseModel):
    id: uuid.UUID
    filename: str
    page_count: int
    needs_review: bool
    created_at: datetime
    updated_at: datetime
    fields: dict


@router.post("/upload", status_code=status.HTTP_201_CREATED, response_model=OrderOut)
def upload(
    file: UploadFile,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    pdf = file.file.read()
    page_count = len(PdfReader(io.BytesIO(pdf)).pages)
    fields = build_fields(extract(pdf))
    order = Order(
        owner_id=user.id,
        filename=file.filename,
        page_count=page_count,
        needs_review=needs_review(fields),
        fields=fields,
    )
    session.add(order)
    session.commit()
    return order
