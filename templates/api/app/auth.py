"""Who is making the request. Add one of these to every route that isn't public:

CurrentUser  a signed-in person, or a program using that person's API key
SignedIn     a signed-in person only, for managing the account itself
Admin        a signed-in person with the admin role
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.db import Db
from app.models import ApiKey, Purpose, Role, Token, User
from app.security import hash_secret

bearer = HTTPBearer(auto_error=False, description="The token from /auth/sign-in")
api_key = APIKeyHeader(name="X-API-Key", auto_error=False)

Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
Key = Annotated[str | None, Depends(api_key)]


@dataclass(frozen=True)
class Login:
    user: User
    token_id: int


def unauthorized() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Not signed in", headers={"WWW-Authenticate": "Bearer"}
    )


def require_login(db: Db, credentials: Bearer) -> Login:
    if credentials:
        row = db.execute(
            select(User, Token.id)
            .join(Token, Token.user_id == User.id)
            .where(
                Token.token_hash == hash_secret(credentials.credentials),
                Token.purpose == Purpose.session,
                Token.expires_at > datetime.now(UTC),
                User.disabled_at.is_(None),
            )
        ).first()
        if row:
            return Login(row[0], row[1])
    raise unauthorized()


def require_user(db: Db, credentials: Bearer, key: Key) -> User:
    if credentials or not key:
        return require_login(db, credentials).user
    user = db.scalar(
        select(User)
        .join(ApiKey, ApiKey.user_id == User.id)
        .where(ApiKey.key_hash == hash_secret(key), User.disabled_at.is_(None))
    )
    if user is None:
        raise unauthorized()
    return user


def require_admin(login: Annotated[Login, Depends(require_login)]) -> User:
    if login.user.role != Role.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admins only")
    return login.user


CurrentUser = Annotated[User, Depends(require_user)]
SignedIn = Annotated[Login, Depends(require_login)]
Admin = Annotated[User, Depends(require_admin)]
