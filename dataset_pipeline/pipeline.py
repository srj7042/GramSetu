"""GramSetu Automated Selective Dataset Downloader & Preparation Pipeline."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import random
import shutil
import time
import urllib.error
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import cv2

from dataset_pipeline.config import (
    ALLOWED_CROPS,
    DATASET_DIR,
    HTTP_TIMEOUT,
    MAX_HEALTHY_PER_CROP,
    MAX_IMAGES_PER_CROP,
    MAX_IMAGES_PER_DISEASE_CLASS,
    MAX_RETRIES,
    MAX_STORAGE_BYTES,
    METADATA_DIR,
    MIN_FREE_DISK_BYTES,
    PROCESSED_DIR,
    RAW_DIR,
    TARGET_EXTRACTED_BYTES,
    TEST_RATIO,
    TRAIN_RATIO,
    USER_AGENT,
    VAL_RATIO,
)
from dataset_pipeline.sources import (
    SOURCE_REGISTRY,
    discover_digigreen_candidates,
    discover_hf_streaming_candidates,
    discover_plantvillage_candidates,
    http_get_json,
    slugify_label,
)


def ensure_directories() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    for crop in ALLOWED_CROPS:
        (PROCESSED_DIR / crop).mkdir(parents=True, exist_ok=True)


def check_disk_and_budget(current_used_bytes: int, incoming_bytes: int = 0) -> None:
    usage = shutil.disk_usage(DATASET_DIR)
    if usage.free < MIN_FREE_DISK_BYTES:
        raise RuntimeError(
            f"Insufficient free disk space ({usage.free:,} bytes < {MIN_FREE_DISK_BYTES:,} bytes)."
        )
    if current_used_bytes + incoming_bytes > MAX_STORAGE_BYTES:
        raise RuntimeError(
            f"Storage budget exceeded: {current_used_bytes + incoming_bytes:,} > {MAX_STORAGE_BYTES:,} bytes."
        )


def dir_size_bytes(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, _, files in os.walk(path):
        for fn in files:
            fp = Path(root) / fn
            if fp.is_file():
                total += fp.stat().st_size
    return total


def download_file_with_resume(url: str, dest: Path, expected_max_bytes: int | None = None) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")

    if dest.exists() and dest.stat().st_size > 0:
        return 0  # Already downloaded

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            existing_size = part.stat().st_size if part.exists() else 0
            headers = {"User-Agent": USER_AGENT}
            if existing_size > 0:
                headers["Range"] = f"bytes={existing_size}-"

            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                status = getattr(resp, "status", 200)
                mode = "ab" if (status == 206 and existing_size > 0) else "wb"
                downloaded = 0
                with open(part, mode) as f:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        downloaded += len(chunk)
                        if expected_max_bytes and (existing_size + downloaded) > expected_max_bytes:
                            raise RuntimeError("Download exceeded expected per-file size limit.")
                        f.write(chunk)
            part.rename(dest)
            return dest.stat().st_size
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt == MAX_RETRIES:
                raise RuntimeError(f"Failed after {MAX_RETRIES} attempts: {exc}") from exc
            time.sleep(1.5 * attempt)
    return 0


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def validate_image_file(path: Path) -> bool:
    img = cv2.imread(str(path))
    if img is None:
        return False
    h, w = img.shape[:2]
    return h >= 32 and w >= 32


def write_source_licenses_csv() -> None:
    out = METADATA_DIR / "source_licenses.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_id", "name", "url", "license_name", "license_url", "verified", "notes"])
        for s in SOURCE_REGISTRY:
            w.writerow([s.source_id, s.name, s.url, s.license_name, s.license_url, s.verified, s.notes])


def build_selective_manifest() -> list[dict]:
    print("1. Inspecting approved sources & building selective manifest...")
    all_candidates: list[dict] = []

    # 1. DigiGreen (Indian field images, CC BY 4.0)
    all_candidates.extend(discover_digigreen_candidates())

    # 2. Project-AgML Rice India (CC BY 4.0)
    all_candidates.extend(
        discover_hf_streaming_candidates(
            source_id="agml_rice_india",
            dataset_id="Project-AgML/rice_leaf_disease_classification_india",
            config_name="default",
            crop="rice",
            healthy_labels={"healthy"},
            max_scan_rows=500,
        )
    )

    # 3. Project-AgML Cotton Raw (CC BY 4.0)
    all_candidates.extend(
        discover_hf_streaming_candidates(
            source_id="agml_cotton_raw",
            dataset_id="Project-AgML/cotton_leaf_disease_classification_bangladesh_2",
            config_name="raw",
            crop="cotton",
            healthy_labels={"healthy leaf", "healthy"},
            max_scan_rows=600,
        )
    )

    # 4. Project-AgML COLD Onion Raw (CC BY 4.0)
    all_candidates.extend(
        discover_hf_streaming_candidates(
            source_id="agml_onion_raw",
            dataset_id="Project-AgML/COLD_onion_leaf_disease_classification",
            config_name="raw",
            crop="onion",
            healthy_labels={"healthy"},
            max_scan_rows=500,
        )
    )

    # 5. Project-AgML Brinjal (CC BY 4.0)
    all_candidates.extend(
        discover_hf_streaming_candidates(
            source_id="agml_brinjal",
            dataset_id="Project-AgML/BrinjalFruitX_disease_classification",
            config_name="default",
            crop="brinjal",
            healthy_labels={"healty brinjal", "healthy brinjal", "healthy"},
            max_scan_rows=500,
        )
    )

    # 6. Project-AgML Sugarcane (CC BY 4.0, selective HF streaming)
    all_candidates.extend(
        discover_hf_streaming_candidates(
            source_id="agml_sugarcane",
            dataset_id="Project-AgML/sugarcane_leaf_disease_classification",
            config_name="default",
            crop="sugarcane",
            healthy_labels={"healthy"},
            max_scan_rows=1000,
        )
    )

    # 7. PlantVillage (CC0 1.0 - Tomato, Potato, Maize)
    all_candidates.extend(discover_plantvillage_candidates())

    # Enforce per-crop, per-disease, and healthy limits BEFORE downloading
    selected: list[dict] = []
    crop_counts: Counter[str] = Counter()
    class_counts: Counter[tuple[str, str]] = Counter()

    for item in all_candidates:
        crop = item["crop"]
        disease = item["disease"]
        if crop not in ALLOWED_CROPS:
            continue
        if crop_counts[crop] >= MAX_IMAGES_PER_CROP:
            continue
        limit = MAX_HEALTHY_PER_CROP if item["health_status"] == "healthy" else MAX_IMAGES_PER_DISEASE_CLASS
        if class_counts[(crop, disease)] >= limit:
            continue
        crop_counts[crop] += 1
        class_counts[(crop, disease)] += 1
        selected.append(item)

    planned_path = METADATA_DIR / "planned_manifest.json"
    with open(planned_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "total_planned_http_images": len(selected),
                "estimated_http_bytes": len(selected) * 180_000,
                "planned_per_crop": dict(crop_counts),
                "items": selected,
            },
            f,
            indent=2,
        )
    print(f"   Planned HTTP images: {len(selected)} (est. ~{len(selected) * 180_000 / 1e6:.1f} MB)")
    return selected


def process_mendeley_sugarcane(
    seen_hashes: dict[str, str],
    manifest_rows: list[dict],
    duplicates: list[dict],
    failures: list[dict],
) -> tuple[int, int]:
    """Inspect Mendeley Sugarcane zips and selectively extract up to limits."""
    print("2. Inspecting Mendeley Sugarcane (7fbnxcbnhp/2)...")
    api_url = "https://data.mendeley.com/public-api/datasets/7fbnxcbnhp"
    meta = http_get_json(api_url)
    target_zips = {"Healthy Leaves.zip", "Diseases.zip"}

    downloaded_bytes = 0
    extracted_bytes = 0
    class_counts: Counter[str] = Counter()
    total_sugarcane = 0

    raw_sugar_dir = RAW_DIR / "mendeley_sugarcane"
    raw_sugar_dir.mkdir(parents=True, exist_ok=True)

    for fobj in meta.get("files", []):
        fname = fobj.get("filename")
        if fname not in target_zips:
            continue
        fsize = int(fobj.get("size") or 0)
        dl_url = fobj.get("content_details", {}).get("download_url")
        if not dl_url:
            continue

        current_used = dir_size_bytes(DATASET_DIR)
        check_disk_and_budget(current_used, fsize)
        if current_used + fsize > MAX_STORAGE_BYTES:
            failures.append({"source": "mendeley_sugarcane", "url": dl_url, "error": "Storage budget exceeded"})
            continue

        zip_path = raw_sugar_dir / fname
        try:
            dl_bytes = download_file_with_resume(dl_url, zip_path)
            downloaded_bytes += dl_bytes
        except Exception as exc:
            failures.append({"source": "mendeley_sugarcane", "url": dl_url, "error": str(exc)})
            continue

        # Inspect zip entries BEFORE extracting
        with zipfile.ZipFile(zip_path, "r") as zf:
            entries = [
                zi for zi in zf.infolist()
                if not zi.is_dir()
                and zi.filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
                and "__MACOSX" not in zi.filename
            ]
            est_total_unzip = sum(zi.file_size for zi in entries)
            print(f"   {fname}: {len(entries)} images (full uncompressed {est_total_unzip / 1e6:.1f} MB) -> extracting selectively...")

            for zi in entries:
                if total_sugarcane >= MAX_IMAGES_PER_CROP:
                    break
                parts = [p for p in Path(zi.filename).parts if p not in (".", "..")]
                if fname == "Healthy Leaves.zip":
                    disease = "healthy"
                    health = "healthy"
                    limit = MAX_HEALTHY_PER_CROP
                else:
                    # Use parent directory name as disease class
                    raw_cls = parts[-2] if len(parts) >= 2 else "diseased"
                    disease = slugify_label(raw_cls)
                    health = "healthy" if "healthy" in disease else "diseased"
                    limit = MAX_HEALTHY_PER_CROP if health == "healthy" else MAX_IMAGES_PER_DISEASE_CLASS

                if class_counts[disease] >= limit:
                    continue

                if dir_size_bytes(PROCESSED_DIR) + zi.file_size > TARGET_EXTRACTED_BYTES:
                    break

                tmp_extract = raw_sugar_dir / f"tmp_{Path(zi.filename).name}"
                with zf.open(zi, "r") as src, open(tmp_extract, "wb") as dst:
                    shutil.copyfileobj(src, dst)

                if not validate_image_file(tmp_extract):
                    tmp_extract.unlink(missing_ok=True)
                    failures.append({"source": "mendeley_sugarcane", "url": zi.filename, "error": "Corrupt image"})
                    continue

                digest = sha256_file(tmp_extract)
                if digest in seen_hashes:
                    tmp_extract.unlink(missing_ok=True)
                    duplicates.append({
                        "sha256": digest,
                        "source": "mendeley_sugarcane",
                        "original_filename": Path(zi.filename).name,
                        "kept_path": seen_hashes[digest],
                    })
                    continue

                out_dir = PROCESSED_DIR / "sugarcane" / disease
                out_dir.mkdir(parents=True, exist_ok=True)
                ext = Path(zi.filename).suffix.lower() or ".jpg"
                out_name = f"mendeley_sugarcane_{total_sugarcane:04d}{ext}"
                out_path = out_dir / out_name
                shutil.move(str(tmp_extract), str(out_path))

                fsize_out = out_path.stat().st_size
                extracted_bytes += fsize_out
                seen_hashes[digest] = str(out_path.relative_to(DATASET_DIR))
                class_counts[disease] += 1
                total_sugarcane += 1

                manifest_rows.append({
                    "crop": "sugarcane",
                    "disease": disease,
                    "health_status": health,
                    "original_source": "mendeley_sugarcane",
                    "original_filename": Path(zi.filename).name,
                    "license": "CC BY 4.0",
                    "annotation_type": "classification",
                    "sha256": digest,
                    "size_bytes": fsize_out,
                    "processed_path": str(out_path.relative_to(DATASET_DIR)),
                })

    return downloaded_bytes, extracted_bytes


def run_pipeline() -> None:
    ensure_directories()
    write_source_licenses_csv()
    selected_http = build_selective_manifest()

    seen_hashes: dict[str, str] = {}
    manifest_rows: list[dict] = []
    duplicates: list[dict] = []
    failures: list[dict] = []
    per_source_bytes: Counter[str] = Counter()
    total_downloaded_bytes = 0
    total_extracted_bytes = 0

    # Download & validate HTTP-streamed items
    print(f"3. Downloading & validating {len(selected_http)} selective HTTP images...")
    for idx, item in enumerate(selected_http):
        if dir_size_bytes(PROCESSED_DIR) >= TARGET_EXTRACTED_BYTES:
            print("   Reached 1.5 GB target extracted limit. Stopping HTTP downloads.")
            break
        check_disk_and_budget(dir_size_bytes(DATASET_DIR), 500_000)

        crop = item["crop"]
        disease = item["disease"]
        src_id = item["source_id"]
        raw_path = RAW_DIR / src_id / crop / disease / item["original_filename"]

        try:
            dl = download_file_with_resume(item["download_url"], raw_path, expected_max_bytes=15_000_000)
            total_downloaded_bytes += dl
            per_source_bytes[src_id] += raw_path.stat().st_size if dl > 0 else 0
        except Exception as exc:
            failures.append({"source": src_id, "url": item["download_url"], "error": str(exc)})
            continue

        if not validate_image_file(raw_path):
            failures.append({"source": src_id, "url": item["download_url"], "error": "Invalid/corrupt image"})
            raw_path.unlink(missing_ok=True)
            continue

        digest = sha256_file(raw_path)
        if digest in seen_hashes:
            duplicates.append({
                "sha256": digest,
                "source": src_id,
                "original_filename": item["original_filename"],
                "kept_path": seen_hashes[digest],
            })
            continue

        out_dir = PROCESSED_DIR / crop / disease
        out_dir.mkdir(parents=True, exist_ok=True)
        ext = Path(item["original_filename"]).suffix.lower() or ".jpg"
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        out_path = out_dir / f"{src_id}_{idx:05d}{ext}"
        shutil.copy2(raw_path, out_path)

        fsize = out_path.stat().st_size
        total_extracted_bytes += fsize
        seen_hashes[digest] = str(out_path.relative_to(DATASET_DIR))

        manifest_rows.append({
            "crop": crop,
            "disease": disease,
            "health_status": item["health_status"],
            "original_source": src_id,
            "original_filename": item["original_filename"],
            "license": item["license"],
            "annotation_type": item["annotation_type"],
            "sha256": digest,
            "size_bytes": fsize,
            "processed_path": str(out_path.relative_to(DATASET_DIR)),
        })

    # All 10 crops are now covered via selective HTTP streaming!

    # Stratified train/val/test splits per (crop, disease) with zero SHA-256 overlap
    by_class: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in manifest_rows:
        by_class[(r["crop"], r["disease"])].append(r)

    rng = random.Random(42)
    split_rows: list[dict] = []
    split_hashes: dict[str, set[str]] = {"train": set(), "val": set(), "test": set()}

    for (_crop, _dis), group in sorted(by_class.items()):
        rng.shuffle(group)
        n = len(group)
        n_train = max(1, int(n * TRAIN_RATIO)) if n >= 3 else n
        n_val = max(1, int(n * VAL_RATIO)) if n >= 5 else (1 if n >= 3 else 0)
        for i, row in enumerate(group):
            if i < n_train:
                sp = "train"
            elif i < n_train + n_val:
                sp = "val"
            else:
                sp = "test"
            split_hashes[sp].add(row["sha256"])
            split_rows.append({
                "processed_path": row["processed_path"],
                "crop": row["crop"],
                "disease": row["disease"],
                "health_status": row["health_status"],
                "sha256": row["sha256"],
                "split": sp,
            })

    # Verify zero duplicate SHA-256 across splits
    cross_overlap = (
        (split_hashes["train"] & split_hashes["val"])
        | (split_hashes["train"] & split_hashes["test"])
        | (split_hashes["val"] & split_hashes["test"])
    )
    assert len(cross_overlap) == 0, f"Duplicate SHA-256 found across splits: {cross_overlap}"

    # Write all required CSV & JSON metadata files
    with open(METADATA_DIR / "dataset_manifest.csv", "w", newline="", encoding="utf-8") as f:
        fields = [
            "crop", "disease", "health_status", "original_source", "original_filename",
            "license", "annotation_type", "sha256", "size_bytes", "processed_path",
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(manifest_rows)

    with open(METADATA_DIR / "class_counts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["crop", "disease", "health_status", "count"])
        for (crop, disease), group in sorted(by_class.items()):
            w.writerow([crop, disease, group[0]["health_status"], len(group)])

    with open(METADATA_DIR / "failed_downloads.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "url", "error"])
        w.writeheader()
        w.writerows(failures)

    with open(METADATA_DIR / "duplicates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sha256", "source", "original_filename", "kept_path"])
        w.writeheader()
        w.writerows(duplicates)

    with open(METADATA_DIR / "splits.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["processed_path", "crop", "disease", "health_status", "sha256", "split"])
        w.writeheader()
        w.writerows(split_rows)

    # Per-crop summary
    crop_summary: list[dict] = []
    missing_crops: list[str] = []
    missing_healthy_crops: list[str] = []

    for crop in ALLOWED_CROPS:
        c_rows = [r for r in manifest_rows if r["crop"] == crop]
        healthy_n = sum(1 for r in c_rows if r["health_status"] == "healthy")
        diseased_n = sum(1 for r in c_rows if r["health_status"] == "diseased")
        sources_used = sorted({r["original_source"] for r in c_rows})
        if len(c_rows) == 0:
            status = "MISSING"
            missing_crops.append(crop)
        elif healthy_n == 0:
            status = "INCOMPLETE (no healthy)"
            missing_healthy_crops.append(crop)
        else:
            status = "COMPLETE"
        crop_summary.append({
            "crop": crop,
            "healthy": healthy_n,
            "diseased": diseased_n,
            "total": len(c_rows),
            "sources": ", ".join(sources_used) if sources_used else "none",
            "status": status,
        })

    actual_raw_bytes = dir_size_bytes(RAW_DIR)
    actual_processed_bytes = dir_size_bytes(PROCESSED_DIR)
    actual_total_bytes = dir_size_bytes(DATASET_DIR)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_unique_images": len(manifest_rows),
        "total_downloaded_bytes": total_downloaded_bytes,
        "actual_raw_bytes": actual_raw_bytes,
        "actual_extracted_processed_bytes": actual_processed_bytes,
        "actual_total_dataset_bytes": actual_total_bytes,
        "storage_limit_bytes": MAX_STORAGE_BYTES,
        "target_extracted_bytes": TARGET_EXTRACTED_BYTES,
        "per_source_bytes": dict(per_source_bytes),
        "duplicates_skipped": len(duplicates),
        "failed_downloads": len(failures),
        "missing_crops": missing_crops,
        "missing_healthy_crops": missing_healthy_crops,
        "crop_summary": crop_summary,
    }
    with open(METADATA_DIR / "download_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n| Crop | Healthy | Diseased | Total | Source | Status |")
    print("|---|---:|---:|---:|---|---|")
    for c in crop_summary:
        print(f"| {c['crop']} | {c['healthy']} | {c['diseased']} | {c['total']} | {c['sources']} | {c['status']} |")
    print(f"\nTotal unique images: {len(manifest_rows)}")
    print(f"Actual processed bytes: {actual_processed_bytes:,} ({actual_processed_bytes / 1e6:.2f} MB)")
    print(f"Actual total dataset bytes: {actual_total_bytes:,} ({actual_total_bytes / 1e6:.2f} MB)")


if __name__ == "__main__":
    run_pipeline()
