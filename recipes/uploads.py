# /// script
# requires-python = ">=3.12"
# dependencies = ["fastapi>=0.170", "uvicorn>=0.40"]
# ///
"""Accepts file uploads safely, with FastAPI.

uv run recipes/uploads.py
curl --data-binary @photo.png http://localhost:8000/files

From a web page: fetch('/files', { method: 'POST', body: input.files[0] })

In the api template, add a user to both routes, save who owns each file in the database, and only let that person
download it. Keep the folder out of your website's own files, and in your backups.
"""

import os
import uuid
from pathlib import Path
from typing import Annotated

import fastapi
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

FOLDER = Path(os.environ.get("UPLOAD_DIR", "uploads"))
MAX_BYTES = 10 * 1024 * 1024
# How each allowed type starts. The name and type that the sender gives can be false.
TYPES = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg", b"%PDF-": "pdf"}

router = APIRouter()
FileName = Annotated[str, fastapi.Path(pattern=r"^[0-9a-f]{32}\.(png|jpg|pdf)$")]


@router.post("/files", status_code=201)
async def upload(request: Request) -> dict[str, str]:
    FOLDER.mkdir(parents=True, exist_ok=True)
    # A name of our own, because the sender's could contain "../" or replace someone's file.
    name = uuid.uuid4().hex
    partial = FOLDER / f"{name}.part"
    size, start = 0, b""
    try:
        with partial.open("xb") as file:
            # Counted while it arrives, so a huge file is stopped early.
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, f"Files can be up to {MAX_BYTES // 1024 // 1024} MB")
                if len(start) < 16:
                    start += chunk[:16]
                file.write(chunk)
        kind = next((kind for sign, kind in TYPES.items() if start.startswith(sign)), None)
        if kind is None:
            raise HTTPException(415, f"Only these files are allowed: {', '.join(TYPES.values())}")
        partial.rename(FOLDER / f"{name}.{kind}")
    finally:
        partial.unlink(missing_ok=True)
    return {"name": f"{name}.{kind}"}


@router.get("/files/{name}")
def download(name: FileName) -> FileResponse:
    path = FOLDER / name
    if not path.is_file():
        raise HTTPException(404, "File not found")
    # Saved instead of opened, so a file can't run as a page of your site.
    return FileResponse(path, filename=name, headers={"X-Content-Type-Options": "nosniff"})


if __name__ == "__main__":
    import uvicorn

    app = FastAPI()
    app.include_router(router)
    uvicorn.run(app)
