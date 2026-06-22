import io
import os
import re
import uuid
from datetime import datetime
from typing import Optional, Tuple, Dict, Any
from PIL import Image, ImageDraw, ImageFont, ExifTags

from app.core.config import settings


def extract_exif_datetime(image_path: str) -> Optional[datetime]:
    try:
        img = Image.open(image_path)
        exif_data = img._getexif()
        if not exif_data:
            return None
        datetime_tag = 36867
        if datetime_tag in exif_data:
            dt_str = exif_data[datetime_tag]
            return datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
        return None
    except Exception:
        return None


def get_image_dimensions(image_path: str) -> Tuple[Optional[int], Optional[int]]:
    try:
        img = Image.open(image_path)
        return img.width, img.height
    except Exception:
        return None, None


def compress_image(
    src_path: str,
    dst_path: Optional[str] = None,
    max_width: int = 1920,
    max_height: int = 1920,
    quality: int = 85,
) -> Tuple[str, int]:
    if dst_path is None:
        dst_path = src_path

    try:
        img = Image.open(src_path)
        img = img.convert("RGB") if img.mode in ("RGBA", "P") else img

        if img.width > max_width or img.height > max_height:
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

        img.save(dst_path, "JPEG", quality=quality, optimize=True, progressive=True)

        compressed_size = os.path.getsize(dst_path)
        return dst_path, compressed_size
    except Exception:
        try:
            original_size = os.path.getsize(src_path)
            return src_path, original_size
        except Exception:
            return src_path, 0


def create_thumbnail(
    src_path: str,
    dst_dir: str,
    size: Tuple[int, int] = (300, 300),
) -> Optional[str]:
    try:
        os.makedirs(dst_dir, exist_ok=True)
        filename = os.path.basename(src_path)
        name, ext = os.path.splitext(filename)
        thumb_filename = f"{name}_thumb{ext}"
        dst_path = os.path.join(dst_dir, thumb_filename)

        img = Image.open(src_path)
        img = img.convert("RGB") if img.mode in ("RGBA", "P") else img
        img.thumbnail(size, Image.Resampling.LANCZOS)
        img.save(dst_path, "JPEG", quality=80, optimize=True)

        return dst_path
    except Exception:
        return None


def add_watermark(
    image_path: str,
    text: str = "BrewTrack",
    position: str = "bottom-right",
    opacity: int = 128,
) -> str:
    try:
        img = Image.open(image_path).convert("RGBA")
        width, height = img.size

        overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)

        try:
            font_size = max(12, min(width, height) // 50)
        except Exception:
            font_size = 20

        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except Exception:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        margin = 15

        if position == "bottom-right":
            x = width - text_width - margin
            y = height - text_height - margin
        elif position == "bottom-left":
            x = margin
            y = height - text_height - margin
        elif position == "top-right":
            x = width - text_width - margin
            y = margin
        elif position == "top-left":
            x = margin
            y = margin
        else:
            x = (width - text_width) // 2
            y = (height - text_height) // 2

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        full_text = f"{text}\n{timestamp}"

        draw.text((x, y), full_text, font=font, fill=(255, 255, 255, opacity))

        watermarked = Image.alpha_composite(img, overlay)
        watermarked = watermarked.convert("RGB")
        watermarked.save(image_path, "JPEG", quality=90, optimize=True)

        return image_path
    except Exception:
        return image_path


def extract_gravity_from_text(text: str) -> Dict[str, Any]:
    if not text:
        return {}

    result = {
        "gravity": None,
        "temperature": None,
        "ph": None,
        "confidence": 0.0,
        "raw_text": text,
    }

    gravity_patterns = [
        r'SG\s*[:=]\s*(1\.\d{1,4})',
        r'\b(1\.\d{1,4})\b',
        r'\b(\d{3})\b',
    ]

    for pattern in gravity_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            try:
                val = float(match)
                if 1.0 <= val <= 1.2:
                    result["gravity"] = val
                    result["confidence"] += 0.3
                    break
                elif val > 100 and val < 120:
                    result["gravity"] = 1.0 + val / 1000
                    result["confidence"] += 0.2
                    break
            except (ValueError, TypeError):
                continue

    temp_patterns = [
        r'(?:Temp|T|温度)\s*[:=]?\s*(\d{1,3}(?:\.\d{1,2})?)\s*°?[Cc]?',
        r'(\d{1,3}(?:\.\d{1,2})?)\s*°[Cc]',
    ]

    for pattern in temp_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            try:
                val = float(match[0] if isinstance(match, tuple) else match)
                if 0 <= val <= 120:
                    result["temperature"] = val
                    result["confidence"] += 0.2
                    break
            except (ValueError, TypeError):
                continue

    ph_patterns = [
        r'pH\s*[:=]\s*(\d{1,2}(?:\.\d{1,2})?)',
        r'\bpH\s*[:=]?\s*(\d{1,2}(?:\.\d{1,2})?)',
    ]

    for pattern in ph_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            try:
                val = float(match)
                if 2 <= val <= 8:
                    result["ph"] = val
                    result["confidence"] += 0.2
                    break
            except (ValueError, TypeError):
                continue

    result["confidence"] = min(result["confidence"], 1.0)
    return result


def perform_ocr(image_path: str) -> Dict[str, Any]:
    ocr_text = ""
    success = False
    error_msg = ""
    try:
        import pytesseract
        try:
            img = Image.open(image_path)
            try:
                ocr_text = pytesseract.image_to_string(img, lang='eng')
                success = True
            except Exception as e:
                error_msg = str(e)
        except Exception as e:
            error_msg = str(e)
    except ImportError:
        error_msg = "pytesseract not installed"

    if not success:
        return {"success": False, "error": error_msg or "OCR processing failed", "raw_text": ocr_text}

    extracted = extract_gravity_from_text(ocr_text)

    return {
        "success": True,
        "raw_text": ocr_text,
        "gravity": extracted.get("gravity"),
        "temperature": extracted.get("temperature"),
        "ph": extracted.get("ph"),
        "confidence": extracted.get("confidence", 0.0),
    }
