"""API keys let a user's programs act as them. Only a signed-in person can manage keys."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select

from app.auth import SignedIn
from app.db import Db
from app.models import ApiKey
from app.security import hash_secret, new_secret

router = APIRouter(prefix="/api-keys", tags=["api keys"])


class KeyIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class KeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class NewKeyOut(KeyOut):
    key: str = Field(description="Shown once. Send it in the X-API-Key header.")


@router.get("", response_model=list[KeyOut])
def list_keys(db: Db, login: SignedIn):
    query = select(ApiKey).where(ApiKey.user_id == login.user.id).order_by(ApiKey.id)
    return db.scalars(query).all()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_key(db: Db, login: SignedIn, body: KeyIn) -> NewKeyOut:
    secret = new_secret()
    record = ApiKey(user_id=login.user.id, name=body.name, key_hash=hash_secret(secret))
    db.add(record)
    db.commit()
    return NewKeyOut(id=record.id, name=record.name, created_at=record.created_at, key=secret)


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_key(db: Db, login: SignedIn, key_id: int) -> None:
    query = delete(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == login.user.id)
    if db.scalar(query.returning(ApiKey.id)) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Key not found")
    db.commit()
