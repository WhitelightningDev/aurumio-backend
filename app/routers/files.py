from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db
from app.schemas.file import FilePublic
from app.services.file import FileService


router = APIRouter()


@router.post("/upload")
async def upload_file(
    f: UploadFile = File(...),
    current=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data = await f.read()
    svc = FileService(db)
    obj = await svc.save_upload(user_id=current["id"], filename=f.filename, content_type=f.content_type or "application/octet-stream", data=data)  # type: ignore[index]
    return {"file_id": obj.id, "url": f"/api/v1/files/{obj.id}"}


@router.get("/{file_id}", response_model=FilePublic)
async def get_file(file_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.repositories.file import FileRepository

    repo = FileRepository(db)
    obj = await repo.get_by_id(file_id)
    if not obj:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=404, content={"code": "NOT_FOUND", "message": "File not found"})
    # Allow if owner or admin
    if obj.owner_user_id and obj.owner_user_id != current.get("id") and not current.get("is_superuser"):
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=403, content={"code": "FORBIDDEN", "message": "Not allowed"})
    return obj
