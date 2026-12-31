"""Sign-up, sign-in, passwords and the user's own account."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.auth import CurrentUser, SignedIn
from app.db import Db
from app.email import send_password_reset, send_verification
from app.models import ApiKey, Purpose, Role, Token, User
from app.rate_limit import allow, client_ip, limit
from app.security import create_token, delete_tokens, hash_password, password_matches, use_once

router = APIRouter(tags=["accounts"])

Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]
Password = Annotated[str, Field(max_length=128)]


class SignUp(BaseModel):
    email: Email
    password: NewPassword


class SignIn(BaseModel):
    email: Email
    password: Password


class SessionOut(BaseModel):
    token: str


class EmailIn(BaseModel):
    email: Email


class TokenIn(BaseModel):
    token: str


class ResetPassword(TokenIn):
    password: NewPassword


class ChangePassword(BaseModel):
    current_password: Password
    new_password: NewPassword


class PasswordChanged(BaseModel):
    api_keys: int = Field(description="API keys that still work. Delete any you don't recognize.")


class ConfirmPassword(BaseModel):
    password: Password


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: str
    email_verified_at: datetime | None
    created_at: datetime


def check_password(db: Db, user: User, password: str) -> None:
    """Asks for the password again before a sensitive change, and locks the user."""
    limit(db, f"password:{user.id}", 10, timedelta(minutes=15))
    db.refresh(user, with_for_update=True)
    if not password_matches(password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wrong password")


@router.post("/auth/sign-up", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def sign_up(db: Db, request: Request, tasks: BackgroundTasks, body: SignUp):
    limit(db, f"sign-up:{client_ip(request)}", 20, timedelta(hours=1))
    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This email has an account") from error
    token = create_token(db, user.id, Purpose.verify_email)
    db.commit()
    tasks.add_task(send_verification, user.email, token)
    return user


@router.post("/auth/sign-in")
def sign_in(db: Db, request: Request, body: SignIn) -> SessionOut:
    ip, window = client_ip(request), timedelta(minutes=15)
    limit(db, f"sign-in:{ip}", 100, window)
    limit(db, f"sign-in:{ip}:{body.email}", 10, window)
    user = db.scalar(select(User).where(User.email == body.email).with_for_update())
    # One message for every failure, so guessing here doesn't show which emails have accounts.
    if (
        not password_matches(body.password, user.password_hash if user else None)
        or user is None
        or user.disabled_at
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    token = create_token(db, user.id, Purpose.session)
    db.commit()
    return SessionOut(token=token)


@router.post("/auth/sign-out", status_code=status.HTTP_204_NO_CONTENT)
def sign_out(db: Db, login: SignedIn) -> None:
    db.execute(delete(Token).where(Token.id == login.token_id))
    db.commit()


@router.post("/auth/verify-email", status_code=status.HTTP_204_NO_CONTENT)
def verify_email(db: Db, body: TokenIn) -> None:
    user = use_once(db, body.token, Purpose.verify_email)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired")
    user.email_verified_at = datetime.now(UTC)
    db.commit()


@router.post("/auth/resend-verification", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(db: Db, tasks: BackgroundTasks, login: SignedIn) -> None:
    limit(db, f"verify:{login.user.id}", 3, timedelta(hours=1))
    if login.user.email_verified_at is None:
        token = create_token(db, login.user.id, Purpose.verify_email)
        db.commit()
        tasks.add_task(send_verification, login.user.email, token)


@router.post("/auth/forgot-password", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(db: Db, request: Request, tasks: BackgroundTasks, body: EmailIn) -> None:
    """Gives the same answer whether or not the email has an account. Sign-up does reveal that."""
    limit(db, f"forgot:{client_ip(request)}", 20, timedelta(hours=1))
    user = db.scalar(select(User).where(User.email == body.email, User.disabled_at.is_(None)))
    if user and allow(db, f"forgot:{user.id}", 3, timedelta(hours=1)):
        token = create_token(db, user.id, Purpose.reset_password)
        db.commit()
        tasks.add_task(send_password_reset, user.email, token)


@router.post("/auth/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(db: Db, body: ResetPassword) -> None:
    """Also ends every login and API key, in case someone else had access to the account."""
    user = use_once(db, body.token, Purpose.reset_password)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired")
    user.password_hash = hash_password(body.password)
    # Receiving the link proves the address is theirs.
    user.email_verified_at = user.email_verified_at or datetime.now(UTC)
    delete_tokens(db, user.id, Purpose.reset_password)
    delete_tokens(db, user.id, Purpose.session)
    db.execute(delete(ApiKey).where(ApiKey.user_id == user.id))
    db.commit()


@router.post("/auth/change-password")
def change_password(db: Db, login: SignedIn, body: ChangePassword) -> PasswordChanged:
    """Signs out every other device. API keys keep working, so programs using them don't break."""
    check_password(db, login.user, body.current_password)
    login.user.password_hash = hash_password(body.new_password)
    delete_tokens(db, login.user.id, Purpose.reset_password)
    delete_tokens(db, login.user.id, Purpose.session, keep=login.token_id)
    keys = select(func.count()).select_from(ApiKey).where(ApiKey.user_id == login.user.id)
    result = PasswordChanged(api_keys=db.scalar(keys) or 0)
    db.commit()
    return result


@router.get("/users/me", response_model=UserOut)
def get_me(user: CurrentUser):
    return user


@router.post("/users/me/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(db: Db, login: SignedIn, body: ConfirmPassword) -> None:
    """Deletes the account and everything that belongs to it."""
    # Another admin has to remove the role first, so there is always at least one admin.
    if login.user.role == Role.admin:
        raise HTTPException(status.HTTP_409_CONFLICT, "Admins can't delete their own account")
    check_password(db, login.user, body.password)
    db.delete(login.user)
    db.commit()
