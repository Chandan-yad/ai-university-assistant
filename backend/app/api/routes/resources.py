import os
import uuid
from datetime import datetime
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
)
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core import config
from app.db.session import get_db
from app.models import Chunk, Resource, Unit, User
from app.services import office, storage
from app.services.access import can_see_subject, visible_resources

router = APIRouter(prefix="/resources", tags=["resources"])

KINDS = {"notes", "pyq", "syllabus"}
EXTENSIONS = {".pdf", ".txt", ".docx", ".pptx"}


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    filename: str
    kind: str
    visibility: str
    subject_id: int | None
    unit_id: int | None
    status: str
    error: str | None
    created_at: datetime
    mine: bool = False


def _can_manage(resource: Resource, user: User) -> bool:
    """The uploader, or an admin for official files (e.g. the sample material owned by the system account)."""
    return resource.owner_id == user.id or (user.role == "admin" and resource.visibility == "official")


def _out(resource: Resource, user: User) -> ResourceOut:
    out = ResourceOut.model_validate(resource)
    out.mine = _can_manage(resource, user)
    if not out.mine:
        out.error = None  # failure details are for the uploader only
    return out


def _check_content(ext: str, data: bytes) -> None:
    """Trust the bytes, not the filename or the browser's content-type."""
    if ext == ".pdf" and not data.startswith(b"%PDF-"):
        raise HTTPException(415, "That file is not a valid PDF")
    if ext in office.MAIN_PART and not office.is_valid(ext, data):
        raise HTTPException(415, f"That file is not a valid {ext[1:].upper()} (old .doc/.ppt files are not supported)")
    if ext == ".txt":
        try:
            if b"\x00" in data:
                raise ValueError
            data.decode("utf-8")
        except ValueError:
            raise HTTPException(415, "Text files must be UTF-8") from None


def _get_visible(db: Session, user: User, resource_id: int) -> Resource:
    resource = db.scalar(select(Resource).where(Resource.id == resource_id, visible_resources(user)))
    if resource is None:
        raise HTTPException(404, "Resource not found")
    return resource


@router.post("", status_code=201, response_model=ResourceOut)
def upload(
    file: UploadFile = File(...),
    kind: str = Form(...),
    visibility: str = Form(...),
    subject_id: int | None = Form(None),
    unit_id: int | None = Form(None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if kind not in KINDS or visibility not in {"official", "private"}:
        raise HTTPException(422, "Invalid kind or visibility")
    if visibility == "official":
        if user.role not in {"teacher", "admin"}:
            raise HTTPException(403, "Only teachers can upload official material")
        if subject_id is None:
            raise HTTPException(422, "subject_id is required for official material")
    if subject_id is not None and not can_see_subject(db, user, subject_id):
        raise HTTPException(403, "You can't upload to that subject")
    if unit_id is not None:
        unit = db.get(Unit, unit_id)
        if unit is None or unit.subject_id != subject_id:
            raise HTTPException(422, "Unit does not belong to that subject")

    if visibility == "private":
        # shortcut: counts files, not bytes (each is already capped at MAX_UPLOAD_BYTES); add a size column if abused
        owned = db.scalar(select(func.count()).where(
            Resource.owner_id == user.id, Resource.visibility == "private"))
        if owned >= config.MAX_PRIVATE_FILES:
            raise HTTPException(429, f"You can keep {config.MAX_PRIVATE_FILES} private files. Delete one first.")

    filename = os.path.basename(file.filename or "")[:200]
    ext = os.path.splitext(filename)[1].lower()
    if ext not in EXTENSIONS:
        raise HTTPException(415, "Only PDF, DOCX, PPTX and TXT files are supported")
    data = file.file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"File is larger than {config.MAX_UPLOAD_BYTES // 2**20} MB")
    _check_content(ext, data)

    key = f"{uuid.uuid4().hex}{ext}"  # never derived from the user's filename
    storage.save(key, data)
    resource = Resource(
        owner_id=user.id, visibility=visibility, subject_id=subject_id, unit_id=unit_id,
        kind=kind, title=os.path.splitext(filename)[0] or "Untitled", filename=filename,
        object_key=key,
    )
    db.add(resource)
    db.commit()
    return _out(resource, user)


@router.get("", response_model=list[ResourceOut])
def list_resources(
    subject_id: int | None = Query(None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    q = select(Resource).where(visible_resources(user)).order_by(Resource.id.desc())
    if subject_id is not None:
        q = q.where(Resource.subject_id == subject_id)
    return [_out(r, user) for r in db.scalars(q)]


@router.get("/{resource_id}", response_model=ResourceOut)
def get_resource(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _out(_get_visible(db, user, resource_id), user)


MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


@router.get("/{resource_id}/file")
def get_file(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The original file, for the reader. Same visibility rule as everything else."""
    resource = _get_visible(db, user, resource_id)
    ext = os.path.splitext(resource.object_key)[1]
    try:
        data = storage.read(resource.object_key)
    except FileNotFoundError:
        raise HTTPException(404, "File is missing") from None
    return Response(
        data,
        media_type=MEDIA_TYPES[ext],
        headers={
            # browsers can't show Office files inline, so those download under their real name
            "Content-Disposition": "inline" if ext in {".pdf", ".txt"}
            else f"attachment; filename*=UTF-8''{quote(resource.filename)}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/{resource_id}/retry", response_model=ResourceOut)
def retry(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_visible(db, user, resource_id)
    if not _can_manage(resource, user):
        raise HTTPException(403, "Only the uploader can retry")
    if resource.status != "failed":
        raise HTTPException(409, "Only failed uploads can be retried")
    resource.status, resource.error, resource.attempts = "pending", None, 0
    db.commit()
    return _out(resource, user)


@router.delete("/{resource_id}", status_code=204)
def delete_resource(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_visible(db, user, resource_id)
    if not _can_manage(resource, user):
        raise HTTPException(403, "Only the uploader can delete")
    key = resource.object_key
    db.execute(delete(Chunk).where(Chunk.resource_id == resource.id))
    db.delete(resource)
    db.commit()
    storage.delete(key)
