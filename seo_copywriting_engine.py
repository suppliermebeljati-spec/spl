#!/usr/bin/env python3
"""
seo_copywriting_engine.py (v4.0 — Rejuvenation Luxury PDP + Google Images SEO + Connected @graph Schema)
Mesin Copywriting SEO & HTML Editorial untuk Sultan Klasik Furniture Jepara (https://www.furnituresultan.com/).

Struktur Halaman Produk (terbuka, mengalir, tanpa tombol buka-tutup):
1. Deskripsi Pendek SEO (<p class="pdp-lead">, <=160 karakter, identik dengan meta_description).
2. Gambar Ukuran Original Besar (/s0/) dalam <figure><figcaption> sesuai dokumentasi Google Images SEO.
3. Keunggulan yang Anda Dapatkan (4-5 poin singkat ala Rejuvenation).
4. Kotak Tabel Spesifikasi Produk (krem-emas serasi furnituresultan.com, Pre-Order 3 bulan / 90 hari).
5. Uraian Fokus Produk (ringkas, padat, tanpa kata 'bengkel', memakai istilah produksi/pengrajin/pabrik/manufaktur/supplier/eksportir).
6. Panduan Perawatan (Care Instructions 3-4 poin praktis).
7. Produksi 3 Bulan, Pengiriman, Pengembalian & Padu Padan Internal Link (silo/cluster SEO terhubung).
8. Schema.org @graph JSON-LD saling terhubung (@id): Product + ImageObject (Google Images) + Organization (#org) +
   Offer (PreOrder) + OfferShippingDetails (90 hari) + ShippingService + MerchantReturnPolicy.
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
    ("Mengenai Kami", "https://www.furnituresultan.com/p/mengenai-kami.html"),
    ("Cara Pesan", "https://www.furnituresultan.com/p/cara-pesan.html"),
    ("Hubungi Kami", "https://www.furnituresultan.com/p/hubungi-kami.html"),
    ("Kebijakan Pengiriman", "https://www.furnituresultan.com/p/kebijakan-pengiriman.html"),
    ("Kebijakan Pengembalian dan Pengembalian Dana", "https://www.furnituresultan.com/p/kebijakan-pengembalian-dan-pengembalian.html"),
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

PHOTO_ANGLE_DESCRIPTIONS = [
    ("Tampak depan penuh", "Tampilan depan menampilkan proporsi utuh rangka, alur pahatan 3D, dan kilau lapisan finishing secara jelas."),
    ("Tampak detail ukiran dekat", "Sorotan dekat memperlihatkan kedalaman pahatan tangan serta kehalusan sambungan kayu solid."),
    ("Tampak sudut samping", "Sudut samping menegaskan ketebalan papan kayu kering serta keseimbangan bentuk bingkai."),
    ("Tampak tekstur serat dan finishing", "Permukaan hasil amplas bertahap tampak halus dan merata saat terkena cahaya ruangan."),
]

_TRAILING_STOPWORDS = {
    "seri", "dan", "serta", "dengan", "untuk", "pada", "di", "ke", "dari", "yang", "atau", "karya", "berbahan", "warna", "finishing",
}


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


def _fit_title_with_atomic_suffix(prefix: str, suffix: str = "", min_len: int = 55, max_len: int = 70) -> str:
    pref = enforce_zero_ai_footprint(prefix).rstrip(",;:- ")
    suf = enforce_zero_ai_footprint(suffix).strip()
    reserve = (len(suf) + 1) if suf else 0
    max_pref = max(25, max_len - reserve)

    if len(pref) > max_pref:
        pref = _trim_words_clean(pref, max_pref, add_period=False)

    cand = f"{pref} {suf}".strip() if suf else pref
    if len(cand) < min_len:
        for extra_tok in ("Jepara", "Klasik", "Pilihan"):
            if extra_tok.lower() not in cand.lower():
                trial = f"{pref} {extra_tok} {suf}".strip() if suf else f"{pref} {extra_tok}".strip()
                if len(trial) <= max_len:
                    pref = f"{pref} {extra_tok}".strip()
                    cand = trial
                if len(cand) >= min_len:
                    break
    return cand


def build_unique_seo_title(
    item: dict,
    used_titles: set[str] | None = None,
    sku: str = "",
    rng: random.Random | None = None,
    detail_hint: str | None = None,
) -> str:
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
    wood_short = _normalize_wood_short(material, finishing, color)
    fin_short = _short_finishing_label(finishing, color)
    sku_code = clean_ws(sku or item.get("sku") or "")
    sku_short = sku_code.split("-")[-1][:6].upper() if sku_code else ""

    local_rng = _stable_rng(f"{sku_code}|{raw_title}|{category}", rng)
    chosen_detail = detail_hint or _detect_specific_detail(item, category, local_rng)

    lead_map = {
        "Pintu": "Pintu Utama Klasik",
        "Meja Makan": "Meja Makan Klasik",
        "Papan Meja": "Papan Meja Makan",
        "Wall Panel": "Wall Panel Ukir",
        "Lemari": "Lemari Hias Klasik",
        "Nakas": "Nakas Klasik Ukir",
        "Gebyok": "Gebyok Ukir Jepara",
        "Sofa": "Sofa Tamu Klasik",
        "Kursi Tamu": "Kursi Tamu Ukir",
        "Meja Tamu": "Meja Tamu Klasik",
        "Tempat Tidur": "Tempat Tidur Klasik",
        "Bufet": "Bufet Klasik Ukir",
        "Rak": "Rak Pajangan Klasik",
    }
    primary_kw = lead_map.get(category, f"{category} Klasik" if "klasik" not in category.lower() else category)
    suf_sku = f"Seri {sku_short}" if sku_short else "Jepara"

    candidates = [
        _fit_title_with_atomic_suffix(f"{primary_kw} {chosen_detail} {wood_short} {fin_short}", suf_sku),
        _fit_title_with_atomic_suffix(f"{primary_kw} {wood_short} {chosen_detail} {fin_short}", "Jepara"),
        _fit_title_with_atomic_suffix(f"{primary_kw} {fin_short} {chosen_detail} {wood_short}", suf_sku),
    ]

    for trimmed in candidates:
        if trimmed.lower() not in used_norm:
            if used_titles is not None:
                used_titles.add(trimmed)
            return trimmed

    unique_tag = sku_short or hashlib.md5(f"{raw_title}{len(used_norm)}".encode()).hexdigest()[:5].upper()
    final_title = _fit_title_with_atomic_suffix(
        f"{primary_kw} {chosen_detail} {wood_short} {fin_short}",
        f"Seri {unique_tag}",
    )
    if used_titles is not None:
        used_titles.add(final_title)
    return final_title


def build_seo_opening_and_meta(
    seo_title: str,
    category: str,
    wood_short: str,
    fin_short: str,
    detail_hint: str,
    rng: random.Random,
) -> tuple[str, str]:
    short_name = re.sub(r"\s+Seri\s+[A-Z0-9]+$", "", seo_title, flags=re.I).strip()
    templates = [
        f"{short_name} dari {wood_short.lower()} kering berfinishing {fin_short.lower()} dengan {detail_hint.lower()} rapi untuk ruang eksklusif Anda.",
        f"{short_name} berbahan {wood_short.lower()} pilihan dengan {detail_hint.lower()} halus, diproduksi langsung pengrajin Jepara dan bisa custom.",
        f"{short_name} memadukan {wood_short.lower()} solid, {detail_hint.lower()}, dan lapisan {fin_short.lower()} tahan lama untuk hunian mewah Anda.",
        f"Temukan {short_name} berbahan {wood_short.lower()} oven dengan detail {detail_hint.lower()} serta finishing {fin_short.lower()} khas Jepara.",
    ]
    opening = _trim_words_clean(rng.choice(templates), max_len=158, add_period=True)
    meta_desc = _trim_words_clean(opening, max_len=158, add_period=True)
    return opening, meta_desc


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
) -> tuple[str, str, str]:
    angle_label, angle_sentence = PHOTO_ANGLE_DESCRIPTIONS[index % len(PHOTO_ANGLE_DESCRIPTIONS)]
    fc_short = _short_finishing_label(finishing, color)
    fc_phrase = f" finishing {fc_short}" if fc_short.lower() not in seo_title.lower() else ""
    wood_phrase = f" bahan {wood_short}" if wood_short.lower() not in seo_title.lower() else ""

    raw_alt = f"{angle_label} {seo_title}{wood_phrase}{fc_phrase}, {company} Jepara"
    alt_txt = _trim_words_clean(raw_alt, max_len=148, add_period=False)
    title_txt = _trim_words_clean(f"{seo_title} ({angle_label}, {wood_short})", max_len=110, add_period=False)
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
            f"Keunggulan yang Anda Dapatkan dari {short_clean}",
            f"Detail Istimewa pada {short_clean}",
            f"Nilai Lebih {short_clean} Langsung dari {prod_term} Jepara",
        ])),
        "specs": enforce_zero_ai_footprint(rng.choice([
            f"Spesifikasi Produk {short_clean}",
            f"Rincian Material dan Konstruksi {short_clean}",
            f"Data Teknis {short_clean}",
        ])),
        "story": enforce_zero_ai_footprint(rng.choice([
            f"Karakter Desain dan Kualitas {wood_short} pada {short_clean}",
            f"Mengenal Detail {detail_hint} dan Finishing {fin_short}",
            f"Standar Produksi {prod_term} Jepara untuk {short_clean}",
        ])),
        "care": enforce_zero_ai_footprint(rng.choice([
            f"Panduan Perawatan {category} {wood_short}",
            f"Cara Merawat Lapisan {fin_short} agar Tetap Awet",
            f"Tips Perawatan Harian {short_clean}",
        ])),
        "shipping": enforce_zero_ai_footprint(rng.choice([
            "Produksi Pre-Order 3 Bulan, Pengiriman, dan Kebijakan Resmi",
            "Jadwal Produksi 3 Bulan dan Pengiriman Seluruh Indonesia",
            "Informasi Pre-Order 3 Bulan, Custom, dan Layanan Resmi",
        ])),
        "related": enforce_zero_ai_footprint(rng.choice([
            f"Padu Padan Koleksi {category} dan Interior Senada",
            f"Inspirasi Produk Terkait untuk Melengkapi Ruangan Anda",
            f"Koleksi Pelengkap dari Pabrik dan Supplier Jepara",
        ])),
    }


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

    seo_title = build_unique_seo_title(item, used_titles=used_titles, sku=sku, rng=local_rng, detail_hint=detail_hint)
    short_clean = re.sub(r"\s+Seri\s+[A-Z0-9]+$", "", seo_title, flags=re.I).strip()

    opening_p, meta_desc = build_seo_opening_and_meta(
        seo_title=seo_title,
        category=category,
        wood_short=wood_short,
        fin_short=fin_short,
        detail_hint=detail_hint,
        rng=local_rng,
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
        max_links=3,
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

    # 1. DESKRIPSI PENDEK SEO (<p class="pdp-lead"> -> muncul di .lead kotak atas, tersembunyi di .post-body)
    parts.append(f'<p class="pdp-lead">{html_esc(opening_p)}</p>')

    # 2. GAMBAR UKURAN ORIGINAL BESAR (/s0/) sesuai Google Images SEO (<figure> + <img> + <figcaption>)
    if orig_images:
        for idx, img_u in enumerate(orig_images):
            alt_txt, title_txt, angle_desc = build_seo_image_attributes(
                seo_title=seo_title,
                wood_short=wood_short,
                finishing=finishing or fin_short,
                color=color,
                index=idx,
                company=company,
            )
            image_entries.append({"url": img_u, "alt": alt_txt, "title": title_txt})
            loading_attr = "eager" if idx == 0 else "lazy"
            caption_txt = enforce_zero_ai_footprint(
                f"{title_txt}. {angle_desc}"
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

    # 3. KEUNGGULAN YANG ANDA DAPATKAN (Gaya Rejuvenation: 4-5 poin ringkas & langsung ke inti)
    parts.append(f"<h2>{html_esc(headings['highlights'])}</h2>")
    highlights_lis = [
        f"<li>Diproduksi khusus <strong>Pre-Order</strong> selama 3 bulan (90 hari) langsung oleh {html_esc(t1)} {html_esc(company)} Jepara.</li>",
        f"<li>Memakai rangka <strong>{html_esc(material)}</strong> kering oven agar kokoh, stabil, dan awet puluhan tahun.</li>",
        f"<li>Detail <strong>{html_esc(detail_hint)}</strong> dipahat manual 3D mengikuti sketsa tangan presisi sebelum tahap finishing.</li>",
        f"<li>Lapisan akhir <strong>{html_esc(finishing or fin_short)}</strong> berpadu warna {html_esc(color or fin_short)} yang halus dan rata.</li>",
        "<li>Bisa custom ukuran ruangan, pilihan Kayu Jati atau Kayu Mahoni, serta menerima laporan foto dan video progres produksi.</li>",
    ]
    parts.append("<ul>" + "".join(highlights_lis) + "</ul>")

    # 4. KOTAK TABEL SPESIFIKASI PRODUK (serasi tampilan krem-emas furnituresultan.com)
    parts.append(f"<h2>{html_esc(headings['specs'])}</h2>")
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

    parts.append(
        '<table class="pdp-spec" style="width:100%;border-collapse:collapse;margin:14px 0 22px;font-size:15px;line-height:1.6">'
        "<tbody>" + "".join(spec_rows) + "</tbody></table>"
    )

    # 5. URAIAN FOKUS PRODUK (ringkas, padat, fokus membahas produk itu saja)
    parts.append(f"<h3>{html_esc(headings['story'])}</h3>")
    extra_bit = f" Ciri menonjol pada model ini terlihat dari {extra.rstrip('.')}." if extra else ""
    story_p1 = enforce_zero_ai_footprint(
        f"{short_clean} menghadirkan proporsi {style} yang matang untuk rumah mewah, villa, maupun proyek hotel. "
        f"Pahatan {detail_hint.lower()} pada permukaan {fin_short.lower()} tampak tajam dan seimbang dari dekat maupun jauh.{extra_bit}"
    )
    story_p2 = enforce_zero_ai_footprint(
        f"Sebagai {t2} dan {t3} Jepara, {company} menyeleksi papan {wood_short} kering oven sebelum memasuki tahap ukir manual dan amplas bertahap. "
        f"Hasilnya adalah konstruksi {category.lower()} yang rapi, solid, dan siap menjadi investasi interior jangka panjang."
    )
    parts.append(f"<p>{html_esc(story_p1)}</p>")
    parts.append(f"<p>{html_esc(story_p2)}</p>")

    # 6. PANDUAN PERAWATAN (Care Instructions ala Rejuvenation)
    parts.append(f"<h4>{html_esc(headings['care'])}</h4>")
    care_lis = [
        "<li>Bersihkan debu secara rutin memakai kain mikrofiber lembut kering agar kilau lapisan tetap terjaga.</li>",
        f"<li>Hindari paparan sinar matahari langsung dan kelembapan berlebih untuk menjaga stabilitas {html_esc(wood_short.lower())}.</li>",
        f"<li>Jangan gunakan cairan pembersih berbahan kimia keras pada permukaan {html_esc(fin_short.lower())}; cukup lap lembut sedikit lembap lalu keringkan.</li>",
    ]
    parts.append("<ul>" + "".join(care_lis) + "</ul>")

    # 7. PRODUKSI 3 BULAN, PENGIRIMAN, PENGEMBALIAN & INTERNAL LINKING TERPUSAT
    parts.append(f"<h5>{html_esc(headings['shipping'])}</h5>")
    parts.append(
        f'<p>Pesanan diproduksi secara <strong>Pre-Order selama 3 bulan (90 hari kerja)</strong> di pusat produksi kami di Jepara, '
        f'kemudian dikirim memakai ekspedisi mebel terpercaya (estimasi transit 3 sampai 7 hari ke seluruh Indonesia) dengan pengemasan busa tebal berlapis. '
        f'Pelajari rincian lengkapnya di halaman <a href="https://www.furnituresultan.com/p/cara-pesan.html">Cara Pesan</a>, '
        f'<a href="https://www.furnituresultan.com/p/kebijakan-pengiriman.html">Kebijakan Pengiriman</a>, '
        f'<a href="https://www.furnituresultan.com/p/kebijakan-pengembalian-dan-pengembalian.html">Kebijakan Pengembalian dan Pengembalian Dana</a>, '
        f'<a href="https://www.furnituresultan.com/p/mengenai-kami.html">Mengenai Kami</a>, '
        f'<a href="https://www.furnituresultan.com/p/hubungi-kami.html">Hubungi Kami</a>, '
        f'<a href="https://www.furnituresultan.com/p/kebijakan-privasi.html">Kebijakan Privasi</a>, dan '
        f'<a href="https://www.furnituresultan.com/p/syarat-dan-ketentuan.html">Syarat dan Ketentuan</a>.</p>'
    )

    parts.append(f"<h6>{html_esc(headings['related'])}</h6>")
    cat_link_html = f'<a href="{html_esc(category_url)}">koleksi {html_esc(category)} Jepara</a>'
    rel_anchors = [f'<a href="{html_esc(r["url"])}">{html_esc(r["title"])}</a>' for r in related_links]
    if len(rel_anchors) >= 2:
        joined_rel = ", ".join(rel_anchors[:-1]) + f", maupun {rel_anchors[-1]}"
        parts.append(
            f"<p>Agar tata ruang terasa menyatu dalam satu gaya, Anda dapat memadukan {html_esc(short_clean)} dengan {joined_rel}. "
            f"Jelajahi pula ragam model lainnya di halaman {cat_link_html} untuk menemukan ukuran dan motif yang paling sesuai dengan denah ruangan Anda.</p>"
        )
    elif len(rel_anchors) == 1:
        parts.append(
            f"<p>Untuk melengkapi kesatuan tema ruangan, padukan desain ini bersama {rel_anchors[0]} atau telusuri pilihan lain pada {cat_link_html}.</p>"
        )
    else:
        parts.append(
            f"<p>Telusuri variasi motif ukiran, pilihan kayu, dan warna finishing lainnya pada halaman {cat_link_html} untuk melengkapi ruangan Anda.</p>"
        )

    # 8. SCHEMA.ORG @GRAPH JSON-LD SALING TERHUBUNG (6 Dokumentasi Google)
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
        "meta_description": meta_desc,
        "html_content": html_content,
        "total_words": _count_plain_words(re.sub(r"<script[^>]*>.*?</script>", "", html_content, flags=re.S | re.I)),
        "product_schema": product_schema,
        "internal_links": related_links,
        "category_url": category_url,
        "warnings": warnings,
    }


def validate_seo_output(payload: dict) -> list[str]:
    """Audit otomatis menyeluruh: Rejuvenation flow, Google Images SEO, zero 'bengkel', tanpa <details>, dan @graph Schema valid."""
    errors: list[str] = []
    title = str(payload.get("seo_title") or "")
    meta = str(payload.get("meta_description") or "")
    html = str(payload.get("html_content") or "")
    html_no_ld = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.S | re.I)

    if "wa.me/" in html_no_ld.lower() or "konsultasi via whatsapp" in html_no_ld.lower():
        errors.append("Ditemukan tombol/tautan WhatsApp inline lama.")
    if "<details" in html_no_ld.lower() or "<summary" in html_no_ld.lower():
        errors.append("Ditemukan tombol buka-tutup (<details>/<summary>).")
    if "bengkel" in html.lower() or "bengkel" in title.lower() or "bengkel" in meta.lower():
        errors.append('Ditemukan kata terlarang "bengkel".')
    if not (50 <= len(title) <= 72):
        errors.append(f"Panjang seo_title {len(title)} karakter (target 55-70).")
    if len(meta) > 160 or len(meta) < 60:
        errors.append(f"Panjang meta_description {len(meta)} karakter (target <=160).")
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
