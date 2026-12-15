from dataclasses import dataclass
import cv2
import numpy as np


ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
MIN_WIDTH = 128
MIN_HEIGHT = 128
MIN_BLUR_VARIANCE = 20.0
MIN_BRIGHTNESS = 25.0
MAX_BRIGHTNESS = 245.0


@dataclass
class ImageCheckResult:
    passed: bool
    rejection_reason: str | None
    quality_checks: dict
    compressed_jpeg: bytes | None
    thumbnail_jpeg: bytes | None
    decoded_bgr: np.ndarray | None


def validate_and_process_image(raw_bytes: bytes, content_type: str | None, max_bytes: int) -> ImageCheckResult:
    if not raw_bytes:
        return ImageCheckResult(False, "Empty file uploaded.", {"empty": True}, None, None, None)

    if len(raw_bytes) > max_bytes:
        return ImageCheckResult(
            False,
            f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            {"size_bytes": len(raw_bytes), "max_bytes": max_bytes},
            None,
            None,
            None,
        )

    if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
        return ImageCheckResult(
            False,
            f"Unsupported image format '{content_type}'. Use JPEG, PNG, or WebP.",
            {"content_type": content_type},
            None,
            None,
            None,
        )

    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return ImageCheckResult(
            False,
            "Invalid or corrupted image file.",
            {"decodable": False},
            None,
            None,
            None,
        )

    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))

    checks = {
        "width": int(width),
        "height": int(height),
        "size_bytes": len(raw_bytes),
        "blur_variance": round(blur_var, 2),
        "brightness": round(brightness, 2),
        "resolution_ok": width >= MIN_WIDTH and height >= MIN_HEIGHT,
        "focus_ok": blur_var >= MIN_BLUR_VARIANCE,
        "lighting_ok": MIN_BRIGHTNESS <= brightness <= MAX_BRIGHTNESS,
    }

    if not checks["resolution_ok"]:
        return ImageCheckResult(
            False,
            f"Image resolution ({width}x{height}) is too low. Minimum is {MIN_WIDTH}x{MIN_HEIGHT}.",
            checks,
            None,
            None,
            None,
        )

    if not checks["focus_ok"]:
        return ImageCheckResult(
            False,
            "Image is too blurry for reliable inspection. Please capture a clearer photo.",
            checks,
            None,
            None,
            None,
        )

    if not checks["lighting_ok"]:
        return ImageCheckResult(
            False,
            "Image lighting is too dark or overexposed. Please retake in natural daylight.",
            checks,
            None,
            None,
            None,
        )

    # Compress original (resize max 1280px longest edge) and create 320px thumbnail
    max_edge = max(width, height)
    save_img = img
    if max_edge > 1280:
        scale = 1280.0 / max_edge
        save_img = cv2.resize(img, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)

    ok_full, buf_full = cv2.imencode(".jpg", save_img, [cv2.IMWRITE_JPEG_QUALITY, 82])
    thumb_scale = 320.0 / max(save_img.shape[:2])
    thumb_img = cv2.resize(
        save_img,
        (max(1, int(save_img.shape[1] * thumb_scale)), max(1, int(save_img.shape[0] * thumb_scale))),
        interpolation=cv2.INTER_AREA,
    )
    ok_thumb, buf_thumb = cv2.imencode(".jpg", thumb_img, [cv2.IMWRITE_JPEG_QUALITY, 75])

    return ImageCheckResult(
        True,
        None,
        checks,
        buf_full.tobytes() if ok_full else raw_bytes,
        buf_thumb.tobytes() if ok_thumb else None,
        img,
    )
