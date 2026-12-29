# Riset Harga, Kata Kunci & Strategi SEO — Sultan Klasik Furniture

Dokumen ini merangkum pola riset pasar, struktur `harga.json`, struktur `kata_kunci.json`, serta alur sinkronisasi ke `local_seo_builder.py`, `seo_copywriting_engine.py`, dan `blogger_selenium_auto_upload.py` untuk **Sultan Klasik Furniture** (`https://www.furnituresultan.com`, `BLOG_ID: 2953013709913605643`).

---

## 1. Cara Kerja Integrasi File Riset

1. **Riset & Penyimpanan**
   * Simpan patokan harga dan pengali di **`harga.json`**.
   * Simpan klaster kata kunci, modifier, LSI, dan FAQ di **`kata_kunci.json`**.
2. **Kompilasi Lokal (`local_seo_builder.py`)**
   * Membaca `data/products_specs.json` (hasil AI scan Ollama).
   * Memanggil `build_seo_package()` di `seo_copywriting_engine.py` yang menggabungkan `harga.json` + `kata_kunci.json`.
   * Menulis hasil siap unggah ke `products_plan_local.json`.
3. **Unggah Blogger (`blogger_selenium_auto_upload.py`)**
   * Mengambil `title`, `labels`, `slug`, dan `images` dari `products_plan_local.json`.
   * Mengunggah gambar lewat mode Compose, mengambil URL `/s1600/`, lalu beralih ke HTML untuk menyuntikkan artikel + JSON-LD (`FurnitureStore`, `Product`, `BreadcrumbList`, `FAQPage`).

---

## 2. Cara Mengatur `harga.json`

* **Override per produk (`product_overrides`):** pakai jika ada kode produk yang harganya harus dikunci manual (misalnya proyek khusus).
* **Rentang per kategori & kayu (`categories.<kategori>.materials`):** isi `min_idr` dan `max_idr` sesuai kelas kayu (`Kayu Trembesi / Suar (Meh)`, `Kayu Jati Solid`, `Kayu Mahoni Oven`).
* **Pengali gaya & ukuran:**
  * `style_multipliers`: sesuaikan kenaikan untuk *klasik*, *ukir*, *gebyok*, *slab*, *live edge*, atau *luxury*.
  * `size_tier_multipliers`: sesuaikan skala *compact*, *standard*, *large*, dan *jumbo* berdasarkan angka dimensi di `specs.dimensions_est`.
* **Pembulatan & multiplier global:** atur `rounding_step_idr` (default `100000`) dan `PRICE_MULTIPLIER` di `.env` bila ingin menggeser seluruh katalog sekaligus.

---

## 3. Cara Mengatur `kata_kunci.json`

* **`popular`:** kata kunci utama bervolume tinggi (contoh: *papan meja kayu trembesi*, *pintu utama rumah mewah*, *meja makan kayu jati*).
* **`low_competition`:** frasa panjang dengan niat beli jelas (ukuran, ketebalan, kusen, finishing, atau asal workshop Jepara) untuk judul sekunder, kalimat pembuka, dan `alt` gambar.
* **`lsi` & `global_modifiers`:** variasi istilah semantik agar artikel tidak terasa mengulang satu frasa kaku.
* **`faq`:** 2–3 tanya jawab per kategori yang dirender ke HTML dan schema `FAQPage`.

---

## 4. Langkah Praktis Menjalankan di Windows

1. Ekstrak **`sultan_klasik_furniture_v15_riset_lengkap.zip`** menimpa folder `D:urniture\Sultan Furniture` (jaga `.env` tetap berisi `BLOG_ID=2953013709913605643`).
2. Perbarui `harga.json` atau `kata_kunci.json` sesuai stok/kampanye terbaru.
3. Jalankan `3_JALANKAN_UPLOAD.bat sultan 1` untuk memverifikasi `products_plan_local.json` dan hasil unggahan pertama sebelum menaikkan limit batch.
4. Pantau performa indeks dan klik per label/slug di Google Search Console, lalu pangkas frasa yang tidak menghasilkan impresi pada putaran riset berikutnya.
