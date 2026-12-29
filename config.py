import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)

BRAND_NAME = "Sultan Klasik Furniture"
SITE_URL = "https://www.furnituresultan.com"
BLOG_ID = os.getenv("BLOG_ID", "").strip()
PRICE_MULTIPLIER = float(os.getenv("PRICE_MULTIPLIER", "1"))

MASTER_PROFILES = {
    "sultan": Path(r"D:\furniture\Sultan Furniture\chrome_bot_profile_sultan"),
    "sultan_baru": Path(r"D:\furniture\Sultan Furniture\chrome_bot_profile_sultan_baru"),
}
ACTIVE_PROFILE_KEY = os.getenv("CHROME_PROFILE_KEY", "sultan")
MASTER_PROFILE_DIR = MASTER_PROFILES.get(ACTIVE_PROFILE_KEY, MASTER_PROFILES["sultan"])

TEMP_PROFILE_ROOT = Path(r"C:\Temp\skf_chrome_runs")
LOCK_FILE = BASE_DIR / "upload.lock"

SPECS_JSON_PATH = BASE_DIR / "data" / "products_specs.json"
HARGA_JSON_PATH = BASE_DIR / "harga.json"
KATA_KUNCI_JSON_PATH = BASE_DIR / "kata_kunci.json"
PLAN_JSON_PATH = BASE_DIR / "products_plan_local.json"
IMAGES_DIR = BASE_DIR / "images"

HEADLESS = os.getenv("HEADLESS", "1") == "1"
BATCH_LIMIT = int(os.getenv("BATCH_LIMIT", "50"))
UPLOAD_SINGLE_IMAGE = True

STORE_ADDRESS = {
    "streetAddress": "Jl. Dr. Sutomo No. 26",
    "addressLocality": "Jepara",
    "addressRegion": "Jawa Tengah",
    "postalCode": "59411",
    "addressCountry": "ID",
}
