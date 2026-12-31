"""Example resource. Copy its shape for your own, then delete it."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import CurrentUser
from app.db import Db
from app.events import publish
from app.jobs import enqueue, job
from app.models import Item, User

router = APIRouter(prefix="/items", tags=["items"])


Name = Annotated[str, Field(min_length=1, max_length=200)]


class ItemIn(BaseModel):
    name: Name


class ImportIn(BaseModel):
    names: list[Name] = Field(min_length=1, max_length=1000)


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


def find_item(db: Session, user: User, item_id: int) -> Item:
    """404 for other users' items too, so their ids aren't revealed."""
    item = db.scalar(select(Item).where(Item.id == item_id, Item.user_id == user.id))
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    return item


@router.get("", response_model=list[ItemOut])
def list_items(
    db: Db,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    after: Annotated[int, Query(ge=0, description="Last id from the previous page")] = 0,
):
    query = (
        select(Item).where(Item.user_id == user.id, Item.id > after).order_by(Item.id).limit(limit)
    )
    return db.scalars(query).all()


@router.post("", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(db: Db, user: CurrentUser, body: ItemIn):
    item = Item(name=body.name, user_id=user.id)
    db.add(item)
    db.commit()
    return item


@job
def import_items(db: Session, user_id: int, names: list[str]) -> None:
    """Example job. It adds its changes and lets the worker commit them."""
    db.add_all(Item(name=name, user_id=user_id) for name in names)
    publish(db, user_id, "items-imported", count=len(names))


@router.post("/import", status_code=status.HTTP_202_ACCEPTED)
def start_import(db: Db, user: CurrentUser, body: ImportIn) -> None:
    """Adds many items in the background. Sends "items-imported" when it's done."""
    enqueue(db, import_items, user_id=user.id, names=body.names)
    db.commit()


@router.get("/{item_id}", response_model=ItemOut)
def get_item(db: Db, user: CurrentUser, item_id: int):
    return find_item(db, user, item_id)


@router.put("/{item_id}", response_model=ItemOut)
def update_item(db: Db, user: CurrentUser, item_id: int, body: ItemIn):
    item = find_item(db, user, item_id)
    item.name = body.name
    db.commit()
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(db: Db, user: CurrentUser, item_id: int) -> None:
    db.delete(find_item(db, user, item_id))
    db.commit()
