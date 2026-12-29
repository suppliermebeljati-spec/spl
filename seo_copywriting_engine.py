import hashlib
import html
import json
import re
from datetime import date
from typing import Any, Dict, List, Tuple
from urllib.parse import quote

from config import (
    BRAND_NAME,
    SITE_URL,
    PRICE_MULTIPLIER,
    STORE_ADDRESS,
    HARGA_JSON_PATH,
    KATA_KUNCI_JSON_PATH,
)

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

DEFAULT_HARGA_DATA: Dict[str, Any] = {
    "meta": {"default_multiplier": 1.0, "rounding_step_idr": 100000},
    "style_multipliers": {"klasik": 1.2, "ukir": 1.25, "slab": 1.25, "live edge": 1.25},
    "size_tier_multipliers": {"compact": 0.85, "standard": 1.0, "large": 1.35, "jumbo": 1.75},
    "categories": {
        "furniture": {"default_range_idr": [2000000, 12000000], "materials": {}},
    },
    "product_overrides": {},
}

DEFAULT_KEYWORDS_DATA: Dict[str, Any] = {
    "global_modifiers": {
        "transactional": ["jual", "harga", "pesan custom", "pengrajin", "supplier"],
        "quality_trust": ["kayu solid", "asli jepara", "custom ukuran", "langsung pengrajin"],
        "low_competition_angles": ["custom ukuran ruang", "langsung dari workshop jepara"],
    },
    "categories": {
        "furniture": {
            "popular": ["furniture jepara", "mebel kayu jati jepara", "custom furniture kayu solid"],
            "low_competition": ["produsen mebel jepara langsung dari pengrajin"],
            "lsi": ["mebel jepara", "kayu solid", "custom mebel"],
            "faq": [],
        }
    },
}


def load_harga_config() -> Dict[str, Any]:
    if HARGA_JSON_PATH.exists():
        try:
            return json.loads(HARGA_JSON_PATH.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[WARN] Gagal membaca {HARGA_JSON_PATH.name}, memakai fallback internal: {e}")
    return DEFAULT_HARGA_DATA


def load_kata_kunci_config() -> Dict[str, Any]:
    if KATA_KUNCI_JSON_PATH.exists():
        try:
            return json.loads(KATA_KUNCI_JSON_PATH.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[WARN] Gagal membaca {KATA_KUNCI_JSON_PATH.name}, memakai fallback internal: {e}")
    return DEFAULT_KEYWORDS_DATA


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")


PHONE = "+6285111395677"
POSTAL_CODE = "59417"
SHIPPING_FEE_IDR = 0
LEAD_TIME_DAYS = (60, 90)
RETURN_URL = f"{SITE_URL}/p/kebijakan-pengembalian-dan-pengembalian.html"
LOGO_URL = (
    "https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEirBwto65U_cu_wAd9bdWQmAl-iUmp0ZvZFj03IiWnrql_rYDTG-Vov1ApOMEc51kyFxZFj0rM13wGVlm_tBHm48rZF80viNGRwYjlyJPwIqaCpB5j-uUzCODIb5Fr9zd0Nj4np0l20H52G/s1600/sultan+furniture+logo.webp"
)
SAME_AS = [
    "https://en.indonetwork.co.id/company/sultanfurniture",
    "https://pintu.furnituresultan.com/",
    "https://suarslab.furnituresultan.com/",
]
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
    return 1000 + int(hashlib.md5(code.encode("utf-8")).hexdigest()[:8], 16) % 9000


def make_sku(code: str) -> str:
    value = int(hashlib.md5(code.encode("utf-8")).hexdigest(), 16)
    letters = ""
    for _ in range(6):
        value, r = divmod(value, 26)
        letters += chr(65 + r)
    return f"SKF-{letters}"


def product_name_from(ai_title: str, prefix: str, style: str, code: str) -> str:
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


def _detect_size_tier(dimensions: str) -> str:
    nums = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", dimensions or "")]
    if not nums:
        return "standard"
    # Konversi cm ke meter jika angka besar (>= 50)
    meters = [n / 100.0 if n >= 50 else n for n in nums if n > 0]
    max_dim = max(meters) if meters else 1.5
    if max_dim >= 3.5:
        return "jumbo"
    if max_dim >= 2.2:
        return "large"
    if max_dim <= 1.0:
        return "compact"
    return "standard"


def calculate_flexible_price(
    category: str,
    material: str,
    code: str,
    base_price_idr: int = 0,
    style: str = "",
    dimensions: str = "",
    harga_cfg: Dict[str, Any] = None,
) -> Dict[str, Any]:
    cfg = harga_cfg or load_harga_config()
    meta = cfg.get("meta") or {}
    cat_key = category.lower().strip()
    mat_family = normalize_material_family(material)

    # 1. Cek override manual per kode produk di harga.json -> product_overrides
    overrides = cfg.get("product_overrides") or {}
    if code in overrides and isinstance(overrides[code], dict) and overrides[code].get("price_idr"):
        manual_price = int(overrides[code]["price_idr"])
        return {
            "material_family": mat_family,
            "base_price_idr": manual_price,
            "multiplier": 1.0,
            "final_price_idr": manual_price,
            "price_source": "harga_json_override",
        }

    cat_node = (cfg.get("categories") or {}).get(cat_key) or (cfg.get("categories") or {}).get("furniture") or {}
    mat_node = (cat_node.get("materials") or {}).get(mat_family) or {}

    if "min_idr" in mat_node and "max_idr" in mat_node:
        low, high = int(mat_node["min_idr"]), int(mat_node["max_idr"])
    else:
        dr = cat_node.get("default_range_idr") or [2000000, 12000000]
        low, high = int(dr[0]), int(dr[1])

    # 2. Gabungkan sinyal harga AI (Ollama) + rentang riset pasar di harga.json
    if base_price_idr and base_price_idr > 0:
        # Jika hasil AI masih harga dasar kecil (< low), skalakan ke rentang pasar
        candidate = int(base_price_idr)
        if candidate < low:
            ratio = _stable_ratio(f"{code}-{cat_key}")
            candidate = int(low + (high - low) * (0.25 + 0.45 * ratio))
        clamped = max(low, min(high, candidate))
        jitter = 0.94 + (_stable_ratio(f"{code}-{cat_key}-jitter") * 0.12)
        base_calc = clamped * jitter
        source = "harga_json_plus_ai"
    else:
        ratio = _stable_ratio(f"{code}-{cat_key}-{mat_family}")
        base_calc = low + (high - low) * ratio
        source = "harga_json_market_range"

    # 3. Pengali gaya & ukuran dari harga.json
    style_low = (style or "").lower()
    style_mult = 1.0
    for token, mult in (cfg.get("style_multipliers") or {}).items():
        if token.lower() in style_low:
            style_mult = max(style_mult, float(mult))

    size_tier = _detect_size_tier(dimensions)
    size_mult = float((cfg.get("size_tier_multipliers") or {}).get(size_tier, 1.0))

    global_mult = float(PRICE_MULTIPLIER) if PRICE_MULTIPLIER else float(meta.get("default_multiplier", 1.0))
    if global_mult <= 0:
        global_mult = 1.0

    raw_final = base_calc * style_mult * size_mult * global_mult
    # Jaga agar tetap dalam batas wajar (maksimal 1.35x high jika tidak dikalikan multiplier ekstra)
    if global_mult <= 1.0:
        raw_final = max(low, min(int(high * 1.25), raw_final))

    step = int(meta.get("rounding_step_idr", 100000)) or 100000
    final_price = int(round(raw_final / float(step)) * step)

    return {
        "material_family": mat_family,
        "base_price_idr": int(round(base_calc / 50000.0) * 50000),
        "multiplier": round(style_mult * size_mult * global_mult, 2),
        "final_price_idr": final_price,
        "price_source": f"{source}_{size_tier}",
    }


def select_seo_keywords(
    category: str,
    product_name: str,
    material: str,
    style: str,
    code: str,
    kw_cfg: Dict[str, Any] = None,
) -> Dict[str, Any]:
    cfg = kw_cfg or load_kata_kunci_config()
    cat_key = category.lower().strip()
    cat_node = (cfg.get("categories") or {}).get(cat_key) or (cfg.get("categories") or {}).get("furniture") or {}
    mods = cfg.get("global_modifiers") or {}

    popular = list(cat_node.get("popular") or [])
    low_comp = list(cat_node.get("low_competition") or [])
    lsi = list(cat_node.get("lsi") or [])
    faqs = list(cat_node.get("faq") or [])

    # Pilih 1 keyword populer utama + 2 keyword low-competition yang stabil per produk
    p_idx = int(_stable_ratio(f"{code}-pop") * max(len(popular), 1)) % max(len(popular), 1)
    primary_kw = popular[p_idx] if popular else product_name.lower()

    selected_longtail: List[str] = []
    if low_comp:
        for offset in range(min(3, len(low_comp))):
            idx = (int(_stable_ratio(f"{code}-lc-{offset}") * len(low_comp)) + offset) % len(low_comp)
            if low_comp[idx] not in selected_longtail:
                selected_longtail.append(low_comp[idx])

    trans = mods.get("transactional") or ["jual", "harga"]
    trust = mods.get("quality_trust") or ["asli jepara", "custom ukuran"]
    t_word = trans[int(_stable_ratio(f"{code}-tr") * len(trans)) % len(trans)]
    q_word = trust[int(_stable_ratio(f"{code}-qt") * len(trust)) % len(trust)]

    # Judul standar SEO: ringkas (~45-60 karakter), natural dibaca manusia, tanpa full keyword stuffing
    mat_short = material.replace("Kayu ", "").split("(")[0].strip()
    title_candidates = [
        f"{product_name} {mat_short} Asli Jepara",
        f"{product_name} {mat_short} – Sultan Klasik",
        f"{product_name} {style.title()} Jepara",
        f"{product_name} – {BRAND_NAME}",
    ]
    seo_title = next((t for t in title_candidates if 35 <= len(t) <= 60), title_candidates[0])
    if len(seo_title) > 62:
        seo_title = f"{product_name} – Jepara"

    # Susun maksimal 4 label Blogger yang relevan & bersih
    labels: List[str] = []
    for candidate in [
        CATEGORY_PREFIX.get(cat_key, "Produk Furniture"),
        primary_kw.title(),
        material,
        f"{CATEGORY_PREFIX.get(cat_key, 'Furniture')} Jepara",
    ]:
        clean = " ".join(str(candidate).split()).strip()
        if clean and clean not in labels and len(clean) <= 45:
            labels.append(clean)

    all_keywords = list(dict.fromkeys([primary_kw, *selected_longtail, *popular[:3], *lsi[:4]]))

    return {
        "primary_keyword": primary_kw,
        "longtail_keywords": selected_longtail,
        "lsi_keywords": lsi,
        "all_keywords": all_keywords,
        "seo_title": seo_title,
        "labels": labels[:4],
        "transactional_prefix": t_word,
        "trust_phrase": q_word,
        "faqs": faqs[:3],
    }


def _text(value: Any, default: str) -> str:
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
            "deliveryTime": {
                "@type": "ShippingDeliveryTime",
                "handlingTime": days(*LEAD_TIME_DAYS),
                "transitTime": days(3, 7),
            },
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
        "keywords": ", ".join(item.get("seo_keywords") or []),
        "description": item["short_description"],
        "brand": {"@type": "Brand", "name": BRAND_NAME},
        "offers": offer,
    }
    if image_urls:
        product["image"] = image_urls

    crumbs = [
        (BRAND_NAME, f"{SITE_URL}/"),
        (item["label"], label_url(item["label"])),
        (item["product_name"], page_url),
    ]
    breadcrumb = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)
        ],
    }

    graph: List[Dict[str, Any]] = [store, product, breadcrumb]

    faqs = item.get("faqs") or []
    if faqs:
        graph.append(
            {
                "@type": "FAQPage",
                "@id": f"{page_url}#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                    }
                    for f in faqs
                    if f.get("q") and f.get("a")
                ],
            }
        )

    schema = {"@context": "https://schema.org", "@graph": graph}
    payload = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{payload}</script>'


def render_html(item: Dict[str, Any], image_urls: List[str] = (), page_url: str = "") -> str:
    esc = html.escape
    image_urls = list(image_urls)
    name, label = item["product_name"], item["label"]
    low = name.lower()
    page_url = page_url or label_url(label)
    primary_kw = item.get("primary_keyword") or label.lower()
    longtails = item.get("longtail_keywords") or []

    parts = []
    for i, url in enumerate(image_urls, 1):
        lazy = "" if i == 1 else 'loading="lazy" '
        alt_kw = longtails[i - 1] if i - 1 < len(longtails) else primary_kw
        parts.append(
            f'<div style="margin:0 0 14px;text-align:center;"><a href="{esc(url)}" target="_blank" rel="noopener">'
            f'<img src="{esc(url)}" alt="{esc(name)} - {esc(alt_kw)} - {BRAND_NAME} Jepara" '
            f"{lazy}"
            f'style="max-width:100%;height:auto;border-radius:8px;border:1px solid #e5e7eb;" /></a></div>'
        )

    pick = lambda options, salt: options[int(_stable_ratio(f"{item['code']}-{salt}") * 997) % len(options)]
    intro = item.get("ai_description") or pick(
        [
            f"{name} dikerjakan langsung oleh pengrajin Jepara menggunakan {item['material']} pilihan.",
            f"{name} hadir sebagai solusi {primary_kw} bergaya {item['style']} dari workshop {BRAND_NAME} di Jepara.",
        ],
        "intro",
    )
    longtail_sentence = (
        f" Cocok bagi Anda yang mencari {longtails[0]} maupun {longtails[1]} dengan standar pengerjaan halus."
        if len(longtails) >= 2
        else (f" Cocok untuk kebutuhan {longtails[0]}." if longtails else "")
    )
    custom = pick(
        [
            f"Ukuran, ketebalan, dan warna finishing {low} dapat disesuaikan dengan ruangan Anda sebelum produksi dimulai.",
            f"Kirim ukuran ruangan dan referensi warna yang diinginkan, lalu tim kami sesuaikan {low} secara presisi.",
        ],
        "custom",
    )
    greeting = f"Halo {BRAND_NAME}, saya tertarik dengan {name} ({item['sku']}) - {primary_kw}"
    wa = f"https://wa.me/{PHONE.lstrip('+')}?text={quote(greeting)}"

    parts += [
        f'<p class="pdp-lead"><strong>{esc(name)}</strong> — {esc(primary_kw)} berbahan {esc(item["material"])}, '
        f'finishing {esc(item["finishing"])}. Estimasi harga mulai {item["price_formatted"]}.</p>',
        f"<h2>{esc(name)}: {esc(primary_kw.title())}</h2>",
        f"<p>{esc(intro)}{esc(longtail_sentence)}</p>",
        f"<p>{esc(custom)}</p>",
        f"<h3>Spesifikasi Teknis {esc(name)}</h3>",
    ]
    rows = [
        ("Nama Produk", name),
        ("Kode / SKU", item["sku"]),
        ("Kategori", label),
        ("Material Utama", item["material"]),
        ("Finishing", item["finishing"]),
        ("Pilihan Warna", item["color"]),
        ("Perkiraan Ukuran", item["dimensions"]),
        ("Estimasi Harga", f"Mulai {item['price_formatted']} (Pre-Order {LEAD_TIME_DAYS[0]}-{LEAD_TIME_DAYS[1]} hari)"),
        (
            "Workshop",
            f"{STORE_ADDRESS['streetAddress']}, {STORE_ADDRESS['addressLocality']}, "
            f"{STORE_ADDRESS['addressRegion']} {POSTAL_CODE}",
        ),
    ]
    th = "text-align:left;padding:10px 14px;width:35%;background:#f8fafc;border-bottom:1px solid #e5e7eb;color:#14532d;"
    td = "text-align:left;padding:10px 14px;border-bottom:1px solid #e5e7eb;color:#1f2937;background:#fff;"
    parts.append(
        '<table style="width:100%;max-width:760px;border-collapse:collapse;margin:14px 0 22px;border:1px solid #e5e7eb;">'
        + "".join(f'<tr><th style="{th}">{k}</th><td style="{td}">{esc(str(v))}</td></tr>' for k, v in rows)
        + "</table>"
    )

    supplier_verbs = [
        "supplier",
        "menjual",
        "menjajakan",
        "memproduksi",
        "menyediakan",
        "membuat",
        "menghadirkan",
        "menyalurkan",
    ]
    verb = pick(supplier_verbs, "supplier-verb")
    if verb == "supplier":
        supplier_heading = f"Sultan Furniture Supplier {esc(name)}"
        supplier_paragraph = (
            f"Sultan Furniture merupakan supplier {esc(name)} ({esc(primary_kw)}) berbahan {esc(item['material'])} "
            f"yang dikerjakan langsung dari workshop di Jepara. "
            f"Keunggulan: {', '.join(esc(h) for h in item['highlights'])}."
        )
    else:
        supplier_heading = f"Sultan Furniture {verb.title()} {esc(name)}"
        supplier_paragraph = (
            f"Sultan Furniture {verb} {esc(name)} ({esc(primary_kw)}) berbahan {esc(item['material'])} "
            f"dengan standar pengerjaan halus dari Jepara. "
            f"Keunggulan: {', '.join(esc(h) for h in item['highlights'])}."
        )
    parts += [
        f"<h3>{supplier_heading}</h3>",
        f"<p>{supplier_paragraph}</p>",
    ]

    faqs = item.get("faqs") or []
    if faqs:
        parts.append(f"<h3>Pertanyaan Umum Seputar {esc(label)}</h3>")
        for f in faqs:
            if f.get("q") and f.get("a"):
                parts.append(f"<p><strong>{esc(f['q'])}</strong><br />{esc(f['a'])}</p>")

    if longtails:
        tags_html = " &bull; ".join(esc(k) for k in longtails)
        parts.append(f'<p style="font-size:13px;color:#4b5563;">Pencarian terkait: {tags_html}</p>')

    parts.append(
        f'<p><a href="{esc(wa)}" target="_blank" rel="noopener">Konsultasi &amp; Pesan {esc(name)} via WhatsApp</a> | '
        f'<a href="{esc(label_url(label))}">Lihat koleksi {esc(label)} lainnya</a></p>'
    )
    parts.append(build_json_ld(item, image_urls, page_url))
    return "\n".join(parts)


def build_seo_package(item: Dict[str, Any]) -> Dict[str, Any]:
    harga_cfg = load_harga_config()
    kw_cfg = load_kata_kunci_config()

    code = str(item["code"]).strip().upper()
    cat = str(item.get("category", "furniture")).strip().lower()
    specs = item.get("specs") or {}
    prefix = CATEGORY_PREFIX.get(cat, "Produk Furniture")

    family = normalize_material_family(_text(specs.get("material"), "Kayu Jati Solid"))
    style = _text(specs.get("style"), "Klasik Jepara")
    dimensions = _text(specs.get("dimensions_est"), "Custom sesuai kebutuhan ruang")

    price = calculate_flexible_price(
        category=cat,
        material=family,
        code=code,
        base_price_idr=item.get("base_price_idr", 0),
        style=style,
        dimensions=dimensions,
        harga_cfg=harga_cfg,
    )
    price_fmt = f"Rp {price['final_price_idr']:,.0f}".replace(",", ".")

    highlights = specs.get("highlights")
    if isinstance(highlights, str):
        highlights = [highlights]
    highlights = [_text(h, "") for h in highlights or [] if h][:4] or [
        "Dikerjakan pengrajin berpengalaman asli Jepara",
        "Konstruksi kayu solid kuat dan tahan lama",
        "Bisa custom ukuran, ketebalan, dan warna finishing",
    ]

    name = product_name_from(_text(item.get("title"), ""), prefix, style, code)
    material = MATERIAL_DISPLAY.get(family, family)
    kw_pack = select_seo_keywords(cat, name, material, style, code, kw_cfg=kw_cfg)

    package = {
        "code": code,
        "sku": make_sku(code),
        "category": cat,
        "label": prefix,
        "labels": kw_pack["labels"],
        "product_name": name,
        "title": kw_pack["seo_title"],
        "slug": slugify(f"{name}-{kw_pack['primary_keyword']}"),
        "primary_keyword": kw_pack["primary_keyword"],
        "longtail_keywords": kw_pack["longtail_keywords"],
        "seo_keywords": kw_pack["all_keywords"],
        "faqs": kw_pack["faqs"],
        "material": material,
        "style": style,
        "finishing": _text(specs.get("finishing"), "Natural / Custom"),
        "color": _text(specs.get("color"), "Sesuai pilihan"),
        "dimensions": dimensions,
        "highlights": highlights,
        "ai_description": _text(item.get("description"), "")[:320],
        "price_idr": price["final_price_idr"],
        "price_formatted": price_fmt,
        "price_source": price["price_source"],
        "short_description": (
            f"{name} ({kw_pack['primary_keyword']}) dari {material}, buatan Jepara. "
            f"Estimasi mulai {price_fmt}, bisa custom ukuran dan finishing."
        ),
        "images": item.get("images") or [item["image"]],
    }
    package["long_description_html"] = render_html(package)
    return package
