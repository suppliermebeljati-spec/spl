import argparse
import json
import os
import re
import shutil
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config
from local_seo_builder import (
    build_pdp_html,
    detect_furniture_attributes,
    slug_to_title,
    validate_no_base64_image,
)


BASE_DIR = Path(__file__).resolve().parent
HISTORY_FILE = BASE_DIR / "upload_history.json"
LOCK_FILE = getattr(config, "LOCK_FILE", BASE_DIR / "upload.lock")
GENERATED_HTML_DIR = BASE_DIR / "generated_html"


# ---------------------------------------------------------------------------
# LOCK & HISTORY
# ---------------------------------------------------------------------------
def acquire_lock() -> None:
    if LOCK_FILE.exists():
        print(f"[INFO] Menimpa lock lama: {LOCK_FILE.name}")
    LOCK_FILE.write_text(str(os.getpid()), encoding="utf-8")


def release_lock() -> None:
    try:
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
    except Exception:
        pass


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


def slugify_clean(text: str) -> str:
    """Ubah 'Wall Panel' / 'Kursi Tamu' -> 'wall-panel' / 'kursi-tamu'."""
    s = (text or "").lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def extract_number_from_filename(filename: str, fallback: int) -> int:
    """
    Ambil nomor asli di akhir nama file gambar jika ada
    (misal 'wall-panel-klasik-129.webp' -> 129). Jika tidak ada, pakai fallback.
    """
    stem = Path(filename).stem
    m = re.search(r"(\d+)$", stem)
    if m:
        return int(m.group(1))
    return fallback


# ---------------------------------------------------------------------------
# CHROME PROFILE & DRIVER
# ---------------------------------------------------------------------------
def prepare_temp_profile(master_dir: Path, profile_key: str) -> Path:
    temp_root = getattr(config, "TEMP_PROFILE_ROOT", Path(r"C:\Temp\skf_chrome_runs"))
    temp_root.mkdir(parents=True, exist_ok=True)
    run_dir = temp_root / f"run_{profile_key}_{int(time.time())}"
    if master_dir.exists():
        shutil.copytree(
            master_dir,
            run_dir,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("Singleton*", "Lock*", "*.lock"),
        )
    else:
        run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def cleanup_temp_profile(run_dir: Path) -> None:
    try:
        if run_dir.exists():
            shutil.rmtree(run_dir, ignore_errors=True)
    except Exception:
        pass


def create_driver(profile_dir: Path, show_browser: bool = True) -> webdriver.Chrome:
    opts = Options()
    opts.add_argument(f"--user-data-dir={profile_dir}")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--start-maximized")
    opts.add_argument(
        "--disable-features=ThirdPartyStoragePartitioning,TrackingProtection3pcd"
    )
    opts.add_argument("--disable-site-isolation-trials")
    opts.add_experimental_option(
        "prefs",
        {
            "profile.default_content_setting_values.cookies": 1,
            "profile.block_third_party_cookies": False,
            "profile.cookie_controls_mode": 0,
            "profile.tracking_protection_enabled": False,
            "profile.content_settings.exceptions.cookies": {
                "[*.]google.com,*": {"setting": 1},
                "[*.]blogger.com,*": {"setting": 1},
                "[*.]googleusercontent.com,*": {"setting": 1},
            },
        },
    )
    if not show_browser and getattr(config, "HEADLESS", False):
        opts.add_argument("--headless=new")
    return webdriver.Chrome(options=opts)


def is_driver_alive(driver: webdriver.Chrome) -> bool:
    try:
        _ = driver.current_url
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# COOKIES & LOGIN
# ---------------------------------------------------------------------------
def accept_cookies_current_frame(driver: webdriver.Chrome) -> bool:
    cookie_xpath = (
        "//*[(self::button or self::a or self::div or self::span) and ("
        "@role='button' or self::button or self::a"
        ") and ("
        "normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='allow cookies' or "
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'allow all cookies') or "
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'allow cookies') or "
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'accept all') or "
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'terima semua') or "
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'izinkan cookie')"
        ")]"
    )
    try:
        for btn in driver.find_elements(By.XPATH, cookie_xpath):
            if btn.is_displayed():
                driver.execute_script("arguments[0].click();", btn)
                time.sleep(1.2)
                return True
    except Exception:
        pass
    return False


def accept_cookies_recursive(
    driver: webdriver.Chrome, max_depth: int = 3, depth: int = 0
) -> bool:
    if accept_cookies_current_frame(driver):
        return True
    if depth >= max_depth:
        return False
    for frame in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            driver.switch_to.frame(frame)
            if accept_cookies_recursive(driver, max_depth=max_depth, depth=depth + 1):
                driver.switch_to.default_content()
                return True
            driver.switch_to.parent_frame()
        except Exception:
            try:
                driver.switch_to.parent_frame()
            except Exception:
                pass
    return False


def wait_for_blogger_login(
    driver: webdriver.Chrome, blog_id: str, wait_seconds: int = 90
) -> None:
    end_time = time.time() + wait_seconds
    while time.time() < end_time:
        driver.switch_to.default_content()
        accept_cookies_recursive(driver, max_depth=2)
        url = driver.current_url.lower()
        if "accounts.google.com" in url or "servicelogin" in url:
            print("[INFO] Silakan login akun Google di jendela Chrome...")
            time.sleep(3)
            continue
        if f"/blog/posts/{blog_id}" in url or "blogger.com/blog/" in url:
            return
        time.sleep(2)
    raise RuntimeError(f"Login Blogger timeout. URL terakhir: {driver.current_url}")


# ---------------------------------------------------------------------------
# EDITOR HELPERS
# ---------------------------------------------------------------------------
def is_html_view_active(driver: webdriver.Chrome) -> bool:
    return bool(
        driver.execute_script(
            """
            const isVisible = (el) => {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || s.opacity === '0') return false;
                const r = el.getBoundingClientRect();
                return r.width > 50 && r.height > 50;
            };
            const cm = document.querySelector('.CodeMirror');
            if (cm && cm.CodeMirror && isVisible(cm)) return true;
            for (const ta of document.querySelectorAll('textarea')) {
                if (isVisible(ta)) return true;
            }
            return false;
            """
        )
    )


def ensure_html_view(driver: webdriver.Chrome) -> None:
    if is_html_view_active(driver):
        return
    try:
        for vb in driver.find_elements(
            By.CSS_SELECTOR,
            'div[aria-label*="view" i], div[aria-label*="tampilan" i], div[data-tooltip*="view" i]',
        ):
            if vb.is_displayed():
                driver.execute_script("arguments[0].click();", vb)
                time.sleep(1)
                break
        for opt in driver.find_elements(
            By.XPATH,
            "//*[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'html view') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'tampilan html')]",
        ):
            if opt.is_displayed():
                driver.execute_script("arguments[0].click();", opt)
                time.sleep(1.5)
                break
    except Exception:
        pass


def clear_editor_content(driver: webdriver.Chrome) -> None:
    driver.switch_to.default_content()
    ensure_html_view(driver)
    driver.execute_script(
        """
        const cm = document.querySelector('.CodeMirror');
        if (cm && cm.CodeMirror) {
            cm.CodeMirror.setValue('');
            cm.CodeMirror.save();
            return;
        }
        const tas = Array.from(document.querySelectorAll('textarea'));
        const ta = tas.find(el => {
            const r = el.getBoundingClientRect();
            return r.width > 50 && r.height > 50;
        }) || tas[0];
        if (ta) {
            ta.value = '';
            ta.dispatchEvent(new Event('input', { bubbles: true }));
            ta.dispatchEvent(new Event('change', { bubbles: true }));
        }
        """
    )


def paste_html_to_editor(driver: webdriver.Chrome, html_content: str) -> None:
    driver.switch_to.default_content()
    ensure_html_view(driver)
    injected = driver.execute_script(
        """
        const content = arguments[0];
        const cm = document.querySelector('.CodeMirror');
        if (cm && cm.CodeMirror) {
            cm.CodeMirror.setValue(content);
            cm.CodeMirror.save();
            return 'codemirror';
        }
        const tas = Array.from(document.querySelectorAll('textarea'));
        const ta = tas.find(el => {
            const r = el.getBoundingClientRect();
            return r.width > 50 && r.height > 50;
        }) || tas[0];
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
    if not injected:
        raise RuntimeError("Editor HTML (CodeMirror / textarea) tidak ditemukan.")
    print(f"[OK] HTML di-paste ke editor ({injected}).")


# ---------------------------------------------------------------------------
# DRAFT REUSE & NEW POST (NO SCROLL)
# ---------------------------------------------------------------------------
def try_open_existing_draft(driver: webdriver.Chrome) -> bool:
    """
    Langsung ambil URL edit Draft pertama dari halaman ?q=status%3Adraft
    lalu navigasi dengan driver.get(href) — tanpa scroll naik-turun.
    """
    driver.switch_to.default_content()
    time.sleep(1.5)

    links = driver.execute_script(
        """
        const out = [];
        for (const a of document.querySelectorAll('a[href*="/blog/post/edit/"]')) {
            const href = a.href || '';
            if (href.includes('/blog/post/edit/')) {
                out.push(href);
            }
        }
        return out;
        """
    ) or []

    if links:
        target_url = links[0]
        driver.get(target_url)
        time.sleep(2.5)
        if "/blog/post/edit/" in driver.current_url:
            print(f"[OK] Draft dibuka langsung: {driver.current_url}")
            return True

    for el in driver.find_elements(By.CSS_SELECTOR, "a[href*='/blog/post/edit/']"):
        try:
            href = (el.get_attribute("href") or "").strip()
            if "/blog/post/edit/" in href:
                driver.get(href)
                time.sleep(2.5)
                if "/blog/post/edit/" in driver.current_url:
                    print(f"[OK] Draft dibuka langsung: {driver.current_url}")
                    return True
        except Exception:
            continue

    return False


def click_new_post_button(driver: webdriver.Chrome, timeout: int = 30) -> None:
    end_time = time.time() + timeout
    selectors = [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Create New Post"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Create New Post"]'),
        (By.CSS_SELECTOR, 'div[role="button"][jsname="UOx8F"]'),
        (
            By.XPATH,
            "//span[contains(@class,'MIJMVe') and normalize-space(.)='New Post']/ancestor::div[@role='button'][1]",
        ),
        (
            By.XPATH,
            "//div[@role='button' and (contains(@aria-label,'Create New Post') or contains(@aria-label,'Postingan Baru') or contains(@aria-label,'Buat postingan baru'))]",
        ),
    ]
    while time.time() < end_time:
        for by, loc in selectors:
            for el in driver.find_elements(by, loc):
                try:
                    if not el.is_displayed():
                        continue
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
                    time.sleep(0.3)
                    try:
                        el.click()
                    except Exception:
                        driver.execute_script("arguments[0].click();", el)
                    time.sleep(2.5)
                    if "/blog/post/edit/" in driver.current_url or "post/create" in driver.current_url:
                        print("[OK] Halaman New Post terbuka.")
                        return
                except Exception:
                    continue
        time.sleep(1)
    raise RuntimeError(f"Tombol Create New Post tidak bisa diklik. URL: {driver.current_url}")


def open_existing_draft_or_create_new(driver: webdriver.Chrome, timeout: int = 30) -> bool:
    if try_open_existing_draft(driver):
        time.sleep(1.5)
        clear_editor_content(driver)
        print("[OK] Draft lama dikosongkan.")
        return True
    print("[INFO] Tidak ada Draft tersisa, membuat New Post...")
    click_new_post_button(driver, timeout=timeout)
    return False


# ---------------------------------------------------------------------------
# UPLOAD IMAGE -> ORIGINAL SIZE -> CUT HTML -> HTTPS FULL URL
# ---------------------------------------------------------------------------
def open_upload_from_computer(driver: webdriver.Chrome) -> None:
    driver.switch_to.default_content()
    try:
        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
        time.sleep(0.4)
    except Exception:
        pass

    if driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]'):
        return

    for by, loc in [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Insert image"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Insert image"]'),
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Sisipkan gambar"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Sisipkan gambar"]'),
        (By.CSS_SELECTOR, '[aria-label*="image" i][role="button"]'),
    ]:
        clicked = False
        for el in driver.find_elements(by, loc):
            try:
                if el.is_displayed():
                    driver.execute_script("arguments[0].click();", el)
                    clicked = True
                    time.sleep(1.5)
                    break
            except Exception:
                continue
        if clicked:
            break

    for by, loc in [
        (By.CSS_SELECTOR, 'div[data-command="imageUploadPickerV2"]'),
        (By.CSS_SELECTOR, 'span[role="menuitem"][aria-label="Upload from computer"]'),
        (By.CSS_SELECTOR, 'span[role="menuitem"][aria-label="Upload dari komputer"]'),
        (
            By.XPATH,
            "//span[@role='menuitem' and (contains(normalize-space(.), 'Upload from computer') or contains(normalize-space(.), 'Upload dari komputer'))]",
        ),
    ]:
        try:
            item = WebDriverWait(driver, 6).until(EC.element_to_be_clickable((by, loc)))
            try:
                item.click()
            except Exception:
                driver.execute_script("arguments[0].click();", item)
            print("[OK] Menu Upload from computer diklik.")
            time.sleep(2.5)
            return
        except Exception:
            continue
    print("[PERINGATAN] Menu Upload from computer belum terklik.")


def _find_file_input_recursive(driver: webdriver.Chrome, max_depth: int = 3, depth: int = 0):
    accept_cookies_current_frame(driver)
    inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]')
    if inputs:
        return inputs[-1]
    if depth >= max_depth:
        return None
    for frame in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            driver.switch_to.frame(frame)
            found = _find_file_input_recursive(driver, max_depth=max_depth, depth=depth + 1)
            if found is not None:
                return found
            driver.switch_to.parent_frame()
        except Exception:
            try:
                driver.switch_to.parent_frame()
            except Exception:
                pass
    return None


def wait_for_file_input_any_frame(driver: webdriver.Chrome, timeout: int = 25):
    end_time = time.time() + timeout
    while time.time() < end_time:
        driver.switch_to.default_content()
        found = _find_file_input_recursive(driver, max_depth=3, depth=0)
        if found is not None:
            return found
        time.sleep(1.5)
    driver.switch_to.default_content()
    return None


def wait_and_select_original_size(driver: webdriver.Chrome, timeout: int = 120) -> bool:
    print("[INFO] Menunggu dialog 'Choose a layout.' (timeout 120s)...")
    end_time = time.time() + timeout
    orig_xpaths = [
        "//label[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'original size')]",
        "//label[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'ukuran asli')]",
        "//*[@role='radio' and (contains(translate(@aria-label, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'original size') or contains(translate(@aria-label, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'ukuran asli'))]",
        "//*[(self::div or self::span or self::label) and (normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='original size' or normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='ukuran asli')]",
    ]
    ok_xpaths = [
        "//div[@role='button' and (normalize-space(.)='OK' or normalize-space(.)='Ok')]",
        "//button[normalize-space(.)='OK' or normalize-space(.)='Ok']",
    ]
    while time.time() < end_time:
        driver.switch_to.default_content()
        clicked_orig = False
        for xp in orig_xpaths:
            for el in driver.find_elements(By.XPATH, xp):
                try:
                    if el.is_displayed():
                        driver.execute_script("arguments[0].click();", el)
                        clicked_orig = True
                        time.sleep(0.8)
                        break
                except Exception:
                    continue
            if clicked_orig:
                break
        if clicked_orig:
            for xp in ok_xpaths:
                for btn in driver.find_elements(By.XPATH, xp):
                    try:
                        if btn.is_displayed():
                            driver.execute_script("arguments[0].click();", btn)
                            print("[OK] Original size + OK diklik.")
                            time.sleep(2)
                            return True
                    except Exception:
                        continue
        time.sleep(1.5)
    print("[INFO] Dialog 'Choose a layout.' tidak muncul dalam waktu tunggu.")
    return False


def cut_editor_html_and_extract_url(driver: webdriver.Chrome, timeout: int = 35) -> str:
    ensure_html_view(driver)
    end_time = time.time() + timeout
    raw_html = ""
    while time.time() < end_time:
        raw_html = driver.execute_script(
            """
            const cm = document.querySelector('.CodeMirror');
            if (cm && cm.CodeMirror) return cm.CodeMirror.getValue() || '';
            const tas = Array.from(document.querySelectorAll('textarea'));
            const ta = tas.find(el => {
                const r = el.getBoundingClientRect();
                return r.width > 50 && r.height > 50;
            }) || tas[0];
            return ta ? (ta.value || '') : '';
            """
        ) or ""
        if "googleusercontent.com" in raw_html:
            clear_editor_content(driver)
            print("[OK] HTML gambar di-CUT dari editor Blogger.")
            break
        time.sleep(1.5)

    if not raw_html or "googleusercontent.com" not in raw_html:
        raise RuntimeError("Timeout: URL googleusercontent.com tidak muncul di editor.")

    m_href = re.search(
        r'href=["\'](https://[a-zA-Z0-9._-]*googleusercontent\.com/[^"\']+)["\']',
        raw_html,
    )
    if m_href:
        return validate_no_base64_image(m_href.group(1))

    m_src = re.search(
        r'src=["\'](https://[a-zA-Z0-9._-]*googleusercontent\.com/[^"\']+)["\']',
        raw_html,
    )
    if m_src:
        return validate_no_base64_image(m_src.group(1))

    raise RuntimeError("Tidak ditemukan URL HTTPS googleusercontent.com valid.")


def upload_image_and_cut_https_url(
    driver: webdriver.Chrome, image_path: Path, timeout: int = 120
) -> str:
    open_upload_from_computer(driver)
    file_input = wait_for_file_input_any_frame(driver, timeout=25)
    if file_input is None:
        raise RuntimeError("input[type=file] tidak ditemukan di halaman maupun iframe.")
    file_input.send_keys(str(image_path.resolve()))
    driver.switch_to.default_content()
    print(f"[INFO] Mengunggah gambar: {image_path.name}")
    wait_and_select_original_size(driver, timeout=timeout)
    return cut_editor_html_and_extract_url(driver, timeout=35)


# ---------------------------------------------------------------------------
# FORM FILLING: TITLE, LABEL (CATEGORY ONLY), DESCRIPTION
# ---------------------------------------------------------------------------
def fill_post_title(driver: webdriver.Chrome, title: str) -> None:
    driver.switch_to.default_content()
    for sel in [
        'input[aria-label="Title"]',
        'input[aria-label="Judul"]',
        'input[placeholder="Title"]',
        'input[placeholder="Judul"]',
    ]:
        for el in driver.find_elements(By.CSS_SELECTOR, sel):
            if el.is_displayed():
                el.click()
                el.send_keys(Keys.CONTROL, "a")
                el.send_keys(Keys.BACKSPACE)
                el.send_keys(title)
                print(f"[OK] Judul diisi: {title}")
                return
    raise RuntimeError("Kolom Judul (Title) tidak ditemukan di editor Blogger.")


def fill_post_labels(driver: webdriver.Chrome, category_only: str) -> None:
    """Isi kolom Labels HANYA dengan kategori produk saja."""
    label_str = str(category_only or "").strip()
    if not label_str:
        return
    driver.switch_to.default_content()
    selectors = [
        'textarea[aria-label="Separate labels by commas"]',
        'input[aria-label="Separate labels by commas"]',
        'textarea[aria-label*="labels by commas" i]',
        'input[aria-label*="labels by commas" i]',
        'textarea[aria-label*="label dengan koma" i]',
        'input[aria-label*="label dengan koma" i]',
    ]
    label_el = None
    for sel in selectors:
        for el in driver.find_elements(By.CSS_SELECTOR, sel):
            if el.is_displayed():
                label_el = el
                break
        if label_el:
            break

    if not label_el:
        for t in driver.find_elements(
            By.XPATH,
            "//*[@role='button' or self::div or self::span][normalize-space(.)='Labels' or normalize-space(.)='Label']",
        ):
            if t.is_displayed():
                driver.execute_script("arguments[0].click();", t)
                time.sleep(0.8)
                break
        for sel in selectors:
            for el in driver.find_elements(By.CSS_SELECTOR, sel):
                if el.is_displayed():
                    label_el = el
                    break
            if label_el:
                break

    if label_el:
        label_el.click()
        label_el.send_keys(Keys.CONTROL, "a")
        label_el.send_keys(Keys.BACKSPACE)
        label_el.send_keys(label_str)
        label_el.send_keys(Keys.ENTER)
        print(f"[OK] Label (kategori saja) diisi: {label_str}")
        time.sleep(0.5)
    else:
        print("[PERINGATAN] Kolom Labels tidak ditemukan.")


def fill_search_description(driver: webdriver.Chrome, description: str) -> None:
    if not description:
        return
    driver.switch_to.default_content()
    try:
        for t in driver.find_elements(
            By.XPATH,
            "//div[@role='button' or self::span or self::div]"
            "[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'search description') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'deskripsi penelusuran')]",
        ):
            if t.is_displayed():
                driver.execute_script("arguments[0].click();", t)
                time.sleep(0.8)
                break
        for sel in [
            'textarea[aria-label*="Search description" i]',
            'textarea[aria-label*="Deskripsi penelusuran" i]',
            'textarea[maxlength="150"]',
        ]:
            for el in driver.find_elements(By.CSS_SELECTOR, sel):
                if el.is_displayed():
                    el.click()
                    el.send_keys(Keys.CONTROL, "a")
                    el.send_keys(description[:150])
                    print("[OK] Search Description diisi.")
                    return
    except Exception:
        pass


# ---------------------------------------------------------------------------
# LIVE PERMALINK & SCHEMA URL SYNC
# ---------------------------------------------------------------------------
def get_live_permalink_url(driver: webdriver.Chrome, fallback_slug: str = "") -> str:
    driver.switch_to.default_content()
    pattern_url = re.compile(
        r"https://(?:www\.)?furnituresultan\.com/\d{4}/\d{2}/[a-zA-Z0-9_-]+\.html"
    )

    def _scan() -> str:
        for a in driver.find_elements(By.CSS_SELECTOR, "a[href*='furnituresultan.com']"):
            href = (a.get_attribute("href") or "").strip()
            if pattern_url.fullmatch(href):
                return href
        for m in pattern_url.findall(driver.page_source):
            if "/p/" not in m:
                return m
        return ""

    found = _scan()
    if found:
        return found

    try:
        for t in driver.find_elements(
            By.XPATH,
            "//*[@role='button' or self::div or self::span]["
            "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'permalink') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'tautan permanen')]",
        ):
            if t.is_displayed():
                driver.execute_script("arguments[0].click();", t)
                time.sleep(1.5)
                break
        found = _scan()
        if found:
            return found
    except Exception:
        pass

    if fallback_slug:
        ym = time.strftime("%Y/%m")
        return f"https://www.furnituresultan.com/{ym}/{fallback_slug}.html"
    return ""


def sync_schema_urls(html_content: str, live_url: str) -> str:
    """
    Ganti SEMUA URL postingan furnituresultan.com/YYYY/MM/apa-saja.html
    (termasuk #product dan #image-*) dengan live_url asli.
    Tidak menyentuh URL gambar googleusercontent.com, SKU, maupun judul.
    """
    if not live_url:
        return html_content

    def _repl(match: re.Match) -> str:
        suffix = match.group(1) or ""
        return f"{live_url}{suffix}"

    return re.sub(
        r"https://(?:www\.)?furnituresultan\.com/\d{4}/\d{2}/[a-zA-Z0-9_-]+\.html(#product|#image-\d+)?",
        _repl,
        html_content,
    )


def assert_html_no_base64(html_content: str) -> None:
    if not html_content:
        raise ValueError("HTML kosong!")
    low = html_content.lower()
    if "data:image" in low or "base64," in low:
        raise ValueError("DIBLOKIR: Konten HTML mengandung gambar base64!")


# ---------------------------------------------------------------------------
# PUBLISH & UPDATE
# ---------------------------------------------------------------------------
def click_publish(driver: webdriver.Chrome) -> None:
    driver.switch_to.default_content()
    pub_btn = None
    end_time = time.time() + 15
    while time.time() < end_time and pub_btn is None:
        for by, loc in [
            (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Publish" i]'),
            (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Publikasikan" i]'),
            (By.CSS_SELECTOR, 'button[aria-label*="Publish" i]'),
            (
                By.XPATH,
                "//*[@role='button' and (contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'publish') "
                "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'publikasikan'))]",
            ),
        ]:
            for el in driver.find_elements(by, loc):
                try:
                    if el.is_displayed():
                        pub_btn = el
                        break
                except Exception:
                    continue
            if pub_btn:
                break
        if not pub_btn:
            time.sleep(0.5)

    if not pub_btn:
        raise RuntimeError("Tombol Publish tidak ditemukan.")

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", pub_btn)
    time.sleep(0.5)
    try:
        pub_btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", pub_btn)
    print("[OK] Tombol Publish diklik.")
    time.sleep(2)

    confirm_xpath = (
        "//*[@role='button' or self::button]["
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'confirm') or "
        "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'konfirmasi') or "
        "normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='ok']"
    )
    end_confirm = time.time() + 12
    while time.time() < end_confirm:
        for btn in driver.find_elements(By.XPATH, confirm_xpath):
            try:
                if btn.is_displayed():
                    driver.execute_script("arguments[0].click();", btn)
                    print("[OK] Confirm Publish diklik!")
                    time.sleep(3)
                    return
            except Exception:
                continue
        time.sleep(0.5)
    print("[INFO] Dialog Confirm tidak muncul (mungkin langsung terpublikasi).")


def click_update(driver: webdriver.Chrome) -> None:
    driver.switch_to.default_content()
    upd_btn = None
    end_time = time.time() + 15
    while time.time() < end_time and upd_btn is None:
        for by, loc in [
            (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Update" i]'),
            (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Perbarui" i]'),
            (By.CSS_SELECTOR, 'button[aria-label*="Update" i]'),
            (
                By.XPATH,
                "//*[@role='button' and (contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'update') "
                "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'perbarui'))]",
            ),
        ]:
            for el in driver.find_elements(by, loc):
                try:
                    if el.is_displayed():
                        upd_btn = el
                        break
                except Exception:
                    continue
            if upd_btn:
                break
        if not upd_btn:
            time.sleep(0.5)

    if not upd_btn:
        raise RuntimeError("Tombol Update / Perbarui tidak ditemukan.")

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", upd_btn)
    time.sleep(0.5)
    try:
        upd_btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", upd_btn)
    print("[OK] Tombol Update diklik (live URL schema & judul asli tersimpan).")
    time.sleep(3)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Sultan Klasik Furniture - Blogger Auto Upload v9.2 DIRECT LIVE URL"
    )
    parser.add_argument("--profile", default=getattr(config, "ACTIVE_PROFILE_KEY", "sultan"))
    parser.add_argument("--limit", type=int, default=getattr(config, "BATCH_LIMIT", 50))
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

    images_dir = Path(getattr(config, "IMAGES_DIR", BASE_DIR / "images"))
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

    print("=" * 72)
    print(" VERSI SCRIPT  : v9.2-DIRECT-LIVE-URL (UNIVERSAL + DRAFT-REUSE + NO-SCROLL)")
    print(f" Profil aktif  : {args.profile} -> {master_dir}")
    print(f" BLOG_ID       : {blog_id}")
    print(f" Total antrian : {len(files)} gambar (ANTI-BASE64 aktif)")
    print("=" * 72)

    acquire_lock()
    run_profile = prepare_temp_profile(master_dir, args.profile)
    driver = None
    drafts_url = f"https://www.blogger.com/blog/posts/{blog_id}?q=status%3Adraft"
    sukses = 0
    gagal = 0

    try:
        driver = create_driver(run_profile, show_browser=args.show_browser)
        driver.get(drafts_url)
        time.sleep(2)
        accept_cookies_recursive(driver)
        wait_for_blogger_login(driver, blog_id, wait_seconds=args.login_wait)

        for idx, p in enumerate(files, start=1):
            print(f"\n[{idx}/{len(files)}] PROSES: {p.name}")

            if not is_driver_alive(driver):
                print("[PERINGATAN] Koneksi Chrome terputus, membuka ulang browser...")
                try:
                    driver.quit()
                except Exception:
                    pass
                cleanup_temp_profile(run_profile)
                run_profile = prepare_temp_profile(master_dir, args.profile)
                driver = create_driver(run_profile, show_browser=args.show_browser)
                driver.get(drafts_url)
                time.sleep(2.5)
                accept_cookies_recursive(driver)
                wait_for_blogger_login(driver, blog_id, wait_seconds=args.login_wait)

            try:
                if "status%3adraft" not in driver.current_url.lower():
                    driver.get(drafts_url)
                    time.sleep(2.5)
                    accept_cookies_recursive(driver)

                # 1. Buka Draft yang ada (atau buat baru) & simpan edit_url
                open_existing_draft_or_create_new(driver, timeout=30)
                time.sleep(2)
                edit_url = driver.current_url

                # 2. Upload gambar -> Original size -> OK -> CUT HTML -> URL HTTPS full
                img_url = upload_image_and_cut_https_url(driver, p, timeout=120)
                print(f"[OK] URL gambar full: {img_url}")

                # 3. Ambil kategori & nomor slug DULU agar URL asli tepat sejak awal
                raw_slug_tmp, raw_title_tmp = slug_to_title(str(p.resolve()))
                detected_tmp = detect_furniture_attributes(raw_title_tmp)
                category_only = str(detected_tmp.get("category") or "Produk").strip()

                nomor_slug = extract_number_from_filename(p.name, fallback=len(history) + 1)
                short_title = f"{category_only} {nomor_slug}"
                expected_slug = slugify_clean(short_title)
                ym = time.strftime("%Y/%m")
                expected_live_url = f"https://www.furnituresultan.com/{ym}/{expected_slug}.html"

                # 4. Bangun HTML produk LANGSUNG dengan post_url=expected_live_url
                post_data = build_pdp_html(
                    img_url=img_url,
                    filename_or_path=str(p.resolve()),
                    post_url=expected_live_url,
                    price=123,
                )
                assert_html_no_base64(post_data["html"])
                synced_html = sync_schema_urls(post_data["html"], expected_live_url)

                # --- TAHAP 1: Publish dengan judul pendek "{Kategori} {Nomor}" + URL schema sudah benar ---
                print(f"[TAHAP 1] Publish kunci URL: {short_title} -> {expected_live_url}")
                fill_post_title(driver, short_title)
                fill_post_labels(driver, category_only)
                fill_search_description(driver, post_data["description"])
                paste_html_to_editor(driver, synced_html)
                click_publish(driver)

                # --- TAHAP 2: Buka ulang edit_url -> cek live permalink -> sinkron ulang & ganti judul asli -> Update ---
                print(f"[TAHAP 2] Update judul asli: {post_data['title']}")
                driver.get(edit_url)
                time.sleep(3.5)

                live_url = get_live_permalink_url(driver, fallback_slug=expected_slug)
                final_html = sync_schema_urls(synced_html, live_url)
                if live_url != expected_live_url:
                    print(f"[INFO] Live URL berbeda ({live_url}), menyinkronkan ulang schema...")
                    paste_html_to_editor(driver, final_html)

                GENERATED_HTML_DIR.mkdir(parents=True, exist_ok=True)
                out_file = GENERATED_HTML_DIR / f"{post_data['slug']}.html"
                out_file.write_text(final_html, encoding="utf-8")

                fill_post_title(driver, post_data["title"])
                fill_post_labels(driver, category_only)
                click_update(driver)

                history.add(p.name)
                save_history(history)
                sukses += 1
                print(
                    f"[SELESAI] Kategori: {category_only} | Live URL: {live_url} | Judul: {post_data['title']}"
                )
                time.sleep(2)

            except Exception as err:
                gagal += 1
                print(f"[GAGAL] {p.name} -> {err}")
                try:
                    if is_driver_alive(driver):
                        driver.switch_to.default_content()
                        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                        driver.get(drafts_url)
                        time.sleep(3)
                except Exception:
                    pass

        print("\n" + "=" * 72)
        print(f" REKAP: {sukses} berhasil, {gagal} gagal dari {len(files)} gambar.")
        print("=" * 72)
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass
        cleanup_temp_profile(run_profile)
        release_lock()


if __name__ == "__main__":
    main()