import argparse
import json
import os
import re
import shutil
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config
from local_seo_builder import build_pdp_html, validate_no_base64_image


HISTORY_FILE = Path(__file__).resolve().parent / "upload_history.json"


def load_history() -> set:
    if not HISTORY_FILE.exists():
        return set()
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return set(data if isinstance(data, list) else [])
    except Exception:
        return set()


def save_history(history: set) -> None:
    HISTORY_FILE.write_text(
        json.dumps(sorted(history), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def prepare_temp_profile(master_dir: Path, profile_key: str) -> Path:
    temp_root = getattr(config, "TEMP_PROFILE_ROOT", Path(r"C:\Temp\skf_chrome_runs"))
    run_dir = temp_root / f"run_{profile_key}_{int(time.time())}"
    if master_dir.exists():
        shutil.copytree(
            master_dir,
            run_dir,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("Singleton*", "Lock*"),
        )
    else:
        run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def create_driver(profile_dir: Path, show_browser: bool = True) -> webdriver.Chrome:
    opts = Options()
    opts.add_argument(f"--user-data-dir={profile_dir}")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--start-maximized")
    if not show_browser and getattr(config, "HEADLESS", False):
        opts.add_argument("--headless=new")
    return webdriver.Chrome(options=opts)


def click_new_post_button(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    """Mengklik tombol 'Create New Post' di dashboard Blogger."""
    selectors = [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Create New Post"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Create New Post"]'),
        (By.CSS_SELECTOR, 'div[role="button"][jsname="UOx8F"]'),
        (
            By.XPATH,
            "//*[@role='button' and (contains(@aria-label, 'Create New Post') or contains(@aria-label, 'Postingan Baru') or contains(@aria-label, 'Buat postingan baru'))]",
        ),
    ]

    for by, locator in selectors:
        try:
            el = wait.until(EC.element_to_be_clickable((by, locator)))
            try:
                el.click()
            except Exception:
                driver.execute_script("arguments[0].click();", el)

            time.sleep(2)
            if "/blog/post/edit/" in driver.current_url:
                print("[OK] Berhasil klik tombol Create New Post.")
                return
        except Exception:
            continue

    raise RuntimeError(
        "Tombol 'Create New Post' tidak ditemukan. Pastikan sudah login di halaman dashboard Blogger."
    )


def open_upload_from_computer(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    """Membuka ikon Insert Image -> Upload from computer di editor Blogger."""
    # Jika input[type=file] sudah ada di DOM, langsung pakai
    if driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]'):
        return

    img_btn_selectors = [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Insert image"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Insert image"]'),
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Sisipkan gambar"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Sisipkan gambar"]'),
    ]
    for by, locator in img_btn_selectors:
        try:
            btn = wait.until(EC.element_to_be_clickable((by, locator)))
            driver.execute_script("arguments[0].click();", btn)
            time.sleep(1.5)
            break
        except Exception:
            continue

    upload_menu_xpath = (
        "//*[@role='menuitem' or @role='option' or self::div or self::span]"
        "[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'upload from computer') "
        "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'upload dari komputer')]"
    )
    try:
        menu_item = WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.XPATH, upload_menu_xpath))
        )
        driver.execute_script("arguments[0].click();", menu_item)
        time.sleep(2)
    except Exception:
        pass


def extract_https_image_url_from_editor(driver: webdriver.Chrome, timeout: int = 60) -> str:
    """
    Menunggu hingga gambar selesai diunggah ke server Blogger dan menghasilkan
    URL HTTPS googleusercontent.com. Gambar data:image / base64 ditolak.
    """
    end_time = time.time() + timeout
    while time.time() < end_time:
        page_src = driver.page_source
        matches = re.findall(
            r'https://[a-zA-Z0-9._-]*googleusercontent\.com/[^\s"\'<>]+',
            page_src,
        )
        for m in matches:
            if "s1600" in m or "/img/b/" in m or "/img/a/" in m:
                return validate_no_base64_image(m)
        time.sleep(2)
    raise RuntimeError(
        "Timeout: Tidak ditemukan URL gambar HTTPS dari Blogger (base64 ditolak)."
    )


def assert_html_no_base64(html_content: str) -> None:
    if not html_content:
        raise ValueError("HTML kosong!")
    low = html_content.lower()
    if "data:image" in low or "base64," in low:
        raise ValueError("DIBLOKIR: Konten HTML mengandung gambar base64!")


def fill_post_title(driver: webdriver.Chrome, title: str) -> None:
    title_selectors = [
        'input[aria-label="Title"]',
        'input[aria-label="Judul"]',
        'input[placeholder="Title"]',
        'input[placeholder="Judul"]',
    ]
    for sel in title_selectors:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        if els:
            el = els[0]
            el.click()
            el.send_keys(Keys.CONTROL, "a")
            el.send_keys(title)
            print(f"[OK] Judul diisi: {title}")
            return
    print("[PERINGATAN] Kolom judul tidak ditemukan.")


def paste_html_to_editor(driver: webdriver.Chrome, html_content: str) -> None:
    """Pindah ke HTML view (jika ada) lalu masukkan konten HTML."""
    # Coba buka dropdown Switch view -> HTML view
    try:
        view_btns = driver.find_elements(
            By.CSS_SELECTOR,
            'div[aria-label*="view" i], div[aria-label*="tampilan" i], div[data-tooltip*="view" i]',
        )
        if view_btns:
            driver.execute_script("arguments[0].click();", view_btns[0])
            time.sleep(1)
            html_opt = driver.find_elements(
                By.XPATH,
                "//*[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'html view') "
                "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'tampilan html')]",
            )
            if html_opt:
                driver.execute_script("arguments[0].click();", html_opt[0])
                time.sleep(1.5)
    except Exception:
        pass

    # Masukkan ke CodeMirror jika aktif, atau textarea HTML
    injected = driver.execute_script(
        """
        const content = arguments[0];
        const cmEl = document.querySelector('.CodeMirror');
        if (cmEl && cmEl.CodeMirror) {
            cmEl.CodeMirror.setValue(content);
            cmEl.CodeMirror.save();
            return 'codemirror';
        }
        const ta = document.querySelector('textarea');
        if (ta) {
            ta.value = content;
            ta.dispatchEvent(new Event('input', { bubbles: true }));
            ta.dispatchEvent(new Event('change', { bubbles: true }));
            return 'textarea';
        }
        return '';
        """,
        html_content,
    )
    if injected:
        print(f"[OK] HTML dimasukkan lewat {injected}.")
    else:
        raise RuntimeError("Editor HTML (CodeMirror / textarea) tidak ditemukan.")


def click_publish(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    """Klik tombol Publish lalu tombol Confirm di dialog Blogger."""
    pub_xpath = (
        "//div[@role='button' and ("
        "normalize-space(@aria-label)='Publish' or "
        "normalize-space(@aria-label)='Publikasikan' or "
        "normalize-space(.)='Publish' or "
        "normalize-space(.)='Publikasikan')]"
    )
    pub_btn = wait.until(EC.element_to_be_clickable((By.XPATH, pub_xpath)))
    driver.execute_script("arguments[0].click();", pub_btn)
    time.sleep(2)

    confirm_xpath = (
        "//div[@role='button' and ("
        "normalize-space(.)='Confirm' or "
        "normalize-space(.)='Konfirmasi' or "
        "normalize-space(.)='OK')]"
    )
    try:
        confirm_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, confirm_xpath))
        )
        driver.execute_script("arguments[0].click();", confirm_btn)
        time.sleep(3)
        print("[OK] Postingan berhasil dipublikasikan.")
    except Exception:
        print("[PERINGATAN] Tombol konfirmasi Publish tidak muncul, cek jendela browser.")


def main():
    parser = argparse.ArgumentParser(
        description="Blogger Selenium Auto Upload (Anti-Base64)"
    )
    parser.add_argument(
        "--profile", default=getattr(config, "ACTIVE_PROFILE_KEY", "sultan")
    )
    parser.add_argument(
        "--limit", type=int, default=getattr(config, "BATCH_LIMIT", 50)
    )
    parser.add_argument("--login-wait", type=int, default=90)
    parser.add_argument("--show-browser", action="store_true")
    args = parser.parse_args()

    master_profiles = getattr(config, "MASTER_PROFILES", {})
    master_dir = master_profiles.get(
        args.profile,
        Path(r"D:\furniture\Sultan Furniture\chrome_bot_profile_sultan"),
    )
    blog_id = getattr(config, "BLOG_ID", "").strip()
    if not blog_id:
        raise RuntimeError("BLOG_ID belum diisi di file .env!")

    images_dir = Path(
        getattr(config, "IMAGES_DIR", Path(__file__).resolve().parent / "images")
    )
    images_dir.mkdir(parents=True, exist_ok=True)
    allowed = (".webp", ".jpg", ".jpeg", ".png")

    history = load_history()
    files = [
        p
        for p in sorted(images_dir.iterdir())
        if p.is_file() and p.suffix.lower() in allowed and p.name not in history
    ][: args.limit]

    if not files:
        print(f"[INFO] Tidak ada gambar baru di folder: {images_dir}")
        return

    print(f"[INFO] Profil aktif : {args.profile} -> {master_dir}")
    print(f"[INFO] BLOG_ID      : {blog_id}")
    print(f"[INFO] Total antrian: {len(files)} gambar (ANTI-BASE64 aktif)")

    run_profile = prepare_temp_profile(master_dir, args.profile)
    driver = create_driver(run_profile, show_browser=args.show_browser)
    posts_url = f"https://www.blogger.com/blog/posts/{blog_id}"

    try:
        driver.get(posts_url)
        wait = WebDriverWait(driver, args.login_wait)

        for p in files:
            print(f"\n[PROSES] {p.name}")
            if f"/blog/posts/{blog_id}" not in driver.current_url:
                driver.get(posts_url)
                time.sleep(2)

            # 1. Klik Create New Post
            click_new_post_button(driver, wait)
            time.sleep(3)

            # 2. Buka dialog Upload from computer & kirim file gambar
            open_upload_from_computer(driver, wait)
            file_inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]')
            if not file_inputs:
                raise RuntimeError(
                    "Elemen input[type=file] tidak ditemukan setelah membuka dialog upload."
                )
            file_inputs[-1].send_keys(str(p.resolve()))

            # 3. Ambil URL HTTPS hasil upload Blogger (tolak base64)
            img_url = extract_https_image_url_from_editor(driver, timeout=60)
            print(f"[OK] URL HTTPS terverifikasi: {img_url}")

            # 4. Generate HTML skf-pdp + Schema.org Product (harga=123, deskripsi acak)
            post_data = build_pdp_html(
                img_url=img_url,
                filename_or_path=str(p.resolve()),
                price=123,
            )
            assert_html_no_base64(post_data["html"])

            # 5. Backup lokal ke generated_html/
            out_dir = Path(__file__).resolve().parent / "generated_html"
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / f"{post_data['slug']}.html"
            out_file.write_text(post_data["html"], encoding="utf-8")

            # 6. Isi Judul, masukkan HTML, lalu Publish
            fill_post_title(driver, post_data["title"])
            paste_html_to_editor(driver, post_data["html"])
            click_publish(driver, wait)

            print(
                f"[SELESAI] {post_data['category']} | {post_data['style']} | {out_file.name}"
            )
            history.add(p.name)
            save_history(history)
            time.sleep(2)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()