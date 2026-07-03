import os
import tempfile

from fastapi import APIRouter, UploadFile

from app.schemas.core import UrlIngestRequest
from app.workers.tasks import ingest_document_task, ingest_url_task

router = APIRouter(prefix="/documents", tags=["perception"])

UPLOAD_DIR = os.environ.get("UPLOAD_DIR", tempfile.gettempdir())


@router.post("/upload")
async def upload(file: UploadFile):
    """Nourrir l'enfant avec un document (PDF, txt, md...)."""
    dest = os.path.join(UPLOAD_DIR, file.filename or "upload.bin")
    with open(dest, "wb") as f:
        f.write(await file.read())
    task = ingest_document_task.delay(dest, file.filename or "document")
    return {"task_id": task.id, "status": "queued", "filename": file.filename}


@router.post("/url")
def ingest_url(req: UrlIngestRequest):
    task = ingest_url_task.delay(req.url, req.trust)
    return {"task_id": task.id, "status": "queued", "url": req.url}
