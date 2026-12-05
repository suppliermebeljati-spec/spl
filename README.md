# Sultan Klasik Furniture — Auto Blogger 24 Jam (Gemma 3 4B Estafet + Selenium)

Sistem otomatisasi katalog AI & publikasi Blogger penuh untuk **Sultan Klasik Furniture** (Jepara):

- **Identitas Brand:** Sultan Klasik Furniture, Website **[Sultan Klasik Furniture](https://www.furnituresultan.com/)**, WhatsApp **`0812-2990-9657`** (`https://wa.me/6281229909657`), SKU random unik **`SKF-XXXXXX`**.
- **Material Kayu:** Khusus **Kayu Jati** dan **Kayu Mahoni** (guardrail otomatis memblokir jenis kayu di luar Jati/Mahoni).
- **Struktur Artikel Baru (v7.0):** H2 bervariasi, H3 Keistimewaan & Nilai Estetika, H3 Galeri Tampilan, H3 Rincian Spesifikasi Teknis (status **Pre-Order** + estimasi harga + disclaimer harga sewaktu-waktu dapat berubah), H4 Catatan Custom & Estimasi Pengerjaan, H3 Mengapa Memilih Sultan Klasik Furniture, H3 Cara Pemesanan & Konsultasi Langsung, serta **Schema.org** (`Product`, `Brand`, `Offer` PreOrder IDR, `ImageObject`).
- **GitHub Actions Estafet Otomatis:** Memproses 2 gambar per run (512px) dengan `gemma4:e4b` Turbo Cache, **smart-merge anti-bentrok** (4x retry push), dan otomatis lanjut batch berikutnya sampai seluruh folder `images/` selesai.
- **PC Lokal (`D:\blogger\`):** Jalankan `MULAI_AUTO_24JAM.bat` untuk auto-sync 24 jam + upload langsung ke Blogger via Selenium (30 slot acak per hari, reset otomatis jam 00:00).

## Cara Pakai Cepat
1. Ekstrak isi `sultan-klasik-furniture-auto-blogger.zip` langsung ke `D:\blogger\` (pilih **Replace**; file pribadi `.env` dan `chrome_bot_profile` tidak ikut tertimpa).
2. Push perubahan ke GitHub (`git add -A && git commit -m "rebuild: Sultan Klasik Furniture" && git push origin main`).
3. Jalankan `MULAI_AUTO_24JAM.bat` untuk sinkronisasi & upload otomatis 24 jam.
