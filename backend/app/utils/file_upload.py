import os
import uuid
from datetime import datetime
from typing import List, Tuple, Dict, Any
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.utils.image_processor import (
    compress_image,
    create_thumbnail,
    add_watermark,
    extract_exif_datetime,
    get_image_dimensions,
)


def _validate_image(file: UploadFile, content: bytes) -> None:
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only jpg/png images allowed")
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 5MB limit")
    header = content[:8]
    if file.content_type == "image/jpeg" and not header[:2] == b'\xff\xd8':
        raise HTTPException(status_code=400, detail="Invalid JPEG file")
    if file.content_type == "image/png" and not header[:8] == b'\x89PNG\r\n\x1a\n':
        raise HTTPException(status_code=400, detail="Invalid PNG file")


async def save_upload_file(file: UploadFile, sub_dir: str = "") -> str:
    content = await file.read()
    _validate_image(file, content)
    ext = "jpg" if file.content_type == "image/jpeg" else "png"
    filename = f"{uuid.uuid4().hex}.{ext}"
    dir_path = os.path.join(settings.UPLOAD_DIR, sub_dir)
    os.makedirs(dir_path, exist_ok=True)
    file_path = os.path.join(dir_path, filename)
    with open(file_path, "wb") as f:
        f.write(content)
    return f"/uploads/{sub_dir}/{filename}" if sub_dir else f"/uploads/{filename}"


async def process_brew_photo(
    file: UploadFile,
    batch_id: int,
    apply_compression: bool = True,
    apply_watermark: bool = True,
    create_thumb: bool = True,
) -> Dict[str, Any]:
    content = await file.read()
    _validate_image(file, content)
    original_size = len(content)
    ext = "jpg" if file.content_type == "image/jpeg" else "png"
    stored_filename = f"{uuid.uuid4().hex}.{ext}"
    batch_subdir = f"batch_{batch_id}"
    dir_path = os.path.join(settings.UPLOAD_DIR, batch_subdir)
    thumb_dir = os.path.join(dir_path, "thumbnails")
    os.makedirs(dir_path, exist_ok=True)
    os.makedirs(thumb_dir, exist_ok=True)
    file_path = os.path.join(dir_path, stored_filename)
    with open(file_path, "wb") as f:
        f.write(content)

    taken_at = extract_exif_datetime(file_path)
    width, height = get_image_dimensions(file_path)
    compressed_size = original_size
    has_watermark = False

    if apply_compression:
        file_path, compressed_size = compress_image(file_path, quality=80)

    if apply_watermark:
        file_path = add_watermark(file_path, text=f"BrewTrack B{batch_id}")
        has_watermark = True

    file_size = compressed_size if apply_compression else original_size
    thumbnail_path = None
    if create_thumb:
        thumb_result = create_thumbnail(file_path, thumb_dir)
        if thumb_result:
            thumbnail_path = f"/uploads/{batch_subdir}/thumbnails/{os.path.basename(thumb_result)}"

    relative_file_path = f"/uploads/{batch_subdir}/{stored_filename}"

    return {
        "original_filename": file.filename or stored_filename,
        "stored_filename": stored_filename,
        "file_path": relative_file_path,
        "thumbnail_path": thumbnail_path,
        "file_size": original_size,
        "compressed_size": compressed_size,
        "width": width,
        "height": height,
        "taken_at": taken_at,
        "has_watermark": has_watermark,
        "abs_file_path": file_path,
    }


async def process_multiple_photos(
    files: List[UploadFile],
    batch_id: int,
    apply_compression: bool = True,
    apply_watermark: bool = True,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    results = []
    failed = []
    for f in files:
        try:
            result = await process_brew_photo(
                f, batch_id, apply_compression, apply_watermark,
            )
            results.append(result)
        except HTTPException as e:
            failed.append({
                "filename": f.filename,
                "error": e.detail,
            })
        except Exception as e:
            failed.append({
                "filename": f.filename,
                "error": str(e),
            })
    results.sort(key=lambda x: (x.get("taken_at") or datetime.max))
    return results, failed
