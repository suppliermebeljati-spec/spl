import html
import os
import random
import re
from datetime import date, timedelta


def validate_no_base64_image(img_url: str) -> str:
    """
    Memastikan URL gambar adalah URL HTTP/HTTPS valid, BUKAN data:image/base64.
    Akan melempar ValueError jika terdeteksi base64 atau kosong.
    """
    if not img_url or not isinstance(img_url, str):
        raise ValueError("URL gambar kosong! Upload dibatalkan agar tidak mengirim gambar rusak.")
    clean = img_url.strip()
    lower = clean.lower()
    if lower.startswith("data:") or "base64," in lower:
        raise ValueError("TERDETEKSI GAMBAR BASE64! Pengiriman base64 diblokir. Gunakan URL HTTPS Blogger.")
    if not (lower.startswith("https://") or lower.startswith("http://")):
        raise ValueError(f"URL gambar tidak valid (harus http/https): {clean[:80]}")
    return clean


def slug_to_title(filename_or_path: str) -> tuple[str, str]:
    """
    Mengubah nama file gambar menjadi (slug, Title Case).
    Contoh: 'kursi-tamu-sofa-ukir-eropa-gold-champagne-12.webp'
    -> ('kursi-tamu-sofa-ukir-eropa-gold-champagne-12',
        'Kursi Tamu Sofa Ukir Eropa Gold Champagne 12')
    """
    base = os.path.splitext(os.path.basename(filename_or_path))[0]
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", base).strip("-").lower()
    title = " ".join(w.capitalize() for w in slug.split("-") if w)
    return slug, title


def make_sku(slug: str) -> str:
    parts = [p for p in slug.split("-") if p]
    initials = "".join(p[0].upper() for p in parts[:3] if not p.isdigit())
    num = parts[-1] if parts and parts[-1].isdigit() else "01"
    return f"SKF-{initials}-{num}"


def detect_furniture_attributes(title: str) -> dict:
    """
    Otomatis mendeteksi kategori produk, gaya desain, material, finishing,
    dan warna langsung dari nama file / judul gambar.
    Mendukung berbagai jenis produk furniture & desain.
    """
    t = title.lower()

    # 1. Deteksi Kategori Produk
    category_map = [
        (["wall panel", "wallpanel", "panel dinding", "backdrop"], "Wall Panel", "dinding interior, ruang tamu, kamar utama, dan lobi"),
        (["pintu", "door", "kusen", "gebyok"], "Pintu", "pintu utama rumah, villa, mansion, dan hunian eksklusif"),
        (["kursi tamu", "sofa tamu", "set tamu", "sofa"], "Kursi Tamu & Sofa", "ruang tamu, lobi hotel, dan ruang keluarga"),
        (["kursi makan", "meja makan", "set makan", "dining"], "Set Meja Makan", "ruang makan rumah, villa, restoran, dan hotel"),
        (["tempat tidur", "dipan", "ranjang", "bed", "kamar set", "set kamar"], "Tempat Tidur", "kamar tidur utama, villa, dan suite hotel"),
        (["lemari", "almari", "wardrobe"], "Lemari", "kamar tidur, ruang ganti, dan area penyimpanan"),
        (["buffet", "bufet", "credenza", "meja tv"], "Buffet & Meja TV", "ruang keluarga, ruang tamu, dan area hiburan"),
        (["meja konsol", "console", "meja rias", "vanity", "nakas", "nightstand"], "Meja Konsol & Rias", "foyer, lorong, kamar tidur, dan ruang tamu"),
        (["meja kerja", "desk", "meja kantor"], "Meja Kerja", "ruang kerja, kantor pribadi, dan perpustakaan"),
        (["kursi teras", "bench", "bangku", "daybed", "kursi santai", "armchair"], "Kursi Santai", "teras, balkon, sudut ruang tamu, dan kamar"),
        (["rak", "bookshelf", "display", "cabinet", "kabinet", "etalase"], "Kabinet & Rak Display", "ruang tamu, ruang kerja, dan ruang makan"),
        (["gazebo", "bale"], "Gazebo", "taman, halaman belakang, dan area villa"),
        (["kaligrafi", "cermin", "mirror", "frame", "pigura"], "Dekorasi Interior", "ruang tamu, foyer, dan kamar tidur"),
        (["suar", "trembesi", "slab"], "Meja Kayu Solid", "ruang makan, ruang rapat, dan kafe"),
    ]
    category = "Furniture Jepara"
    usage_area = "ruang tamu, kamar tidur, villa, dan hunian eksklusif"
    for keywords, cat_name, usage in category_map:
        if any(k in t for k in keywords):
            category = cat_name
            usage_area = usage
            break

    # 2. Deteksi Gaya Desain
    style_map = [
        (["rococo", "rokoko"], "Klasik Rococo"),
        (["baroque", "barok"], "Klasik Baroque"),
        (["french", "prancis", "perancis"], "Klasik Prancis"),
        (["italian", "italia", "italy"], "Klasik Italia"),
        (["victorian"], "Klasik Victorian"),
        (["eropa", "european"], "Klasik Eropa"),
        (["neoklasik", "neoclassical", "neo classic"], "Neoklasik"),
        (["american classic", "amerika"], "American Classic"),
        (["art deco"], "Art Deco"),
        (["industrial"], "Industrial"),
        (["scandinavian", "skandinavia", "nordic"], "Scandinavian"),
        (["japandi"], "Japandi"),
        (["minimalis", "minimalist"], "Minimalis Modern"),
        (["modern"], "Modern Elegan"),
        (["retro", "vintage", "antique", "antik"], "Vintage Antik"),
        (["jepara", "ukir"], "Klasik Ukir Jepara"),
        (["klasik", "classic", "luxury", "mewah"], "Klasik Mewah"),
    ]
    style = "Klasik Modern"
    for keywords, style_name in style_map:
        if any(k in t for k in keywords):
            style = style_name
            break

    # 3. Deteksi Material
    material_map = [
        (["jati", "teak"], "Kayu Jati"),
        (["mahoni", "mahogany"], "Kayu Mahoni"),
        (["suar", "trembesi"], "Kayu Suar (Trembesi)"),
        (["sungkai"], "Kayu Sungkai"),
        (["mindy", "mindi"], "Kayu Mindi"),
        (["marmer", "marble"], "Kayu & Marmer"),
        (["rotan", "rattan"], "Kayu & Rotan"),
        (["stainless", "besi", "iron", "brass", "kuningan"], "Kayu & Metal"),
    ]
    material = "Kayu Jati"
    for keywords, mat_name in material_map:
        if any(k in t for k in keywords):
            material = mat_name
            break

    # 4. Deteksi Finishing
    finishing_map = [
        (["limewash", "lime wash"], "Limewash"),
        (["duco", "doko"], "Cat Duco"),
        (["gold leaf", "emas"], "Gold Leaf / Emas"),
        (["silver leaf", "perak"], "Silver Leaf"),
        (["natural", "melamic", "melamin"], "Natural Melamine"),
        (["salak"], "Salak Brown"),
        (["walnut"], "Walnut Doff/Gloss"),
        (["rustic", "washed", "distressed"], "Rustic Washed"),
        (["gloss", "glossy"], "High Gloss"),
        (["doff", "matte"], "Matte / Doff"),
    ]
    finishing = "Halus Premium"
    for keywords, fin_name in finishing_map:
        if any(k in t for k in keywords):
            finishing = fin_name
            break

    # 5. Deteksi Warna
    color_map = [
        (["dove grey", "dove gray"], "Dove Grey"),
        (["off white", "broken white", "ivory", "krem", "cream"], "Broken White / Cream"),
        (["champagne"], "Champagne"),
        (["gold", "emas"], "Gold / Emas"),
        (["silver", "perak"], "Silver"),
        (["putih", "white"], "Putih"),
        (["hitam", "black", "ebony"], "Hitam"),
        (["abu", "grey", "gray"], "Abu-abu"),
        (["coklat", "brown", "salak", "walnut", "espresso"], "Coklat Natural"),
        (["navy", "biru", "blue"], "Biru"),
        (["hijau", "green", "sage", "emerald"], "Hijau"),
        (["natural"], "Natural Kayu"),
    ]
    color = "Sesuai Foto / Custom"
    for keywords, col_name in color_map:
        if any(k in t for k in keywords):
            color = col_name
            break

    return {
        "category": category,
        "usage_area": usage_area,
        "style": style,
        "material": material,
        "finishing": finishing,
        "color": color,
    }


def build_pdp_html(
    img_url: str,
    filename_or_path: str = "",
    post_url: str = "",
    price: int = 123,
    material: str = "",
    finishing: str = "",
    color: str = "",
    style: str = "",
    origin: str = "Jepara",
    sku: str = "",
    img_width: int = 1376,
    img_height: int = 768,
) -> dict:
    """
    Generator HTML skf-pdp + Schema.org Product universal untuk semua jenis
    produk furniture dan berbagai gaya desain.
    - Otomatis menolak gambar base64 (wajib URL HTTP/HTTPS).
    - Otomatis mendeteksi kategori, gaya, material, finishing, dan warna dari nama file.
    - Deskripsi (meta, lead, H2) diacak setiap kali dipanggil.
    - Harga default = 123.
    """
    valid_img_url = validate_no_base64_image(img_url)

    source_name = filename_or_path or valid_img_url
    slug, title = slug_to_title(source_name)
    sku = sku or make_sku(slug)

    detected = detect_furniture_attributes(title)
    category = detected["category"]
    usage_area = detected["usage_area"]
    style = style or detected["style"]
    material = material or detected["material"]
    finishing = finishing or detected["finishing"]
    color = color or detected["color"]
    h2_title = f"Sultan Klasik Furniture Supplier {category}"

    if not post_url:
        today = date.today()
        post_url = f"https://www.furnituresultan.com/{today.year}/{today.month:02d}/{slug}.html"

    # Variasi Meta Description (universal untuk semua produk & desain)
    meta_templates = [
        f"{title} dari Sultan Klasik Furniture Jepara. Desain {style.lower()} berbahan {material.lower()} dengan finishing {finishing.lower()} untuk {usage_area}.",
        f"Jual {title} asli Jepara. Perpaduan gaya {style.lower()} dan warna {color.lower()} yang rapi, cocok melengkapi {usage_area}.",
        f"Hadirkan karakter elegan pada ruangan dengan {title}. Diproduksi langsung di Jepara menggunakan material {material.lower()} pilihan.",
        f"{title} custom ukuran & warna dari Sultan Klasik Furniture Jepara. Pilihan tepat untuk konsep interior {style.lower()}.",
    ]

    # Variasi Paragraf Pembuka
    lead_templates = [
        f"{title} menghadirkan sentuhan {style.lower()} yang berkelas untuk {usage_area}. Menggunakan material {material.lower()} dengan finishing {finishing.lower()} warna {color.lower()}, produk ini dirancang kokoh sekaligus estetik.",
        f"Sedang mencari {category.lower()} dengan karakter kuat? {title} dari Sultan Klasik Furniture Jepara memadukan desain {style.lower()} dan pengerjaan rapi untuk mempercantik {usage_area}.",
        f"Keindahan gaya {style.lower()} tampil menawan dalam {title}. Dibuat dari {material.lower()} pilihan oleh pengrajin Jepara, sangat pas untuk melengkapi {usage_area}.",
        f"{title} dirancang untuk Anda yang mengutamakan kualitas dan detail. Balutan warna {color.lower()} dengan finishing {finishing.lower()} membuatnya serasi untuk berbagai konsep interior.",
    ]

    # Variasi Paragraf H2
    h2_templates = [
        f"Sultan Klasik Furniture Jepara melayani pembuatan {title} custom sesuai ukuran, warna, dan kebutuhan ruangan Anda. Cocok untuk {usage_area} maupun proyek interior komersial.",
        f"Sebagai pengrajin langsung dari Jepara, kami memastikan setiap detail {title} dikerjakan dengan teliti. Spesifikasi material {material.lower()} dan finishing {finishing.lower()} dapat disesuaikan dengan konsep desain Anda.",
        f"Pilih {title} untuk mempertegas gaya {style.lower()} pada bangunan Anda. Kami siap membantu pemesanan satuan maupun partai proyek dengan pengiriman aman ke seluruh Indonesia.",
        f"Diproduksi langsung di workshop Jepara, {title} memadukan konstruksi kuat dengan tampilan {style.lower()} yang tak lekang oleh waktu. Hubungi kami untuk konsultasi ukuran dan custom warna.",
    ]

    meta_desc = random.choice(meta_templates)
    lead_text = random.choice(lead_templates)
    h2_body = random.choice(h2_templates)

    img_alt = f"{title} Sultan Klasik Furniture Jepara"
    img_caption = title

    price_int = int(price)
    price_formatted = f"Rp {price_int:,.0f}".replace(",", ".")
    valid_from = date.today().isoformat()
    valid_until = (date.today() + timedelta(days=365)).isoformat()
    logo_url = "https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEirBwto65U_cu_wAd9bdWQmAl-iUmp0ZvZFj03IiWnrql_rYDTG-Vov1ApOMEc51kyFxZFj0rM13wGVlm_tBHm48rZF80viNGRwYjlyJPwIqaCpB5j-uUzCODIb5Fr9zd0Nj4np0l20H52G/s1600/sultan+furniture+logo.webp"
    return_policy_url = "https://www.furnituresultan.com/p/kebijakan-pengembalian.html"

    e_title = html.escape(title)
    e_sku = html.escape(sku)
    e_cat = html.escape(category)
    e_desc = html.escape(meta_desc)
    e_lead = html.escape(lead_text)
    e_url = html.escape(post_url)
    e_img = html.escape(valid_img_url)
    e_alt = html.escape(img_alt)
    e_cap = html.escape(img_caption)

    article_html = f'''<article class="skf-pdp" itemscope itemtype="https://schema.org/Product" itemid="{e_url}#product" style="max-width:820px;margin:0 auto;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.65;color:#222;">
  <meta itemprop="name" content="{e_title}" />
  <meta itemprop="sku" content="{e_sku}" />
  <meta itemprop="mpn" content="{e_sku}" />
  <meta itemprop="category" content="{e_cat}" />
  <meta itemprop="description" content="{e_desc}" />

  <div itemprop="brand" itemscope itemtype="https://schema.org/Brand">
    <meta itemprop="name" content="Sultan Klasik Furniture" />
  </div>

  <div itemprop="manufacturer" itemscope itemtype="https://schema.org/Organization" itemid="https://www.furnituresultan.com/#organization">
    <meta itemprop="name" content="Sultan Klasik Furniture" />
    <link itemprop="url" href="https://www.furnituresultan.com" />
    <link itemprop="logo" href="{logo_url}" />
    <div itemprop="address" itemscope itemtype="https://schema.org/PostalAddress">
      <meta itemprop="streetAddress" content="Jl. Dr. Sutomo No. 26, Jepara, Jawa Tengah" />
      <meta itemprop="addressLocality" content="Jepara" />
      <meta itemprop="addressRegion" content="Jawa Tengah" />
      <meta itemprop="postalCode" content="59417" />
      <meta itemprop="addressCountry" content="ID" />
    </div>
  </div>

  <p class="pdp-lead" style="font-size:15px;margin:0 0 16px;">{e_lead}</p>

  <div class="pdp-gallery">
    <figure itemprop="image" itemscope itemtype="https://schema.org/ImageObject" itemid="{e_url}#image-1" style="margin:0 0 16px;text-align:center;">
      <meta itemprop="url" content="{e_img}" />
      <meta itemprop="name" content="{e_alt}" />
      <meta itemprop="caption" content="{e_alt}" />
      <meta itemprop="width" content="{img_width}" />
      <meta itemprop="height" content="{img_height}" />
      <a href="{e_img}" style="display:block;padding:0.5em 0;text-align:center;">
        <img itemprop="contentUrl" src="{e_img}" alt="{e_alt}" title="{e_alt}" width="{img_width}" height="{img_height}" loading="eager" decoding="async" style="max-width:100%;height:auto;border-radius:6px;display:block;margin:0 auto;" />
      </a>
      <figcaption style="font-size:13px;color:#555;margin-top:6px;">{e_cap}</figcaption>
    </figure>
  </div>

  <h2 style="font-size:18px;margin:20px 0 8px;">{html.escape(h2_title)}</h2>
  <p style="margin:0 0 14px;">{html.escape(h2_body)}</p>

  <h2 style="font-size:18px;margin:20px 0 8px;">Spesifikasi {e_title}</h2>
  <table style="width:100%;border-collapse:collapse;margin:12px 0 18px;font-size:14px;">
    <tbody>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;width:36%;background:#f7f7f7;">Kode Produk</th><td style="padding:8px;border:1px solid #ddd;">{e_sku}</td></tr>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Kategori</th><td style="padding:8px;border:1px solid #ddd;">{e_cat}</td></tr>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Material Utama</th><td itemprop="material" style="padding:8px;border:1px solid #ddd;">{html.escape(material)}</td></tr>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Finishing</th><td style="padding:8px;border:1px solid #ddd;">{html.escape(finishing)}</td></tr>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Warna</th><td itemprop="color" style="padding:8px;border:1px solid #ddd;">{html.escape(color)}</td></tr>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Gaya Desain</th><td style="padding:8px;border:1px solid #ddd;">{html.escape(style)}</td></tr>
      <tr itemprop="offers" itemscope itemtype="https://schema.org/Offer">
        <th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Harga</th>
        <td style="padding:8px;border:1px solid #ddd;">
          {price_formatted}
          <link itemprop="url" href="{e_url}" />
          <meta itemprop="priceCurrency" content="IDR" />
          <meta itemprop="price" content="{price_int}" />
          <meta itemprop="validFrom" content="{valid_from}" />
          <meta itemprop="priceValidUntil" content="{valid_until}" />
          <link itemprop="availability" href="https://schema.org/InStock" />
          <link itemprop="itemCondition" href="https://schema.org/NewCondition" />
          <div itemprop="seller" itemscope itemtype="https://schema.org/Organization" itemid="https://www.furnituresultan.com/#organization">
            <meta itemprop="name" content="Sultan Klasik Furniture" />
            <link itemprop="url" href="https://www.furnituresultan.com" />
            <link itemprop="logo" href="{logo_url}" />
          </div>
          <div itemprop="hasMerchantReturnPolicy" itemscope itemtype="https://schema.org/MerchantReturnPolicy">
            <meta itemprop="applicableCountry" content="ID" />
            <link itemprop="returnPolicyCategory" href="https://schema.org/MerchantReturnNotPermitted" />
            <link itemprop="merchantReturnLink" href="{return_policy_url}" />
          </div>
          <div itemprop="shippingDetails" itemscope itemtype="https://schema.org/OfferShippingDetails">
            <div itemprop="shippingRate" itemscope itemtype="https://schema.org/MonetaryAmount">
              <meta itemprop="value" content="0" />
              <meta itemprop="currency" content="IDR" />
            </div>
            <div itemprop="shippingDestination" itemscope itemtype="https://schema.org/DefinedRegion">
              <meta itemprop="addressCountry" content="ID" />
            </div>
            <div itemprop="deliveryTime" itemscope itemtype="https://schema.org/ShippingDeliveryTime">
              <div itemprop="handlingTime" itemscope itemtype="https://schema.org/QuantitativeValue">
                <meta itemprop="minValue" content="14" />
                <meta itemprop="maxValue" content="30" />
                <meta itemprop="unitCode" content="DAY" />
              </div>
              <div itemprop="transitTime" itemscope itemtype="https://schema.org/QuantitativeValue">
                <meta itemprop="minValue" content="2" />
                <meta itemprop="maxValue" content="7" />
                <meta itemprop="unitCode" content="DAY" />
              </div>
            </div>
          </div>
        </td>
      </tr>
      <tr><th style="text-align:left;padding:8px;border:1px solid #ddd;background:#f7f7f7;">Asal Produksi</th><td style="padding:8px;border:1px solid #ddd;">{html.escape(origin)}</td></tr>
    </tbody>
  </table>
</article>'''

    if "data:image" in article_html.lower() or "base64," in article_html.lower():
        raise ValueError("Keamanan gagal: HTML mengandung data base64!")

    return {
        "title": title,
        "slug": slug,
        "sku": sku,
        "category": category,
        "style": style,
        "material": material,
        "finishing": finishing,
        "color": color,
        "description": meta_desc,
        "html": article_html,
    }


if __name__ == "__main__":
    import json
    from pathlib import Path
    import config

    images_dir = Path(getattr(config, "IMAGES_DIR", Path(__file__).resolve().parent / "images"))
    images_dir.mkdir(parents=True, exist_ok=True)
    plan_path = Path(getattr(config, "PLAN_JSON_PATH", Path(__file__).resolve().parent / "products_plan_local.json"))

    allowed = (".webp", ".jpg", ".jpeg", ".png")
    items = []
    for p in sorted(images_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in allowed:
            slug, title = slug_to_title(p.name)
            attrs = detect_furniture_attributes(title)
            items.append({
                "filename": p.name,
                "local_path": str(p.resolve()),
                "slug": slug,
                "title": title,
                "sku": make_sku(slug),
                "price": 123,
                "category": attrs["category"],
                "style": attrs["style"],
                "material": attrs["material"],
                "finishing": attrs["finishing"],
                "color": attrs["color"],
            })

    with open(plan_path, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
    print(f"[OK] {len(items)} produk disiapkan di {plan_path}")
