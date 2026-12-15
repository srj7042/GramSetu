import cv2
from fastapi.testclient import TestClient
import numpy as np
from onnx import TensorProto, helper

from app.core.database import get_session_factory
from app.models import CropModel


def _make_sharp_test_jpeg(width: int = 256, height: int = 256) -> bytes:
    rng = np.random.default_rng(42)
    img = rng.integers(40, 220, size=(height, width, 3), dtype=np.uint8)
    # Add sharp checkerboard edges for high Laplacian variance
    img[::8, :, :] = 20
    img[:, ::8, :] = 235
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _register_and_login(client: TestClient, phone: str):
    r = client.post(
        "/api/v1/auth/register",
        json={"phone": phone, "password": "Password#123", "full_name": "Crop Tester", "preferred_language": "en"},
    )
    assert r.status_code == 201


def test_crop_upload_validation_and_model_unavailable(client: TestClient):
    _register_and_login(client, "9800000020")

    # 1. Reject invalid file
    bad = client.post(
        "/api/v1/crop-intelligence/analyze",
        data={"crop_code": "wheat"},
        files={"image": ("bad.jpg", b"not-an-image", "image/jpeg")},
    )
    assert bad.status_code == 422

    # 2. Reject tiny image
    tiny = np.full((32, 32, 3), 120, dtype=np.uint8)
    _, tiny_buf = cv2.imencode(".jpg", tiny)
    tiny_resp = client.post(
        "/api/v1/crop-intelligence/analyze",
        data={"crop_code": "wheat"},
        files={"image": ("tiny.jpg", tiny_buf.tobytes(), "image/jpeg")},
    )
    assert tiny_resp.status_code == 422

    # 3. Valid image with no active model -> honest model_unavailable + signed thumbnail + escalation
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        db.query(CropModel).delete()
        db.commit()
    finally:
        db.close()

    good_jpeg = _make_sharp_test_jpeg()
    ok_resp = client.post(
        "/api/v1/crop-intelligence/analyze",
        data={"crop_code": "wheat"},
        files={"image": ("leaf.jpg", good_jpeg, "image/jpeg")},
    )
    assert ok_resp.status_code == 201, ok_resp.text
    body = ok_resp.json()
    assert body["status"] == "model_unavailable"
    assert body["predicted_label"] is None
    assert body["thumbnail_url"] is not None

    # Signed URL works, tampered URL fails
    media_resp = client.get(body["thumbnail_url"])
    assert media_resp.status_code == 200
    bad_sig = client.get(body["thumbnail_url"] + "tamper")
    assert bad_sig.status_code == 403

    # Escalation works
    esc = client.post(
        "/api/v1/crop-intelligence/escalate",
        json={"diagnosis_id": body["id"], "farmer_notes": "Yellow spots on wheat leaf"},
    )
    assert esc.status_code == 201
    assert esc.json()["status"] == "open"

    # Delete diagnosis works
    del_resp = client.delete(f"/api/v1/crop-intelligence/history/{body['id']}")
    assert del_resp.status_code == 204
    hist_after = client.get("/api/v1/crop-intelligence/history")
    assert hist_after.status_code == 200
    assert hist_after.json() == []


def test_unsupported_crop_and_low_confidence_onnx(client: TestClient, tmp_path):
    _register_and_login(client, "9800000021")

    # Build a tiny ONNX model that outputs [0.0, 0.0] -> softmax [0.5, 0.5] (below 0.80 threshold)
    X = helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, 3, 16, 16])
    Y = helper.make_tensor_value_info("output", TensorProto.FLOAT, [1, 2])
    const_tensor = helper.make_tensor("zero_logits", TensorProto.FLOAT, [1, 2], [0.0, 0.0])
    const_node = helper.make_node("Constant", inputs=[], outputs=["output"], value=const_tensor)
    graph = helper.make_graph([const_node], "tiny_test_model", [X], [Y])
    model_proto = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    onnx_path = tmp_path / "wheat_test.onnx"
    onnx_path.write_bytes(model_proto.SerializeToString())

    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        db.query(CropModel).delete()
        db.add(
            CropModel(
                name="wheat_leaf_screen",
                version="0.1.0",
                artifact_path=str(onnx_path),
                supported_crops=["wheat"],
                supported_classes=["Healthy", "Yellow Rust"],
                input_dimensions={"width": 16, "height": 16},
                preprocessing_config={"normalize": "0_1"},
                label_mapping={"0": "Healthy", "1": "Yellow Rust"},
                evaluation_metrics={"val_acc": 0.85},
                dataset_provenance="Unit test fixture",
                license="MIT",
                confidence_threshold=0.80,
                is_active=True,
            )
        )
        db.commit()
    finally:
        db.close()

    good_jpeg = _make_sharp_test_jpeg()

    # 1. Unsupported crop -> unsupported_crop
    unsup = client.post(
        "/api/v1/crop-intelligence/analyze",
        data={"crop_code": "onion"},
        files={"image": ("onion.jpg", good_jpeg, "image/jpeg")},
    )
    assert unsup.status_code == 201
    assert unsup.json()["status"] == "unsupported_crop"

    # 2. Supported crop with 0.50 confidence < 0.80 -> low_confidence
    lowc = client.post(
        "/api/v1/crop-intelligence/analyze",
        data={"crop_code": "wheat"},
        files={"image": ("wheat.jpg", good_jpeg, "image/jpeg")},
    )
    assert lowc.status_code == 201
    assert lowc.json()["status"] == "low_confidence"
    assert lowc.json()["confidence"] == 0.5
    assert "threshold" in lowc.json()["uncertainty_warning"].lower()
