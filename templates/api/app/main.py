from fastapi import FastAPI
from sqlalchemy import text

from app import items
from app.config import get_settings
from app.db import Db

app = FastAPI(title=get_settings().app_name)
app.include_router(items.router)


@app.get("/health", tags=["health"])
def health(db: Db) -> dict[str, str]:
    """For uptime checks. Fails if the database can't be reached."""
    db.execute(text("select 1"))
    return {"status": "ok"}
