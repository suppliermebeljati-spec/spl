#!/usr/bin/env python3
"""
seo_copywriting_engine.py (v5.0 — Adaptive Multi-Length SEO + Google Shopping Title + Connected @graph Schema)
Mesin Copywriting SEO & HTML Editorial untuk Sultan Klasik Furniture Jepara (https://www.furnituresultan.com/).

Pembaruan v5.0 (Tahan Rolling Core Update & Google Shopping / Merchant Listing):
1. Varian Judul Dinamis (Short, Medium, Long) + Standar Google Shopping:
   - Lead keyword bervariasi per kategori (bukan satu pola seragam).
   - Rotasi panjang judul (singkat 32-48 kar, menengah 49-68 kar, panjang 69-98 kar) tanpa kode acak 'Seri XXX' kecuali bentrok.
   - Bebas kata promosi/spam (promo, murah, diskon, terlaris), bebas ALL CAPS, atribut utama di depan.
2. Variasi Struktur & Panjang Konten (short_compact, spec_first, medium_balanced, long_editorial):
   - Menghindari pola template identik (scaled content footprint) saat Google melakukan rolling algoritma.
   - Hirarki heading semantik bersih (h2/h3), variasi pembuka, panduan perawatan spesifik kayu/finishing, serta mini-FAQ pada mode editorial.
   - Rotasi tautan kebijakan & anchor text internal link silo agar natural.
3. Elemen Wajib Tetap Utuh 100%:
   - <p class="pdp-lead"> (<=160 kar, identik dengan meta_description).
   - Gambar ukuran original (/s0/) dalam <figure><figcaption> sesuai Google Images SEO.
   - Kotak Tabel Spesifikasi Produk lengkap (Pre-Order 3 bulan / 90 hari).
   - Schema.org @graph JSON-LD saling terhubung (@id): Product + ImageObject + Organization + Offer + OfferShippingDetails + ShippingService + MerchantReturnPolicy.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import random
import re
import urllib.parse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SITE_URL = "https://www.furnituresultan.com/"
DEFAULT_POSTED_LOG = BASE_DIR / "posted_log.json"

DEFAULT_PREORDER_DAYS = 90  # Estimasi pengerjaan Pre-Order 3 bulan (90 hari)
DEFAULT_TRANSIT_MIN_DAYS = 3
DEFAULT_TRANSIT_MAX_DAYS = 7

SULTAN_INFO_PAGES: list[tuple[str, str]] = [
    ("Cara Pesan", "https://www.furnituresultan.com/p/cara-pesan.html"),
    ("Kebijakan Pengiriman", "https://www.furnituresultan.com/p/kebijakan-pengiriman.html"),
    ("Kebijakan Pengembalian dan Pengembalian Dana", "https://www.furnituresultan.com/p/kebijakan-pengembalian-dan-pengembalian.html"),
    ("Mengenai Kami", "https://www.furnituresultan.com/p/mengenai-kami.html"),
    ("Hubungi Kami", "https://www.furnituresultan.com/p/hubungi-kami.html"),
    ("Kebijakan Privasi", "https://www.furnituresultan.com/p/kebijakan-privasi.html"),
    ("Syarat dan Ketentuan", "https://www.furnituresultan.com/p/syarat-dan-ketentuan.html"),
]

PRODUCER_TERMS = [
    "pabrik furniture",
    "pengrajin mebel",
    "manufaktur mebel",
    "supplier furniture",
    "eksportir mebel",
    "pusat produksi mebel",
    "exporter furniture",
]

BANNED_AI_PHRASES = [
    "di era modern ini",
    "tidak hanya itu",
    "lebih dari sekadar",
    "kesimpulannya",
    "hadirkan sentuhan",
    "memberikan sentuhan",
    "sentuhan mewah",
    "tak tertandingi",
    "tidak diragukan lagi",
    "selain itu,",
    "focal point yang menawan",
]

SHOPPING_PROMO_SPAM = [
    "promo",
    "diskon",
    "murah",
    "termurah",
    "terlaris",
    "gratis ongkir",
    "free ongkir",
    "best seller",
    "sale",
    "cuci gudang",
    "ready stock",
]

COMPLEMENTARY_CATEGORIES: dict[str, list[str]] = {
    "Pintu": ["Wall Panel", "Gebyok", "Lemari", "Meja Tamu", "Sofa", "Kursi Tamu", "Pintu"],
    "Wall Panel": ["Pintu", "Meja Tamu", "Sofa", "Kursi Tamu", "Lemari", "Bufet", "Wall Panel"],
    "Meja Makan": ["Lemari", "Bufet", "Wall Panel", "Pintu", "Kursi Makan", "Meja Makan"],
    "Papan Meja": ["Meja Makan", "Meja Tamu", "Wall Panel", "Lemari", "Pintu", "Papan Meja"],
    "Lemari": ["Pintu", "Wall Panel", "Nakas", "Tempat Tidur", "Meja Makan", "Lemari"],
    "Nakas": ["Tempat Tidur", "Lemari", "Wall Panel", "Pintu", "Nakas"],
    "Gebyok": ["Pintu", "Wall Panel", "Kursi Tamu", "Meja Tamu", "Lemari", "Gebyok"],
    "Sofa": ["Meja Tamu", "Wall Panel", "Pintu", "Bufet", "Kursi Tamu", "Sofa"],
    "Kursi Tamu": ["Meja Tamu", "Wall Panel", "Pintu", "Gebyok", "Sofa", "Kursi Tamu"],
    "Meja Tamu": ["Sofa", "Kursi Tamu", "Wall Panel", "Pintu", "Bufet", "Meja Tamu"],
    "Tempat Tidur": ["Nakas", "Lemari", "Wall Panel", "Pintu", "Tempat Tidur"],
    "Bufet": ["Meja Makan", "Wall Panel", "Lemari", "Pintu", "Bufet"],
    "Rak": ["Lemari", "Wall Panel", "Meja Kerja", "Pintu", "Rak"],
}

CATEGORY_LEAD_VARIANTS: dict[str, list[str]] = {
    "Pintu": [
        "Pintu Utama Klasik",
        "Pintu Kupu Tarung",
        "Daun Pintu Ukir",
        "Pintu Rumah Mewah",
        "Pintu Kayu Ukir",
        "Pintu Masuk Rumah",
        "Set Pintu Utama",
    ],
    "Meja Makan": [
        "Meja Makan Klasik",
        "Set Meja Makan",
        "Meja Makan Ukir",
        "Meja Makan Mewah",
        "Meja Makan Kayu",
        "Meja Ruang Makan",
    ],
    "Papan Meja": [
        "Papan Meja Makan",
        "Daun Meja Kayu",
        "Top Meja Solid",
        "Papan Meja Solid",
        "Papan Meja Tamu",
    ],
    "Wall Panel": [
        "Wall Panel Ukir",
        "Panel Dinding Kayu",
        "Wall Panel Klasik",
        "Hiasan Dinding Ukir",
        "Panel Dinding 3D",
    ],
    "Lemari": [
        "Lemari Hias Klasik",
        "Lemari Pajangan Ukir",
        "Lemari Kayu Klasik",
        "Lemari Pakaian Ukir",
        "Lemari Kaca Mewah",
    ],
    "Nakas": [
        "Nakas Klasik Ukir",
        "Meja Samping Tidur",
        "Nakas Kayu Ukir",
        "Nakas Kamar Mewah",
        "Meja Nakas Klasik",
    ],
    "Gebyok": [
        "Gebyok Ukir Jepara",
        "Pintu Gebyok Klasik",
        "Gebyok Jawa Ukir",
        "Gebyok Kayu Jati",
        "Partisi Gebyok Ukir",
    ],
    "Sofa": [
        "Sofa Tamu Klasik",
        "Set Sofa Ukir",
        "Sofa Ruang Tamu",
        "Sofa Mewah Eropa",
        "Sofa Klasik Jepara",
    ],
    "Kursi Tamu": [
        "Kursi Tamu Ukir",
        "Set Kursi Tamu",
        "Kursi Tamu Klasik",
        "Kursi Tamu Mewah",
        "Kursi Ruang Tamu",
    ],
    "Meja Tamu": [
        "Meja Tamu Klasik",
        "Meja Kopi Ukir",
        "Meja Tengah Tamu",
        "Coffee Table Klasik",
        "Meja Tamu Mewah",
    ],
    "Tempat Tidur": [
        "Tempat Tidur Klasik",
        "Ranjang Ukir Mewah",
        "Dipan Kayu Ukir",
        "Tempat Tidur Eropa",
        "Ranjang Tidur Klasik",
    ],
    "Bufet": [
        "Bufet Klasik Ukir",
        "Credenza Kayu Ukir",
        "Bufet Ruang Tamu",
        "Meja Bufet TV",
        "Bufet Hias Klasik",
    ],
    "Rak": [
        "Rak Pajangan Klasik",
        "Rak Buku Ukir",
        "Rak Hias Kayu",
        "Rak Display Klasik",
        "Rak Sudut Ukir",
    ],
}

CATEGORY_MODEL_HINTS: dict[str, list[str]] = {
    "Pintu": [
        "Kupu Tarung 2 Daun",
        "Ukiran Mahkota 3D",
        "Relif Floral Klasik",
        "Model Daun Ganda",
        "Bingkai Profil Eropa",
        "Pahatan Aksen Klasik",
        "Pintu Utama 2 Daun",
        "Ukiran Sulur Dalam",
    ],
    "Meja Makan": [
        "Formasi 6 Kursi",
        "Formasi 8 Kursi",
        "Top Papan Tebal",
        "Kaki Ukir Klasik",
        "Model Persegi Panjang",
        "Serat Kayu Utuh",
        "Profil Tepi Halus",
        "Kaki Bubut Elegan",
    ],
    "Papan Meja": [
        "Papan Solid Utuh",
        "Tepi Alami Natural",
        "Serat Kayu Pilihan",
        "Ketebalan Ekstra Solid",
        "Sambungan Presisi Halus",
    ],
    "Wall Panel": [
        "Relif Klasik Eropa",
        "Bingkai Profil Ukir",
        "Panel Dinding 3D",
        "Aksen Mahkota Klasik",
        "Susunan Simetris Mewah",
    ],
    "Lemari": [
        "Model 2 Pintu Kaca",
        "Ukiran Mahkota Atas",
        "Rak Pajangan Klasik",
        "Model 3 Pintu Ukir",
        "Kaki Cabriole Halus",
    ],
    "Nakas": [
        "Model 2 Laci Ukir",
        "Model 3 Laci Klasik",
        "Kaki Lengkung Halus",
        "Top Profil Elegan",
    ],
    "Gebyok": [
        "Ukiran 3 Dimensi Penuh",
        "Pintu Tengah 2 Daun",
        "Motif Kudus Klasik",
        "Relif Wayang dan Floral",
    ],
    "Sofa": [
        "Formasi 3-2-1 Klasik",
        "Ukiran Mahkota Eropa",
        "Sandaran Kancing Dalam",
        "Lengan Lengkung Ukir",
    ],
    "Kursi Tamu": [
        "Formasi 3-2-1-1",
        "Ukiran Tangan Jepara",
        "Sandaran Tinggi Klasik",
        "Rangka Ukir Penuh",
    ],
    "Meja Tamu": [
        "Top Profil Klasik",
        "Kaki Lengkung Ukir",
        "Model Persegi Elegan",
        "Aksen Ukiran Sisi",
    ],
    "Tempat Tidur": [
        "Headboard Ukir Mahkota",
        "Model Kanopi Klasik",
        "Sandaran Tinggi Empuk",
        "Bingkai Rangka Solid",
    ],
    "Bufet": [
        "Model 4 Pintu Ukir",
        "Pintu Lengkung Klasik",
        "Laci Tengah Simetris",
        "Top Profil Lebar",
    ],
    "Rak": [
        "Susunan 4 Tingkat",
        "Bingkai Ukir Klasik",
        "Model Pajangan Terbuka",
    ],
}

PHOTO_ANGLE_VARIANTS = [
    [
        ("Tampak depan penuh", "Tampilan depan menampilkan proporsi utuh rangka, alur pahatan 3D, dan kilau lapisan finishing secara jelas."),
        ("Sisi muka utama", "Sudut depan memperlihatkan keseimbangan bentuk, simetri ukiran, serta kerapian konstruksi rangka kayu."),
        ("Tampilan keseluruhan depan", "Fokus utama dari depan menonjolkan detail ornamen klasik sekaligus keserasian warna finishing."),
    ],
    [
        ("Tampak detail ukiran dekat", "Sorotan dekat memperlihatkan kedalaman pahatan tangan serta kehalusan sambungan kayu solid."),
        ("Close up motif pahatan", "Detail jarak dekat menunjukkan ketelitian pahatan manual pengrajin Jepara pada setiap lekuk ornamen."),
        ("Detail ukiran 3D", "Tekstur pahatan timbul terlihat tajam dan rapi sebelum maupun sesudah tahap pelapisan akhir."),
    ],
    [
        ("Tampak sudut samping", "Sudut samping menegaskan ketebalan papan kayu kering serta keseimbangan bentuk bingkai."),
        ("Perspektif samping", "Dari arah samping tampak ketebalan material kayu solid yang kokoh dan presisi sambungannya."),
        ("Tampilan sisi miring", "Sudut serong memperlihatkan dimensi kedalaman ukiran serta kekokohan struktur utama."),
    ],
    [
        ("Tampak tekstur serat dan finishing", "Permukaan hasil amplas bertahap tampak halus dan merata saat terkena cahaya ruangan."),
        ("Detail serat dan lapisan akhir", "Kualitas amplas halus membuat lapisan warna menempel rata dan menonjolkan karakter kayu pilihan."),
        ("Sorotan kilau permukaan", "Pantulan cahaya pada permukaan menunjukkan hasil finishing yang halus, bersih, dan tahan lama."),
    ],
]

_TRAILING_STOPWORDS = {
    "seri", "dan", "serta", "dengan", "untuk", "pada", "di", "ke", "dari", "yang", "atau", "karya", "berbahan", "warna", "finishing",
}

CONTENT_PROFILES = ("short_compact", "spec_first", "medium_balanced", "long_editorial")


def clean_ws(val) -> str:
    return " ".join(str(val or "").split())


def html_esc(val) -> str:
    return (
        clean_ws(val)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _to_original_image_url(url: str) -> str:
    """Pastikan URL gambar Blogger memakai ukuran original besar (/s0/) agar tajam untuk Google Images."""
    u = clean_ws(url)
    if not u:
        return ""
    if "googleusercontent.com" in u or "bp.blogspot.com" in u:
        u = re.sub(r"/(?:s\d+|w\d+(?:-h\d+)?)(?:-[A-Za-z0-9-]+)?/(?=[^/?#]+(?:[?#].*)?$)", "/s0/", u)
        u = re.sub(r"=(?:s|w)\d+(?:-[A-Za-z0-9-]+)*$", "=s0", u)
    return u


def _parse_int_price(val) -> int | None:
    digits = re.sub(r"\D", "", re.sub(r",\d{1,2}$", "", clean_ws(val)))
    if digits and int(digits) > 0:
        return int(digits)
    return None


def _format_rupiah(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def sanitize_wood_only(text: str, finishing: str = "", color: str = "") -> str:
    if not text:
        return ""
    ctx = f"{finishing} {color} {text}".lower()
    prefer_mahoni = any(
        k in ctx
        for k in ("duco", "putih", "krem", "ivory", "gold", "emas", "silver", "champagne", "hitam")
    )
    target = "Kayu Mahoni" if prefer_mahoni else "Kayu Jati"
    out = re.sub(
        r"kayu\s+(?:suar|trembesi)(?:\s*\((?:trembesi|suar)\))?(?:\s+(?:trembesi|suar))?|\b(?:suar|trembesi)\b",
        target,
        text,
        flags=re.I,
    )
    out = re.sub(r"\b(kayu\s+(?:jati|mahoni))(?:\s+\1)+\b", r"\1", out, flags=re.I)
    out = re.sub(r"\b(jati|mahoni)\s+\1\b", r"\1", out, flags=re.I)
    return clean_ws(out)


def enforce_zero_ai_footprint(text: str) -> str:
    if not text:
        return ""
    out = str(text)
    out = re.sub(r"\s*[—–]\s*", ", ", out)
    out = re.sub(r"\s+-\s+", ", ", out)

    replacements = [
        (r"\bdi era modern ini,?\s*", ""),
        (r"\btidak hanya itu,?\s*", "Di samping tampilan utamanya, "),
        (r"\blebih dari sekadar\b", "bukan hanya soal"),
        (r"\bkesimpulannya,?\s*", "Secara menyeluruh, "),
        (r"\bhadirkan sentuhan\b", "ciptakan suasana"),
        (r"\bmemberikan sentuhan mewah\b", "menampilkan karakter berkelas"),
        (r"\bmemberikan sentuhan\b", "menampilkan kesan"),
        (r"\bsentuhan mewah\b", "kesan berkelas"),
        (r"\bfocal point yang menawan\b", "pusat perhatian utama"),
        (r"\btak tertandingi\b", "yang sulit disamai produk massal"),
        (r"\btidak diragukan lagi,?\s*", ""),
        (r"\bselain itu,?\s*", "Menariknya lagi, "),
        (r"\bmotif\s+motif\b", "motif"),
    ]
    for pattern, repl in replacements:
        out = re.sub(pattern, repl, out, flags=re.I)

    out = re.sub(r",\s*,+", ", ", out)
    out = re.sub(r"\.\s*,", ".", out)
    out = re.sub(r"\s+([,.;:])", r"\1", out)
    out = clean_ws(out)
    if out and out[0].islower():
        out = out[0].upper() + out[1:]
    return out


def _clean_shopping_title(text: str) -> str:
    """Bersihkan judul agar patuh kebijakan Google Shopping (tanpa promo spam, tanpa simbol berlebih, tanpa ALL CAPS)."""
    txt = enforce_zero_ai_footprint(text)
    for spam in SHOPPING_PROMO_SPAM:
        txt = re.sub(rf"\b{re.escape(spam)}\b", "", txt, flags=re.I)
    txt = re.sub(r"[!|*~<>]+", " ", txt)
    txt = re.sub(r"\s{2,}", " ", txt).strip(" ,;:-")
    # Deduplikasi kata berurutan yang sama (misal: "Klasik Klasik")
    txt = re.sub(r"\b([A-Za-zÀ-ÿ0-9]+)(?:\s+\1)+\b", r"\1", txt, flags=re.I)
    return clean_ws(txt)


def _trim_words_clean(text: str, max_len: int, add_period: bool = False) -> str:
    txt = enforce_zero_ai_footprint(text)
    if len(txt) <= max_len:
        return txt
    limit = max_len - 1 if add_period else max_len
    cut = txt[:limit].rsplit(" ", 1)[0].rstrip(",;:- ")
    words = cut.split()
    while words and words[-1].lower().strip(",;:-.") in _TRAILING_STOPWORDS:
        words.pop()
    out = " ".join(words).rstrip(",;:- ")
    if add_period and out and not out.endswith((".", "!", "?")):
        out += "."
    return out


def _stable_rng(seed_str: str, fallback_rng: random.Random | None = None) -> random.Random:
    if seed_str:
        digest = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
        return random.Random(int(digest[:12], 16))
    return fallback_rng or random.Random()


def _detect_specific_detail(item: dict, category: str, rng: random.Random) -> str:
    extra = clean_ws(item.get("extra"))
    desc = clean_ws(item.get("ai_description") or item.get("description"))
    dim = clean_ws(item.get("dimension"))
    title = clean_ws(item.get("title"))
    blob = f"{title} {extra} {desc}".lower()

    patterns = [
        (r"kupu\s*tarung|2\s*daun|dua\s*daun|double\s*door", "Kupu Tarung 2 Daun"),
        (r"1\s*daun|satu\s*daun|single\s*door", "Model 1 Daun"),
        (r"mahkota", "Ukiran Mahkota"),
        (r"floral|bunga|sulur", "Motif Floral 3D"),
        (r"3[\-\s]?2[\-\s]?1", "Formasi 3-2-1"),
        (r"12\s*kursi", "Formasi 12 Kursi"),
        (r"10\s*kursi", "Formasi 10 Kursi"),
        (r"8\s*kursi", "Formasi 8 Kursi"),
        (r"6\s*kursi", "Formasi 6 Kursi"),
        (r"4\s*kursi", "Formasi 4 Kursi"),
        (r"4\s*pintu", "Model 4 Pintu"),
        (r"3\s*pintu", "Model 3 Pintu"),
        (r"2\s*pintu", "Model 2 Pintu"),
        (r"3\s*laci", "Model 3 Laci"),
        (r"2\s*laci", "Model 2 Laci"),
        (r"kaca|display|pajangan", "Pintu Kaca Klasik"),
        (r"handle\s+kuningan|pegangan\s+kuningan", "Aksen Kuningan"),
        (r"kaki\s+lengkung|cabriole", "Kaki Lengkung Klasik"),
        (r"papan\s+utuh|live\s*edge|slab", "Papan Solid Utuh"),
        (r"gebyok", "Ukiran 3D Penuh"),
    ]
    for pat, label in patterns:
        if re.search(pat, blob, flags=re.I):
            return label

    if dim and len(dim) <= 22:
        return f"Ukuran {dim}"

    hints = CATEGORY_MODEL_HINTS.get(category)
    if hints:
        return rng.choice(hints)
    return "Ukiran Tangan Jepara"


def _normalize_wood_short(material: str, finishing: str, color: str) -> str:
    mat_clean = sanitize_wood_only(material, finishing, color)
    low = mat_clean.lower()
    if "mahoni" in low:
        return "Kayu Mahoni"
    if "jati" in low:
        return "Kayu Jati"
    ctx = f"{finishing} {color}".lower()
    return "Kayu Mahoni" if any(k in ctx for k in ("duco", "putih", "krem", "gold", "emas", "silver")) else "Kayu Jati"


def _short_finishing_label(finishing: str, color: str) -> str:
    fc = f"{finishing} {color}".lower()
    if "gold leaf" in fc and "duco" in fc:
        return "Duco Gold Leaf"
    if "gold leaf" in fc:
        return "Gold Leaf"
    if "duco" in fc and "emas" in fc:
        return "Duco Emas"
    if "duco" in fc and "putih" in fc:
        return "Duco Putih"
    if "champagne" in fc:
        return "Champagne Klasik"
    if "salak" in fc:
        return "Salak Brown"
    if "walnut" in fc:
        return "Walnut Doff"
    if "natural" in fc and "gloss" in fc:
        return "Natural Glossy"
    if "natural" in fc:
        return "Natural Doff"
    if finishing:
        return enforce_zero_ai_footprint(finishing).split(",")[0][:24].strip()
    if color:
        return enforce_zero_ai_footprint(color).split(",")[0][:20].strip()
    return "Finishing Halus"


def _pick_category_leads(category: str, rng: random.Random) -> list[str]:
    leads = list(CATEGORY_LEAD_VARIANTS.get(category) or [])
    if not leads:
        base = clean_ws(category) or "Furniture Klasik"
        leads = [
            f"{base} Klasik" if "klasik" not in base.lower() else base,
            f"{base} Ukir Jepara",
            f"Set {base} Mewah",
            f"{base} Kayu Solid",
        ]
    rng.shuffle(leads)
    return leads


def _fit_title_range(raw: str, min_len: int, max_len: int) -> str:
    cleaned = _clean_shopping_title(raw)
    if len(cleaned) > max_len:
        cleaned = _trim_words_clean(cleaned, max_len, add_period=False)
    return _clean_shopping_title(cleaned)


def build_google_shopping_title(
    item: dict,
    brand: str = "Sultan Klasik",
    rng: random.Random | None = None,
    detail_hint: str | None = None,
) -> str:
    """
    Menyusun judul terstruktur standar Google Shopping:
    [Tipe Produk] + [Model/Detail] + [Material] + [Warna/Finishing] + [Brand/Jepara]
    (panjang ideal 45-90 karakter, tanpa promo spam, tanpa ALL CAPS).
    """
    category = clean_ws(item.get("category"))
    if not category:
        labels = item.get("labels") or []
        category = clean_ws(labels[0]) if labels else "Furniture Klasik"

    finishing = clean_ws(item.get("finishing"))
    color = clean_ws(item.get("color"))
    material = clean_ws(item.get("material"))
    wood_short = _normalize_wood_short(material, finishing, color)
    fin_short = _short_finishing_label(finishing, color)
    dim = clean_ws(item.get("dimension"))
    sku_code = clean_ws(item.get("sku") or "")

    local_rng = _stable_rng(f"gshop|{sku_code}|{item.get('title')}|{category}", rng)
    chosen_detail = detail_hint or _detect_specific_detail(item, category, local_rng)
    leads = _pick_category_leads(category, local_rng)
    lead = leads[0]

    dim_part = f" {dim}" if dim and len(dim) <= 18 else ""
    base = f"{lead} {chosen_detail} {wood_short} {fin_short}{dim_part} {brand}"
    return _fit_title_range(base, min_len=40, max_len=95)


def build_unique_seo_title(
    item: dict,
    used_titles: set[str] | None = None,
    sku: str = "",
    rng: random.Random | None = None,
    detail_hint: str | None = None,
    length_mode: str | None = None,
) -> str:
    """
    Membuat judul unik bervariasi (short / medium / long) yang tetap kuat secara SEO
    dan patuh standar Google Shopping (tanpa pola 'Seri XXXXXX' yang monoton).
    """
    used_norm = {clean_ws(t).lower() for t in (used_titles or set()) if clean_ws(t)}
    raw_title = sanitize_wood_only(
        re.sub(r"^jual\s+", "", clean_ws(item.get("title")), flags=re.I),
        clean_ws(item.get("finishing")),
        clean_ws(item.get("color")),
    )
    category = clean_ws(item.get("category"))
    if not category:
        labels = item.get("labels") or []
        category = clean_ws(labels[0]) if labels else "Furniture Klasik"

    finishing = clean_ws(item.get("finishing"))
    color = clean_ws(item.get("color"))
    material = clean_ws(item.get("material"))
    style = clean_ws(item.get("style")) or "Klasik Eropa"
    dim = clean_ws(item.get("dimension"))
    wood_short = _normalize_wood_short(material, finishing, color)
    wood_tiny = "Mahoni" if "mahoni" in wood_short.lower() else "Jati"
    fin_short = _short_finishing_label(finishing, color)
    sku_code = clean_ws(sku or item.get("sku") or "")
    sku_short = sku_code.split("-")[-1][:6].upper() if sku_code else ""

    local_rng = _stable_rng(f"{sku_code}|{raw_title}|{category}", rng)
    chosen_detail = detail_hint or _detect_specific_detail(item, category, local_rng)
    leads = _pick_category_leads(category, local_rng)
    hints_pool = list(CATEGORY_MODEL_HINTS.get(category) or [chosen_detail])
    if chosen_detail not in hints_pool:
        hints_pool.insert(0, chosen_detail)

    mode = length_mode or local_rng.choices(
        ["short", "medium", "long"],
        weights=[0.32, 0.38, 0.30],
        k=1,
    )[0]

    candidates: list[str] = []

    if mode == "short":
        # Short Google Shopping & mobile-friendly (28 - 48 chars)
        for ld in leads[:4]:
            candidates.extend([
                _fit_title_range(f"{ld} {wood_tiny} {fin_short}", 28, 48),
                _fit_title_range(f"{ld} {wood_short} {fin_short}", 28, 48),
                _fit_title_range(f"{ld} {chosen_detail} {wood_tiny}", 28, 48),
                _fit_title_range(f"{ld} {fin_short} Jepara", 28, 48),
            ])
    elif mode == "long":
        # Long-tail SEO + Google Shopping full attribute (66 - 102 chars)
        dim_bit = f" {dim}" if dim and len(dim) <= 18 else ""
        for ld in leads[:4]:
            candidates.extend([
                _fit_title_range(f"{ld} {chosen_detail} {wood_short} {fin_short}{dim_bit} Sultan Klasik Jepara", 66, 102),
                _fit_title_range(f"{ld} Gaya {style} {wood_short} {fin_short} {chosen_detail} Custom", 66, 102),
                _fit_title_range(f"{ld} {wood_short} {chosen_detail} Finishing {fin_short} Pengrajin Jepara", 66, 102),
            ])
    else:
        # Medium balanced (48 - 68 chars)
        for ld in leads[:4]:
            candidates.extend([
                _fit_title_range(f"{ld} {chosen_detail} {wood_short} {fin_short}", 48, 68),
                _fit_title_range(f"{ld} {wood_short} {fin_short} Khas Jepara", 48, 68),
                _fit_title_range(f"{ld} {fin_short} {chosen_detail} {wood_tiny}", 48, 68),
                _fit_title_range(f"{ld} {wood_short} {chosen_detail} {style}", 48, 68),
            ])

    # Tambahkan varian kombinasi hint lain dari kategori yang sama jika masih bentrok
    for alt_hint in hints_pool:
        for ld in leads:
            candidates.append(_fit_title_range(f"{ld} {alt_hint} {wood_short} {fin_short}", 32, 78))
            candidates.append(_fit_title_range(f"{ld} {wood_short} {alt_hint} {fin_short} Jepara", 36, 86))

    # Juga coba raw_title yang sudah dibersihkan jika unik
    if raw_title and len(raw_title) >= 28:
        candidates.append(_fit_title_range(raw_title, 28, 95))

    for cand in candidates:
        if len(cand) >= 28 and cand.lower() not in used_norm:
            if used_titles is not None:
                used_titles.add(cand)
            return cand

    # Fallback terakhir dengan penanda seri unik hanya jika semua variasi alami sudah terpakai
    unique_tag = sku_short or hashlib.md5(f"{raw_title}{len(used_norm)}".encode()).hexdigest()[:5].upper()
    final_title = _fit_title_range(
        f"{leads[0]} {chosen_detail} {wood_short} {fin_short} Seri {unique_tag}",
        32,
        92,
    )
    if used_titles is not None:
        used_titles.add(final_title)
    return final_title


def slugify_clean(text: str, limit: int = 65) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", clean_ws(text).lower()).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0] or s[:limit]
    return s.strip("-")


def build_unique_seo_slug(
    item: dict,
    seo_title: str = "",
    used_slugs: set[str] | None = None,
    sku: str = "",
    rng: random.Random | None = None,
    include_code: bool = False,
    limit: int = 65,
) -> str:
    """
    Menghasilkan slug URL & nama file gambar yang bervariasi dan dijamin unik
    (menambahkan kode SKU singkat bila diperlukan atau saat include_code=True untuk gambar).
    """
    used_norm = {clean_ws(s).lower() for s in (used_slugs or set()) if clean_ws(s)}
    sku_code = clean_ws(sku or item.get("sku") or "")
    sku_short = re.sub(r"[^a-z0-9]", "", sku_code.split("-")[-1].lower())[:6]
    if not sku_short:
        seed_raw = f"{seo_title}|{item.get('title')}|{len(used_norm)}"
        sku_short = hashlib.md5(seed_raw.encode("utf-8")).hexdigest()[:5]

    finishing = clean_ws(item.get("finishing"))
    color = clean_ws(item.get("color"))
    base_text = sanitize_wood_only(seo_title or clean_ws(item.get("seo_slug")) or clean_ws(item.get("title")), finishing, color)
    base_slug = slugify_clean(base_text, limit=max(24, limit - 9 if include_code else limit))
    if not base_slug:
        base_slug = f"furniture-jepara-{sku_short}"

    if include_code:
        cand = f"{base_slug}-{sku_short}" if sku_short not in base_slug else base_slug
        if len(cand) > limit:
            cand = f"{slugify_clean(base_slug, limit=limit - len(sku_short) - 1)}-{sku_short}"
        if cand.lower() not in used_norm:
            if used_slugs is not None:
                used_slugs.add(cand)
            return cand

    if base_slug.lower() not in used_norm:
        if used_slugs is not None:
            used_slugs.add(base_slug)
        return base_slug

    # Tambahkan kode unik jika slug sudah terpakai
    cand_with_code = f"{slugify_clean(base_slug, limit=limit - len(sku_short) - 1)}-{sku_short}"
    counter = 2
    final_slug = cand_with_code
    while final_slug.lower() in used_norm:
        suffix = f"{sku_short}{counter}"
        final_slug = f"{slugify_clean(base_slug, limit=limit - len(suffix) - 1)}-{suffix}"
        counter += 1
    if used_slugs is not None:
        used_slugs.add(final_slug)
    return final_slug


def build_seo_opening_and_meta(
    seo_title: str,
    category: str,
    wood_short: str,
    fin_short: str,
    detail_hint: str,
    rng: random.Random,
    used_descriptions: set[str] | None = None,
    sku: str = "",
) -> tuple[str, str]:
    used_norm = {clean_ws(d).lower() for d in (used_descriptions or set()) if clean_ws(d)}
    short_name = re.sub(r"\s+Seri\s+[A-Z0-9]+$", "", seo_title, flags=re.I).strip()
    prod_term = rng.choice(PRODUCER_TERMS)
    sku_short = clean_ws(sku).split("-")[-1][:6].upper() if sku else ""
    templates = [
        f"{short_name} dari {wood_short.lower()} kering berfinishing {fin_short.lower()} dengan {detail_hint.lower()} rapi untuk ruang eksklusif Anda.",
        f"{short_name} berbahan {wood_short.lower()} pilihan dengan {detail_hint.lower()} halus, diproduksi langsung {prod_term} Jepara dan bisa custom.",
        f"{short_name} memadukan {wood_short.lower()} solid, {detail_hint.lower()}, dan lapisan {fin_short.lower()} tahan lama untuk hunian mewah Anda.",
        f"Temukan {short_name} berbahan {wood_short.lower()} oven dengan detail {detail_hint.lower()} serta finishing {fin_short.lower()} khas Jepara.",
        f"Dibuat pre-order oleh {prod_term} Jepara, {short_name} tampil kokoh dengan {wood_short.lower()} solid dan sentuhan akhir {fin_short.lower()}.",
        f"Model {category.lower()} bergaya klasik: {short_name}, konstruksi {wood_short.lower()} kering oven berukir halus, siap custom ukuran ruangan.",
        f"Rancangan {short_name} menonjolkan {detail_hint.lower()} pada {wood_short.lower()} berkualitas dengan balutan {fin_short.lower()} yang rapi.",
        f"Pilihan {category.lower()} berkelas dari Jepara, {short_name} hadir dengan struktur {wood_short.lower()} kuat dan warna {fin_short.lower()} tahan lama.",
    ]
    rng.shuffle(templates)
    chosen = ""
    for tpl in templates:
        cand = _trim_words_clean(tpl, max_len=158, add_period=True)
        if cand.lower() not in used_norm:
            chosen = cand
            break
    if not chosen:
        tag = f" (Kode {sku_short})" if sku_short else ""
        chosen = _trim_words_clean(f"{templates[0].rstrip('.')}{tag}.", max_len=158, add_period=True)
    if used_descriptions is not None:
        used_descriptions.add(chosen)
    return chosen, chosen


def _resolve_post_url(entry: dict, site_url: str = DEFAULT_SITE_URL) -> str:
    live = clean_ws(entry.get("live_url") or entry.get("url"))
    if live.startswith(("http://", "https://")):
        return live
    slug = clean_ws(entry.get("slug"))
    posted_at = clean_ws(entry.get("posted_at"))
    if slug and len(posted_at) >= 7 and posted_at[4] == "-":
        year, month = posted_at[:4], posted_at[5:7]
        return f"{site_url.rstrip('/')}/{year}/{month}/{slug}.html"
    return ""


def build_category_silo_url(category: str, site_url: str = DEFAULT_SITE_URL, explicit_url: str = "") -> str:
    if clean_ws(explicit_url).startswith(("http://", "https://")):
        return clean_ws(explicit_url)
    cat_label = clean_ws(category) or "Pintu"
    return f"{site_url.rstrip('/')}/search/label/{urllib.parse.quote(cat_label)}"


def load_posted_items_safe(posted_log_path: Path | None = None) -> list[dict]:
    path = posted_log_path or DEFAULT_POSTED_LOG
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("posted"), list):
            return data["posted"]
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def select_related_internal_links(
    item: dict,
    posted_items: list[dict] | None = None,
    site_url: str = DEFAULT_SITE_URL,
    max_links: int = 3,
    rng: random.Random | None = None,
) -> list[dict]:
    cur_sku = clean_ws(item.get("sku")).upper()
    cur_slug = clean_ws(item.get("seo_slug") or item.get("slug")).lower()
    cur_cat = clean_ws(item.get("category")) or (
        clean_ws((item.get("labels") or [""])[0]) if item.get("labels") else ""
    )

    explicit = item.get("related_products") or item.get("daftar_produk_terkait") or []
    selected: list[dict] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    if isinstance(explicit, list):
        for rel in explicit:
            if not isinstance(rel, dict):
                continue
            url = clean_ws(rel.get("url") or rel.get("live_url"))
            title = enforce_zero_ai_footprint(clean_ws(rel.get("title") or rel.get("judul")))
            if url.startswith(("http://", "https://")) and title and url not in seen_urls:
                selected.append({"title": title, "url": url, "category": clean_ws(rel.get("category"))})
                seen_urls.add(url)
                seen_titles.add(title.lower())
            if len(selected) >= max_links:
                return selected

    pool = posted_items if posted_items is not None else load_posted_items_safe()
    preferred_cats = COMPLEMENTARY_CATEGORIES.get(cur_cat, [cur_cat])
    scored: list[tuple[int, dict]] = []

    for entry in pool:
        if not isinstance(entry, dict):
            continue
        e_sku = clean_ws(entry.get("sku")).upper()
        e_slug = clean_ws(entry.get("slug")).lower()
        if (cur_sku and e_sku == cur_sku) or (cur_slug and e_slug == cur_slug):
            continue
        url = _resolve_post_url(entry, site_url)
        if not url or url in seen_urls:
            continue
        e_title = enforce_zero_ai_footprint(sanitize_wood_only(clean_ws(entry.get("title"))))
        if not e_title:
            continue
        e_labels = entry.get("labels") or []
        e_cat = clean_ws(e_labels[0]) if e_labels else ""

        score = 0
        if "/blog-post" not in url:
            score += 30
        if clean_ws(entry.get("live_url")):
            score += 20
        if e_cat and e_cat != cur_cat and e_cat in preferred_cats:
            score += 45
        elif e_cat and e_cat == cur_cat:
            score += 25
        elif e_cat:
            score += 10

        jitter = (rng.randint(0, 12) if rng else 0)
        scored.append((score + jitter, {"title": e_title, "url": url, "category": e_cat, "sku": e_sku}))

    scored.sort(key=lambda x: x[0], reverse=True)
    for _, cand in scored:
        if cand["url"] in seen_urls:
            continue
        anchor = cand["title"]
        if anchor.lower() in seen_titles and cand.get("sku"):
            anchor = f"{anchor} ({cand['sku']})"
        seen_urls.add(cand["url"])
        seen_titles.add(anchor.lower())
        selected.append({"title": anchor, "url": cand["url"], "category": cand["category"]})
        if len(selected) >= max_links:
            break

    return selected


def build_seo_image_attributes(
    seo_title: str,
    wood_short: str,
    finishing: str,
    color: str,
    index: int,
    company: str = "Sultan Klasik Furniture",
    rng: random.Random | None = None,
    sku: str = "",
) -> tuple[str, str, str]:
    variants = PHOTO_ANGLE_VARIANTS[index % len(PHOTO_ANGLE_VARIANTS)]
    local_rng = rng or _stable_rng(f"{seo_title}|{sku}|{index}")
    angle_label, angle_sentence = local_rng.choice(variants)
    fc_short = _short_finishing_label(finishing, color)
    fc_phrase = f" finishing {fc_short}" if fc_short.lower() not in seo_title.lower() else ""
    wood_phrase = f" bahan {wood_short}" if wood_short.lower() not in seo_title.lower() else ""
    sku_short = clean_ws(sku).split("-")[-1][:6].upper() if sku else ""
    sku_bit = f" [{sku_short}]" if sku_short and sku_short.lower() not in seo_title.lower() else ""

    raw_alt = f"{angle_label} {seo_title}{wood_phrase}{fc_phrase}, {company} Jepara{sku_bit}"
    alt_txt = _trim_words_clean(raw_alt, max_len=148, add_period=False)
    title_txt = _trim_words_clean(f"{seo_title} ({angle_label}, {wood_short}){sku_bit}", max_len=110, add_period=False)
    return alt_txt, title_txt, angle_sentence


def _count_plain_words(html_or_text: str) -> int:
    plain = re.sub(r"<[^>]+>", " ", html_or_text)
    return len(re.findall(r"[A-Za-z0-9À-ÿ'-]+", plain))


def _build_dynamic_headings(
    seo_title: str,
    category: str,
    wood_short: str,
    fin_short: str,
    detail_hint: str,
    rng: random.Random,
) -> dict[str, str]:
    short_clean = re.sub(r"\s+Seri\s+[A-Z0-9]+$", "", seo_title, flags=re.I).strip()
    prod_term = rng.choice(PRODUCER_TERMS).title()

    return {
        "highlights": enforce_zero_ai_footprint(rng.choice([
            f"Keunggulan Utama {short_clean}",
            f"Detail Istimewa pada {short_clean}",
            f"Nilai Lebih Produksi {prod_term} Jepara",
            f"Alasan Memilih {category} {wood_short} Ini",
        ])),
        "specs": enforce_zero_ai_footprint(rng.choice([
            f"Spesifikasi Produk {short_clean}",
            f"Rincian Material dan Dimensi {category}",
            f"Data Teknis {short_clean}",
            f"Tabel Spesifikasi Furniture",
        ])),
        "story": enforce_zero_ai_footprint(rng.choice([
            f"Karakter Desain dan Kualitas {wood_short}",
            f"Mengenal Detail {detail_hint} dan Finishing {fin_short}",
            f"Standar Pengerjaan {prod_term} Jepara",
            f"Kesesuaian Ruang untuk {short_clean}",
        ])),
        "care": enforce_zero_ai_footprint(rng.choice([
            f"Panduan Perawatan {category} {wood_short}",
            f"Cara Merawat Lapisan {fin_short} agar Tetap Awet",
            f"Tips Perawatan Harian",
        ])),
        "faq": enforce_zero_ai_footprint(rng.choice([
            f"Pertanyaan Umum Seputar Pemesanan {category}",
            "Info Custom Ukuran dan Pengiriman",
            "Tanya Jawab Singkat Pembeli",
        ])),
        "shipping": enforce_zero_ai_footprint(rng.choice([
            "Produksi Pre-Order 3 Bulan dan Pengiriman",
            "Jadwal Pengerjaan dan Pengiriman Ekspedisi Mebel",
            "Informasi Pemesanan dan Layanan Resmi",
        ])),
        "related": enforce_zero_ai_footprint(rng.choice([
            f"Padu Padan Koleksi {category} Senada",
            "Inspirasi Produk Pelengkap Ruangan",
            f"Koleksi Lain dari {prod_term} Jepara",
        ])),
    }


def _build_spec_table_html(
    company: str,
    category: str,
    style: str,
    material: str,
    finishing: str,
    fin_short: str,
    color: str,
    dimension: str,
    price_val: int | None,
    sku: str,
) -> str:
    td_lbl = 'style="padding:12px 16px;border:1px solid #d9ccb8;background:#f7f2e7;width:36%;font-weight:700;color:#1b4d2e;vertical-align:top"'
    td_val = 'style="padding:12px 16px;border:1px solid #d9ccb8;background:#fcfaf5;color:#223828;vertical-align:top"'

    spec_rows = [
        f"<tr><td {td_lbl}>Produsen / Brand</td><td {td_val}>{html_esc(company)}</td></tr>",
        f"<tr><td {td_lbl}>Kategori</td><td {td_val}>{html_esc(category)}</td></tr>",
        f"<tr><td {td_lbl}>Gaya Desain</td><td {td_val}>{html_esc(style)}</td></tr>",
        f"<tr><td {td_lbl}>Bahan Baku Kayu</td><td {td_val}>{html_esc(material)}</td></tr>",
        f"<tr><td {td_lbl}>Teknik Finishing</td><td {td_val}>{html_esc(finishing or fin_short)}</td></tr>",
        f"<tr><td {td_lbl}>Pilihan Warna</td><td {td_val}>{html_esc(color or fin_short)}</td></tr>",
    ]
    if dimension:
        spec_rows.append(f"<tr><td {td_lbl}>Dimensi / Ukuran</td><td {td_val}>{html_esc(dimension)} (tersedia custom ruangan)</td></tr>")
    spec_rows.append(
        f"<tr><td {td_lbl}>Status Ketersediaan</td><td {td_val}><strong>Pre-Order</strong> (Diproduksi khusus sesuai pesanan, estimasi pengerjaan 3 bulan / 90 hari)</td></tr>"
    )
    if price_val:
        spec_rows.append(
            f"<tr><td {td_lbl}>Estimasi Harga</td><td {td_val}><strong>Rp {_format_rupiah(price_val)},-</strong>"
            "<br><em>*Harga sewaktu-waktu dapat berubah. Silakan tanya kami untuk informasi lebih lanjut mengenai harga.</em></td></tr>"
        )
    else:
        spec_rows.append(
            f"<tr><td {td_lbl}>Estimasi Harga</td><td {td_val}><strong>Hubungi Kami</strong>"
            "<br><em>*Harga sewaktu-waktu dapat berubah. Silakan tanya kami untuk informasi lebih lanjut mengenai harga.</em></td></tr>"
        )
    if sku:
        spec_rows.append(f"<tr><td {td_lbl}>Kode Produk (SKU)</td><td {td_val}>{html_esc(sku)}</td></tr>")

    return (
        '<table class="pdp-spec" style="width:100%;border-collapse:collapse;margin:14px 0 22px;font-size:15px;line-height:1.6">'
        "<tbody>" + "".join(spec_rows) + "</tbody></table>"
    )


def _build_tailored_care_items(wood_short: str, fin_short: str, rng: random.Random) -> list[str]:
    is_mahoni = "mahoni" in wood_short.lower()
    is_duco = any(k in fin_short.lower() for k in ("duco", "gold", "emas", "champagne", "putih"))

    tips = [
        "Bersihkan debu harian menggunakan kain mikrofiber kering atau kemoceng lembut agar permukaan tidak tergores.",
        "Tempatkan di area dengan sirkulasi udara sejuk dan hindari paparan terik matahari langsung secara terus-menerus.",
    ]
    if is_duco:
        tips.append(
            f"Untuk lapisan {fin_short.lower()}, hindari cairan kimia keras, alkohol, atau tiner; cukup seka dengan kain lembap tipis lalu langsung keringkan."
        )
    else:
        tips.append(
            f"Agar warna {fin_short.lower()} tetap hidup, Anda dapat mengaplikasikan polish kayu berbahan dasar beeswax tipis setiap 6 hingga 12 bulan."
        )
    if is_mahoni:
        tips.append("Jaga kelembapan ruangan agar rangka Kayu Mahoni tetap stabil dan bebas jamur.")
    else:
        tips.append("Karakter minyak alami Kayu Jati sudah tahan cuaca, cukup jaga sambungan dari genangan air berlebih.")

    rng.shuffle(tips)
    return [f"<li>{html_esc(t)}</li>" for t in tips[:3]]


def _build_policy_paragraph(rng: random.Random, compact: bool = False) -> str:
    core_links = [
        ("Cara Pesan", "https://www.furnituresultan.com/p/cara-pesan.html"),
        ("Kebijakan Pengiriman", "https://www.furnituresultan.com/p/kebijakan-pengiriman.html"),
        ("Kebijakan Pengembalian dan Pengembalian Dana", "https://www.furnituresultan.com/p/kebijakan-pengembalian-dan-pengembalian.html"),
    ]
    extra_links = [
        ("Mengenai Kami", "https://www.furnituresultan.com/p/mengenai-kami.html"),
        ("Hubungi Kami", "https://www.furnituresultan.com/p/hubungi-kami.html"),
        ("Kebijakan Privasi", "https://www.furnituresultan.com/p/kebijakan-privasi.html"),
        ("Syarat dan Ketentuan", "https://www.furnituresultan.com/p/syarat-dan-ketentuan.html"),
    ]
    chosen_extra = rng.sample(extra_links, 1 if compact else 2)
    picked = core_links + chosen_extra
    anchors = [f'<a href="{url}">{html_esc(label)}</a>' for label, url in picked]
    joined = ", ".join(anchors[:-1]) + f", serta {anchors[-1]}"

    if compact:
        templates = [
            f"<p>Unit diproduksi <strong>Pre-Order 3 bulan (90 hari kerja)</strong> di Jepara dan dikirim ke seluruh Indonesia via ekspedisi mebel (estimasi transit 3-7 hari). Rincian lengkap tersedia di halaman {joined}.</p>",
            f"<p>Pengerjaan khusus memakan waktu sekitar <strong>90 hari kerja (Pre-Order 3 bulan)</strong> dengan pengemasan busa berlapis. Lihat informasi lengkap pada {joined}.</p>",
        ]
    else:
        templates = [
            f"<p>Setiap pesanan dibuat secara <strong>Pre-Order selama 3 bulan (90 hari kerja)</strong> di pusat produksi kami di Jepara, lalu dikirim memakai ekspedisi mebel terpercaya (estimasi transit 3 sampai 7 hari ke seluruh Indonesia) dengan pengemasan busa tebal berlapis. Pelajari rinciannya di halaman {joined}.</p>",
            f"<p>Untuk menjaga presisi pahatan dan kekeringan kayu, proses produksi berjalan secara <strong>Pre-Order 3 bulan (90 hari)</strong> sebelum dikirim ke seluruh Indonesia. Informasi prosedur pemesanan, pengiriman, dan garansi dapat Anda baca melalui {joined}.</p>",
        ]
    return rng.choice(templates)


def _build_related_paragraph(
    short_clean: str,
    category: str,
    category_url: str,
    related_links: list[dict],
    rng: random.Random,
    compact: bool = False,
) -> str:
    cat_anchor_texts = [
        f"koleksi {category} Jepara",
        f"katalog {category} ukir lainnya",
        f"pilihan {category} klasik custom",
        f"daftar model {category} terbaru",
    ]
    cat_link_html = f'<a href="{html_esc(category_url)}">{html_esc(rng.choice(cat_anchor_texts))}</a>'
    rel_anchors = [f'<a href="{html_esc(r["url"])}">{html_esc(r["title"])}</a>' for r in related_links]

    if len(rel_anchors) >= 2:
        joined_rel = ", ".join(rel_anchors[:-1]) + f", maupun {rel_anchors[-1]}"
        if compact:
            return (
                f"<p>Lihat juga {joined_rel}, atau telusuri {cat_link_html}.</p>"
            )
        return rng.choice([
            f"<p>Agar tata ruang terasa menyatu dalam satu gaya, Anda dapat memadukan {html_esc(short_clean)} dengan {joined_rel}. Jelajahi pula ragam model lainnya di halaman {cat_link_html}.</p>",
            f"<p>Sebagai pelengkap interior yang serasi, pertimbangkan {joined_rel}. Ragam ukuran dan motif lain tersedia di halaman {cat_link_html}.</p>",
        ])
    if len(rel_anchors) == 1:
        return f"<p>Padukan desain ini bersama {rel_anchors[0]} atau telusuri pilihan lain pada {cat_link_html}.</p>"
    return f"<p>Telusuri variasi motif ukiran, pilihan kayu, dan warna finishing lainnya pada halaman {cat_link_html}.</p>"


def build_connected_graph_jsonld(
    seo_title: str,
    meta_desc: str,
    item: dict,
    seller: dict,
    image_entries: list[dict],
    category: str,
    material: str,
    color: str,
    finishing: str,
    sku: str,
    category_url: str,
) -> dict:
    """
    Schema.org @graph JSON-LD 100% valid & saling terhubung (@id) sesuai 6 dokumentasi resmi Google:
    1. Product (product)
    2. Merchant Listing (merchant-listing)
    3. Product Snippet (product-snippet)
    4. Shipping Policy (shipping-policy: OfferShippingDetails + Organization ShippingService)
    5. Return Policy (return-policy: MerchantReturnPolicy di Offer & Organization)
    6. Google Images (google-images: ImageObject dengan contentUrl, caption, creditText, creator, copyrightNotice, acquireLicensePage)
    """
    site_url = (clean_ws(seller.get("website")) or DEFAULT_SITE_URL).rstrip("/") + "/"
    org_id = f"{site_url}#org"
    company = clean_ws(seller.get("company")) or "Sultan Klasik Furniture"
    city = clean_ws(seller.get("city")) or "Jepara"
    wa_digits = re.sub(r"\D", "", clean_ws(seller.get("whatsapp")) or "6281229909657")
    if wa_digits.startswith("0"):
        wa_digits = "62" + wa_digits[1:]
    tel_formatted = f"+{wa_digits}" if wa_digits else "+6281229909657"

    price_val = _parse_int_price(item.get("price"))
    next_year = datetime.date.today().year + 1
    product_url = clean_ws(item.get("live_url") or item.get("url")) or category_url or site_url
    product_id = f"{product_url}#product"

    return_policy_obj = {
        "@type": "MerchantReturnPolicy",
        "applicableCountry": "ID",
        "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
        "merchantReturnDays": 7,
        "returnMethod": "https://schema.org/ReturnByMail",
        "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility",
        "merchantReturnLink": f"{site_url}p/kebijakan-pengembalian-dan-pengembalian.html",
    }

    shipping_details_obj = {
        "@type": "OfferShippingDetails",
        "shippingRate": {
            "@type": "MonetaryAmount",
            "value": 0,
            "currency": "IDR",
        },
        "shippingDestination": {
            "@type": "DefinedRegion",
            "addressCountry": "ID",
        },
        "deliveryTime": {
            "@type": "ShippingDeliveryTime",
            "handlingTime": {
                "@type": "QuantitativeValue",
                "minValue": DEFAULT_PREORDER_DAYS,
                "maxValue": DEFAULT_PREORDER_DAYS,
                "unitCode": "DAY",
            },
            "transitTime": {
                "@type": "QuantitativeValue",
                "minValue": DEFAULT_TRANSIT_MIN_DAYS,
                "maxValue": DEFAULT_TRANSIT_MAX_DAYS,
                "unitCode": "DAY",
            },
        },
    }

    org_shipping_service = {
        "@type": "ShippingService",
        "name": "Pengiriman Ekspedisi Mebel Seluruh Indonesia",
        "description": "Produksi Pre-Order 3 bulan (90 hari) di pabrik Jepara diikuti pengiriman ekspedisi mebel ke seluruh Indonesia.",
        "fulfillmentType": "https://schema.org/FulfillmentTypeDelivery",
        "handlingTime": {
            "@type": "ServicePeriod",
            "duration": {
                "@type": "QuantitativeValue",
                "minValue": DEFAULT_PREORDER_DAYS,
                "maxValue": DEFAULT_PREORDER_DAYS,
                "unitCode": "DAY",
            },
        },
        "shippingConditions": {
            "@type": "ShippingConditions",
            "shippingDestination": {
                "@type": "DefinedRegion",
                "addressCountry": "ID",
            },
            "transitTime": {
                "@type": "ServicePeriod",
                "duration": {
                    "@type": "QuantitativeValue",
                    "minValue": DEFAULT_TRANSIT_MIN_DAYS,
                    "maxValue": DEFAULT_TRANSIT_MAX_DAYS,
                    "unitCode": "DAY",
                },
            },
        },
    }

    org_node = {
        "@type": "Organization",
        "@id": org_id,
        "name": company,
        "url": site_url,
        "telephone": tel_formatted,
        "address": {
            "@type": "PostalAddress",
            "addressLocality": city,
            "addressRegion": "Jawa Tengah",
            "addressCountry": "ID",
        },
        "contactPoint": {
            "@type": "ContactPoint",
            "contactType": "customer service",
            "telephone": tel_formatted,
            "url": f"{site_url}p/hubungi-kami.html",
            "areaServed": "ID",
            "availableLanguage": ["id"],
        },
        "hasMerchantReturnPolicy": return_policy_obj,
        "hasShippingService": org_shipping_service,
    }

    image_nodes: list[dict] = []
    image_refs: list[dict] = []
    for idx, img_info in enumerate(image_entries, start=1):
        img_id = f"{product_url}#image-{idx}"
        image_nodes.append({
            "@type": "ImageObject",
            "@id": img_id,
            "url": img_info["url"],
            "contentUrl": img_info["url"],
            "name": img_info["title"],
            "caption": img_info["alt"],
            "representativeOfPage": idx == 1,
            "creditText": company,
            "creator": {"@id": org_id},
            "copyrightNotice": company,
            "acquireLicensePage": f"{site_url}p/hubungi-kami.html",
        })
        image_refs.append({"@id": img_id})

    offer: dict = {
        "@type": "Offer",
        "url": product_url,
        "priceCurrency": "IDR",
        "priceValidUntil": f"{next_year}-12-31",
        "availability": "https://schema.org/PreOrder",
        "itemCondition": "https://schema.org/NewCondition",
        "seller": {"@id": org_id},
        "shippingDetails": shipping_details_obj,
        "hasMerchantReturnPolicy": return_policy_obj,
    }
    if price_val:
        offer["price"] = str(price_val)

    product_node: dict = {
        "@type": "Product",
        "@id": product_id,
        "name": seo_title,
        "description": meta_desc,
        "brand": {
            "@type": "Brand",
            "name": company,
        },
        "manufacturer": {"@id": org_id},
        "category": category,
        "material": material,
        "url": product_url,
        "offers": offer,
        "additionalProperty": [
            {
                "@type": "PropertyValue",
                "name": "Status Produksi",
                "value": "Pre-Order Custom Pabrik & Pengrajin Jepara",
            },
            {
                "@type": "PropertyValue",
                "name": "Estimasi Pengerjaan",
                "value": "3 Bulan (90 Hari Kerja)",
            },
        ],
    }
    if sku:
        product_node["sku"] = sku
        product_node["mpn"] = sku
    if image_refs:
        product_node["image"] = image_refs
    if color:
        product_node["color"] = color
    if finishing:
        product_node["additionalProperty"].append(
            {"@type": "PropertyValue", "name": "Finishing", "value": finishing}
        )

    graph: list[dict] = [org_node, product_node] + image_nodes
    return {
        "@context": "https://schema.org/",
        "@graph": graph,
    }


def build_seo_catalog_content(
    item: dict,
    seller: dict,
    image_urls: list[str],
    rng: random.Random | None = None,
    posted_items: list[dict] | None = None,
    used_titles: set[str] | None = None,
    used_slugs: set[str] | None = None,
    used_descriptions: set[str] | None = None,
) -> dict:
    sku = clean_ws(item.get("sku"))
    raw_title = clean_ws(item.get("title"))
    category = clean_ws(item.get("category"))
    if not category:
        lbls = item.get("labels") or []
        category = clean_ws(lbls[0]) if lbls else "Furniture Klasik"

    finishing = clean_ws(item.get("finishing"))
    color = clean_ws(item.get("color"))
    material = sanitize_wood_only(clean_ws(item.get("material")), finishing, color)
    wood_short = _normalize_wood_short(material, finishing, color)
    if not material:
        material = wood_short
    fin_short = _short_finishing_label(finishing, color)
    style = clean_ws(item.get("style")) or "Klasik Ukir Jepara"
    dimension = clean_ws(item.get("dimension"))
    extra = enforce_zero_ai_footprint(sanitize_wood_only(clean_ws(item.get("extra")), finishing, color))
    company = clean_ws(seller.get("company")) or "Sultan Klasik Furniture"
    site_url = clean_ws(seller.get("website")) or DEFAULT_SITE_URL
    price_val = _parse_int_price(item.get("price"))

    local_rng = _stable_rng(f"{sku}|{raw_title}|{category}|{finishing}", rng)
    detail_hint = _detect_specific_detail(item, category, local_rng)
    t1, t2, t3 = local_rng.sample(PRODUCER_TERMS, 3)

    # Pilih profil konten (short_compact, spec_first, medium_balanced, long_editorial)
    profile = local_rng.choices(
        list(CONTENT_PROFILES),
        weights=[0.28, 0.22, 0.25, 0.25],
        k=1,
    )[0]

    # Judul bervariasi (short / medium / long) & Google Shopping Title
    seo_title = build_unique_seo_title(
        item,
        used_titles=used_titles,
        sku=sku,
        rng=local_rng,
        detail_hint=detail_hint,
    )
    google_shopping_title = build_google_shopping_title(
        item,
        brand=company,
        rng=local_rng,
        detail_hint=detail_hint,
    )
    short_clean = re.sub(r"\s+Seri\s+[A-Z0-9]+$", "", seo_title, flags=re.I).strip()

    if used_slugs is None and posted_items:
        used_slugs = {clean_ws(e.get("slug")) for e in posted_items if clean_ws(e.get("slug"))}
    if used_descriptions is None and posted_items:
        used_descriptions = {clean_ws(e.get("meta_description")) for e in posted_items if clean_ws(e.get("meta_description"))}

    seo_slug = build_unique_seo_slug(
        item=item,
        seo_title=seo_title,
        used_slugs=used_slugs,
        sku=sku,
        rng=local_rng,
        include_code=False,
    )

    opening_p, meta_desc = build_seo_opening_and_meta(
        seo_title=seo_title,
        category=category,
        wood_short=wood_short,
        fin_short=fin_short,
        detail_hint=detail_hint,
        rng=local_rng,
        used_descriptions=used_descriptions,
        sku=sku,
    )
    headings = _build_dynamic_headings(
        seo_title=seo_title,
        category=category,
        wood_short=wood_short,
        fin_short=fin_short,
        detail_hint=detail_hint,
        rng=local_rng,
    )
    related_links = select_related_internal_links(
        item=item,
        posted_items=posted_items,
        site_url=site_url,
        max_links=2 if profile == "short_compact" else 3,
        rng=local_rng,
    )
    category_url = build_category_silo_url(
        category=category,
        site_url=site_url,
        explicit_url=clean_ws(item.get("url_kategori") or item.get("category_url")),
    )

    warnings: list[str] = []
    if not image_urls:
        warnings.append("belum ada URL gambar")
    if len(related_links) < 2:
        warnings.append("internal link produk terkait kurang dari 2")

    orig_images = [_to_original_image_url(u) for u in (image_urls or []) if clean_ws(u)]
    image_entries: list[dict] = []
    parts: list[str] = []

    # 1. DESKRIPSI PENDEK SEO (<p class="pdp-lead">)
    parts.append(f'<p class="pdp-lead">{html_esc(opening_p)}</p>')

    # 2. GAMBAR UKURAN ORIGINAL BESAR (/s0/) sesuai Google Images SEO
    if orig_images:
        for idx, img_u in enumerate(orig_images):
            alt_txt, title_txt, angle_desc = build_seo_image_attributes(
                seo_title=seo_title,
                wood_short=wood_short,
                finishing=finishing or fin_short,
                color=color,
                index=idx,
                company=company,
                rng=local_rng,
                sku=sku,
            )
            image_entries.append({"url": img_u, "alt": alt_txt, "title": title_txt})
            loading_attr = "eager" if idx == 0 else "lazy"
            caption_txt = enforce_zero_ai_footprint(
                title_txt if profile == "short_compact" else f"{title_txt}. {angle_desc}"
            )
            parts.append(
                '<figure style="margin:0 0 22px">'
                f'<a href="{html_esc(img_u)}" title="{html_esc(title_txt)}">'
                f'<img src="{html_esc(img_u)}" alt="{html_esc(alt_txt)}" title="{html_esc(title_txt)}" '
                f'loading="{loading_attr}" decoding="async" '
                f'style="width:100%;max-width:100%;height:auto;display:block;border-radius:10px"></a>'
                f'<figcaption style="margin-top:8px;font-size:13.5px;color:#4a684b;text-align:center">{html_esc(caption_txt)}</figcaption>'
                "</figure>"
            )

    spec_table_html = _build_spec_table_html(
        company=company,
        category=category,
        style=style,
        material=material,
        finishing=finishing,
        fin_short=fin_short,
        color=color,
        dimension=dimension,
        price_val=price_val,
        sku=sku,
    )

    extra_bit = f" Ciri menonjol pada model ini terlihat dari {extra.rstrip('.')}." if extra else ""
    story_p1 = enforce_zero_ai_footprint(
        local_rng.choice([
            f"{short_clean} menghadirkan proporsi {style} yang matang untuk rumah mewah, villa, maupun proyek hotel. "
            f"Pahatan {detail_hint.lower()} pada permukaan {fin_short.lower()} tampak tajam dan seimbang dari dekat maupun jauh.{extra_bit}",
            f"Dirancang dengan gaya {style}, {short_clean} menonjolkan {detail_hint.lower()} yang dikerjakan langsung oleh tangan pengrajin berpengalaman. "
            f"Balutan {fin_short.lower()} membuat serat {wood_short.lower()} terlihat rapi sekaligus terlindungi.{extra_bit}",
            f"Karakter kuat {short_clean} berasal dari perpaduan konstruksi {wood_short.lower()} solid dan aksen {detail_hint.lower()} bergaya {style}.{extra_bit}",
        ])
    )
    story_p2 = enforce_zero_ai_footprint(
        local_rng.choice([
            f"Sebagai {t2} dan {t3} Jepara, {company} menyeleksi papan {wood_short} kering oven sebelum memasuki tahap ukir manual dan amplas bertahap. "
            f"Hasilnya adalah konstruksi {category.lower()} yang rapi, solid, dan siap menjadi investasi interior jangka panjang.",
            f"Proses pengerjaan di {company} mencakup pemilihan {wood_short} kadar air rendah, penyambungan rangka presisi, hingga kontrol kualitas lapisan {fin_short.lower()} sebelum pengemasan.",
        ])
    )

    highlights_pool = [
        f"<li>Diproduksi khusus <strong>Pre-Order</strong> selama 3 bulan (90 hari) langsung oleh {html_esc(t1)} {html_esc(company)} Jepara.</li>",
        f"<li>Memakai rangka <strong>{html_esc(material)}</strong> kering oven agar kokoh, stabil, dan awet puluhan tahun.</li>",
        f"<li>Detail <strong>{html_esc(detail_hint)}</strong> dipahat manual 3D mengikuti sketsa tangan presisi sebelum tahap finishing.</li>",
        f"<li>Lapisan akhir <strong>{html_esc(finishing or fin_short)}</strong> berpadu warna {html_esc(color or fin_short)} yang halus dan rata.</li>",
        "<li>Bisa custom ukuran ruangan, pilihan Kayu Jati atau Kayu Mahoni, serta menerima laporan foto dan video progres produksi.</li>",
    ]
    care_lis = _build_tailored_care_items(wood_short=wood_short, fin_short=fin_short, rng=local_rng)

    # Susun blok konten sesuai profil panjang/struktur yang terpilih
    if profile == "short_compact":
        # Mode Singkat & Padat (~135-200 kata)
        parts.append(f"<p>{html_esc(story_p1)}</p>")
        parts.append(f"<h2>{html_esc(headings['specs'])}</h2>")
        parts.append(spec_table_html)
        parts.append(f"<h2>{html_esc(headings['shipping'])}</h2>")
        parts.append(_build_policy_paragraph(local_rng, compact=True))
        parts.append(_build_related_paragraph(short_clean, category, category_url, related_links, local_rng, compact=True))

    elif profile == "spec_first":
        # Mode Spesifikasi di Atas (~180-260 kata)
        parts.append(f"<h2>{html_esc(headings['specs'])}</h2>")
        parts.append(spec_table_html)
        parts.append(f"<h2>{html_esc(headings['story'])}</h2>")
        parts.append(f"<p>{html_esc(story_p1)}</p>")
        parts.append(f"<p>{html_esc(story_p2)}</p>")
        parts.append(f"<h2>{html_esc(headings['shipping'])}</h2>")
        parts.append(_build_policy_paragraph(local_rng, compact=True))
        parts.append(f"<h3>{html_esc(headings['related'])}</h3>")
        parts.append(_build_related_paragraph(short_clean, category, category_url, related_links, local_rng, compact=False))

    elif profile == "medium_balanced":
        # Mode Menengah Seimbang (~240-340 kata)
        parts.append(f"<h2>{html_esc(headings['highlights'])}</h2>")
        parts.append("<ul>" + "".join(local_rng.sample(highlights_pool, 4)) + "</ul>")
        parts.append(f"<h2>{html_esc(headings['specs'])}</h2>")
        parts.append(spec_table_html)
        parts.append(f"<h2>{html_esc(headings['story'])}</h2>")
        parts.append(f"<p>{html_esc(story_p1)}</p>")
        parts.append(f"<h3>{html_esc(headings['care'])}</h3>")
        parts.append("<ul>" + "".join(care_lis[:2]) + "</ul>")
        parts.append(f"<h2>{html_esc(headings['shipping'])}</h2>")
        parts.append(_build_policy_paragraph(local_rng, compact=False))
        parts.append(_build_related_paragraph(short_clean, category, category_url, related_links, local_rng, compact=False))

    else:
        # Mode Long Editorial (~350-480 kata, kaya konteks Helpful Content)
        parts.append(f"<h2>{html_esc(headings['story'])}</h2>")
        parts.append(f"<p>{html_esc(story_p1)}</p>")
        parts.append(f"<p>{html_esc(story_p2)}</p>")
        parts.append(f"<h2>{html_esc(headings['highlights'])}</h2>")
        parts.append("<ul>" + "".join(highlights_pool) + "</ul>")
        parts.append(f"<h2>{html_esc(headings['specs'])}</h2>")
        parts.append(spec_table_html)
        parts.append(f"<h2>{html_esc(headings['care'])}</h2>")
        parts.append("<ul>" + "".join(care_lis) + "</ul>")
        parts.append(f"<h2>{html_esc(headings['faq'])}</h2>")
        parts.append(
            f"<p><strong>Apakah ukuran dan warna bisa disesuaikan?</strong> Ya, ukuran {html_esc(category.lower())}, "
            f"pilihan {html_esc(wood_short)}, serta tone {html_esc(fin_short)} dapat disesuaikan dengan kebutuhan denah ruangan Anda.</p>"
            f"<p><strong>Berapa lama proses pembuatannya?</strong> Estimasi produksi <strong>Pre-Order 3 bulan (90 hari kerja)</strong> "
            f"untuk memastikan kayu benar-benar kering dan detail ukiran serta finishing matang sempurna.</p>"
        )
        parts.append(f"<h2>{html_esc(headings['shipping'])}</h2>")
        parts.append(_build_policy_paragraph(local_rng, compact=False))
        parts.append(f"<h3>{html_esc(headings['related'])}</h3>")
        parts.append(_build_related_paragraph(short_clean, category, category_url, related_links, local_rng, compact=False))

    # SCHEMA.ORG @GRAPH JSON-LD SALING TERHUBUNG (6 Dokumentasi Google)
    product_schema = build_connected_graph_jsonld(
        seo_title=seo_title,
        meta_desc=meta_desc,
        item=item,
        seller=seller,
        image_entries=image_entries,
        category=category,
        material=material,
        color=color,
        finishing=finishing or fin_short,
        sku=sku,
        category_url=category_url,
    )
    schema_json = json.dumps(product_schema, ensure_ascii=False, separators=(",", ":"))
    parts.append(f'<script type="application/ld+json">{schema_json}</script>')

    html_content = "\n".join(parts)

    return {
        "seo_title": seo_title,
        "seo_slug": seo_slug,
        "google_shopping_title": google_shopping_title,
        "content_profile": profile,
        "meta_description": meta_desc,
        "html_content": html_content,
        "total_words": _count_plain_words(re.sub(r"<script[^>]*>.*?</script>", "", html_content, flags=re.S | re.I)),
        "product_schema": product_schema,
        "internal_links": related_links,
        "category_url": category_url,
        "warnings": warnings,
    }


def validate_seo_output(payload: dict) -> list[str]:
    """Audit otomatis menyeluruh: variasi panjang judul/konten, Google Shopping, Google Images SEO, zero 'bengkel', tanpa <details>, dan @graph Schema valid."""
    errors: list[str] = []
    title = str(payload.get("seo_title") or "")
    gshop_title = str(payload.get("google_shopping_title") or title)
    meta = str(payload.get("meta_description") or "")
    html = str(payload.get("html_content") or "")
    html_no_ld = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.S | re.I)

    if "wa.me/" in html_no_ld.lower() or "konsultasi via whatsapp" in html_no_ld.lower():
        errors.append("Ditemukan tombol/tautan WhatsApp inline lama.")
    if "<details" in html_no_ld.lower() or "<summary" in html_no_ld.lower():
        errors.append("Ditemukan tombol buka-tutup (<details>/<summary>).")
    if "bengkel" in html.lower() or "bengkel" in title.lower() or "bengkel" in meta.lower():
        errors.append('Ditemukan kata terlarang "bengkel".')
    if not (25 <= len(title) <= 115):
        errors.append(f"Panjang seo_title {len(title)} karakter (target 28-105).")
    if any(spam in gshop_title.lower() for spam in SHOPPING_PROMO_SPAM):
        errors.append("Judul Google Shopping mengandung kata promosi terlaris/promo/murah.")
    if len(meta) > 160 or len(meta) < 60:
        errors.append(f"Panjang meta_description {len(meta)} karakter (target 60-160).")
    if '<p class="pdp-lead">' not in html_no_ld:
        errors.append("Tag <p class='pdp-lead'> tidak ditemukan.")
    if "<table" not in html_no_ld.lower() or "Produsen / Brand" not in html_no_ld:
        errors.append("Kotak tabel spesifikasi produk tidak ditemukan.")

    # Google Images SEO check
    if "<img" in html_no_ld.lower():
        if "<figure" not in html_no_ld.lower() or "<figcaption" not in html_no_ld.lower():
            errors.append("Google Images SEO: gambar belum dibungkus <figure> dan <figcaption>.")
        for img_tag in re.findall(r"<img\b[^>]*>", html_no_ld, flags=re.I):
            if 'alt="' not in img_tag or 'title="' not in img_tag:
                errors.append("Google Images SEO: tag <img> belum memiliki alt dan title lengkap.")

    # Zero AI footprint
    combined = f"{title} {meta} {html_no_ld}"
    if "—" in combined or "–" in combined:
        errors.append("Ditemukan em-dash (—) atau en-dash (–).")
    low_comb = combined.lower()
    for phrase in BANNED_AI_PHRASES:
        if phrase in low_comb:
            errors.append(f"Ditemukan frasa klise AI '{phrase}'.")

    # Connected @graph Schema.org JSON-LD validation (6 Google Docs)
    ld_match = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.S)
    if not ld_match:
        errors.append("Schema JSON-LD tidak ditemukan.")
    else:
        try:
            ld = json.loads(ld_match.group(1))
            graph = ld.get("@graph") or []
            nodes_by_type = {n.get("@type"): n for n in graph if isinstance(n, dict)}
            prod = nodes_by_type.get("Product")
            org = nodes_by_type.get("Organization")
            img_obj = nodes_by_type.get("ImageObject")
            if not prod:
                errors.append("Schema @graph: node Product tidak ditemukan.")
            else:
                offers = prod.get("offers") or {}
                if offers.get("availability") != "https://schema.org/PreOrder":
                    errors.append("Schema Product: availability bukan https://schema.org/PreOrder.")
                sd = offers.get("shippingDetails") or {}
                ht = ((sd.get("deliveryTime") or {}).get("handlingTime") or {})
                if ht.get("maxValue") != DEFAULT_PREORDER_DAYS or ht.get("unitCode") != "DAY":
                    errors.append("Schema Product: handlingTime bukan 90 hari (3 bulan).")
                if not (sd.get("shippingRate") or {}).get("currency"):
                    errors.append("Schema Product: shippingRate belum lengkap.")
                if not (offers.get("hasMerchantReturnPolicy") or {}).get("merchantReturnLink"):
                    errors.append("Schema Product: merchantReturnLink belum lengkap.")
            if not org or not (org.get("hasShippingService") or {}).get("@type"):
                errors.append("Schema @graph: node Organization/hasShippingService belum lengkap.")
            if "<img" in html_no_ld.lower() and (not img_obj or not img_obj.get("contentUrl")):
                errors.append("Schema @graph: node ImageObject (Google Images) belum lengkap.")
        except Exception as exc:
            errors.append(f"Schema JSON-LD tidak valid: {exc}")

    return errors