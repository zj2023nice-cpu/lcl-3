import os
import uuid
from fastapi import UploadFile, HTTPException
from app.core.config import settings


async def save_upload_file(file: UploadFile, sub_dir: str = "") -> str:
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only jpg/png images allowed")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 5MB limit")

    header = content[:8]
    if file.content_type == "image/jpeg" and not header[:2] == b'\xff\xd8':
        raise HTTPException(status_code=400, detail="Invalid JPEG file")
    if file.content_type == "image/png" and not header[:8] == b'\x89PNG\r\n\x1a\n':
        raise HTTPException(status_code=400, detail="Invalid PNG file")

    ext = "jpg" if file.content_type == "image/jpeg" else "png"
    filename = f"{uuid.uuid4().hex}.{ext}"
    dir_path = os.path.join(settings.UPLOAD_DIR, sub_dir)
    os.makedirs(dir_path, exist_ok=True)
    file_path = os.path.join(dir_path, filename)

    with open(file_path, "wb") as f:
        f.write(content)

    return f"/uploads/{sub_dir}/{filename}" if sub_dir else f"/uploads/{filename}"
