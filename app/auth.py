import os
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import User

TOKEN_LIFETIME = timedelta(minutes=60)

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_token = OAuth2PasswordBearer(tokenUrl="/auth/login")


class Registration(BaseModel):
    email: str = Field(min_length=1)
    # bcrypt hashes at most 72 bytes and the bcrypt package refuses longer input.
    password: str = Field(min_length=1, max_length=72)


class RegisteredUser(BaseModel):
    id: str
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str


def issue_token(user: User) -> str:
    claims = {"sub": str(user.id), "exp": datetime.now(timezone.utc) + TOKEN_LIFETIME}
    return jwt.encode(claims, os.environ["JWT_SECRET"], algorithm="HS256")


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=RegisteredUser)
def register(registration: Registration, session: Session = Depends(get_session)):
    password_hash = bcrypt.hashpw(registration.password.encode(), bcrypt.gensalt()).decode()
    user = User(email=registration.email, password_hash=password_hash)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    return RegisteredUser(id=str(user.id), email=user.email)


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(User.email == form.username))
    if user is None or not bcrypt.checkpw(form.password.encode(), user.password_hash.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    return Token(access_token=issue_token(user), token_type="bearer")


def current_user(
    request: Request, token: str = Depends(bearer_token), session: Session = Depends(get_session)
) -> User:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        claims = jwt.decode(token, os.environ["JWT_SECRET"], algorithms=["HS256"])
        user = session.get(User, uuid.UUID(claims["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise unauthorized
    if user is None:
        raise unauthorized
    request.state.user_id = str(user.id)
    return user
