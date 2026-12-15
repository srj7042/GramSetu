from pathlib import Path
import uuid

from app.core.config import get_settings
from app.core.security import create_signed_storage_token


class LocalPrivateStorage:
    def __init__(self, base_dir: str | None = None):
        settings = get_settings()
        self.base_dir = Path(base_dir or settings.LOCAL_STORAGE_DIR).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, object_key: str) -> Path:
        clean_parts = [p for p in Path(object_key).parts if p not in ("", ".", "..", "/", "\\")]
        if not clean_parts:
            raise ValueError("Invalid object key.")
        target = (self.base_dir / Path(*clean_parts)).resolve()
        base_str = str(self.base_dir)
        if not str(target).startswith(base_str + "/") and str(target) != base_str:
            raise ValueError("Path traversal attempt detected.")
        return target

    def save_bytes(self, folder: str, ext: str, data: bytes) -> str:
        safe_folder = Path(folder).name
        safe_ext = ext.lstrip(".").lower()
        if safe_ext not in ("jpg", "jpeg", "png", "webp"):
            safe_ext = "jpg"
        object_key = f"{safe_folder}/{uuid.uuid4().hex}.{safe_ext}"
        target = self._safe_resolve(object_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return object_key

    def read_bytes(self, object_key: str) -> bytes:
        target = self._safe_resolve(object_key)
        if not target.is_file():
            raise FileNotFoundError("Stored object not found.")
        return target.read_bytes()

    def delete_bytes(self, object_key: str) -> None:
        try:
            target = self._safe_resolve(object_key)
            target.unlink(missing_ok=True)
        except ValueError:
            pass

    def build_signed_url(self, object_key: str, user_id: str, expires_seconds: int = 300) -> str:
        sig, exp = create_signed_storage_token(object_key, user_id, expires_seconds)
        return f"/api/v1/crop-intelligence/media/{object_key}?uid={user_id}&exp={exp}&sig={sig}"


storage_service = LocalPrivateStorage()
