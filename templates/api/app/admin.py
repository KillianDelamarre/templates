"""Managing other people's accounts.

Make the first admin, once they have signed up:  uv run python -m app.admin someone@example.com
"""

import sys
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import UserOut
from app.auth import Admin
from app.db import Db, get_engine
from app.models import Purpose, Role, User
from app.security import delete_tokens

router = APIRouter(prefix="/admin", tags=["admin"])


class AdminUserOut(UserOut):
    disabled_at: datetime | None


class UserChanges(BaseModel):
    role: Role | None = None
    disabled: bool | None = None


@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    db: Db,
    admin: Admin,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    after: Annotated[int, Query(ge=0, description="Last id from the previous page")] = 0,
):
    return db.scalars(select(User).where(User.id > after).order_by(User.id).limit(limit)).all()


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def change_user(db: Db, admin: Admin, user_id: int, body: UserChanges):
    # Together with delete_me, this keeps at least one working admin.
    if user_id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't change your own account here")
    # Locks every admin, so two who remove each other at the same moment can't both succeed.
    admins = select(User.id).where(User.role == Role.admin, User.disabled_at.is_(None))
    if admin.id not in db.scalars(admins.order_by(User.id).with_for_update()).all():
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admins only")
    user = db.get(User, user_id, with_for_update=True)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if body.role is not None:
        user.role = body.role
    if body.disabled is not None:
        user.disabled_at = datetime.now(UTC) if body.disabled else None
        delete_tokens(db, user.id, Purpose.session)
    db.commit()
    return user


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: uv run python -m app.admin someone@example.com")
    with Session(get_engine()) as db:
        user = db.scalar(select(User).where(User.email == sys.argv[1].lower()))
        if user is None:
            raise SystemExit(f"{sys.argv[1]} has no account. Sign up first.")
        user.role = Role.admin
        db.commit()
        print(f"{user.email} is now an admin")


if __name__ == "__main__":
    main()
