import json
from collections import Counter
from config import SPECS_JSON_PATH, PLAN_JSON_PATH
from seo_copywriting_engine import build_seo_package, render_html

def main():
    if not SPECS_JSON_PATH.exists():
        raise FileNotFoundError(f"File belum tersedia: {SPECS_JSON_PATH}. Jalankan 4_SYNC_GITHUB.bat terlebih dahulu.")

    raw_items = json.loads(SPECS_JSON_PATH.read_text(encoding="utf-8"))
    plan = []
    for item in raw_items:
        try:
            plan.append(build_seo_package(item))
        except Exception as e:  # satu data rusak tidak menggagalkan semua
            print(f"[WARN] Lewati {item.get('code', '?') if isinstance(item, dict) else item}: {e!r}")
    if raw_items and not plan:
        raise SystemExit("Semua data gagal diproses; plan lama tidak ditimpa.")

    seen = Counter()
    for pkg in plan:
        seen[pkg["title"]] += 1
        if seen[pkg["title"]] > 1:
            old, new = pkg["product_name"], f"{pkg['product_name']}-{seen[pkg['title']]}"
            pkg["product_name"], pkg["title"] = new, f"{new} Jepara"
            pkg["short_description"] = pkg["short_description"].replace(old, new, 1)
            pkg["long_description_html"] = render_html(pkg)

    PLAN_JSON_PATH.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Berhasil membangun {len(plan)} paket SEO -> {PLAN_JSON_PATH}")

if __name__ == "__main__":
    main()
