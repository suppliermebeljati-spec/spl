import hashlib
import html
import json
import re
from datetime import date
from typing import Any, Dict, List, Tuple
from urllib.parse import quote

from config import BRAND_NAME, SITE_URL, PRICE_MULTIPLIER, STORE_ADDRESS

CATEGORY_PREFIX = {
    "papan meja": "Papan Meja",
    "meja makan": "Meja Makan",
    "kursi makan": "Kursi Makan",
    "pintu": "Pintu",
    "wall panel": "Wall Panel",
    "bufet": "Bufet",
    "lemari": "Lemari",
    "meja kopi": "Meja Kopi",
    "tempat tidur": "Tempat Tidur",
    "furniture": "Produk Furniture",
}

MATERIAL_ALIASES = {
    "jati": "Kayu Jati Solid",
    "teak": "Kayu Jati Solid",
    "mahoni": "Kayu Mahoni Oven",
    "mahogany": "Kayu Mahoni Oven",
    "trembesi": "Kayu Trembesi / Suar (Meh)",
    "suar": "Kayu Trembesi / Suar (Meh)",
    "meh": "Kayu Trembesi / Suar (Meh)",
    "raintree": "Kayu Trembesi / Suar (Meh)",
    "rain tree": "Kayu Trembesi / Suar (Meh)",
}

CATEGORY_MATERIAL_BASE_RANGE: Dict[Tuple[str, str], Tuple[int, int]] = {
    ("papan meja", "Kayu Trembesi / Suar (Meh)"): (3800000, 7400000),
    ("papan meja", "Kayu Jati Solid"): (3500000, 6200000),
    ("pintu", "Kayu Jati Solid"): (2800000, 4800000),
    ("pintu", "Kayu Mahoni Oven"): (2200000, 3800000),
    ("meja makan", "Kayu Jati Solid"): (3200000, 5600000),
    ("meja makan", "Kayu Mahoni Oven"): (2800000, 4600000),
    ("meja makan", "Kayu Trembesi / Suar (Meh)"): (3800000, 7200000),
    ("kursi makan", "Kayu Jati Solid"): (950000, 1650000),
    ("kursi makan", "Kayu Mahoni Oven"): (850000, 1450000),
    ("wall panel", "Kayu Jati Solid"): (1600000, 2900000),
    ("wall panel", "Kayu Mahoni Oven"): (1400000, 2500000),
    ("bufet", "Kayu Jati Solid"): (2400000, 4200000),
    ("bufet", "Kayu Mahoni Oven"): (2100000, 3600000),
    ("lemari", "Kayu Jati Solid"): (3600000, 6200000),
    ("lemari", "Kayu Mahoni Oven"): (3100000, 5200000),
    ("meja kopi", "Kayu Jati Solid"): (1400000, 2400000),
    ("meja kopi", "Kayu Trembesi / Suar (Meh)"): (1800000, 3400000),
    ("tempat tidur", "Kayu Jati Solid"): (3800000, 6500000),
    ("tempat tidur", "Kayu Mahoni Oven"): (3200000, 5500000),
}

CATEGORY_FALLBACK_RANGE: Dict[str, Tuple[int, int]] = {
    "papan meja": (3600000, 7000000),
    "meja makan": (3200000, 6200000),
    "kursi makan": (900000, 1600000),
    "pintu": (2400000, 4500000),
    "wall panel": (1500000, 2800000),
    "bufet": (2200000, 3900000),
    "lemari": (3300000, 5800000),
    "meja kopi": (1500000, 3000000),
    "tempat tidur": (3400000, 6000000),
    "furniture": (1800000, 3600000),
}


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")


# ---- Data usaha (periksa: ikut tampil di halaman dan schema) ----
PHONE = "+6285111395677"
POSTAL_CODE = "59417"
SHIPPING_FEE_IDR = 0  # 0 = gratis ongkir. Isi None jika ongkir tidak gratis / belum pasti.
LEAD_TIME_DAYS = (60, 90)
RETURN_URL = f"{SITE_URL}/p/kebijakan-pengembalian-dan-pengembalian.html"
LOGO_URL = ("https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEirBwto65U_cu_wAd9bdWQmAl-iUmp0ZvZFj03IiWnrql_rYDTG-Vov1ApOMEc51kyFxZFj0rM13wGVlm_tBHm48rZF80viNGRwYjlyJPwIqaCpB5j-uUzCODIb5Fr9zd0Nj4np0l20H52G/s1600/sultan+furniture+logo.webp")
SAME_AS = [
    "https://en.indonetwork.co.id/company/sultanfurniture",
    "https://pintu.furnituresultan.com/",
    "https://suarslab.furnituresultan.com/",
]
# Nama bahan yang ditampilkan: tanpa klaim asal/umur kayu yang tidak bisa dibuktikan dari foto.
MATERIAL_DISPLAY = {
    "Kayu Trembesi / Suar (Meh)": "Kayu Trembesi (Suar)",
    "Kayu Jati Solid": "Kayu Jati Solid",
    "Kayu Mahoni Oven": "Kayu Mahoni Solid",
}
BANNED_WORDS = {"furniture", "supplier", "sultan", "klasik furniture", "jpg", "webp", "image", "foto", "gambar"}


def normalize_material_family(raw: str) -> str:
    key = (raw or "").strip().lower()
    for token, label in MATERIAL_ALIASES.items():
        if token in key:
            return label
    return "Kayu Jati Solid"


def _number(code: str) -> int:
    """Nomor model 4 digit yang stabil, pembeda nama antar produk."""
    return 1000 + int(hashlib.md5(code.encode("utf-8")).hexdigest()[:8], 16) % 9000


def make_sku(code: str) -> str:
    value = int(hashlib.md5(code.encode("utf-8")).hexdigest(), 16)
    letters = ""
    for _ in range(6):
        value, r = divmod(value, 26)
        letters += chr(65 + r)
    return f"SKF-{letters}"


def product_name_from(ai_title: str, prefix: str, style: str, code: str) -> str:
    """Pakai judul Ollama jika masuk akal; jika tidak, susun dari kategori + gaya."""
    words = [w for w in re.findall(r"[A-Za-z]+", ai_title) if w.lower() not in BANNED_WORDS]
    base = " ".join(words)
    if base.lower().startswith(prefix.lower()):
        base = base[len(prefix):].strip()
    if not base or len(base.split()) > 4:
        base = " ".join(re.findall(r"[A-Za-z]+", style)[:2]) or "Jepara"
    return f"{prefix} {base.title()} {_number(code)}"


def label_url(label: str) -> str:
    return f"{SITE_URL}/search/label/{quote(label)}"


def _stable_ratio(seed_text: str) -> float:
    digest = hashlib.md5(seed_text.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def calculate_varied_price_x8(
    category: str,
    material: str,
    code: str,
    base_price_idr: int = 0,
    style: str = "",
) -> Dict[str, Any]:
    cat_key = category.lower().strip()
    mat_family = normalize_material_family(material)

    low, high = CATEGORY_MATERIAL_BASE_RANGE.get(
        (cat_key, mat_family),
        CATEGORY_FALLBACK_RANGE.get(cat_key, (1800000, 3600000)),
    )

    if base_price_idr and base_price_idr > 0:
        clamped = max(int(low * 0.8), min(int(high * 1.25), int(base_price_idr)))
        jitter = 0.93 + (_stable_ratio(f"{code}-{cat_key}") * 0.14)
        base_calc = clamped * jitter
        source = "ollama_clamped_varied"
    else:
        ratio = _stable_ratio(f"{code}-{cat_key}-{mat_family}")
        base_calc = low + (high - low) * ratio
        source = "matrix_varied"

    style_low = (style or "").lower()
    if any(k in style_low for k in ("eropa", "klasik", "ukir", "luxury", "royal", "slab", "live edge")):
        base_calc *= 1.08

    base_rounded = int(round(base_calc / 50000.0) * 50000)
    final_price = int(round((base_rounded * PRICE_MULTIPLIER) / 100000.0) * 100000)

    return {
        "material_family": mat_family,
        "base_price_idr": base_rounded,
        "multiplier": PRICE_MULTIPLIER,
        "final_price_idr": final_price,
        "price_source": source,
    }


def _text(value: Any, default: str) -> str:
    """Rapikan output AI: bisa berupa None, list, atau angka."""
    if isinstance(value, (list, tuple)):
        value = ", ".join(str(v) for v in value if v)
    return " ".join(str(value or "").split()) or default


def build_json_ld(item: Dict[str, Any], image_urls: List[str], page_url: str) -> str:
    org_id = f"{SITE_URL}/#org"
    returns = {
        "@type": "MerchantReturnPolicy",
        "applicableCountry": "ID",
        "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
        "merchantReturnDays": 7,
        "returnMethod": "https://schema.org/ReturnByMail",
        "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility",
        "merchantReturnLink": RETURN_URL,
    }
    store = {
        "@type": "FurnitureStore",
        "@id": org_id,
        "name": BRAND_NAME,
        "url": f"{SITE_URL}/",
        "logo": LOGO_URL,
        "image": image_urls[:1] or [LOGO_URL],
        "telephone": PHONE,
        "priceRange": "Rp 1.500.000 - Rp 150.000.000",
        "address": {"@type": "PostalAddress", **STORE_ADDRESS, "postalCode": POSTAL_CODE},
        "sameAs": SAME_AS,
    }
    offer = {
        "@type": "Offer",
        "url": page_url,
        "priceCurrency": "IDR",
        "price": item["price_idr"],
        "priceValidUntil": f"{date.today().year + 1}-12-31",
        "itemCondition": "https://schema.org/NewCondition",
        "availability": "https://schema.org/PreOrder",
        "seller": {"@id": org_id},
        "hasMerchantReturnPolicy": returns,
    }
    if SHIPPING_FEE_IDR is not None:
        days = lambda lo, hi: {"@type": "QuantitativeValue", "minValue": lo, "maxValue": hi, "unitCode": "DAY"}
        offer["shippingDetails"] = {
            "@type": "OfferShippingDetails",
            "shippingRate": {"@type": "MonetaryAmount", "value": SHIPPING_FEE_IDR, "currency": "IDR"},
            "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "ID"},
            "deliveryTime": {"@type": "ShippingDeliveryTime",
                             "handlingTime": days(*LEAD_TIME_DAYS), "transitTime": days(3, 7)},
        }
    product = {
        "@type": "Product",
        "@id": f"{page_url}#product",
        "name": item["product_name"],
        "sku": item["sku"],
        "mpn": item["sku"],
        "category": item["label"],
        "material": item["material"],
        "color": item["color"],
        "description": item["short_description"],
        "brand": {"@type": "Brand", "name": BRAND_NAME},
        "offers": offer,
    }
    if image_urls:
        product["image"] = image_urls
    crumbs = [(BRAND_NAME, f"{SITE_URL}/"), (item["label"], label_url(item["label"])), (item["product_name"], page_url)]
    breadcrumb = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)
        ],
    }
    schema = {"@context": "https://schema.org", "@graph": [store, product, breadcrumb]}
    payload = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")  # cegah </script> lolos
    return f'<script type="application/ld+json">{payload}</script>'


def render_html(item: Dict[str, Any], image_urls: List[str] = (), page_url: str = "") -> str:
    """Susun isi postingan. Dipanggil uploader setelah URL gambar Blogger diketahui."""
    esc = html.escape
    image_urls = list(image_urls)
    name, label = item["product_name"], item["label"]
    low = name.lower()
    page_url = page_url or label_url(label)

    parts = []
    for i, url in enumerate(image_urls, 1):
        lazy = "" if i == 1 else 'loading="lazy" '
        parts.append(
            f'<div style="margin:0 0 14px;text-align:center;"><a href="{esc(url)}" target="_blank" rel="noopener">'
            f'<img src="{esc(url)}" alt="{esc(name)} - Foto {i} - {BRAND_NAME} Jepara" '
            f'{lazy}'
            f'style="max-width:100%;height:auto;border-radius:8px;border:1px solid #e5e7eb;" /></a></div>'
        )

    pick = lambda options, salt: options[int(_stable_ratio(f"{item['code']}-{salt}") * 997) % len(options)]
    intro = item.get("ai_description") or pick([
        f"{name} dikerjakan pengrajin Jepara dengan bahan {item['material']}.",
        f"{name} adalah pilihan {label.lower()} bergaya {item['style']} dari workshop kami di Jepara.",
    ], "intro")
    custom = pick([
        f"Ukuran dan warna {low} bisa disesuaikan dengan ruangan Anda sebelum produksi dimulai.",
        f"Kirim ukuran ruangan dan contoh warna, lalu kami sesuaikan {low} dengan kebutuhan Anda.",
    ], "custom")
    greeting = f"Halo, saya tertarik dengan {name} ({item['sku']})"
    wa = f"https://wa.me/{PHONE.lstrip('+')}?text={quote(greeting)}"

    parts += [
        f'<p class="pdp-lead"><strong>{esc(name)}</strong>: {esc(item["material"])}, finishing {esc(item["finishing"])}. '
        f'Estimasi mulai {item["price_formatted"]}.</p>',
        f"<h2>Tentang {esc(name)}</h2>",
        f"<p>{esc(intro)}</p>",
        f"<p>{esc(custom)}</p>",
        "<h3>Keunggulan</h3>",
        "<ul>" + "".join(f"<li>{esc(h)}</li>" for h in item["highlights"]) + "</ul>",
        f"<h3>Spesifikasi {esc(name)}</h3>",
    ]
    rows = [
        ("Nama Produk", name), ("Kode / SKU", item["sku"]), ("Kategori", label),
        ("Material", item["material"]), ("Finishing", item["finishing"]), ("Warna", item["color"]),
        ("Perkiraan Ukuran", item["dimensions"]),
        ("Estimasi Harga", f"Mulai {item['price_formatted']} (Pre-Order {LEAD_TIME_DAYS[0]}-{LEAD_TIME_DAYS[1]} hari)"),
        ("Workshop", f"{STORE_ADDRESS['streetAddress']}, {STORE_ADDRESS['addressLocality']}, "
                     f"{STORE_ADDRESS['addressRegion']} {POSTAL_CODE}"),
    ]
    th = "text-align:left;padding:10px 14px;width:35%;background:#f8fafc;border-bottom:1px solid #e5e7eb;color:#14532d;"
    td = "text-align:left;padding:10px 14px;border-bottom:1px solid #e5e7eb;color:#1f2937;background:#fff;"
    parts.append(
        '<table style="width:100%;max-width:760px;border-collapse:collapse;margin:14px 0 22px;border:1px solid #e5e7eb;">'
        + "".join(f'<tr><th style="{th}">{k}</th><td style="{td}">{esc(str(v))}</td></tr>' for k, v in rows)
        + "</table>"
    )
    parts.append(
        f'<p><a href="{esc(wa)}" target="_blank" rel="noopener">Tanya {esc(name)} via WhatsApp</a> | '
        f'<a href="{esc(label_url(label))}">Lihat koleksi {esc(label)} lainnya</a></p>'
    )
    parts.append(build_json_ld(item, image_urls, page_url))
    return "\n".join(parts)


def build_seo_package(item: Dict[str, Any]) -> Dict[str, Any]:
    code = str(item["code"]).strip().upper()
    cat = str(item.get("category", "furniture")).strip().lower()
    specs = item.get("specs") or {}
    prefix = CATEGORY_PREFIX.get(cat, "Produk Furniture")

    family = normalize_material_family(_text(specs.get("material"), "Kayu Jati Solid"))
    style = _text(specs.get("style"), "Klasik Jepara")
    price = calculate_varied_price_x8(cat, family, code, item.get("base_price_idr", 0), style)
    price_fmt = f"Rp {price['final_price_idr']:,.0f}".replace(",", ".")

    highlights = specs.get("highlights")
    if isinstance(highlights, str):
        highlights = [highlights]
    highlights = [_text(h, "") for h in highlights or [] if h][:4] or [
        "Dikerjakan pengrajin Jepara",
        "Bisa custom ukuran dan warna finishing",
    ]

    name = product_name_from(_text(item.get("title"), ""), prefix, style, code)
    material = MATERIAL_DISPLAY.get(family, family)
    package = {
        "code": code,
        "sku": make_sku(code),
        "category": cat,
        "label": prefix,
        "product_name": name,
        "title": name,
        "slug": slugify(name),
        "material": material,
        "style": style,
        "finishing": _text(specs.get("finishing"), "Natural / Custom"),
        "color": _text(specs.get("color"), "Sesuai pilihan"),
        "dimensions": _text(specs.get("dimensions_est"), "Custom sesuai kebutuhan ruang"),
        "highlights": highlights,
        "ai_description": _text(item.get("description"), "")[:300],
        "price_idr": price["final_price_idr"],
        "price_formatted": price_fmt,
        "price_source": price["price_source"],
        "short_description": f"{name} dari {material}, buatan Jepara. Estimasi mulai {price_fmt}, bisa custom ukuran.",
        "images": item.get("images") or [item["image"]],
    }
    package["long_description_html"] = render_html(package)  # pratinjau tanpa gambar
    return package
