import os
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings


ALLOWED_EXTENSIONS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


class StorageService:
    """Handles secure image upload validation and storage (local disk or Firebase Cloud Storage)."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.upload_dir = Path(self.settings.LOCAL_UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save_image(self, file: UploadFile, owner_id: str) -> Tuple[str, bytes]:
        filename = (file.filename or "upload.png").lower()
        ext = os.path.splitext(filename)[1]
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file type. Only JPG, PNG, and WEBP images are permitted.",
            )

        content = await file.read()
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

        if len(content) > self.settings.MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="File exceeds maximum 5 MB upload limit.",
            )

        # Verify actual image magic bytes with Pillow
        from io import BytesIO
        from PIL import Image, UnidentifiedImageError

        try:
            with Image.open(BytesIO(content)) as img:
                img.verify()
            with Image.open(BytesIO(content)) as img2:
                fmt = (img2.format or "").upper()
                if fmt not in {"JPEG", "PNG", "WEBP"}:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid image format '{fmt}'. Allowed: JPEG, PNG, WEBP.",
                    )
        except HTTPException:
            raise
        except (UnidentifiedImageError, Exception):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is corrupted or not a valid image.",
            )

        safe_name = f"{uuid.uuid4().hex}{ext}"

        if self.settings.DATABASE_BACKEND.lower() == "firestore" and self.settings.FIREBASE_STORAGE_BUCKET:
            try:
                from firebase_admin import storage as fb_storage

                bucket = fb_storage.bucket(self.settings.FIREBASE_STORAGE_BUCKET)
                blob = bucket.blob(f"reports/{owner_id}/{safe_name}")
                blob.upload_from_string(content, content_type=ALLOWED_EXTENSIONS[ext])
                blob.make_public()
                return blob.public_url, content
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Firebase Storage upload failed: {exc}",
                )

        # Default local secure disk storage
        owner_dir = self.upload_dir / owner_id
        owner_dir.mkdir(parents=True, exist_ok=True)
        dest = owner_dir / safe_name
        dest.write_bytes(content)
        return f"/api/uploads/{owner_id}/{safe_name}", content

    def resolve_local_bytes(self, image_url: str) -> bytes | None:
        if not image_url:
            return None
        if image_url.startswith("/api/uploads/"):
            rel = image_url.replace("/api/uploads/", "", 1)
            candidate = (self.upload_dir / rel).resolve()
            if str(candidate).startswith(str(self.upload_dir.resolve())) and candidate.is_file():
                return candidate.read_bytes()
        return None

    def load_images_bytes(self, image_urls: list[str], limit: int = 5) -> list[bytes]:
        """Load local image bytes safely for up to `limit` uploaded report images."""
        out: list[bytes] = []
        for url in image_urls[:limit]:
            b = self.resolve_local_bytes(url)
            if b:
                out.append(b)
        return out
