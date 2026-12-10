# -*- coding: utf-8 -*-
"""
FULL AUTO BLOGGER SYSTEM v7.0 — SULTAN KLASIK FURNITURE (Rombak Total Editorial H2/H3/H4 + Kayu Jati & Mahoni + Full SEO)
Pembaruan v7.0:
- Identitas penuh Sultan Klasik Furniture (Jepara) — Website https://www.furnituresultan.com/ & WhatsApp 0812-2990-9657 (6281229909657).
- Khusus Kayu Jati & Kayu Mahoni (guardrail otomatis membersihkan material di luar Jati/Mahoni).
- Rombak total struktur artikel HTML: H2 bervariasi, H3 Keistimewaan & Nilai Estetika, H3 Galeri Tampilan,
  H3 Rincian Spesifikasi Teknis (dengan status Pre-Order & estimasi harga), H4 Catatan Custom & Estimasi Pengerjaan,
  H3 Mengapa Memilih Sultan Klasik Furniture, Kotak Informasi Harga, dan H3 Cara Pemesanan & Konsultasi Langsung.
- Schema.org Microdata lengkap (Product, Brand, Offer PreOrder IDR, ImageObject, Organization).
- Auto-Rename File Gambar SEO, Alt/Title spesifik produk, slug bersih, SKU random unik (SKF-XXXXXX), label nama barang saja.
"""

import argparse
import datetime
import email.utils
from email.message import EmailMessage
import json
import os
from pathlib import Path
import random
import re
import secrets
import shutil
import smtplib
import ssl
import subprocess
import time
import urllib.parse
import uuid
import webbrowser
import seo_copywriting_engine as sce

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

try:
    from local_image_resolver import resolve_item_images
except ImportError:
    resolve_item_images = None

try:
    from title_sku_planner import expand_product_plan
except ImportError:
    expand_product_plan = None

try:
    from local_vision_analyzer import (
        DEFAULT_OLLAMA_HOST,
        DEFAULT_OLLAMA_MODEL,
        analyze_image_local,
        check_ollama_ready,
    )
except ImportError:
    DEFAULT_OLLAMA_HOST = "http://localhost:11434"
    DEFAULT_OLLAMA_MODEL = "gemma4:e4b"
    analyze_image_local = None
    check_ollama_ready = None

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGES_DIR = BASE_DIR / "images"
DEFAULT_POSTED_IMAGES_DIR = BASE_DIR / "images_posted"
DEFAULT_STAGED_DIR = BASE_DIR / "staged_images"
DEFAULT_DRAFTS_DIR = BASE_DIR / "drafts"
CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"
LOG_FILE = BASE_DIR / "posted_log.json"
TEXT_LOG_FILE = BASE_DIR / "posted_history.log"
PROFILES_FILE = BASE_DIR / "seller_profiles.json"
URL_MAP_FILE = BASE_DIR / "image_urls_map.json"
SCOPES = ["https://www.googleapis.com/auth/blogger"]

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MIME_BY_EXT = {
    ".jpg": ("image", "jpeg"),
    ".jpeg": ("image", "jpeg"),
    ".png": ("image", "png"),
    ".webp": ("image", "webp"),
    ".gif": ("image", "gif"),
}

BUILTIN_PROFILES = {
    "sultan": {
        "company": "Sultan Klasik Furniture",
        "address": "Jepara, Jawa Tengah (Pengiriman Seluruh Indonesia)",
        "city": "Jepara",
        "founded": "",
        "whatsapp": "0812-2990-9657",
        "website": "https://www.furnituresultan.com/",
        "website_label": "Sultan Klasik Furniture",
        "services": "Produksi Mebel Klasik Ukir & Modern berbahan Kayu Jati dan Kayu Mahoni, Pesanan Custom Pre-Order, Interior Rumah, Villa & Hotel",
        "about": (
            "Sultan Klasik Furniture merupakan pengrajin mebel terpercaya dari Jepara yang berfokus pada "
            "pembuatan furniture klasik ukir, luxury classic Eropa, hingga desain modern berbahan Kayu Jati "
            "dan Kayu Mahoni pilihan. Setiap unit dikerjakan teliti oleh tenaga ahli berpengalaman dengan "
            "layanan penyesuaian ukuran, warna finishing, serta pengiriman aman ke seluruh Indonesia."
        ),
        "ship_cost": "",
        "handling": "90",
        "transit": "3-7",
        "return_policy": "https://www.furnituresultan.com/p/kebijakan-pengembalian-dan-pengembalian.html",
        "return_days": "",
        "availability": "PreOrder",
        "sku_brand": "SKF",
    },
}

# Daftar ketat HANYA NAMA BARANG untuk label Blogger (berurutan dari yang paling spesifik ke umum)
PRODUCT_ITEM_LABEL_RULES = [
    (r"\bmeja\s+makan\b|\bdining\s+table\b", "Meja Makan"),
    (r"\bmeja\s+tamu\b|\bmeja\s+kopi\b|\bcoffee\s+table\b", "Meja Tamu"),
    (r"\bmeja\s+kerja\b|\bmeja\s+belajar\b|\bdesk\b", "Meja Kerja"),
    (r"\bmeja\s+konsol\b|\bconsole\s+table\b", "Meja Konsol"),
    (r"\bmeja\s+rias\b|\btolet\b|\bvanity\b", "Meja Rias"),
    (r"\bmeja\s+tv\b|\btv\s+stand\b", "Meja TV"),
    (r"\bmeja\s+bar\b|\bbar\s+table\b", "Meja Bar"),
    (r"\bmeja\b|\btable\b", "Meja"),
    (r"\bkursi\s+tamu\b|\bliving\s+room\s+chair\b", "Kursi Tamu"),
    (r"\bkursi\s+makan\b|\bdining\s+chair\b", "Kursi Makan"),
    (r"\bkursi\s+santai\b|\blounge\s+chair\b|\bkursi\s+malas\b", "Kursi Santai"),
    (r"\bkursi\s+teras\b", "Kursi Teras"),
    (r"\bkursi\s+bar\b|\bbar\s+stool\b", "Kursi Bar"),
    (r"\bkursi\b|\bchair\b|\barmchair\b", "Kursi"),
    (r"\bsofa\b|\bcouch\b", "Sofa"),
    (r"\bbangku\b|\bbench\b|\bbale\s*bale\b", "Bangku"),
    (r"\bgebyok\b", "Gebyok"),
    (r"\bpintu\b|\bdaun\s+pintu\b|\bdoor\b|\bdoors\b", "Pintu"),
    (r"\blemari\s+pakaian\b|\bwardrobe\b", "Lemari Pakaian"),
    (r"\blemari\s+hias\b|\blemari\s+pajangan\b|\bdisplay\s+cabinet\b", "Lemari Hias"),
    (r"\blemari\b|\balmari\b|\bcabinet\b", "Lemari"),
    (r"\bbufet\b|\bbuffet\b|\bsideboard\b|\bcredenza\b", "Bufet"),
    (r"\btempat\s+tidur\b|\bdipan\b|\bbed\b", "Tempat Tidur"),
    (r"\bnakas\b|\bnightstand\b|\bbedside\b", "Nakas"),
    (r"\bwall\s*panel\b|\bpanel\s+dinding\b", "Wall Panel"),
    (r"\brak\s+buku\b|\bbookshelf\b", "Rak Buku"),
    (r"\brak\b|\bshelf\b|\bshelves\b", "Rak"),
    (r"\bcermin\b|\bmirror\b|\bfigura\b", "Cermin"),
    (r"\bkaligrafi\b", "Kaligrafi"),
    (r"\bmimbar\b", "Mimbar"),
    (r"\bgazebo\b", "Gazebo"),
    (r"\bpartisi\b|\bskat\s+ruangan\b|\bpenyekat\b", "Partisi"),
    (r"\bkitchen\s+set\b", "Kitchen Set"),
]

H2_TEMPLATES = [
    "{short} Koleksi Eksklusif {company}",
    "Pesona & Detail {short} Khas Pengrajin Jepara",
    "{short}: Sentuhan Elegan untuk Interior Anda",
    "Inspirasi Interior Mewah dengan {short}",
]

OPEN_TEMPLATES = [
    "Menghadirkan nuansa berkelas di dalam ruangan dimulai dari pemilihan perabot yang tepat, dan {short} dirancang khusus untuk menjawab kebutuhan tersebut.",
    "Bagi Anda yang mengutamakan keindahan detail sekaligus kekuatan konstruksi jangka panjang, {short} hadir sebagai pilihan mebel unggulan dari {company}.",
    "Dirancang dengan proporsi harmonis dan pengerjaan presisi khas pengrajin Jepara, {short} mampu menjadi titik fokus yang memikat pada ruang hunian maupun proyek interior Anda.",
]

MAT_TEMPLATES = [
    "Rangka utamanya menggunakan {material} berkualitas pilihan yang telah melalui proses pengeringan optimal agar kokoh, stabil, dan tahan lama.",
    "Dibuat dari {material} solid pilihan dengan sambungan konstruksi rapat sehingga nyaman digunakan bertahun-tahun.",
]

FC_TEMPLATES = [
    "Lapisan finishing {finishing} berpadu warna {color} menghasilkan permukaan halus, rapi, dan memancarkan kesan mewah yang tahan lama.",
    "Aplikasi finishing {finishing} dalam balutan warna {color} mempertegas karakter desain sekaligus memudahkan penyesuaian dengan palet interior ruangan.",
]

DIM_TEMPLATES = [
    "Dengan dimensi {dimension}, proporsinya pas untuk berbagai layout ruangan dan tetap dapat disesuaikan secara custom.",
    "Ukuran {dimension} dirancang proporsional serta fleksibel untuk menyesuaikan luas ruangan rumah, kantor, maupun villa Anda.",
]

CTA_TEMPLATES = [
    "Ingin menyesuaikan ukuran, pilihan kayu, atau warna finishing? Tim {company} siap membantu konsultasi dan penawaran harga terbaik untuk Anda.",
    "Konsultasikan kebutuhan ruangan, detail custom Pre-Order, serta estimasi pengiriman bersama tim {company} melalui WhatsApp resmi kami.",
]

SEO_CLOSERS = [
    "Pesan custom Pre-Order langsung di {company} Jepara.",
    "Hubungi {company} (0812-2990-9657) untuk konsultasi & harga terbaru.",
]

_SIZE_PATH = re.compile(r"/(?:s\d+|w\d+(?:-h\d+)?)(?:-[A-Za-z0-9-]+)?/(?=[^/?#]+(?:[?#].*)?$)")
_SIZE_EQ = re.compile(r"=(?:s|w)\d+(?:-[A-Za-z0-9-]+)*$")


def sanitize_env_value(val: str) -> str:
    v = (val or "").strip().strip('"').strip("'").strip()
    if v.startswith("[") and v.endswith("]"):
        v = v[1:-1].strip()
    return v


def load_dotenv() -> None:
    for candidate in (BASE_DIR / ".env", BASE_DIR / ".env.txt"):
        if candidate.exists():
            for line in candidate.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), sanitize_env_value(v))
            break


def clean(val) -> str:
    return " ".join(str(val or "").split())


def esc(val) -> str:
    return (
        clean(val)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def natural_sort_key(path: Path) -> list:
    parts = re.split(r"(\d+)", path.name.lower())
    return [int(p) if p.isdigit() else p for p in parts]



def generate_unique_random_sku(used_skus: set[str], prefix: str = "SKF") -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    clean_pref = re.sub(r"[^A-Za-z0-9]", "", prefix or "SKF").upper()[:4] or "SKF"
    for _ in range(1000):
        cand = f"{clean_pref}-{''.join(secrets.choice(alphabet) for _ in range(6))}"
        if cand.upper() not in used_skus:
            used_skus.add(cand.upper())
            return cand
    return f"{clean_pref}-{secrets.token_hex(4).upper()}"


def slugify(text: str, limit: int = 65) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", clean(text).lower()).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0] or s[:limit]
    return s.strip("-")


def parse_price(val):
    t = re.sub(r",\d{1,2}$", "", clean(val))
    digits = re.sub(r"\D", "", t)
    return int(digits) if digits and int(digits) > 0 else None


def format_rupiah(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def normalize_wa(text: str) -> str:
    digits = re.sub(r"\D", "", text or "")
    if not digits:
        return ""
    if digits.startswith("62"):
        return digits
    if digits.startswith("0"):
        return "62" + digits[1:]
    if digits.startswith("8"):
        return "62" + digits
    return digits


def normalize_site(text: str) -> str:
    t = clean(text)
    if t and not re.match(r"^https?://", t, re.I):
        t = "https://" + t
    return t


def with_size(url: str, size: int) -> str:
    if not url.startswith(("http://", "https://")):
        return url
    if _SIZE_PATH.search(url):
        return _SIZE_PATH.sub(f"/s{size}/", url, count=1)
    if _SIZE_EQ.search(url):
        return _SIZE_EQ.sub(f"=s{size}", url)
    return url


def fallback_expand_product_plan(item: dict, rng: random.Random, used_titles: set[str]) -> list[dict]:
    count = max(1, int(item.get("count") or 1))
    base_title = clean(item.get("base_title") or item.get("title") or "Produk Sultan Klasik Furniture Jepara")
    base_sku = clean(item.get("base_sku") or item.get("sku") or "SKF")
    results: list[dict] = []
    for idx in range(1, count + 1):
        variant = dict(item)
        title = base_title if count == 1 else f"{base_title} {idx}"
        while title.lower() in used_titles:
            title = f"{title} {rng.randint(10, 99)}"
        used_titles.add(title.lower())
        variant["title"] = title
        variant["sku"] = base_sku if (count == 1 and base_sku.isdigit()) else str(idx)
        results.append(variant)
    return results


def build_product_item_labels(item: dict, title: str, category: str) -> list[str]:
    """
    Menghasilkan label Blogger KHUSUS NAMA BARANG SAJA (mis. Pintu, Lemari, Meja Makan, Kursi Tamu, Sofa).
    Tidak menyertakan nama bahan, kota, gaya, atau kata umum seperti Furniture/Jepara.
    """
    matched: list[str] = []
    seen: set[str] = set()

    # Prioritaskan pemeriksaan dari category lalu title
    search_sources = [clean(category), clean(title)]
    for src in search_sources:
        if not src:
            continue
        low = src.lower()
        for pattern, label_name in PRODUCT_ITEM_LABEL_RULES:
            if re.search(pattern, low, flags=re.I):
                key = label_name.lower()
                # Hindari duplikat kategori umum jika bentuk spesifik sudah masuk (mis. Meja jika sudah ada Meja Makan)
                if key in ("meja", "kursi", "lemari", "rak") and any(
                    existing.lower().startswith(key + " ") for existing in matched
                ):
                    continue
                if key not in seen:
                    seen.add(key)
                    matched.append(label_name)
        if matched:
            break

    # Jika masih kosong dan category diisi manual dengan nama barang pendek (1-2 kata), pakai itu
    if not matched and clean(category):
        cat_clean = clean(category).split(">")[-1].strip()
        if 1 <= len(cat_clean.split()) <= 3:
            matched.append(cat_clean.title())

    return matched[:2]


def rename_image_for_seo(image_path: Path, seo_slug: str, index: int = 0) -> Path:
    """
    Mengganti nama file gambar lokal menjadi nama ramah SEO sebelum diunggah ke Blogger
    agar URL gambar Google/Blogger mengandung kata kunci produk (mis. pintu-kayu-jati-ukir-klasik.webp).
    """
    if not image_path.exists() or not seo_slug:
        return image_path

    base_slug = slugify(seo_slug, limit=60)
    if not base_slug:
        return image_path

    suffix = image_path.suffix.lower()
    target_stem = base_slug if index == 0 else f"{base_slug}-{index + 1}"
    target_path = image_path.with_name(f"{target_stem}{suffix}")

    if target_path.resolve() == image_path.resolve():
        return image_path

    counter = 2
    while target_path.exists():
        target_path = image_path.with_name(f"{target_stem}-{counter}{suffix}")
        counter += 1

    try:
        image_path.rename(target_path)
        print(f"      [RENAME SEO] {image_path.name} -> {target_path.name}")
        return target_path
    except Exception as exc:
        print(f"      [WARN] Gagal rename '{image_path.name}' ({exc}), memakai nama asli.")
        return image_path


def load_seller_profile(profile_key: str = "sultan") -> dict:
    profiles = {k: dict(v) for k, v in BUILTIN_PROFILES.items()}
    if PROFILES_FILE.exists():
        try:
            loaded = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k, v in loaded.items():
                    if isinstance(v, dict):
                        norm = "sultan" if "sultan" in k.lower() else k.lower()
                        base = dict(profiles.get(norm, BUILTIN_PROFILES["sultan"]))
                        base.update(v)
                        profiles[norm] = base
        except Exception:
            pass
    key = (profile_key or "sultan").strip().lower()
    return profiles.get(key, dict(BUILTIN_PROFILES["sultan"]))


def load_url_map() -> dict:
    if URL_MAP_FILE.exists():
        try:
            data = json.loads(URL_MAP_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_url_map(url_map: dict) -> None:
    URL_MAP_FILE.write_text(json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")


def append_text_log(message: str, log_file: Path = TEXT_LOG_FILE) -> None:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts}] {message}\n")


def extract_used_image_names(log_data: dict) -> set[str]:
    used: set[str] = set()
    for entry in log_data.get("posted", []):
        for key in ("original_images", "source_images", "moved_images"):
            vals = entry.get(key) or []
            if isinstance(vals, list):
                for v in vals:
                    name = Path(str(v)).name.strip().lower()
                    if name:
                        used.add(name)
    return used


def move_posted_images(image_paths: list[Path], posted_images_dir: Path) -> list[str]:
    posted_images_dir.mkdir(parents=True, exist_ok=True)
    moved_paths: list[str] = []

    for src in image_paths:
        if not src.exists():
            continue
        dest = posted_images_dir / src.name
        if dest.exists():
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            dest = posted_images_dir / f"{src.stem}_{stamp}{src.suffix}"
        shutil.move(str(src), str(dest))
        moved_paths.append(str(dest))
        print(f"      [PINDAH FILE] {src.name} -> {dest}")

    return moved_paths


def list_unposted_images(
    images_dir: Path,
    excluded_names: set[str] | None = None,
    posted_images_dir: Path | None = None,
) -> list[Path]:
    if not images_dir.exists():
        return []

    excluded = {n.strip().lower() for n in (excluded_names or set()) if n}
    posted_resolved = posted_images_dir.resolve() if posted_images_dir else None

    all_files: list[Path] = []
    for p in images_dir.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            continue
        if posted_resolved is not None:
            try:
                p.resolve().relative_to(posted_resolved)
                continue
            except ValueError:
                pass
        if p.name.lower() in excluded:
            continue
        all_files.append(p)

    all_files.sort(key=natural_sort_key)
    return all_files


def pick_local_images_for_variant(
    var_item: dict,
    variant_index: int,
    images_dir: Path,
    max_images: int = 1,
    excluded_names: set[str] | None = None,
    posted_images_dir: Path | None = None,
) -> list[Path]:
    all_files = list_unposted_images(
        images_dir=images_dir,
        excluded_names=excluded_names,
        posted_images_dir=posted_images_dir,
    )
    if not all_files:
        return []

    limit = max(1, int(var_item.get("max_images") or max_images or 1))

    explicit_names = var_item.get("image_files") or var_item.get("files")
    if isinstance(explicit_names, list) and explicit_names:
        wanted = {str(x).strip().lower(): idx for idx, x in enumerate(explicit_names)}
        matched = [p for p in all_files if p.name.lower() in wanted]
        if matched:
            matched.sort(key=lambda p: wanted.get(p.name.lower(), 9999))
            return matched[:limit]

    title_lower = clean(var_item.get("title") or var_item.get("base_title") or "").lower()
    stop_words = {"kayu", "ukir", "klasik", "jepara", "daun", "jual", "harga", "model", "desain"}
    tokens = [tok for tok in re.findall(r"[a-z]{3,}", title_lower) if tok not in stop_words]
    kw_hits = [p for p in all_files if any(tok in p.stem.lower() for tok in tokens)]
    pool = kw_hits if kw_hits else all_files

    return pool[: min(limit, len(pool))]


def enrich_item_with_ai_vision(
    var_item: dict,
    image_path: Path,
    seller: dict,
    seq_number: int,
    ai_model: str,
    ollama_url: str,
    ai_hint: str,
    overwrite: bool = False,
    use_cache: bool = True,
) -> dict:
    if analyze_image_local is None:
        raise ImportError("Modul local_vision_analyzer.py tidak ditemukan.")

    print(f"[AI VISION] Menganalisis gambar '{image_path.name}' dengan model '{ai_model}'...")
    ai_info = analyze_image_local(
        image_path=image_path,
        model=ai_model,
        host=ollama_url,
        custom_hint=ai_hint,
        use_cache=use_cache,
    )
    enriched = dict(var_item)

    def assign(field_name: str, ai_val: str) -> None:
        if not ai_val:
            return
        if overwrite or not clean(enriched.get(field_name)):
            enriched[field_name] = ai_val

    assign("title", ai_info.get("title", ""))
    assign("category", ai_info.get("category", ""))
    assign("material", ai_info.get("material", ""))
    assign("finishing", ai_info.get("finishing", ""))
    assign("color", ai_info.get("color", ""))
    assign("style", ai_info.get("style", ""))
    assign("ai_description", ai_info.get("description", ""))
    assign("extra", ai_info.get("extra", ""))
    assign("seo_alt", ai_info.get("seo_alt", ""))
    assign("seo_title", ai_info.get("seo_title", ""))
    assign("seo_slug", ai_info.get("seo_slug", ""))

    if overwrite or not clean(enriched.get("sku")):
        enriched["sku"] = str(seq_number)

    return enriched


def send_images_to_blogger_email(
    smtp_sender: str,
    app_password: str,
    blogger_post_email: str,
    image_paths: list[Path],
    unique_subject: str,
) -> None:
    if not image_paths:
        raise ValueError("Tidak ada file gambar lokal untuk dikirim lewat email.")

    clean_sender = sanitize_env_value(smtp_sender)
    clean_recipient = sanitize_env_value(blogger_post_email)
    clean_app_password = re.sub(r"\s+", "", sanitize_env_value(app_password))

    if not clean_recipient or "@" not in clean_recipient:
        raise ValueError(f"BLOGGER_POST_EMAIL tidak valid: '{blogger_post_email}'.")
    if not clean_app_password or "ISI_16_KARAKTER" in clean_app_password.upper():
        raise ValueError("GMAIL_APP_PASSWORD belum diisi dengan benar.")

    msg = EmailMessage()
    msg["From"] = clean_sender
    msg["To"] = clean_recipient
    msg["Subject"] = unique_subject
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg.set_content(f"Upload otomatis aset gambar untuk artikel: {unique_subject}")

    for img_path in image_paths:
        if not img_path.exists() or not img_path.is_file():
            raise FileNotFoundError(f"File gambar tidak ditemukan: {img_path}")
        ext = img_path.suffix.lower()
        if ext not in MIME_BY_EXT:
            raise ValueError(f"Format gambar '{ext}' tidak didukung: {img_path.name}")
        maintype, subtype = MIME_BY_EXT[ext]
        msg.add_attachment(
            img_path.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=img_path.name,
        )

    ssl_ctx = ssl.create_default_context()
    last_err = None

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=45) as server:
            server.ehlo()
            server.starttls(context=ssl_ctx)
            server.ehlo()
            server.login(clean_sender, clean_app_password)
            server.send_message(msg)
            return
    except smtplib.SMTPAuthenticationError:
        raise ValueError("Login SMTP Gmail ditolak. Cek GMAIL_APP_PASSWORD di .env.")
    except Exception as exc:
        last_err = exc
        print(f"      [INFO] Port 587 gagal ({exc}), mencoba port 465 (SSL)...")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=45, context=ssl_ctx) as server:
        server.ehlo()
        server.login(clean_sender, clean_app_password)
        server.send_message(msg)


def extract_blogger_image_urls(html_content: str, raise_if_empty: bool = True) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()

    def add_if_blogger(raw_url: str) -> None:
        u = (raw_url or "").strip()
        if u and "googleusercontent.com" in u and u not in seen:
            seen.add(u)
            urls.append(u)

    if BeautifulSoup is not None:
        soup = BeautifulSoup(html_content or "", "html.parser")
        for img in soup.find_all("img"):
            add_if_blogger(img.get("src") or "")
        if not urls:
            for a in soup.find_all("a"):
                add_if_blogger(a.get("href") or "")
    else:
        for src in re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html_content or "", flags=re.I):
            add_if_blogger(src)
        if not urls:
            for href in re.findall(r'<a[^>]+href=["\']([^"\']+)["\']', html_content or "", flags=re.I):
                add_if_blogger(href)

    if raise_if_empty and not urls:
        raise ValueError("Tidak ditemukan URL gambar googleusercontent.com di dalam konten HTML draf.")
    return urls


def find_draft_with_uploaded_images(
    service,
    blog_id: str,
    unique_subject: str,
    expected_image_count: int = 1,
    retries: int = 8,
    delay: float = 5.0,
) -> tuple[dict, list[str]]:
    target = unique_subject.strip()
    last_matched_post = None
    last_urls: list[str] = []

    for attempt in range(1, retries + 1):
        resp = service.posts().list(
            blogId=blog_id,
            status="DRAFT",
            fetchBodies=True,
            maxResults=25,
        ).execute()
        items = resp.get("items", [])
        items.sort(key=lambda x: x.get("updated") or x.get("published") or "", reverse=True)

        matched_post = None
        for post in items:
            if (post.get("title") or "").strip() == target:
                matched_post = post
                break

        if matched_post is not None:
            last_matched_post = matched_post
            urls = extract_blogger_image_urls(matched_post.get("content", ""), raise_if_empty=False)
            last_urls = urls
            if len(urls) >= max(1, expected_image_count):
                return matched_post, urls
            print(
                f"      Draf ID {matched_post.get('id')} ditemukan, menunggu gambar "
                f"({len(urls)}/{expected_image_count}, percobaan {attempt}/{retries})..."
            )
        else:
            print(f"      Draf belum muncul (percobaan {attempt}/{retries}), tunggu {delay:.0f} detik...")

        if attempt < retries:
            time.sleep(delay)

    if last_matched_post is not None and last_urls:
        return last_matched_post, last_urls

    raise TimeoutError(f"Draf '{unique_subject}' belum siap setelah {retries} percobaan.")


def find_pending_auto_img_draft(service, blog_id: str) -> tuple[dict, list[str]] | None:
    resp = service.posts().list(
        blogId=blog_id,
        status="DRAFT",
        fetchBodies=True,
        maxResults=25,
    ).execute()
    items = resp.get("items", [])
    items.sort(key=lambda x: x.get("updated") or x.get("published") or "", reverse=True)

    for post in items:
        title = (post.get("title") or "").strip()
        if title.startswith("AUTO-IMG-"):
            urls = extract_blogger_image_urls(post.get("content", ""), raise_if_empty=False)
            if urls:
                return post, urls
    return None


def log_authenticated_blogger_user(service) -> None:
    try:
        me = service.users().get(userId="self").execute()
        print(f"[AUTH] Login Blogger API sebagai: {me.get('displayName') or '(tanpa nama)'} (ID: {me.get('id') or ''})")
    except Exception:
        pass


def update_and_optionally_publish_draft(
    service,
    blog_id: str,
    draft_post: dict,
    new_title: str,
    labels: list[str],
    updated_html: str,
    publish: bool = False,
) -> dict:
    post_id = draft_post["id"]
    patch_body = {
        "title": new_title,
        "content": updated_html,
        "labels": labels,
    }

    try:
        if publish:
            result_post = service.posts().patch(
                blogId=blog_id,
                postId=post_id,
                body=patch_body,
                publish=True,
            ).execute()
            if (result_post.get("status") or "").upper() != "LIVE":
                result_post = service.posts().publish(blogId=blog_id, postId=post_id).execute()
        else:
            result_post = service.posts().patch(
                blogId=blog_id,
                postId=post_id,
                body=patch_body,
            ).execute()
    except HttpError as patch_err:
        if patch_err.resp.status != 403:
            raise
        put_body = {
            "kind": "blogger#post",
            "id": post_id,
            "blog": {"id": blog_id},
            "title": new_title,
            "content": updated_html,
            "labels": labels,
        }
        result_post = service.posts().update(blogId=blog_id, postId=post_id, body=put_body).execute()
        if publish:
            result_post = service.posts().publish(blogId=blog_id, postId=post_id).execute()

    verified_title = (result_post.get("title") or "").strip()
    verified_imgs = extract_blogger_image_urls(result_post.get("content", ""), raise_if_empty=False)
    if str(result_post.get("id")) != str(post_id) or verified_title != new_title.strip():
        raise RuntimeError(f"Verifikasi edit gagal untuk Post ID {post_id}.")
    print(
        f"      [TERVERIFIKASI] Post ID {post_id} -> Judul: '{verified_title}' | "
        f"Label: {labels} | Gambar aktif: {len(verified_imgs)} | Status: {result_post.get('status', 'OK')}"
    )
    return result_post


def resolve_urls_for_picked_images(
    picked_files: list[Path],
    staged_dir: Path,
    url_map: dict,
    public_base_url: str,
    allow_local_uri: bool = False,
) -> tuple[list[str], list[str]]:
    warns: list[str] = []
    if not picked_files:
        return [], warns

    staged_dir.mkdir(parents=True, exist_ok=True)
    resolved: list[str] = []
    for picked in picked_files:
        staged_file = staged_dir / picked.name
        if not staged_file.exists() or staged_file.stat().st_mtime != picked.stat().st_mtime:
            shutil.copy2(picked, staged_file)

        mapped = url_map.get(picked.name) or url_map.get(picked.name.lower()) or ""
        if isinstance(mapped, str) and mapped.strip().startswith(("http://", "https://")):
            resolved.append(mapped.strip())
        elif public_base_url.strip():
            resolved.append(f"{public_base_url.strip().rstrip('/')}/{urllib.parse.quote(picked.name)}")
        elif allow_local_uri:
            resolved.append(staged_file.resolve().as_uri())
            warns.append(f"memakai file lokal '{picked.name}' (mode preview --no-post)")
        else:
            warns.append(f"file '{picked.name}' belum memiliki URL publik")

    return resolved, warns


def build_seo_image_alt_title(
    item: dict,
    short: str,
    material: str,
    color: str,
    finishing: str,
    style: str,
    company: str,
    city: str,
    index: int,
) -> tuple[str, str]:
    """
    Menyusun atribut `alt` dan `title` gambar yang sangat spesifik ke produk,
    mengalir natural, bebas keyword-stuffing, dan ramah Google Images SEO.
    """
    custom_alt = clean(item.get("seo_alt"))
    custom_title = clean(item.get("seo_title"))

    if custom_alt and index == 0:
        alt_txt = custom_alt
    else:
        parts = [short]
        if material and material.lower() not in short.lower():
            parts.append(f"bahan {material}")
        if color and color.lower() not in short.lower():
            parts.append(f"warna {color}")
        if finishing and finishing.lower() not in short.lower():
            parts.append(f"finishing {finishing}")
        if style and style.lower() not in short.lower():
            parts.append(f"gaya {style}")
        if index > 0:
            view_labels = ["tampak detail", "tampak samping", "tampak dekat", "detail serat kayu"]
            parts.append(view_labels[(index - 1) % len(view_labels)])
        tail = f"{company} {city}".strip()
        alt_txt = f"{', '.join(parts)} - {tail}" if tail else ", ".join(parts)

    if custom_title and index == 0:
        ttl_txt = custom_title
    else:
        detail_bits = [b for b in (color, finishing) if b]
        detail_str = f" ({', '.join(detail_bits)})" if detail_bits else ""
        suffix = f" - Tampak {index + 1}" if index > 0 else ""
        ttl_txt = f"{short}{detail_str}{suffix} | {company}"

    return clean(alt_txt)[:145], clean(ttl_txt)[:110]


def sanitize_wood_text(text: str, finishing: str = "", color: str = "") -> str:
    if not text:
        return ""
    ctx = f"{finishing} {color}".lower()
    target = "Kayu Mahoni" if any(k in ctx for k in ("duco", "putih", "krem", "ivory", "gold", "emas", "silver", "hitam")) else "Kayu Jati"
    cleaned = re.sub(r"kayu\s+(?:suar|trembesi)(?:\s*\((?:trembesi|suar)\))?(?:\s+(?:trembesi|suar))?|\b(?:suar|trembesi)\b", target, text, flags=re.I)
    return " ".join(cleaned.split())


def build_product_html(
    item: dict,
    seller: dict,
    image_urls: list[str],
    rng: random.Random,
    posted_items: list[dict] | None = None,
    used_titles: set[str] | None = None,
) -> tuple[str, list[str], dict]:
    """
    Menyusun konten HTML semantik super ringan + metadata SEO sesuai 8 Aturan Mutlak
    Sultan Klasik Furniture melalui modul seo_copywriting_engine.
    """
    finishing = clean(item.get("finishing"))
    color = clean(item.get("color"))
    raw_title = sanitize_wood_text(clean(item.get("title")), finishing, color)
    if not raw_title:
        raise ValueError("Judul produk kosong.")

    # Muat posted_log.json otomatis bila posted_items/used_titles belum dikirim pemanggil
    if posted_items is None:
        posted_items = sce.load_posted_items_safe(BASE_DIR / "posted_log.json")
    if used_titles is None:
        used_titles = {clean(e.get("title")) for e in posted_items if clean(e.get("title"))}

    # Normalisasi URL gambar ke resolusi besar (s1600) agar tajam di Blogger & Google Images
    sized_images = [with_size(u, 0) for u in (image_urls or []) if clean(u)]

    seo_out = sce.build_seo_catalog_content(
        item=item,
        seller=seller,
        image_urls=sized_images,
        rng=rng,
        posted_items=posted_items,
        used_titles=used_titles,
    )

    seo_title = seo_out["seo_title"]
    meta_desc = seo_out["meta_description"]
    html_content = seo_out["html_content"]
    warnings = list(seo_out.get("warnings") or [])

    sku = clean(item.get("sku"))
    company = clean(seller.get("company")) or "Sultan Klasik Furniture"
    category = clean(item.get("category"))
    material = sce.sanitize_wood_only(clean(item.get("material")), finishing, color)
    style = clean(item.get("style"))
    price = parse_price(item.get("price"))
    if not price:
        warnings.append("harga kosong")

    labels = build_product_item_labels(item, seo_title, category)
    if not category and labels:
        category = labels[0]
    slug = clean(seo_out.get("seo_slug")) or slugify(sanitize_wood_text(clean(item.get("seo_slug")) or seo_title, finishing, color), limit=65)

    meta_bundle = {
        "seo_title": seo_title,
        "meta_description": meta_desc,
        "html_content": html_content,
        "title": seo_title,
        "sku": sku,
        "slug": slug,
        "category": category,
        "material": material,
        "finishing": finishing,
        "color": color,
        "style": style,
        "labels": labels,
        "seller": company,
        "price": price,
        "images": sized_images,
        "internal_links": seo_out.get("internal_links", []),
        "category_url": seo_out.get("category_url", ""),
        "warnings": warnings,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "status": "ready",
    }
    return html_content, warnings, meta_bundle


class ChromeProfileBrowser(webbrowser.BaseBrowser):
    def __init__(self, chrome_path: str, profile_dir: str = "Profile 28", name: str = "chrome_p28"):
        super().__init__(name)
        self.chrome_path = chrome_path
        self.profile_dir = profile_dir

    def open(self, url: str, new: int = 0, autoraise: bool = True) -> bool:
        try:
            subprocess.Popen(
                [self.chrome_path, f"--profile-directory={self.profile_dir}", url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except Exception:
            return False


def register_chrome_profile28(profile_dir: str = "Profile 28") -> None:
    chrome_exe = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome_exe):
        return
    browser_obj = ChromeProfileBrowser(chrome_exe, profile_dir=profile_dir)
    if not hasattr(webbrowser, "_browsers") or webbrowser._browsers is None:
        webbrowser._browsers = {}
    webbrowser._browsers["chrome_p28"] = (None, browser_obj)
    current_order = list(webbrowser._tryorder) if getattr(webbrowser, "_tryorder", None) else []
    webbrowser._tryorder = ["chrome_p28"] + [b for b in current_order if b != "chrome_p28"]
    os.environ["BROWSER"] = f'"{chrome_exe}" --profile-directory="{profile_dir}" %s'


def get_blogger_service():
    if not CREDENTIALS_FILE.exists():
        raise FileNotFoundError(
            f"File {CREDENTIALS_FILE} tidak ditemukan. Unduh OAuth Client ID (Desktop app) dulu."
        )
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return build("blogger", "v3", credentials=creds)


def load_posted_log() -> dict:
    if LOG_FILE.exists():
        try:
            data = json.loads(LOG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("posted"), list):
                return data
        except Exception:
            pass
    return {"posted": []}


def save_posted_log(log_data: dict) -> None:
    LOG_FILE.write_text(json.dumps(log_data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_draft_files(drafts_dir: Path, html_str: str, meta_bundle: dict) -> tuple[Path, Path]:
    html_path = drafts_dir / f"{meta_bundle['slug']}.html"
    json_path = drafts_dir / f"{meta_bundle['slug']}.json"
    counter = 2
    while html_path.exists() and html_path.read_text(encoding="utf-8") != html_str:
        html_path = drafts_dir / f"{meta_bundle['slug']}-{counter}.html"
        json_path = drafts_dir / f"{meta_bundle['slug']}-{counter}.json"
        counter += 1

    html_path.write_text(html_str, encoding="utf-8")
    meta_bundle["html_file"] = str(html_path)
    meta_bundle["json_file"] = str(json_path)
    json_path.write_text(json.dumps(meta_bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return html_path, json_path


def run_once(args) -> None:
    seller = load_seller_profile(args.profile)
    url_map = load_url_map()

    images_dir = Path(os.getenv("BLOGGER_IMAGES_DIR") or args.images_dir or DEFAULT_IMAGES_DIR)
    posted_images_dir = Path(
        os.getenv("BLOGGER_POSTED_IMAGES_DIR") or args.posted_images_dir or DEFAULT_POSTED_IMAGES_DIR
    )
    staged_dir = Path(os.getenv("BLOGGER_STAGED_DIR") or DEFAULT_STAGED_DIR)
    drafts_dir = Path(os.getenv("BLOGGER_DRAFTS_DIR") or args.drafts_dir or DEFAULT_DRAFTS_DIR)
    drafts_dir.mkdir(parents=True, exist_ok=True)

    public_base_url = os.getenv("BLOGGER_IMAGE_BASE_URL") or args.image_base_url or ""
    post_email = sanitize_env_value(args.post_email or os.getenv("BLOGGER_POST_EMAIL") or "")
    smtp_sender = sanitize_env_value(args.smtp_sender or os.getenv("GMAIL_SENDER") or "")
    app_password = sanitize_env_value(args.app_password or os.getenv("GMAIL_APP_PASSWORD") or "")

    use_ai = bool(args.use_ai_vision or args.ai_scan_folder)
    ai_model = sanitize_env_value(args.ai_model or os.getenv("OLLAMA_MODEL") or DEFAULT_OLLAMA_MODEL)
    ollama_url = sanitize_env_value(args.ollama_url or os.getenv("OLLAMA_HOST") or DEFAULT_OLLAMA_HOST)
    ai_hint = sanitize_env_value(
        args.ai_hint
        or os.getenv("AI_PRODUCT_HINT")
        or "Produk furniture klasik dan modern berbahan Kayu Jati dan Kayu Mahoni buatan Sultan Klasik Furniture Jepara."
    )

    if use_ai:
        if check_ollama_ready is None:
            raise ImportError("Modul local_vision_analyzer.py belum tersedia.")
        ok, status_msg = check_ollama_ready(host=ollama_url, model=ai_model)
        if not ok:
            raise RuntimeError(status_msg)
        print(f"[AI READY] {status_msg}")

    log_data = load_posted_log()
    done_keys = {
        f"{entry.get('title', '').lower()}::{entry.get('sku', '')}"
        for entry in log_data.get("posted", [])
    }
    done_image_names = extract_used_image_names(log_data)
    numeric_skus = [int(str(e.get("sku", "")).strip()) for e in log_data.get("posted", []) if str(e.get("sku", "")).strip().isdigit()]
    next_seq_base = (max(numeric_skus) + 1) if numeric_skus else (len(log_data.get("posted", [])) + 1)

    rng = random.Random(random.SystemRandom().getrandbits(64))
    used_titles: set[str] = set()
    all_variants: list[dict] = []

    if args.ai_scan_folder:
        pending_imgs = list_unposted_images(
            images_dir=images_dir,
            excluded_names=set() if args.force_repost else done_image_names,
            posted_images_dir=posted_images_dir,
        )
        if not pending_imgs:
            msg = f"Semua file gambar di {images_dir} sudah diproses & dipindahkan ke {posted_images_dir}."
            print(f"[SELESAI] {msg}")
            append_text_log(f"INFO | {msg}")
            return

        step = max(1, int(args.max_images or 1))
        for chunk_idx in range(0, len(pending_imgs), step):
            chunk = pending_imgs[chunk_idx : chunk_idx + step]
            all_variants.append(
                {
                    "title": "",
                    "sku": "",
                    "city": seller.get("city", ""),
                    "brand": seller.get("company", ""),
                    "image_files": [p.name for p in chunk],
                    "_prepicked_paths": chunk,
                }
            )
    else:
        plan_path = Path(args.plan)
        if not plan_path.is_absolute():
            plan_path = BASE_DIR / plan_path
        if not plan_path.exists():
            raise FileNotFoundError(f"File rencana produk tidak ditemukan: {plan_path}.")

        raw_plan = json.loads(plan_path.read_text(encoding="utf-8"))
        raw_items = raw_plan.get("items", raw_plan) if isinstance(raw_plan, dict) else raw_plan
        if not isinstance(raw_items, list) or not raw_items:
            raise ValueError("Format file rencana produk harus berupa list objek JSON.")

        planner_fn = expand_product_plan or fallback_expand_product_plan
        for base_item in raw_items:
            merged = dict(base_item)
            if args.title_mode:
                merged["title_mode"] = args.title_mode
            if args.sku_mode:
                merged["sku_mode"] = args.sku_mode
            if args.count:
                merged["count"] = args.count
            if args.base_title:
                merged["base_title"] = args.base_title
            if args.base_sku:
                merged["base_sku"] = args.base_sku
            merged.setdefault("city", seller.get("city", ""))
            merged.setdefault("brand", seller.get("company", ""))
            all_variants.extend(planner_fn(merged, rng, used_titles))

    use_email_upload = bool(args.upload_via_email) or (
        not args.no_email_upload and bool(post_email and smtp_sender and app_password)
    )

    if args.no_post:
        preview_count = 0
        for idx, var_item in enumerate(all_variants, start=1):
            if args.limit > 0 and preview_count >= args.limit:
                break
            picked_files = var_item.get("_prepicked_paths") or pick_local_images_for_variant(
                var_item=var_item,
                variant_index=idx,
                images_dir=images_dir,
                max_images=args.max_images,
                excluded_names=set() if args.force_repost else done_image_names,
                posted_images_dir=posted_images_dir,
            )
            if use_ai and picked_files:
                var_item = enrich_item_with_ai_vision(
                    var_item=var_item,
                    image_path=picked_files[0],
                    seller=seller,
                    seq_number=next_seq_base + preview_count,
                    ai_model=ai_model,
                    ollama_url=ollama_url,
                    ai_hint=ai_hint,
                    overwrite=bool(args.ai_overwrite or args.ai_scan_folder),
                    use_cache=not args.ai_no_cache,
                )

            img_urls, img_warns = resolve_urls_for_picked_images(
                picked_files=picked_files,
                staged_dir=staged_dir,
                url_map=url_map,
                public_base_url=public_base_url,
                allow_local_uri=True,
            )
            html_str, html_warns, meta_bundle = build_product_html(var_item, seller, img_urls, rng)
            meta_bundle["warnings"] = img_warns + html_warns
            html_path, _ = save_draft_files(drafts_dir, html_str, meta_bundle)
            print(
                f"[PREVIEW {preview_count + 1}] {meta_bundle['title']} | "
                f"Label: {meta_bundle['labels']} | Slug: {meta_bundle['slug']} -> {html_path.name}"
            )
            preview_count += 1
        print("Mode --no-post aktif: selesai membuat file HTML lokal tanpa mengirim ke Blogger.")
        return

    blog_id = sanitize_env_value(os.getenv("BLOG_ID") or args.blog_id or "")
    if not blog_id:
        raise ValueError("BLOG_ID belum diatur di .env atau argumen --blog-id")

    if use_email_upload and not args.resume_post_id:
        if not post_email:
            raise ValueError("BLOGGER_POST_EMAIL belum diatur di .env atau --post-email")
        if not smtp_sender or not app_password:
            raise ValueError("GMAIL_SENDER dan GMAIL_APP_PASSWORD belum diatur di .env")

    register_chrome_profile28(args.chrome_profile)
    service = get_blogger_service()
    log_authenticated_blogger_user(service)

    sent_count = 0
    for idx, var_item in enumerate(all_variants, start=1):
        if sent_count >= max(1, args.limit):
            break

        local_images: list[Path] = var_item.get("_prepicked_paths") or pick_local_images_for_variant(
            var_item=var_item,
            variant_index=idx,
            images_dir=images_dir,
            max_images=args.max_images,
            excluded_names=set() if args.force_repost else done_image_names,
            posted_images_dir=posted_images_dir,
        )

        if use_ai and local_images:
            var_item = enrich_item_with_ai_vision(
                var_item=var_item,
                image_path=local_images[0],
                seller=seller,
                seq_number=next_seq_base + sent_count,
                ai_model=ai_model,
                ollama_url=ollama_url,
                ai_hint=ai_hint,
                overwrite=bool(args.ai_overwrite or args.ai_scan_folder),
                use_cache=not args.ai_no_cache,
            )

        title = clean(var_item.get("title"))
        used_skus_set = {clean(e.get("sku")).upper() for e in log_data.get("posted", []) if clean(e.get("sku"))}
        sku = clean(var_item.get("sku"))
        if not sku or sku.upper() in used_skus_set or sku.isdigit():
            sku = generate_unique_random_sku(used_skus_set, prefix=clean(seller.get("sku_brand")) or "SKF")
            var_item["sku"] = sku
        dedup_key = f"{title.lower()}::{sku}"
        if not args.force_repost and dedup_key in done_keys:
            print(f"[SKIP DUPLIKAT] {title} ({sku}) sudah tercatat di posted_log.json")
            continue

        # Catat nama file asli sebelum rename SEO agar manifest anti-duplikat tetap mengenalinya
        original_image_names = [p.name for p in local_images]

        # Auto-Rename file gambar ke slug SEO bervariasi + kode unik agar URL gambar bebas duplikat!
        used_slugs_set = {clean(e.get("slug")) for e in log_data.get("posted", []) if clean(e.get("slug"))}
        seo_slug = sce.build_unique_seo_slug(
            var_item,
            seo_title=re.sub(r"^jual\s+", "", title, flags=re.I),
            used_slugs=used_slugs_set,
            sku=sku,
            include_code=True,
            limit=60,
        )
        if local_images and not args.no_seo_rename:
            local_images = [
                rename_image_for_seo(p, seo_slug=seo_slug, index=img_i)
                for img_i, p in enumerate(local_images)
            ]

        used_local_images: list[Path] = []

        if use_email_upload:
            draft_post = None
            image_urls: list[str] = []

            if args.resume_post_id:
                draft_post = service.posts().get(
                    blogId=blog_id,
                    postId=args.resume_post_id,
                    view="ADMIN",
                ).execute()
                image_urls = extract_blogger_image_urls(draft_post.get("content", ""), raise_if_empty=True)
            elif args.reuse_pending_drafts:
                pending = find_pending_auto_img_draft(service, blog_id)
                if pending is not None:
                    draft_post, image_urls = pending

            if draft_post is None:
                if not local_images:
                    msg = f"Semua file gambar di {images_dir} sudah diproses & dipindahkan ke {posted_images_dir}."
                    print(f"[SELESAI] {msg}")
                    append_text_log(f"INFO | {msg}")
                    break

                used_local_images = local_images
                unique_subject = f"AUTO-IMG-{uuid.uuid4().hex[:10]}"
                img_names = ", ".join(p.name for p in local_images)
                print(f"[1/5] Kirim gambar SEO ({img_names}) ke {post_email} (subject: {unique_subject})...")
                send_images_to_blogger_email(
                    smtp_sender=smtp_sender,
                    app_password=app_password,
                    blogger_post_email=post_email,
                    image_paths=local_images,
                    unique_subject=unique_subject,
                )

                print(f"[2/5] Menunggu {args.wait_seconds} detik lalu memastikan draf & gambar sudah terunggah...")
                time.sleep(max(1, args.wait_seconds))
                draft_post, image_urls = find_draft_with_uploaded_images(
                    service=service,
                    blog_id=blog_id,
                    unique_subject=unique_subject,
                    expected_image_count=len(local_images),
                    retries=args.retries,
                    delay=args.retry_delay,
                )
                print(f"      Draf & gambar siap -> Post ID: {draft_post['id']} ({len(image_urls)} URL Blogger).")

                for img_path, img_url in zip(local_images, image_urls):
                    url_map[img_path.name] = img_url
                save_url_map(url_map)

            post_id = draft_post["id"]
            print("[3/5] Menyusun HTML Full SEO Sultan Klasik Furniture (Alt/Title Produk, Schema, Label Nama Barang)...")
            html_str, html_warns, meta_bundle = build_product_html(var_item, seller, image_urls, rng)
            meta_bundle["warnings"] = html_warns
            html_path, json_path = save_draft_files(drafts_dir, html_str, meta_bundle)

            action_label = "Edit & Publish" if args.publish else "Edit Draft"
            print(
                f"[4/5] {action_label} Post ID {post_id} | Judul: {meta_bundle['title']} | "
                f"Label: {meta_bundle['labels']}"
            )
            result_post = update_and_optionally_publish_draft(
                service=service,
                blog_id=blog_id,
                draft_post=draft_post,
                new_title=meta_bundle["title"],
                labels=meta_bundle["labels"],
                updated_html=html_str,
                publish=bool(args.publish),
            )
            print("[5/5] Selesai & terverifikasi di Blogger.")
        else:
            used_local_images = local_images
            img_urls, img_warns = resolve_urls_for_picked_images(
                picked_files=local_images,
                staged_dir=staged_dir,
                url_map=url_map,
                public_base_url=public_base_url,
                allow_local_uri=False,
            )
            html_str, html_warns, meta_bundle = build_product_html(var_item, seller, img_urls, rng)
            meta_bundle["warnings"] = img_warns + html_warns
            html_path, json_path = save_draft_files(drafts_dir, html_str, meta_bundle)

            body = {
                "kind": "blogger#post",
                "blog": {"id": blog_id},
                "title": meta_bundle["title"],
                "content": html_str,
            }
            if meta_bundle.get("labels"):
                body["labels"] = meta_bundle["labels"]
            result_post = service.posts().insert(
                blogId=blog_id,
                body=body,
                isDraft=not args.publish,
            ).execute()

        source_image_names = [p.name for p in used_local_images]
        moved_image_paths: list[str] = []
        if used_local_images and not args.keep_source_images:
            moved_image_paths = move_posted_images(used_local_images, posted_images_dir)

        post_id = result_post.get("id")
        post_url = result_post.get("url") or "(draft)"
        mode_tag = "PUBLISHED" if args.publish else "DRAFT"
        print(f"[{mode_tag}] {meta_bundle['title']} -> ID: {post_id} | URL: {post_url}")

        record = {
            "title": meta_bundle["title"],
            "sku": meta_bundle["sku"],
            "slug": meta_bundle["slug"],
            "color": meta_bundle.get("color", ""),
            "material": meta_bundle.get("material", ""),
            "labels": meta_bundle["labels"],
            "original_images": original_image_names,
            "source_images": source_image_names,
            "moved_images": moved_image_paths,
            "images": meta_bundle["images"],
            "html_file": str(html_path),
            "post_id": post_id,
            "url": post_url,
            "is_draft": not args.publish,
            "ai_model": ai_model if use_ai else "",
            "posted_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        log_data["posted"].append(record)
        save_posted_log(log_data)
        append_text_log(
            f"{mode_tag} | ID={post_id} | Title={meta_bundle['title']} | Labels={','.join(meta_bundle['labels'])} | "
            f"Files={','.join(source_image_names) or '-'} | URL={post_url}"
        )

        done_keys.add(dedup_key)
        for name in original_image_names + source_image_names:
            done_image_names.add(name.lower())

        meta_bundle["status"] = "published" if args.publish else "drafted"
        meta_bundle["blogger_post_id"] = post_id
        meta_bundle["blogger_url"] = post_url
        meta_bundle["original_images"] = original_image_names
        meta_bundle["source_images"] = source_image_names
        meta_bundle["moved_images"] = moved_image_paths
        json_path.write_text(json.dumps(meta_bundle, ensure_ascii=False, indent=2), encoding="utf-8")
        sent_count += 1

    if sent_count == 0:
        print("Tidak ada item baru yang diposting (semua judul/gambar sudah tercatat di log).")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Full Auto Blogger v6.0 — Sultan Klasik Furniture (Full SEO + Rename File + Label Nama Barang)"
    )
    parser.add_argument("--profile", default="sultan", help="Profil penjual (default: sultan)")
    parser.add_argument("--plan", default="products_plan_ai.json", help="File JSON rencana produk")
    parser.add_argument("--base-title", default="", help="Override judul dasar produk")
    parser.add_argument("--base-sku", default="", help="Override SKU dasar produk")
    parser.add_argument("--count", type=int, default=0, help="Jumlah varian judul/SKU (0 = ikut JSON)")
    parser.add_argument("--title-mode", choices=["", "sequential", "random"], default="", help="Mode judul")
    parser.add_argument("--sku-mode", choices=["", "sequential", "random"], default="", help="Mode SKU")
    parser.add_argument("--chrome-profile", default="Profile 28", help="Folder profil Google Chrome (default: Profile 28)")
    parser.add_argument("--images-dir", default=str(DEFAULT_IMAGES_DIR), help="Folder gambar lokal sumber")
    parser.add_argument("--posted-images-dir", default=str(DEFAULT_POSTED_IMAGES_DIR), help="Folder gambar sudah tayang")
    parser.add_argument("--keep-source-images", action="store_true", help="Jangan pindahkan file gambar setelah tayang")
    parser.add_argument("--no-seo-rename", action="store_true", help="Jangan ubah nama file gambar ke slug SEO sebelum upload")
    parser.add_argument("--drafts-dir", default=str(DEFAULT_DRAFTS_DIR), help="Folder output HTML & JSON")
    parser.add_argument("--max-images", type=int, default=1, help="Jumlah gambar per artikel (default: 1)")
    parser.add_argument("--image-base-url", default="", help="Base URL publik gambar")
    parser.add_argument("--upload-endpoint", default="", help="Endpoint HTTP upload gambar")
    parser.add_argument("--blog-id", default="", help="Override BLOG_ID")
    parser.add_argument("--upload-via-email", action="store_true", help="Upload gambar via Post-by-Email draft")
    parser.add_argument("--no-email-upload", action="store_true", help="Nonaktifkan upload via email")
    parser.add_argument("--reuse-pending-drafts", action="store_true", help="Edit draf AUTO-IMG-* yang sudah ada")
    parser.add_argument("--resume-post-id", default="", help="Lanjutkan edit/publish draf berdasarkan Post ID")
    parser.add_argument("--post-email", default="", help="Override BLOGGER_POST_EMAIL")
    parser.add_argument("--smtp-sender", default="", help="Override GMAIL_SENDER")
    parser.add_argument("--app-password", default="", help="Override GMAIL_APP_PASSWORD")
    parser.add_argument("--wait-seconds", type=int, default=15, help="Jeda awal setelah kirim email")
    parser.add_argument("--retries", type=int, default=8, help="Jumlah percobaan tunggu draf & gambar")
    parser.add_argument("--retry-delay", type=float, default=5.0, help="Jeda antar percobaan tunggu draf")
    parser.add_argument("--publish", action="store_true", help="Langsung tayang (tanpa flag = simpan Draft)")
    parser.add_argument("--limit", type=int, default=1, help="Maksimal artikel per putaran (default: 1)")
    parser.add_argument("--no-post", action="store_true", help="Hanya generate HTML lokal tanpa ke Blogger")
    parser.add_argument("--force-repost", action="store_true", help="Izinkan posting ulang judul+SKU/gambar")
    parser.add_argument("--interval-seconds", type=int, default=0, help="Jika > 0, jalankan loop tiap N detik")

    parser.add_argument("--use-ai-vision", action="store_true", help="Aktifkan AI Ollama untuk baca gambar")
    parser.add_argument("--ai-scan-folder", action="store_true", help="Scan folder images/ langsung dengan AI")
    parser.add_argument("--ai-model", default="", help="Model Ollama (default: gemma4:e4b)")
    parser.add_argument("--ollama-url", default="", help="URL Ollama (default: http://localhost:11434)")
    parser.add_argument("--ai-hint", default="", help="Konteks produk tambahan untuk AI")
    parser.add_argument("--ai-overwrite", action="store_true", help="Timpa field di plan JSON dengan hasil AI")
    parser.add_argument("--ai-no-cache", action="store_true", help="Abaikan ai_vision_cache.json")
    return parser


def main() -> None:
    load_dotenv()
    parser = build_arg_parser()
    args = parser.parse_args()

    try:
        if args.interval_seconds > 0:
            print(f"Menjalankan mode loop otomatis setiap {args.interval_seconds} detik. Tekan Ctrl+C untuk berhenti.")
            while True:
                try:
                    run_once(args)
                except HttpError as http_err:
                    err_msg = f"ERROR BLOGGER API {http_err.resp.status}: {http_err._get_reason()}"
                    print(f"[{err_msg}]")
                    append_text_log(err_msg)
                except smtplib.SMTPException as smtp_err:
                    err_msg = f"ERROR SMTP GMAIL: {smtp_err}"
                    print(f"[{err_msg}]")
                    append_text_log(err_msg)
                except Exception as exc:
                    err_msg = f"ERROR: {exc}"
                    print(f"[{err_msg}]")
                    append_text_log(err_msg)
                time.sleep(args.interval_seconds)
        else:
            run_once(args)
    except HttpError as http_err:
        err_msg = f"ERROR BLOGGER API {http_err.resp.status}: {http_err._get_reason()}"
        print(f"[{err_msg}]")
        append_text_log(err_msg)
        raise
    except smtplib.SMTPException as smtp_err:
        err_msg = f"ERROR SMTP GMAIL: {smtp_err}"
        print(f"[{err_msg}]")
        append_text_log(err_msg)
        raise


if __name__ == "__main__":
    main()