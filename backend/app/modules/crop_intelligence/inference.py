from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort

from app.models import CropModel


@dataclass
class InferenceOutcome:
    status: str  # diagnosed | low_confidence | unsupported_crop | model_unavailable
    model: CropModel | None
    predicted_label: str | None
    confidence: float | None
    uncertainty_warning: str | None


def run_model_inference(
    img_bgr: np.ndarray,
    crop_code: str,
    active_models: list[CropModel],
) -> InferenceOutcome:
    if not active_models:
        return InferenceOutcome(
            status="model_unavailable",
            model=None,
            predicted_label=None,
            confidence=None,
            uncertainty_warning=(
                "No validated crop disease model is currently active. "
                "Your image passed quality checks and can be escalated to an agricultural expert."
            ),
        )

    matching_model = next(
        (m for m in active_models if crop_code.lower() in [c.lower() for c in (m.supported_crops or [])]),
        None,
    )
    if not matching_model:
        return InferenceOutcome(
            status="unsupported_crop",
            model=None,
            predicted_label=None,
            confidence=None,
            uncertainty_warning=(
                f"No active validated model supports crop '{crop_code}'. "
                "Please escalate to an agricultural expert instead of relying on an unvalidated prediction."
            ),
        )

    artifact = Path(matching_model.artifact_path)
    if not artifact.is_file():
        return InferenceOutcome(
            status="model_unavailable",
            model=matching_model,
            predicted_label=None,
            confidence=None,
            uncertainty_warning=(
                f"Model '{matching_model.name}' ({matching_model.version}) artifact is not present on server. "
                "Escalate to an agricultural expert."
            ),
        )

    dims = matching_model.input_dimensions or {"width": 224, "height": 224}
    w = int(dims.get("width", 224))
    h = int(dims.get("height", 224))
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    nchw = np.transpose(resized, (2, 0, 1))[None, ...]

    session = ort.InferenceSession(str(artifact), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    outputs = session.run(None, {input_name: nchw})
    logits = np.asarray(outputs[0]).squeeze()
    exp_logits = np.exp(logits - np.max(logits))
    probs = exp_logits / np.sum(exp_logits)

    best_idx = int(np.argmax(probs))
    confidence = float(probs[best_idx])
    label = (matching_model.label_mapping or {}).get(str(best_idx))
    if not label and matching_model.supported_classes and best_idx < len(matching_model.supported_classes):
        label = str(matching_model.supported_classes[best_idx])

    if confidence < matching_model.confidence_threshold:
        return InferenceOutcome(
            status="low_confidence",
            model=matching_model,
            predicted_label=label,
            confidence=round(confidence, 4),
            uncertainty_warning=(
                f"Prediction confidence ({confidence:.0%}) is below the validation threshold "
                f"({matching_model.confidence_threshold:.0%}). Do not treat this as a confirmed diagnosis; "
                "please escalate to an agricultural expert."
            ),
        )

    return InferenceOutcome(
        status="diagnosed",
        model=matching_model,
        predicted_label=label,
        confidence=round(confidence, 4),
        uncertainty_warning=(
            "Automated screening only. Consult your local Krishi Vigyan Kendra (KVK) before applying treatments."
        ),
    )
