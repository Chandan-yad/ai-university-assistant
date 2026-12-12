from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import COOKIE, current_user
from app.core.config import ALLOWED_EMAIL_DOMAIN, COOKIE_SECURE, TOKEN_DAYS
from app.core.security import (
    DUMMY_HASH,
    create_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import Program, User

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    program_id: int
    semester: int = Field(ge=1, le=8)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)
    # Which login page was used. When given, the account must have that role.
    portal: Literal["student", "teacher", "admin"] | None = None


PORTAL_NAME = {"student": "student", "teacher": "faculty", "admin": "admin"}


class UserOut(BaseModel):
    id: int
    email: str
    role: str
    program_id: int | None
    semester: int | None


def _login(response: Response, user: User) -> None:
    # SameSite=Lax blocks cross-site POSTs, which covers CSRF for this cookie.
    response.set_cookie(
        COOKIE,
        create_token(user.id),
        max_age=TOKEN_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


@router.post("/register", status_code=201, response_model=UserOut)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    if ALLOWED_EMAIL_DOMAIN and not email.endswith("@" + ALLOWED_EMAIL_DOMAIN):
        raise HTTPException(403, f"Use your @{ALLOWED_EMAIL_DOMAIN} email")
    if db.get(Program, body.program_id) is None:
        raise HTTPException(422, "Unknown program")
    # Role is never taken from the request: everyone registers as a student.
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        role="student",
        program_id=body.program_id,
        semester=body.semester,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Email already registered")
    _login(response, user)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not (user and ok):
        raise HTTPException(401, "Wrong email or password")
    if body.portal and body.portal != user.role:  # said only after the password was right
        name = PORTAL_NAME[user.role]
        raise HTTPException(403, f"Wrong login for this account. Use the {name} login.")
    _login(response, user)
    return user


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
