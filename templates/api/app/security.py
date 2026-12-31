"""Password hashing, and creating and using tokens."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import Purpose, Token

LIFETIMES = {
    Purpose.session: timedelta(days=30),
    Purpose.verify_email: timedelta(days=3),
    Purpose.reset_password: timedelta(hours=1),
}

hasher = PasswordHasher()
# Checked when an email has no account, so both cases take the same time.
UNKNOWN_USER_HASH = hasher.hash(secrets.token_urlsafe())


def hash_password(password: str) -> str:
    return hasher.hash(password)


def password_matches(password: str, password_hash: str | None) -> bool:
    try:
        hasher.verify(password_hash or UNKNOWN_USER_HASH, password)
    except VerifyMismatchError:
        return False
    return password_hash is not None


def new_secret() -> str:
    return secrets.token_urlsafe(32)


def hash_secret(secret: str) -> str:
    # These are long and random, so a fast hash is enough (unlike for passwords).
    return hashlib.sha256(secret.encode()).hexdigest()


def create_token(db: Session, user_id: int, purpose: Purpose) -> str:
    """Returns the token, which is only stored as a hash. The caller commits."""
    secret, now = new_secret(), datetime.now(UTC)
    db.execute(delete(Token).where(Token.user_id == user_id, Token.expires_at < now))
    db.add(
        Token(
            user_id=user_id,
            purpose=purpose,
            token_hash=hash_secret(secret),
            expires_at=now + LIFETIMES[purpose],
        )
    )
    return secret


def use_once(db: Session, secret: str, purpose: Purpose) -> int | None:
    """Deletes a one-time token and returns its user's id, or None if it's invalid or expired."""
    return db.scalar(
        delete(Token)
        .where(
            Token.token_hash == hash_secret(secret),
            Token.purpose == purpose,
            Token.expires_at > datetime.now(UTC),
        )
        .returning(Token.user_id)
    )


def delete_tokens(db: Session, user_id: int, purpose: Purpose, keep: int | None = None) -> None:
    """Ends a user's logins or cancels their emailed links. `keep` is a token id to spare."""
    query = delete(Token).where(Token.user_id == user_id, Token.purpose == purpose)
    db.execute(query if keep is None else query.where(Token.id != keep))
