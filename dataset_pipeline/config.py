from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT_DIR / "GramSetu-Dataset"
RAW_DIR = DATASET_DIR / "raw"
PROCESSED_DIR = DATASET_DIR / "processed"
METADATA_DIR = DATASET_DIR / "metadata"

ALLOWED_CROPS = [
    "wheat",
    "rice",
    "tomato",
    "onion",
    "maize",
    "potato",
    "cotton",
    "chilli",
    "brinjal",
    "sugarcane",
]

MAX_STORAGE_BYTES = 2_000_000_000       # 2.0 GB absolute limit
TARGET_EXTRACTED_BYTES = 1_500_000_000  # 1.5 GB target extracted limit
MIN_FREE_DISK_BYTES = 1_000_000_000     # Require >= 1 GB free disk space safety check

MAX_IMAGES_PER_CROP = 300
MAX_IMAGES_PER_DISEASE_CLASS = 30
MAX_HEALTHY_PER_CROP = 30

TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15

USER_AGENT = "GramSetu-Dataset-Pipeline/1.0"
HTTP_TIMEOUT = 25
MAX_RETRIES = 3

APPROVED_LICENSES = {
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
}
