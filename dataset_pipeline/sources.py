import csv
import io
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass

from dataset_pipeline.config import HTTP_TIMEOUT, USER_AGENT


@dataclass
class SourceRecord:
    source_id: str
    name: str
    url: str
    license_name: str
    license_url: str
    verified: bool
    notes: str


SOURCE_REGISTRY = [
    SourceRecord(
        source_id="digigreen",
        name="Digital Green Crop Disease Images",
        url="https://huggingface.co/datasets/DigiGreen/Crop_Disease_Images",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        verified=True,
        notes="Indian field images; selective HTTP via annotations.csv.",
    ),
    SourceRecord(
        source_id="plantvillage",
        name="PlantVillage Dataset (spMohanty GitHub)",
        url="https://github.com/spMohanty/PlantVillage-Dataset",
        license_name="CC0 1.0",
        license_url="https://creativecommons.org/publicdomain/zero/1.0/",
        verified=True,
        notes="Open-access leaf dataset; selective HTTP per folder (no bell pepper substitution for chilli).",
    ),
    SourceRecord(
        source_id="agml_sugarcane",
        name="Project-AgML Sugarcane Leaf Disease (CC BY 4.0)",
        url="https://huggingface.co/datasets/Project-AgML/sugarcane_leaf_disease_classification",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        verified=True,
        notes="Streamed selectively via HF Datasets Server API (avoids 578 MB Mendeley zip download).",
    ),
    SourceRecord(
        source_id="mendeley_tom2024",
        name="TOM2024 (Mendeley 3d4yg89rtr/1)",
        url="https://data.mendeley.com/datasets/3d4yg89rtr/1",
        license_name="UNVERIFIED",
        license_url="",
        verified=False,
        notes="Skipped: public API returned no license and no accessible file list.",
    ),
    SourceRecord(
        source_id="agml_rice_india",
        name="Project-AgML Rice Leaf Disease (India)",
        url="https://huggingface.co/datasets/Project-AgML/rice_leaf_disease_classification_india",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        verified=True,
        notes="Streamed selectively via HF Datasets Server API.",
    ),
    SourceRecord(
        source_id="agml_cotton_raw",
        name="Project-AgML Cotton Leaf Disease (Raw Split)",
        url="https://huggingface.co/datasets/Project-AgML/cotton_leaf_disease_classification_bangladesh_2",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        verified=True,
        notes="Streamed selectively from config=raw (excludes augmented).",
    ),
    SourceRecord(
        source_id="agml_onion_raw",
        name="Project-AgML COLD Onion Leaf Disease (Raw Split)",
        url="https://huggingface.co/datasets/Project-AgML/COLD_onion_leaf_disease_classification",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        verified=True,
        notes="Streamed selectively from config=raw (excludes augmented).",
    ),
    SourceRecord(
        source_id="agml_brinjal",
        name="Project-AgML BrinjalFruitX Disease Classification",
        url="https://huggingface.co/datasets/Project-AgML/BrinjalFruitX_disease_classification",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        verified=True,
        notes="Streamed selectively via HF Datasets Server API.",
    ),
]


def http_get_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
        return resp.read().decode("utf-8", errors="replace")


def slugify_label(label: str) -> str:
    s = label.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_") or "unknown"


def normalize_digigreen_crop(raw_crop: str) -> str | None:
    c = raw_crop.strip().lower()
    mapping = {
        "wheat": "wheat",
        "rice": "rice",
        "paddy": "rice",
        "tomato": "tomato",
        "onion": "onion",
        "maize": "maize",
        "corn": "maize",
        "potato": "potato",
        "cotton": "cotton",
        "chilli": "chilli",
        "chili": "chilli",
        "brinjal": "brinjal",
        "eggplant": "brinjal",
        "sugarcane": "sugarcane",
    }
    return mapping.get(c)


def discover_digigreen_candidates() -> list[dict]:
    url = "https://huggingface.co/datasets/DigiGreen/Crop_Disease_Images/resolve/main/annotations.csv"
    text = http_get_text(url)
    rows = list(csv.DictReader(io.StringIO(text)))
    items: list[dict] = []
    for row in rows:
        crop = normalize_digigreen_crop(row.get("crop") or "")
        if not crop:
            continue
        diag = (row.get("diagnosis") or "").strip()
        if not diag:
            continue
        # Take primary diagnosis before ';' for clean class folder
        primary = diag.split(";")[0].strip()
        is_healthy = "healthy" in primary.lower()
        disease_slug = "healthy" if is_healthy else slugify_label(primary)
        rel_path = (row.get("image_file") or "").strip()
        if not rel_path:
            continue
        items.append({
            "source_id": "digigreen",
            "crop": crop,
            "disease": disease_slug,
            "health_status": "healthy" if is_healthy else "diseased",
            "original_filename": rel_path.split("/")[-1],
            "download_url": f"https://huggingface.co/datasets/DigiGreen/Crop_Disease_Images/resolve/main/{rel_path}",
            "license": "CC BY 4.0",
            "annotation_type": "classification",
        })
    return items


def discover_hf_streaming_candidates(
    source_id: str,
    dataset_id: str,
    config_name: str,
    crop: str,
    healthy_labels: set[str],
    max_scan_rows: int = 800,
) -> list[dict]:
    items: list[dict] = []
    offset = 0
    batch = 100
    label_names: list[str] | None = None
    step = batch
    scanned = 0

    while scanned < max_scan_rows:
        url = (
            f"https://datasets-server.huggingface.co/rows?"
            f"dataset={dataset_id}&config={config_name}&split=train&offset={offset}&length={batch}"
        )
        try:
            data = http_get_json(url)
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404, 422):
                break
            raise
        if label_names is None:
            for feat in data.get("features", []):
                if feat.get("name") == "label":
                    label_names = feat.get("type", {}).get("names", [])
            total_rows = int(data.get("num_rows_total") or 0)
            if total_rows > max_scan_rows:
                num_calls = max(1, max_scan_rows // batch)
                step = max(batch, total_rows // num_calls)
        rows = data.get("rows", [])
        if not rows:
            break

        for r in rows:
            row_idx = r.get("row_idx")
            row = r.get("row", {})
            img_obj = row.get("image") or {}
            img_url = img_obj.get("src")
            lbl_idx = row.get("label")
            if not img_url or lbl_idx is None or not label_names:
                continue
            raw_label = str(label_names[int(lbl_idx)])
            is_healthy = raw_label.strip().lower() in healthy_labels
            disease_slug = "healthy" if is_healthy else slugify_label(raw_label)
            items.append({
                "source_id": source_id,
                "crop": crop,
                "disease": disease_slug,
                "health_status": "healthy" if is_healthy else "diseased",
                "original_filename": f"{source_id}_{row_idx}.jpg",
                "download_url": img_url,
                "license": "CC BY 4.0",
                "annotation_type": "classification",
            })

        scanned += len(rows)
        offset += step
        if len(rows) < batch:
            break
    return items


def discover_plantvillage_candidates() -> list[dict]:
    folder_map = {
        "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": ("maize", "cercospora_gray_leaf_spot", "diseased"),
        "Corn_(maize)___Common_rust_": ("maize", "common_rust", "diseased"),
        "Corn_(maize)___Northern_Leaf_Blight": ("maize", "northern_leaf_blight", "diseased"),
        "Corn_(maize)___healthy": ("maize", "healthy", "healthy"),
        "Potato___Early_blight": ("potato", "early_blight", "diseased"),
        "Potato___Late_blight": ("potato", "late_blight", "diseased"),
        "Potato___healthy": ("potato", "healthy", "healthy"),
        "Tomato___Bacterial_spot": ("tomato", "bacterial_spot", "diseased"),
        "Tomato___Early_blight": ("tomato", "early_blight", "diseased"),
        "Tomato___Late_blight": ("tomato", "late_blight", "diseased"),
        "Tomato___Leaf_Mold": ("tomato", "leaf_mold", "diseased"),
        "Tomato___Septoria_leaf_spot": ("tomato", "septoria_leaf_spot", "diseased"),
        "Tomato___healthy": ("tomato", "healthy", "healthy"),
    }
    items: list[dict] = []
    for folder, (crop, disease, health) in folder_map.items():
        encoded = urllib.request.quote(folder)
        url = f"https://api.github.com/repos/spMohanty/PlantVillage-Dataset/contents/raw/color/{encoded}"
        files = http_get_json(url)
        for f in files[:40]:  # Take at most 40 candidates per folder (limit is 30 unique)
            if not isinstance(f, dict) or not f.get("download_url"):
                continue
            items.append({
                "source_id": "plantvillage",
                "crop": crop,
                "disease": disease,
                "health_status": health,
                "original_filename": f["name"],
                "download_url": f["download_url"],
                "license": "CC0 1.0",
                "annotation_type": "classification",
            })
    return items
