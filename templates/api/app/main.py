import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError

from app import accounts, admin, api_keys, items
from app.config import get_settings
from app.db import Db

app = FastAPI(title=get_settings().app_name)
for module in (accounts, api_keys, admin, items):
    app.include_router(module.router)


@app.exception_handler(DataError)
def invalid_value(request: Request, error: DataError) -> JSONResponse:
    """For values Postgres can't hold, such as an id beyond its limit or a zero byte in text."""
    logging.getLogger("uvicorn.error").warning("Rejected by Postgres: %s", error.orig)
    return JSONResponse(
        {"detail": "A value is too large or has invalid characters"},
        status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


@app.get("/health", tags=["health"])
def health(db: Db) -> dict[str, str]:
    """For uptime checks. Fails if the database can't be reached."""
    db.execute(text("select 1"))
    return {"status": "ok"}
