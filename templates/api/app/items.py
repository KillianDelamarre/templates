"""Example resource. Copy its shape for your own, then delete it."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import CurrentKey
from app.db import Db
from app.models import ApiKey, Item

router = APIRouter(prefix="/items", tags=["items"])


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


def find_item(db: Session, key: ApiKey, item_id: int) -> Item:
    """404 for other clients' items too, so their ids aren't revealed."""
    item = db.scalar(select(Item).where(Item.id == item_id, Item.api_key_id == key.id))
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    return item


@router.get("", response_model=list[ItemOut])
def list_items(
    db: Db,
    key: CurrentKey,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    after: Annotated[int, Query(ge=0, description="Last id from the previous page")] = 0,
):
    query = (
        select(Item)
        .where(Item.api_key_id == key.id, Item.id > after)
        .order_by(Item.id)
        .limit(limit)
    )
    return db.scalars(query).all()


@router.post("", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(db: Db, key: CurrentKey, body: ItemIn):
    item = Item(name=body.name, api_key_id=key.id)
    db.add(item)
    db.commit()
    return item


@router.get("/{item_id}", response_model=ItemOut)
def get_item(db: Db, key: CurrentKey, item_id: int):
    return find_item(db, key, item_id)


@router.put("/{item_id}", response_model=ItemOut)
def update_item(db: Db, key: CurrentKey, item_id: int, body: ItemIn):
    item = find_item(db, key, item_id)
    item.name = body.name
    db.commit()
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(db: Db, key: CurrentKey, item_id: int) -> None:
    db.delete(find_item(db, key, item_id))
    db.commit()
