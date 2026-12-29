from pathlib import Path

p = Path("seo_copywriting_engine.py")
src = p.read_text(encoding="utf-8")

old_before = (
    '        "<h3>Keunggulan Produk</h3>",\n'
    '        "<ul>" + "".join(f"<li>{esc(h)}</li>" for h in item["highlights"]) + "</ul>",\n'
    '        f"<h3>Spesifikasi Teknis {esc(name)}</h3>",'
)
new_before = '        f"<h3>Spesifikasi Teknis {esc(name)}</h3>",'

if old_before in src:
    src = src.replace(old_before, new_before, 1)
    print("[OK] Bagian Keunggulan Produk lama di atas tabel dihapus.")
else:
    print("[INFO] Bagian Keunggulan Produk lama tidak ditemukan (mungkin sudah dipindah).")

anchor = '        + "</table>"\n    )'
if "supplier_verbs = [" in src:
    print("[INFO] Blok Sultan Furniture Supplier sudah ada.")
else:
    assert anchor in src, "Anchor + '</table>' tidak ditemukan di seo_copywriting_engine.py!"
    block = '''        + "</table>"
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
    ]'''
    src = src.replace(anchor, block, 1)
    print("[OK] Blok Sultan Furniture Supplier ditambahkan setelah tabel spesifikasi.")

compile(src, "seo_copywriting_engine.py", "exec")
p.write_text(src, encoding="utf-8")
print("[SELESAI] seo_copywriting_engine.py berhasil diperbarui ke v26!")