"""Scan foto produk dengan Ollama -> data/products_specs.json (dijalankan GitHub Actions)."""
import base64, glob, hashlib, io, json, os, re, sys, time, urllib.request

SPEC_VERSION = 2
SPECS_PATH = "data/products_specs.json"
STYLES = ["Slab", "Minimalis", "Modern", "Klasik", "Ukir", "Tradisional", "Tidak yakin"]
# Klaim yang tidak bisa dibuktikan dari foto
BANNED = re.compile(
    r"\b(kualitas|berkualitas|terbaik|termurah|mewah|premium|tahan lama|awet|kuat|kokoh|garansi|perhutani|"
    r"asli|ekspor|harga|rupiah|rp|diskon|promo|cm|meter)\b|\d", re.I)
INDONESIAN = re.compile(r"\b(dengan|yang|dan|pada|berwarna|bagian|kayu)\b", re.I)

CATEGORY_RULES = [
    ("papan meja", [r"suar[-_ ]?slab", r"slab", r"papan[-_ ]?meja", r"top[-_ ]?table", r"live[-_ ]?edge"]),
    ("meja makan", [r"meja[-_ ]?makan", r"dining[-_ ]?table"]),
    ("kursi makan", [r"kursi[-_ ]?makan", r"dining[-_ ]?chair", r"kursi"]),
    ("pintu", [r"pintu", r"door", r"kusen", r"gebok"]),
    ("wall panel", [r"wall[-_ ]?panel", r"panel[-_ ]?dinding", r"panelling"]),
    ("bufet", [r"bufet", r"buffet", r"credenza", r"sideboard"]),
    ("lemari", [r"lemari", r"wardrobe", r"cabinet"]),
    ("meja kopi", [r"meja[-_ ]?kopi", r"coffee[-_ ]?table"]),
    ("tempat tidur", [r"tempat[-_ ]?tidur", r"dipan", r"ranjang", r"\bbed\b"]),
]
ALLOWED_CATS = [c for c, _ in CATEGORY_RULES] + ["furniture"]

WOOD_RULES = [
    ("Kayu Trembesi / Suar (Meh)", [r"suar", r"trembesi", r"\bmeh\b", r"raintree", r"rain[-_ ]?tree"]),
    ("Kayu Jati Solid", [r"jati", r"teak"]),
    ("Kayu Mahoni Oven", [r"mahoni", r"mahogany"]),
]


def from_filename(name, rules):
    low = re.sub(r"[-_]+", " ", name.lower())
    return next((key for key, patterns in rules if any(re.search(p, low) for p in patterns)), None)


def load_specs():
    # File rusak sengaja dibiarkan error agar tidak tertimpa data kosong.
    if not os.path.exists(SPECS_PATH):
        return {}
    with open(SPECS_PATH, encoding="utf-8") as f:
        return {row["code"]: row for row in json.load(f)}


def list_products():
    files = [p for p in glob.glob("images/**/*.*", recursive=True) if p.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    files.sort(key=lambda p: (len(os.path.splitext(os.path.basename(p))[0]), p))
    products = {}
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        code = re.sub(r"([-_ ][2-6]|[-_ ]?(thumb|detail))+$", "", stem, flags=re.I).upper()
        products.setdefault(code, {"stem": stem, "photos": []})["photos"].append(path.replace(os.sep, "/"))
    return drop_duplicates(products)


def drop_duplicates(products):
    """Lewati produk yang SEMUA fotonya salinan identik produk lain (hasil rename saat upload)."""
    known = set(load_specs())
    seen, keep = set(), {}
    for code in sorted(products, key=lambda c: (c not in known, len(c), c)):
        hashes = set()
        for path in products[code]["photos"]:
            with open(path, "rb") as f:
                hashes.add(hashlib.sha256(f.read()).hexdigest())
        if hashes <= seen:
            print(f"Duplikat dilewati: {code}")
            continue
        seen |= hashes
        keep[code] = products[code]
    return dict(sorted(keep.items()))


def save(rows, products):
    for code, row in rows.items():
        if code in products:
            row["images"] = products[code]["photos"]
    os.makedirs("data", exist_ok=True)
    with open(SPECS_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump([rows[c] for c in products if c in rows], f, ensure_ascii=False, indent=2)
    os.replace(SPECS_PATH + ".tmp", SPECS_PATH)


def encode_image(path):
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((768, 768))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ALLOWED_CATS},
        "material": {"type": "string", "enum": [w for w, _ in WOOD_RULES] + ["Tidak yakin"]},
        "style": {"type": "string", "enum": STYLES},
        "description": {"type": "string"},
        "features": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 4},
    },
    "required": ["category", "material", "style", "description", "features"],
}

PROMPT = (
    "Anda menulis katalog furnitur dalam Bahasa Indonesia baku. Amati foto, lalu isi JSON.\n"
    "- category, material, style: pilih dari daftar. Jika ragu soal material atau style, pilih 'Tidak yakin'.\n"
    "- style 'Slab' untuk papan kayu utuh.\n"
    "- description: 2 kalimat (100-300 huruf) tentang bentuk, tepi, serat, warna kayu, dan kaki yang TERLIHAT.\n"
    "- features: 2-4 ciri visual berbeda, masing-masing 2-8 kata.\n"
    "Dilarang menulis angka, ukuran, harga, merek, atau klaim mutu dan ketahanan.\n"
    "Petunjuk dari nama file (jangan disalin): "
)


def check(spec):
    """Kembalikan daftar masalah; kosong berarti lolos."""
    problems = []
    desc = " ".join(str(spec.get("description", "")).split())
    if not 80 <= len(desc) <= 350:
        problems.append("description harus 80-350 huruf")
    if BANNED.search(desc):
        problems.append("description memuat angka, harga, atau klaim mutu")
    if not INDONESIAN.search(desc):
        problems.append("description harus Bahasa Indonesia")
    return problems


def clean_features(values):
    out = []
    for value in values if isinstance(values, list) else []:
        text = " ".join(str(value).split()).strip(" .")
        if 2 <= len(text.split()) <= 8 and not BANNED.search(text) and text.lower() not in (o.lower() for o in out):
            out.append(text[0].upper() + text[1:])
    return out[:4]


def ask_ollama(image, hint):
    """Maksimal 3 percobaan; koreksi dikirim balik ke model."""
    messages = [{"role": "user", "content": PROMPT + hint, "images": [image]}]
    last = None
    for attempt in range(1, 4):
        body = {"model": os.environ["OLLAMA_MODEL"], "messages": messages, "stream": False, "think": False,
                "format": SCHEMA, "keep_alive": "30m",
                "options": {"temperature": 0.2 + 0.2 * (attempt - 1), "num_ctx": 4096, "num_predict": 500}}
        try:
            req = urllib.request.Request(os.environ["OLLAMA_HOST"].rstrip("/") + "/api/chat",
                                         json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as resp:
                raw = json.load(resp)["message"]["content"]
            spec = json.loads(re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip())
            if not isinstance(spec, dict):
                raise ValueError("bukan objek JSON")
        except Exception as e:
            print(f"  percobaan {attempt}/3 gagal: {e}")
            time.sleep(3)
            continue
        problems = check(spec)
        if not problems:
            return spec
        print(f"  percobaan {attempt}/3 ditolak: {'; '.join(problems)}")
        last = spec
        messages = messages[:1] + [{"role": "assistant", "content": raw},
                                   {"role": "user", "content": "Perbaiki: " + "; ".join(problems)}]
    if last is not None:
        last["description"] = ""  # pakai teks standar, jangan terbitkan kalimat yang buruk
    return last


def output(**values):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.writelines(f"{k}={v}\n" for k, v in values.items())


def main():
    offset = max(0, int(os.environ.get("OFFSET") or 0))
    limit = max(1, int(os.environ.get("LIMIT") or 5))
    force = os.environ.get("FORCE_RESCAN", "").lower() == "true"
    depth = max(0, int(os.environ.get("RELAY_DEPTH") or 0))
    budget = int(os.environ.get("TIME_BUDGET_SEC") or 3900)

    rows, products = load_specs(), list_products()
    pending = [c for c in products if force or rows.get(c, {}).get("spec_version") != SPEC_VERSION]
    chunk = pending[offset:offset + limit]
    print(f"Produk: {len(products)} | antrean: {len(pending)} | diproses: {len(chunk)}")
    if "--check" in sys.argv:
        output(pending=len(chunk), has_more="false")
        return

    started, done, failed = time.time(), 0, 0
    for code in chunk:
        if time.time() - started > budget:
            print("Batas waktu tercapai; sisanya di run berikutnya.")
            break
        stem, photos = products[code]["stem"], products[code]["photos"]
        print(f"[{code}]")
        try:
            spec = ask_ollama(encode_image(photos[0]), stem)
        except Exception as e:
            print(f"  gambar tidak bisa dibaca: {e}")
            spec = None
        if spec is None:
            failed += 1
            continue
        old = rows.get(code, {})
        file_cat, file_wood = from_filename(stem, CATEGORY_RULES), from_filename(stem, WOOD_RULES)
        ai_cat = spec.get("category") if spec.get("category") in ALLOWED_CATS else "furniture"
        ai_wood = from_filename(str(spec.get("material", "")), WOOD_RULES)
        if not (file_wood or ai_wood):
            print("  PERINGATAN: jenis kayu tidak diketahui, dipakai Jati. Tulis jenis kayu di nama file.")
        rows[code] = {
            "code": code, "spec_version": SPEC_VERSION, "filename": stem, "image": photos[0], "images": photos,
            "description": " ".join(str(spec.get("description", "")).split()),
            "category": file_cat or ai_cat,
            "base_price_idr": old.get("base_price_idr", 0),  # harga tidak ditebak dari foto
            "specs": {
                "material": file_wood or ai_wood or "Kayu Jati Solid",
                "style": spec.get("style") if spec.get("style") in STYLES[:-1] else "",
                "highlights": clean_features(spec.get("features")),
            },
        }
        done += 1
        save(rows, products)  # simpan per produk agar tidak hilang jika job terhenti
        print("  OK")

    next_offset = offset + (done + failed if force else failed)
    remaining = len(pending) if force else len(pending) - done
    output(next_offset=next_offset, next_depth=depth + 1,
           has_more="true" if next_offset < remaining and depth < 60 else "false")
    print(f"Selesai: {done} berhasil, {failed} gagal.")
    if chunk and not done:
        sys.exit("Tidak ada produk yang berhasil; estafet dihentikan.")


if __name__ == "__main__":
    main()
