SULTAN KLASIK FURNITURE - AUTOMATION PACK v4 (OLLAMA FULL DI GITHUB)
====================================================================
Tidak perlu server/tunnel/PC menyala untuk Ollama!
Semua proses install Ollama, pull model vision (default: llava:7b),
scan 1 gambar/produk, dan auto-push data/products_specs.json berjalan
100% di dalam GitHub Actions runner (ubuntu-latest).

Pengaturan Wajib di GitHub Repo:
- Settings -> Actions -> General -> Workflow permissions: "Read and write permissions"
- (Opsional) Variables -> OLLAMA_MODEL: ganti model (mis. llava:7b atau qwen2.5vl:7b)
- Tidak perlu secret OLLAMA_HOST lagi.

Cara Pakai:
1. Taruh 1 gambar per produk di folder images/
2. Jalankan 4_SYNC_GITHUB.bat -> push gambar ke GitHub, Actions otomatis jalan
3. Setelah Actions selesai, jalankan 3_JALANKAN_UPLOAD.bat sultan (atau sultan_baru)
