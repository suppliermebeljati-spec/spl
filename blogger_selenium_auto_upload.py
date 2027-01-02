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
from local_seo_builder import build_pdp_html, validate_no_base64_image


BASE_DIR = Path(__file__).resolve().parent
HISTORY_FILE = BASE_DIR / "upload_history.json"
LOCK_FILE = getattr(config, "LOCK_FILE", BASE_DIR / "upload.lock")
GENERATED_HTML_DIR = BASE_DIR / "generated_html"


def acquire_lock() -> None:
    if LOCK_FILE.exists():
        print(f"[PERINGATAN] File lock ditemukan ({LOCK_FILE.name}), menimpa lock lama...")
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


def slugify_simple(text: str) -> str:
    """Ubah 'Wall Panel Klasik 62' -> 'wall-panel-klasik-62'."""
    s = (text or "").lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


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
        buttons = driver.find_elements(By.XPATH, cookie_xpath)
        for btn in buttons:
            if btn.is_displayed():
                driver.execute_script("arguments[0].click();", btn)
                print(f"[OK] Tombol Allow cookies diklik: {btn.text.strip()[:40]}")
                time.sleep(1.5)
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

    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    for idx, frame in enumerate(iframes):
        try:
            driver.switch_to.frame(frame)
            if accept_cookies_recursive(driver, max_depth=max_depth, depth=depth + 1):
                print(
                    f"[INFO] Allow cookies diklik di iframe depth={depth+1} index={idx}"
                )
                driver.switch_to.default_content()
                return True
            driver.switch_to.parent_frame()
        except Exception:
            try:
                driver.switch_to.parent_frame()
            except Exception:
                pass
    return False


def assert_html_no_base64(html_content: str) -> None:
    if not html_content:
        raise ValueError("HTML kosong!")
    low = html_content.lower()
    if "data:image" in low or "base64," in low:
        raise ValueError("DIBLOKIR: Konten HTML mengandung gambar base64!")


def wait_for_blogger_login(
    driver: webdriver.Chrome, blog_id: str, wait_seconds: int = 90
) -> None:
    posts_url = f"https://www.blogger.com/blog/posts/{blog_id}"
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
    raise RuntimeError(
        f"Login Blogger timeout. URL terakhir: {driver.current_url} (target: {posts_url})"
    )


def clear_editor_content(driver: webdriver.Chrome) -> None:
    """Mengosongkan isi CodeMirror atau textarea di editor HTML Blogger."""
    ensure_html_view(driver)
    driver.execute_script(
        """
        const cmEl = document.querySelector('.CodeMirror');
        if (cmEl && cmEl.CodeMirror) {
            cmEl.CodeMirror.setValue('');
            cmEl.CodeMirror.save();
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


def try_open_existing_draft(driver: webdriver.Chrome) -> bool:
    """
    Mencari postingan berstatus 'Draft' atau 'Draf' di halaman filter Draft Blogger.
    Jika ketemu, langsung diklik agar bisa diedit menjadi postingan baru.
    """
    driver.switch_to.default_content()
    draft_xpaths = [
        "//*[(normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='draft' "
        "or normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='draf')]"
        "/ancestor::*[contains(@class,'oqIa7e') or self::li or self::div[@role='listitem']][1]",
        "//a[contains(@href,'/blog/post/edit/') and (ancestor::*[contains(., 'Draft')] or ancestor::*[contains(., 'Draf')])]",
    ]

    for xp in draft_xpaths:
        items = driver.find_elements(By.XPATH, xp)
        for item in items:
            try:
                if not item.is_displayed():
                    continue
                driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center'});", item
                )
                time.sleep(0.3)

                targets = item.find_elements(
                    By.CSS_SELECTOR, "a[href*='/blog/post/edit/'], .azat, .wCHCXe"
                )
                click_target = targets[0] if targets else item
                try:
                    click_target.click()
                except Exception:
                    try:
                        ActionChains(driver).move_to_element(click_target).click().perform()
                    except Exception:
                        driver.execute_script("arguments[0].click();", click_target)

                time.sleep(2.5)
                if "/blog/post/edit/" in driver.current_url:
                    print(
                        f"[OK] Draft ditemukan & dibuka untuk diedit ulang: {driver.current_url}"
                    )
                    return True
            except Exception:
                continue

    return False


def click_new_post_button(driver: webdriver.Chrome, timeout: int = 30) -> None:
    print(f"[DEBUG] URL sekarang: {driver.current_url}")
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
        for by, locator in selectors:
            elements = driver.find_elements(by, locator)
            for el in elements:
                try:
                    if not el.is_displayed():
                        continue
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block:'center'});", el
                    )
                    time.sleep(0.3)

                    try:
                        el.click()
                    except Exception:
                        try:
                            ActionChains(driver).move_to_element(el).click().perform()
                        except Exception:
                            driver.execute_script("arguments[0].click();", el)

                    time.sleep(2.5)
                    print(f"[DEBUG] URL setelah klik: {driver.current_url}")
                    if (
                        "/blog/post/edit/" in driver.current_url
                        or "post/create" in driver.current_url
                    ):
                        print("[OK] Berhasil masuk ke halaman New Post!")
                        return
                except Exception:
                    continue
        time.sleep(1)

    raise RuntimeError(
        f"Tombol Create New Post tidak bisa diklik. URL terakhir: {driver.current_url}"
    )


def open_existing_draft_or_create_new(
    driver: webdriver.Chrome, timeout: int = 30
) -> bool:
    """
    Cek apakah ada Draft di dashboard Blogger.
    - Jika ada: buka Draft tersebut dan kosongkan isi editor (return True).
    - Jika tidak ada: klik tombol Create New Post (return False).
    """
    if try_open_existing_draft(driver):
        time.sleep(1.5)
        clear_editor_content(driver)
        print("[OK] Isi HTML lama di dalam Draft sudah dikosongkan.")
        return True

    print("[INFO] Tidak ada Draft ditemukan, membuat postingan baru...")
    click_new_post_button(driver, timeout=timeout)
    return False


def open_upload_from_computer(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    driver.switch_to.default_content()
    try:
        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
        time.sleep(0.5)
    except Exception:
        pass

    if driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]'):
        return

    img_btn_selectors = [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Insert image"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Insert image"]'),
        (By.CSS_SELECTOR, 'div[role="button"][aria-label="Sisipkan gambar"]'),
        (By.CSS_SELECTOR, 'div[role="button"][data-tooltip="Sisipkan gambar"]'),
        (By.CSS_SELECTOR, '[aria-label*="image" i][role="button"]'),
    ]
    clicked_icon = False
    for by, locator in img_btn_selectors:
        els = driver.find_elements(by, locator)
        for el in els:
            try:
                if el.is_displayed():
                    driver.execute_script("arguments[0].click();", el)
                    clicked_icon = True
                    print("[OK] Ikon Insert image diklik.")
                    time.sleep(1.5)
                    break
            except Exception:
                continue
        if clicked_icon:
            break

    menu_selectors = [
        (By.CSS_SELECTOR, 'div[data-command="imageUploadPickerV2"]'),
        (By.CSS_SELECTOR, 'span[role="menuitem"][aria-label="Upload from computer"]'),
        (By.CSS_SELECTOR, 'span[role="menuitem"][aria-label="Upload dari komputer"]'),
        (
            By.XPATH,
            "//span[@role='menuitem' and (contains(normalize-space(.), 'Upload from computer') or contains(normalize-space(.), 'Upload dari komputer'))]",
        ),
    ]
    clicked_menu = False
    for by, locator in menu_selectors:
        try:
            menu_item = WebDriverWait(driver, 6).until(
                EC.element_to_be_clickable((by, locator))
            )
            try:
                menu_item.click()
            except Exception:
                driver.execute_script("arguments[0].click();", menu_item)
            clicked_menu = True
            print("[OK] Menu Upload from computer (imageUploadPickerV2) diklik.")
            time.sleep(2.5)
            break
        except Exception:
            continue

    if not clicked_menu:
        print("[PERINGATAN] Menu Upload from computer belum terklik.")


def _find_file_input_recursive(
    driver: webdriver.Chrome, max_depth: int = 3, depth: int = 0
):
    accept_cookies_current_frame(driver)

    inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="file"]')
    if inputs:
        return inputs[-1]

    if depth >= max_depth:
        return None

    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    for idx, frame in enumerate(iframes):
        try:
            driver.switch_to.frame(frame)
            found = _find_file_input_recursive(
                driver, max_depth=max_depth, depth=depth + 1
            )
            if found is not None:
                print(
                    f"[INFO] input[type=file] ditemukan di iframe depth={depth+1} index={idx}"
                )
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
    print("[INFO] Menunggu proses upload gambar selesai & dialog 'Choose a layout.' muncul...")
    end_time = time.time() + timeout
    layout_handled = False

    original_size_xpaths = [
        "//label[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'original size')]",
        "//label[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'ukuran asli')]",
        "//*[@role='radio' and (contains(translate(@aria-label, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'original size') or contains(translate(@aria-label, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'ukuran asli'))]",
        "//*[(self::div or self::span or self::label) and (normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='original size' or normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='ukuran asli')]",
    ]

    ok_btn_xpaths = [
        "//div[@role='button' and (normalize-space(.)='OK' or normalize-space(.)='Ok')]",
        "//button[normalize-space(.)='OK' or normalize-space(.)='Ok']",
    ]

    while time.time() < end_time:
        driver.switch_to.default_content()
        clicked_original = False
        for xp in original_size_xpaths:
            els = driver.find_elements(By.XPATH, xp)
            for el in els:
                try:
                    if el.is_displayed():
                        driver.execute_script("arguments[0].click();", el)
                        clicked_original = True
                        print("[OK] Opsi 'Original size' diklik.")
                        time.sleep(0.8)
                        break
                except Exception:
                    continue
            if clicked_original:
                break

        if clicked_original:
            for xp in ok_btn_xpaths:
                btns = driver.find_elements(By.XPATH, xp)
                for btn in btns:
                    try:
                        if btn.is_displayed():
                            driver.execute_script("arguments[0].click();", btn)
                            print("[OK] Tombol 'OK' pada 'Choose a layout.' diklik.")
                            layout_handled = True
                            time.sleep(2)
                            return True
                    except Exception:
                        continue

        time.sleep(1.5)

    if not layout_handled:
        print("[INFO] Dialog 'Choose a layout.' tidak muncul dalam waktu tunggu.")
    return layout_handled


def is_html_view_active(driver: webdriver.Chrome) -> bool:
    return bool(
        driver.execute_script(
            """
            const isVisible = (el) => {
                if (!el) return false;
                const style = window.getComputedStyle(el);
                if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
                    return false;
                }
                const rect = el.getBoundingClientRect();
                return rect.width > 50 && rect.height > 50;
            };
            const cm = document.querySelector('.CodeMirror');
            if (cm && cm.CodeMirror && isVisible(cm)) return true;
            const tas = document.querySelectorAll('textarea');
            for (const ta of tas) {
                if (isVisible(ta)) return true;
            }
            return false;
            """
        )
    )


def ensure_html_view(driver: webdriver.Chrome) -> None:
    if is_html_view_active(driver):
        print("[OK] Sudah berada di mode HTML View (tidak perlu switch).")
        return

    print("[INFO] Belum di HTML View, mencoba switch ke HTML View...")
    try:
        view_btns = driver.find_elements(
            By.CSS_SELECTOR,
            'div[aria-label*="view" i], div[aria-label*="tampilan" i], div[data-tooltip*="view" i]',
        )
        for vb in view_btns:
            if vb.is_displayed():
                driver.execute_script("arguments[0].click();", vb)
                time.sleep(1)
                break
        html_opt = driver.find_elements(
            By.XPATH,
            "//*[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'html view') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'tampilan html')]",
        )
        for opt in html_opt:
            if opt.is_displayed():
                driver.execute_script("arguments[0].click();", opt)
                time.sleep(1.5)
                break
    except Exception as e:
        print(f"[PERINGATAN] Gagal klik switch view: {e}")


def cut_editor_html_and_extract_url(driver: webdriver.Chrome, timeout: int = 30) -> str:
    ensure_html_view(driver)
    end_time = time.time() + timeout
    raw_html = ""

    while time.time() < end_time:
        raw_html = driver.execute_script(
            """
            const cmEl = document.querySelector('.CodeMirror');
            if (cmEl && cmEl.CodeMirror) {
                return cmEl.CodeMirror.getValue() || '';
            }
            const tas = Array.from(document.querySelectorAll('textarea'));
            const ta = tas.find(el => {
                const r = el.getBoundingClientRect();
                return r.width > 50 && r.height > 50;
            }) || tas[0];
            return ta ? (ta.value || '') : '';
            """
        ) or ""

        if "googleusercontent.com" in raw_html:
            driver.execute_script(
                """
                const cmEl = document.querySelector('.CodeMirror');
                if (cmEl && cmEl.CodeMirror) {
                    cmEl.CodeMirror.setValue('');
                    cmEl.CodeMirror.save();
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
            print("[OK] HTML gambar berhasil di-CUT dari editor Blogger.")
            break
        time.sleep(1.5)

    if not raw_html or "googleusercontent.com" not in raw_html:
        raise RuntimeError(
            "Timeout: HTML gambar googleusercontent.com tidak muncul di editor Blogger."
        )

    href_match = re.search(
        r'href=["\'](https://[a-zA-Z0-9._-]*googleusercontent\.com/[^"\']+)["\']',
        raw_html,
    )
    if href_match:
        return validate_no_base64_image(href_match.group(1))

    src_match = re.search(
        r'src=["\'](https://[a-zA-Z0-9._-]*googleusercontent\.com/[^"\']+)["\']',
        raw_html,
    )
    if src_match:
        return validate_no_base64_image(src_match.group(1))

    raise RuntimeError("Tidak ditemukan URL HTTPS googleusercontent.com di dalam HTML gambar.")


def upload_image_and_cut_https_url(
    driver: webdriver.Chrome, wait: WebDriverWait, image_path: Path, timeout: int = 120
) -> str:
    open_upload_from_computer(driver, wait)

    file_input = wait_for_file_input_any_frame(driver, timeout=25)
    if file_input is None:
        raise RuntimeError(
            "Elemen input[type=file] tidak ditemukan di halaman utama maupun nested iframe."
        )

    file_input.send_keys(str(image_path.resolve()))
    driver.switch_to.default_content()
    print(f"[INFO] Mengunggah gambar: {image_path.name}")

    wait_and_select_original_size(driver, timeout=timeout)
    return cut_editor_html_and_extract_url(driver, timeout=30)


def fill_post_title(driver: webdriver.Chrome, title: str) -> None:
    title_selectors = [
        'input[aria-label="Title"]',
        'input[aria-label="Judul"]',
        'input[placeholder="Title"]',
        'input[placeholder="Judul"]',
    ]
    for sel in title_selectors:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        for el in els:
            if el.is_displayed():
                el.click()
                el.send_keys(Keys.CONTROL, "a")
                el.send_keys(title)
                print(f"[OK] Judul diisi: {title}")
                return
    print("[PERINGATAN] Kolom judul tidak ditemukan.")


def fill_post_labels(driver: webdriver.Chrome, category_label: str) -> None:
    """
    Mengisi kolom 'Labels' / 'Label' di panel kanan Blogger
    HANYA dengan kategori produk saja.
    """
    label_str = str(category_label or "").strip()
    if not label_str:
        return

    driver.switch_to.default_content()
    try:
        label_input_selectors = [
            'textarea[aria-label="Separate labels by commas"]',
            'input[aria-label="Separate labels by commas"]',
            'textarea[aria-label*="labels by commas" i]',
            'input[aria-label*="labels by commas" i]',
            'textarea[aria-label*="label dengan koma" i]',
            'input[aria-label*="label dengan koma" i]',
            'textarea[placeholder*="labels" i]',
            'input[placeholder*="labels" i]',
        ]

        label_el = None
        for sel in label_input_selectors:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            for el in els:
                if el.is_displayed():
                    label_el = el
                    break
            if label_el is not None:
                break

        if label_el is None:
            toggle_xpath = (
                "//*[@role='button' or self::div or self::span]["
                "normalize-space(.)='Labels' or normalize-space(.)='Label']"
            )
            for t in driver.find_elements(By.XPATH, toggle_xpath):
                if t.is_displayed():
                    driver.execute_script("arguments[0].click();", t)
                    time.sleep(0.8)
                    break

            for sel in label_input_selectors:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                for el in els:
                    if el.is_displayed():
                        label_el = el
                        break
                if label_el is not None:
                    break

        if label_el is not None:
            label_el.click()
            label_el.send_keys(Keys.CONTROL, "a")
            label_el.send_keys(label_str)
            label_el.send_keys(Keys.ENTER)
            print(f"[OK] Label (kategori saja) diisi: {label_str}")
            time.sleep(0.5)
        else:
            print("[PERINGATAN] Kolom Labels tidak ditemukan di panel kanan.")
    except Exception as e:
        print(f"[PERINGATAN] Gagal mengisi Label: {e}")


def fill_search_description(driver: webdriver.Chrome, description: str) -> None:
    try:
        toggle_xpath = (
            "//div[@role='button' or self::span or self::div]"
            "[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'search description') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'deskripsi penelusuran')]"
        )
        toggles = driver.find_elements(By.XPATH, toggle_xpath)
        for t in toggles:
            if t.is_displayed():
                driver.execute_script("arguments[0].click();", t)
                time.sleep(0.8)
                break

        desc_selectors = [
            'textarea[aria-label*="Search description" i]',
            'textarea[aria-label*="Deskripsi penelusuran" i]',
            'textarea[maxlength="150"]',
        ]
        for sel in desc_selectors:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            for el in els:
                if el.is_displayed():
                    el.click()
                    el.send_keys(Keys.CONTROL, "a")
                    el.send_keys(description[:150])
                    print("[OK] Search Description diisi.")
                    return
    except Exception:
        pass


def get_live_permalink_url(
    driver: webdriver.Chrome, fallback_short_title: str = ""
) -> str:
    """
    1. Cari link https://www.furnituresultan.com/YYYY/MM/...html di halaman edit Blogger
       (membuka panel Permalink hanya jika belum ada link yang terlihat).
    2. Jika belum ketemu, klik panel Permalink lalu scan ulang.
    3. Jika masih kosong, bangun URL akurat dari judul sementara Tahap 1
       (contoh: 'Wall Panel Klasik 62' -> '.../2027/01/wall-panel-klasik-62.html').
    """
    driver.switch_to.default_content()
    pattern_url = re.compile(
        r"https://(?:www\.)?furnituresultan\.com/\d{4}/\d{2}/[a-zA-Z0-9_-]+\.html"
    )

    def _scan_url() -> str:
        for a in driver.find_elements(By.CSS_SELECTOR, "a[href*='furnituresultan.com']"):
            href = (a.get_attribute("href") or "").strip()
            if pattern_url.fullmatch(href):
                return href
        matches = pattern_url.findall(driver.page_source)
        for m in matches:
            if "/p/" not in m:
                return m
        return ""

    found = _scan_url()
    if found:
        return found

    try:
        toggle_xpath = (
            "//*[@role='button' or self::div or self::span]["
            "contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'permalink') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'tautan permanen')]"
        )
        for t in driver.find_elements(By.XPATH, toggle_xpath):
            if t.is_displayed():
                driver.execute_script("arguments[0].click();", t)
                time.sleep(1.5)
                break
        found = _scan_url()
        if found:
            return found
    except Exception as e:
        print(f"[PERINGATAN] Gagal klik panel Permalink: {e}")

    if fallback_short_title:
        ym = time.strftime("%Y/%m")
        return f"https://www.furnituresultan.com/{ym}/{slugify_simple(fallback_short_title)}.html"

    return ""


def replace_schema_urls(html_content: str, old_slug: str, live_url: str) -> str:
    """
    Mengganti SEMUA kemunculan URL postingan lama (.html, .html#product, .html#image-*)
    di dalam HTML schema menjadi live_url asli tanpa menyentuh URL gambar googleusercontent.com.
    """
    if not live_url:
        return html_content

    def _repl(match: re.Match) -> str:
        suffix = match.group(1) or ""
        return f"{live_url}{suffix}"

    updated = re.sub(
        r"https://(?:www\.)?furnituresultan\.com/\d{4}/\d{2}/[a-zA-Z0-9_-]+\.html(#product|#image-\d+)?",
        _repl,
        html_content,
    )
    return updated


def paste_html_to_editor(driver: webdriver.Chrome, html_content: str) -> None:
    driver.switch_to.default_content()
    ensure_html_view(driver)

    injected = driver.execute_script(
        """
        const content = arguments[0];
        const cmEl = document.querySelector('.CodeMirror');
        if (cmEl && cmEl.CodeMirror) {
            cmEl.CodeMirror.setValue(content);
            cmEl.CodeMirror.save();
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
    if injected:
        print(f"[OK] Seluruh HTML olahan berhasil di-paste lewat {injected}.")
    else:
        raise RuntimeError("Editor HTML (CodeMirror / textarea) tidak ditemukan.")


def click_publish(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    driver.switch_to.default_content()
    pub_selectors = [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Publish" i]'),
        (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Publikasikan" i]'),
        (By.CSS_SELECTOR, 'button[aria-label*="Publish" i]'),
        (
            By.XPATH,
            "//*[@role='button' and (contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'publish') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'publikasikan'))]",
        ),
    ]

    pub_btn = None
    end_time = time.time() + 15
    while time.time() < end_time and pub_btn is None:
        for by, locator in pub_selectors:
            els = driver.find_elements(by, locator)
            for el in els:
                try:
                    if el.is_displayed():
                        pub_btn = el
                        break
                except Exception:
                    continue
            if pub_btn is not None:
                break
        if pub_btn is None:
            time.sleep(0.5)

    if pub_btn is None:
        raise RuntimeError("Tombol Publish tidak ditemukan di halaman editor Blogger.")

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
        btns = driver.find_elements(By.XPATH, confirm_xpath)
        for btn in btns:
            try:
                if btn.is_displayed():
                    driver.execute_script("arguments[0].click();", btn)
                    print("[OK] Tombol konfirmasi Publish (Confirm) diklik!")
                    time.sleep(3)
                    return
            except Exception:
                continue
        time.sleep(0.5)

    print("[PERINGATAN] Tombol konfirmasi Publish tidak muncul, cek jendela browser.")


def click_update(driver: webdriver.Chrome, wait: WebDriverWait) -> None:
    """Klik tombol Update / Perbarui setelah mengganti judul ke judul asli & sinkronisasi URL schema."""
    driver.switch_to.default_content()
    upd_selectors = [
        (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Update" i]'),
        (By.CSS_SELECTOR, 'div[role="button"][aria-label*="Perbarui" i]'),
        (By.CSS_SELECTOR, 'button[aria-label*="Update" i]'),
        (
            By.XPATH,
            "//*[@role='button' and (contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'update') "
            "or contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'perbarui'))]",
        ),
    ]

    upd_btn = None
    end_time = time.time() + 15
    while time.time() < end_time and upd_btn is None:
        for by, locator in upd_selectors:
            els = driver.find_elements(by, locator)
            for el in els:
                try:
                    if el.is_displayed():
                        upd_btn = el
                        break
                except Exception:
                    continue
            if upd_btn is not None:
                break
        if upd_btn is None:
            time.sleep(0.5)

    if upd_btn is None:
        raise RuntimeError("Tombol Update / Perbarui tidak ditemukan.")

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", upd_btn)
    time.sleep(0.5)
    try:
        upd_btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", upd_btn)
    print("[OK] Tombol Update diklik (judul asli & live URL schema tersimpan).")
    time.sleep(3)


def main():
    parser = argparse.ArgumentParser(
        description="Blogger Selenium Auto Upload - v7.9 Accurate Live URL Schema + Slug Then Title + Draft Reuse"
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
    print(" VERSI SCRIPT  : v7.9-ACCURATE-LIVE-URL + DRAFT-URL + ESC-RESET + T120")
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
        wait = WebDriverWait(driver, 25)

        for idx, p in enumerate(files, start=1):
            print(f"\n[{idx}/{len(files)}] PROSES: {p.name}")
            try:
                if "status%3adraft" not in driver.current_url.lower():
                    driver.get(drafts_url)
                    time.sleep(2.5)
                    accept_cookies_recursive(driver)

                # Cek Draft dulu: jika ada pakai & kosongkan, jika tidak ada klik Create New Post
                open_existing_draft_or_create_new(driver, timeout=30)
                time.sleep(2)

                # Simpan URL halaman edit postingan ini agar mudah dibuka ulang di Tahap 2
                edit_url = driver.current_url

                img_url = upload_image_and_cut_https_url(driver, wait, p, timeout=120)
                print(f"[OK] URL HTTPS resolusi penuh: {img_url}")

                post_data = build_pdp_html(
                    img_url=img_url,
                    filename_or_path=str(p.resolve()),
                    price=123,
                )
                assert_html_no_base64(post_data["html"])

                category_only = "Wall Panel Klasik"

                # --- TAHAP 1: Judul pendek "{Kategori} {Nomor}" -> Publish untuk mengunci URL ---
                nomor_url = len(history) + 1
                short_title_for_slug = f"{category_only} {nomor_url}"
                print(f"[TAHAP 1] Set judul sementara (kunci URL): {short_title_for_slug}")

                fill_post_title(driver, short_title_for_slug)
                fill_post_labels(driver, category_only)
                fill_search_description(driver, post_data["description"])
                paste_html_to_editor(driver, post_data["html"])
                click_publish(driver, wait)

                # --- TAHAP 2: Buka ulang postingan yang sama -> ambil live URL -> sinkron schema & ganti judul asli -> Update ---
                print(f"[TAHAP 2] Membuka ulang editor untuk sinkron URL schema & ganti judul asli: {post_data['title']}")
                driver.get(edit_url)
                time.sleep(3)

                live_url = get_live_permalink_url(
                    driver, fallback_short_title=short_title_for_slug
                )
                final_html = post_data["html"]
                if live_url:
                    print(f"[OK] Live Permalink dipakai untuk schema: {live_url}")
                    final_html = replace_schema_urls(
                        final_html, post_data["slug"], live_url
                    )
                    if post_data["slug"] in final_html and live_url not in final_html:
                        print(
                            "[PERINGATAN] URL schema belum terganti, cek format HTML dari local_seo_builder."
                        )
                    paste_html_to_editor(driver, final_html)
                else:
                    print("[INFO] Live Permalink tidak terdeteksi, mempertahankan HTML awal.")

                GENERATED_HTML_DIR.mkdir(parents=True, exist_ok=True)
                out_file = GENERATED_HTML_DIR / f"{post_data['slug']}.html"
                out_file.write_text(final_html, encoding="utf-8")

                fill_post_title(driver, post_data["title"])
                click_update(driver, wait)

                history.add(p.name)
                save_history(history)
                sukses += 1
                print(
                    f"[SELESAI] URL: {live_url or short_title_for_slug} | Judul: {post_data['title']} | {out_file.name}"
                )
                time.sleep(2)

            except Exception as err:
                gagal += 1
                print(f"[GAGAL] {p.name} -> {err}")
                try:
                    driver.switch_to.default_content()
                    ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                    driver.get(drafts_url)
                    time.sleep(3.5)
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
