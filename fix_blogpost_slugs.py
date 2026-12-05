# -*- coding: utf-8 -*-
"""
FIX BLOG-POST.HTML SLUGS — SULTAN KLASIK FURNITURE (Auto Revert to Draft -> Input Ulang Slug -> Publish)
Memperbaiki otomatis semua artikel Blogger yang terlanjur memiliki URL `blog-post*.html`:
1. Membuka daftar postingan Blogger memakai profil bot tersimpan (`chrome_bot_profile_sultan`).
2. Mencari postingan tayang yang URL-nya mengandung `blog-post` (atau sesuai `--limit`).
3. Klik 'Kembalikan ke draf / Revert to draft' -> buka editor -> baca Judul artikel ->
   isi 'Link permanen khusus / Custom Permalink' dengan slug bersih -> klik 'Publikasikan'.
"""

import argparse
import os
from pathlib import Path
import re
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

import blogger_selenium_auto_upload as bsu
import full_auto_blogger as fab

BASE_DIR = Path(__file__).resolve().parent


def revert_current_editor_to_draft(driver) -> bool:
    """Klik tombol 'Kembalikan ke draf / Revert to draft' di toolbar editor (dropdown sebelah Perbarui/Update)."""
    # 1. Cek langsung apakah tombol Kembalikan ke draf sudah terlihat
    direct_btn = bsu.find_first_visible(
        driver,
        [
            (By.XPATH, "//span[contains(normalize-space(),'Kembalikan ke draf') or contains(normalize-space(),'Revert to draft')]/ancestor::div[@role='button'][1]"),
            (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Kembalikan ke draf') or contains(@aria-label,'Revert to draft'))]"),
        ],
        timeout=3,
    )
    if direct_btn is not None:
        bsu.safe_click(driver, direct_btn)
        time.sleep(2.5)
        return True

    # 2. Buka dropdown panah kecil di sebelah tombol Perbarui / Update
    dropdown_btn = bsu.find_first_visible(
        driver,
        [
            (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Opsi publikasi') or contains(@aria-label,'Publish options') or contains(@aria-label,'Opsi lainnya') or contains(@aria-label,'More options'))]"),
            (By.XPATH, "//span[normalize-space()='Perbarui' or normalize-space()='Update']/ancestor::div[@role='button'][1]/following-sibling::div[@role='button'][1]"),
        ],
        timeout=6,
    )
    if dropdown_btn is not None:
        bsu.safe_click(driver, dropdown_btn)
        time.sleep(0.8)
        menu_item = bsu.find_first_visible(
            driver,
            [
                (By.XPATH, "//*[@role='menuitem'][contains(.,'Kembalikan ke draf') or contains(.,'Revert to draft')]"),
                (By.XPATH, "//*[self::span or self::div][contains(text(),'Kembalikan ke draf') or contains(text(),'Revert to draft')]"),
            ],
            timeout=6,
        )
        if menu_item is not None:
            bsu.safe_click(driver, menu_item)
            time.sleep(2.5)
            return True

    return False


def get_editor_title(driver) -> str:
    title_el = bsu.find_first_visible(
        driver,
        [
            (By.CSS_SELECTOR, "input[aria-label='Judul'], input[aria-label='Title']"),
            (By.XPATH, "//input[contains(@aria-label,'Judul') or contains(@aria-label,'Title')]"),
        ],
        timeout=10,
    )
    if title_el is None:
        return ""
    return fab.clean(title_el.get_attribute("value") or "")


def get_current_permalink_text(driver) -> str:
    """Membaca teks preview URL permalink di panel kanan editor Blogger."""
    try:
        text = driver.execute_script(
            """
            const body = document.body.innerText || '';
            const m = body.match(/https?:\\/\\/[^\\s]+\\.html/i);
            return m ? m[0] : '';
            """
        )
        return str(text or "")
    except Exception:
        return ""


def collect_post_edit_urls(driver, blog_id: str, max_scan: int = 40) -> list[str]:
    posts_url = f"https://www.blogger.com/blog/posts/{blog_id}"
    driver.get(posts_url)
    time.sleep(3.5)

    if "accounts.google.com" in (driver.current_url or "") or "blogger.com/about" in (driver.current_url or ""):
        print("[LOGIN] Silakan login Google Blogger di jendela Chrome (maks. tunggu 3 menit)...")
        WebDriverWait(driver, 180).until(lambda d: "blogger.com/blog/" in (d.current_url or ""))
        driver.get(posts_url)
        time.sleep(3.5)

    # Kumpulkan link edit postingan dari daftar Blogger
    links = driver.execute_script(
        """
        const out = [];
        const seen = new Set();
        document.querySelectorAll('a[href*="/blog/post/edit/"]').forEach(a => {
            const h = a.href;
            if (h && !seen.has(h)) { seen.add(h); out.push(h); }
        });
        return out;
        """
    ) or []
    return list(links)[:max_scan]


def main() -> None:
    fab.load_dotenv()
    parser = argparse.ArgumentParser(
        description="Perbaiki otomatis slug blog-post*.html (Revert to Draft -> Input Ulang Slug -> Publish)"
    )
    parser.add_argument("--blog-id", default="", help="Override BLOG_ID")
    parser.add_argument("--chrome-user-data", default=bsu.DEFAULT_USER_DATA_DIR, help="Path profil bot Chrome")
    parser.add_argument("--chrome-profile", default="Default", help="Nama profil Chrome bot")
    parser.add_argument("--limit", type=int, default=10, help="Maksimal artikel blog-post.html yang diperbaiki per run (default: 10)")
    parser.add_argument("--scan-max", type=int, default=40, help="Jumlah postingan terbaru yang dicek (default: 40)")
    parser.add_argument("--force-all", action="store_true", help="Perbaiki semua postingan yang dicek meski bukan blog-post.html")
    parser.add_argument("--headless", action="store_true", help="Jalankan Chrome tanpa jendela")
    args = parser.parse_args()

    blog_id = fab.sanitize_env_value(args.blog_id or os.getenv("BLOG_ID") or "")
    if not blog_id:
        raise ValueError("BLOG_ID belum diatur di .env atau --blog-id")

    driver = bsu.build_chrome_driver(
        user_data_dir=args.chrome_user_data,
        profile_dir=args.chrome_profile,
        headless=args.headless,
    )

    fixed = 0
    try:
        edit_urls = collect_post_edit_urls(driver, blog_id, max_scan=args.scan_max)
        print(f"[SCAN] Ditemukan {len(edit_urls)} postingan untuk diperiksa...")

        for idx, edit_url in enumerate(edit_urls, start=1):
            if fixed >= args.limit:
                break

            driver.get(edit_url)
            time.sleep(3.0)

            title = get_editor_title(driver)
            if not title:
                continue

            # Buka panel Link permanen agar preview URL terbaca
            perm_toggle = bsu.find_first_visible(
                driver,
                [(By.XPATH, "//*[self::span or self::div][normalize-space()='Link permanen' or normalize-space()='Permalink']")],
                timeout=4,
            )
            if perm_toggle is not None:
                bsu.safe_click(driver, perm_toggle)
                time.sleep(0.7)

            cur_perm = get_current_permalink_text(driver)
            is_bad_slug = "blog-post" in cur_perm.lower() or not cur_perm
            if not is_bad_slug and not args.force_all:
                print(f"[{idx}/{len(edit_urls)}] OK (sudah rapi): {title} -> {cur_perm}")
                continue

            clean_slug = fab.slugify(re.sub(r"^jual\s+", "", title, flags=re.I) or title, limit=65)
            print(f"\n[{idx}/{len(edit_urls)}] Memperbaiki: {title}")
            print(f"      Permalink lama : {cur_perm or '(tidak terbaca)'}")
            print(f"      Target slug    : {clean_slug}.html")

            # 1. Kembalikan ke Draf (Revert to Draft) agar Custom Permalink bisa diedit
            reverted = revert_current_editor_to_draft(driver)
            if reverted:
                print("      [1/3] Berhasil dikembalikan ke Draf (Revert to draft).")
            else:
                print("      [1/3] Postingan sudah berstatus Draf / langsung lanjut isi slug.")

            time.sleep(1.5)

            # 2. Input ulang Link permanen khusus (Custom Permalink)
            ok_slug = bsu.set_blogger_permalink_slug(driver, clean_slug)
            if not ok_slug:
                print("      [WARN] Gagal memverifikasi input slug, melewati publikasi agar aman.")
                continue

            # 3. Publikasikan kembali
            bsu.publish_or_save_post(driver, publish=True)
            fixed += 1
            print(f"      [3/3] SELESAI! Artikel dipublikasikan ulang dengan slug: {clean_slug}.html")

        print(f"\n[SELESAI] Total artikel yang berhasil diperbaiki slug-nya: {fixed}")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
