from local_seo_builder import build_pdp_html

sampel_file = [
    "wall-panel-klasik-ukir-eropa-limewash-dove-grey-2.webp",
    "kursi-tamu-sofa-rococo-prancis-mahoni-gold-champagne-12.webp",
    "meja-makan-minimalis-modern-kayu-suar-natural-05.webp",
    "pintu-klasik-kayu-jati-putih-duco-08.webp",
]

for nama in sampel_file:
    hasil = build_pdp_html(
        img_url=f"https://blogger.googleusercontent.com/img/b/R29vZ2xl/CONTOH/s1600/{nama}",
        filename_or_path=nama,
        price=123,
    )
    print(f"FILE      : {nama}")
    print(f"JUDUL     : {hasil['title']}")
    print(f"KATEGORI  : {hasil['category']} | GAYA: {hasil['style']}")
    print(f"MATERIAL  : {hasil['material']} | FINISHING: {hasil['finishing']} | WARNA: {hasil['color']}")
    print(f"DESKRIPSI : {hasil['description']}")
    print("-" * 60)

# Tes proteksi anti-base64
try:
    build_pdp_html(img_url="data:image/webp;base64,UklGRh4AAABXRUJQVlA4...")
except ValueError as e:
    print("PROTEKSI ANTI-BASE64 AKTIF:", e)
