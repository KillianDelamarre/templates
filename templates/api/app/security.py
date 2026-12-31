"""Password hashing, and creating and using tokens."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Purpose, Token, User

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


# Anything that changes a user's password or tokens locks the user's row first. Otherwise a sign-in
# with the old password could slip through while the password is being changed.


def create_token(db: Session, user_id: int, purpose: Purpose) -> str:
    """Returns the token, which is only stored as a hash. The caller commits."""
    secret, now = new_secret(), datetime.now(UTC)
    db.execute(select(User.id).where(User.id == user_id).with_for_update())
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


def use_once(db: Session, secret: str, purpose: Purpose) -> User | None:
    """Deletes a one-time token and returns its user, locked, or None if it's invalid or expired."""
    valid = (
        Token.token_hash == hash_secret(secret),
        Token.purpose == purpose,
        Token.expires_at > datetime.now(UTC),
    )
    owner = select(User).join(Token, Token.user_id == User.id).where(*valid)
    user = db.scalar(owner.with_for_update(of=User))
    # Another request may have used the token while this one waited for the lock.
    used = db.scalar(delete(Token).where(*valid).returning(Token.id))
    return user if used else None


def delete_tokens(db: Session, user_id: int, purpose: Purpose, keep: int | None = None) -> None:
    """Ends a user's logins or cancels their emailed links. `keep` is a token id to spare."""
    query = delete(Token).where(Token.user_id == user_id, Token.purpose == purpose)
    db.execute(query if keep is None else query.where(Token.id != keep))
