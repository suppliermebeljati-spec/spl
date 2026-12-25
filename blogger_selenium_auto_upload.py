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
    """
    Hanya mengklik tombol 'New Post' / 'Postingan Baru' / 'Entri Baru' di Blogger
    dan menghindari link edit postingan lama.
    """
    selectors = [
        (
            By.XPATH,
            "//*[@role='button' and (@aria-label='NEW POST' or @aria-label='Postingan baru' or @aria-label='Entri baru' or @aria-label='Buat postingan baru')]",
        ),
        (
            By.XPATH,
            "//*[@role='button' and (normalize-space(.)='New post' or normalize-space(.)='NEW POST' or normalize-space(.)='Postingan baru' or normalize-space(.)='POSTINGAN BARU' or normalize-space(.)='Entri baru' or normalize-space(.)='ENTRI BARU')]",
        ),
        (
            By.XPATH,
            "//button[contains(@aria-label, 'New post') or contains(@aria-label, 'Postingan baru')]",
        ),
    ]

    for by, xpath in selectors:
        try:
            el = wait.until(EC.element_to_be_clickable((by, xpath)))
            href = (el.get_attribute("href") or "").lower()
            if "/edit" in href:
                continue
            try:
                el.click()
            except Exception:
                driver.execute_script("arguments[0].click();", el)

            time.sleep(2)
            if "/blog/post/edit/" in driver.current_url or "/blog/posts/" not in driver.current_url:
                print("[OK] Berhasil klik tombol New Post.")
                return
        except Exception:
            continue

    raise RuntimeError(
        "Tombol 'New Post' / 'Postingan baru' tidak ditemukan. Pastikan sudah login di halaman dashboard Blogger."
    )


def extract_https_image_url_from_editor(driver: webdriver.Chrome, timeout: int = 45) -> str:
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
            # Pastikan selalu mulai dari halaman daftar postingan
            if f"/blog/posts/{blog_id}" not in driver.current_url:
                driver.get(posts_url)
                time.sleep(2)

            click_new_post_button(driver, wait)
            time.sleep(3)

            file_inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]')
            if not file_inputs:
                print("[INFO] Menunggu input upload gambar di editor Blogger...")
                time.sleep(3)
                file_inputs = driver.find_elements(
                    By.CSS_SELECTOR, 'input[type="file"]'
                )

            if not file_inputs:
                raise RuntimeError(
                    "Elemen input[type=file] tidak ditemukan di editor Blogger."
                )

            file_inputs[-1].send_keys(str(p.resolve()))

            img_url = extract_https_image_url_from_editor(driver, timeout=45)
            print(f"[OK] URL HTTPS terverifikasi: {img_url}")

            post_data = build_pdp_html(
                img_url=img_url,
                filename_or_path=str(p.resolve()),
                price=123,
            )
            assert_html_no_base64(post_data["html"])

            out_dir = Path(__file__).resolve().parent / "generated_html"
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / f"{post_data['slug']}.html"
            out_file.write_text(post_data["html"], encoding="utf-8")
            print(
                f"[OK] {post_data['category']} | {post_data['style']} | {out_file.name}"
            )

            history.add(p.name)
            save_history(history)
            time.sleep(2)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()