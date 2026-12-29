import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Dict, IO

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    NoAlertPresentException,
    TimeoutException,
    UnexpectedAlertPresentException,
    WebDriverException,
)

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from seo_copywriting_engine import render_html
from config import (
    BLOG_ID,
    HEADLESS,
    IMAGES_DIR,
    LOCK_FILE,
    MASTER_PROFILES,
    PLAN_JSON_PATH,
    TEMP_PROFILE_ROOT,
)

CLEANUP_NAMES = {"SingletonLock", "SingletonCookie", "SingletonSocket", "DevToolsActivePort"}
TITLE_SELECTORS = [
    "input[aria-label='Title']",
    "input[aria-label='Judul']",
    "input[aria-label*='Title']",
    "input[aria-label*='Judul']",
    "input[placeholder*='Title']",
    "input[placeholder*='Judul']",
]

HISTORY_PATH = LOCK_FILE.parent / "upload_history.json"
# Tidak peka huruf besar/kecil; hanya teks pendek agar judul postingan tidak ikut cocok.
FIND_NEW_POST_JS = r"""
const re = /(new post|create (a )?(new )?post|postingan baru|buat (sebuah )?(postingan|entri)|entri baru)/i;
return [...document.querySelectorAll('button, [role="button"], a')].find(e => {
    if (!e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') return false;
    if ((e.getAttribute('href') || '').includes('/post/edit/')) return false;
    return [e.getAttribute('aria-label'), e.innerText].some(t => {
        t = (t || '').replace(/\\s+/g, ' ').trim();
        return t.length <= 40 && re.test(t);
    });
}) || null;
"""
VIEW_MENU_XPATHS = [
    "//button[contains(@aria-label,'Compose') or contains(@aria-label,'Tulis') or contains(@aria-label,'View') or contains(@aria-label,'Tampilan')]",
    "//*[@role='button' and (contains(@aria-label,'Compose') or contains(@aria-label,'Tulis'))]",
]
HTML_OPTION_XPATHS = [
    "//button[contains(., 'HTML')]",
    "//div[@role='button' and contains(., 'HTML')]",
    "//span[normalize-space()='HTML']/ancestor::*[@role='button' or self::button][1]",
    "//li[contains(., 'HTML')]//*[self::button or self::a or @role='menuitem'][1]",
]
COMPOSE_OPTION_XPATHS = [
    "//button[contains(., 'Compose') or contains(., 'Tampilan menulis') or contains(., 'Tulis')]",
    "//div[@role='button' and (contains(., 'Compose') or contains(., 'Tampilan menulis') or contains(., 'Tulis'))]",
    "//span[normalize-space()='Compose view' or normalize-space()='Tampilan menulis']/ancestor::*[@role='button' or self::button][1]",
    "//li[contains(., 'Compose') or contains(., 'Tampilan menulis')]//*[self::button or self::a or @role='menuitem'][1]",
]

IMAGE_BUTTON_SELECTORS = [
    "button[aria-label*='Insert image']",
    "button[aria-label*='Sisipkan gambar']",
    "div[role='button'][aria-label*='Insert image']",
    "div[role='button'][aria-label*='Sisipkan gambar']",
]
UPLOAD_OPTION_XPATHS = [
    "[data-command='imageUploadPickerV2']",
    "span[role='menuitem'][aria-label='Upload from computer']",
    "span[role='menuitem'][aria-label='Upload dari komputer']",
    "//div[@data-command='imageUploadPickerV2']",
    "//span[@role='menuitem' and (@aria-label='Upload from computer' or @aria-label='Upload dari komputer')]",
    "//div[contains(@class,'jO7h3c') and (normalize-space()='Upload from computer' or normalize-space()='Upload dari komputer')]",
]
SELECT_IMAGE_XPATHS = [
    "//*[(self::button or @role='button') and (normalize-space()='Select' or normalize-space()='Pilih' or normalize-space()='Add selected' or normalize-space()='Insert' or normalize-space()='Sisipkan')]",
]
LABEL_SELECTORS = [
    "textarea[aria-label*='label' i]",
    "input[aria-label*='label' i]",
]
PERMALINK_SELECTORS = [
    "input[aria-label*='permalink' i]",
    "textarea[aria-label*='permalink' i]",
    "input[placeholder*='permalink' i]",
]
PERMALINK_RADIO_XPATHS = [
    "//label[contains(.,'Custom Permalink') or contains(.,'Permalink khusus')]",
    "//span[contains(.,'Custom Permalink')]",
]
PUBLISH_XPATHS = [
    "//*[(self::button or @role='button') and (@aria-label='Publish' or @aria-label='Publikasikan' or normalize-space()='Publish' or normalize-space()='Publikasikan')]",
]
CONFIRM_XPATHS = [
    "//*[(self::button or @role='button') and (normalize-space()='Confirm' or normalize-space()='Konfirmasi')]",
]


class SessionError(RuntimeError):
    """Login Blogger bermasalah: semua item pasti gagal, jadi batch dihentikan."""


def get_profile_rotation_order(start_profile: str) -> list:
    """Kembalikan urutan profil Chrome mulai dari profil aktif lalu ke profil lainnya."""
    keys = list(MASTER_PROFILES.keys())
    if start_profile in keys:
        idx = keys.index(start_profile)
        return keys[idx:] + keys[:idx]
    return keys


def is_limit_or_session_block(text: str) -> bool:
    low = (text or "").lower()
    markers = (
        "limit",
        "quota",
        "too many",
        "try again later",
        "temporarily unavailable",
        "sessionerror",
        "belum login",
        "accounts.google.com",
        "servicelogin",
        "no such window",
        "target window already closed",
    )
    return any(m in low for m in markers)


def acquire_lock(profile_key: str, timeout_sec: int = 10) -> IO:
    """Lock tingkat OS: atomik, dan otomatis lepas walau proses crash."""
    lock_path = LOCK_FILE.parent / f"upload_{profile_key}.lock"
    handle = open(lock_path, "a")
    deadline = time.time() + timeout_sec
    while True:
        try:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except OSError:
            if time.time() >= deadline:
                handle.close()
                raise RuntimeError(f"Profil '{profile_key}' sedang dipakai proses lain ({lock_path.name}).")
            time.sleep(1)


def accept_alert_if_present(driver: webdriver.Chrome) -> None:
    """Tutup alert 'unsaved changes' jika muncul agar Selenium tidak crash."""
    try:
        alert = driver.switch_to.alert
        text = alert.text
        alert.accept()
        print(f"[ALERT] Menutup alert otomatis: {text}")
        time.sleep(0.5)
    except NoAlertPresentException:
        pass
    except Exception:
        pass


def find_visible(driver: webdriver.Chrome, selectors, timeout: float = 0):
    """Elemen pertama yang tampil & aktif, sesuai urutan prioritas selector. None jika tidak ada."""
    deadline = time.time() + timeout
    while True:
        for sel in selectors:
            by = By.XPATH if sel.startswith("//") else By.CSS_SELECTOR
            try:
                for el in driver.find_elements(by, sel):
                    if el.is_displayed() and el.is_enabled():
                        return el
            except UnexpectedAlertPresentException:
                accept_alert_if_present(driver)
            except WebDriverException:
                continue  # elemen keburu di-render ulang
        if time.time() >= deadline:
            return None
        time.sleep(0.25)


def js_click(driver: webdriver.Chrome, el) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", el)


def click_first(driver: webdriver.Chrome, selectors, timeout: float = 0) -> bool:
    el = find_visible(driver, selectors, timeout)
    if el is None:
        return False
    js_click(driver, el)
    return True


def replace_text(el, text: str) -> None:
    el.click()
    el.send_keys(Keys.CONTROL, "a")
    el.send_keys(Keys.BACKSPACE)
    el.send_keys(text)


def prepare_isolated_profile(master_profile: Path) -> Path:
    if not master_profile.exists():
        raise FileNotFoundError(f"Profil Chrome master tidak ditemukan: {master_profile}")
    TEMP_PROFILE_ROOT.mkdir(parents=True, exist_ok=True)
    run_profile = TEMP_PROFILE_ROOT / f"run_{os.getpid()}_{uuid.uuid4().hex[:6]}"
    try:
        shutil.copytree(
            master_profile,
            run_profile,
            ignore=shutil.ignore_patterns("Cache*", "Code Cache*", "GPUCache*", *CLEANUP_NAMES),
        )
    except Exception:
        shutil.rmtree(run_profile, ignore_errors=True)
        raise
    return run_profile


def create_driver(profile_dir: Path, headless: bool = True) -> webdriver.Chrome:
    # Port debugging diatur otomatis oleh ChromeDriver, tidak perlu dicari manual.
    opts = Options()
    for arg in (
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--window-size=1440,900",
    ):
        opts.add_argument(arg)
    if headless:
        opts.add_argument("--headless=new")
    return webdriver.Chrome(options=opts)


def wait_for_blogger_session(driver: webdriver.Chrome, timeout_sec: int = 90) -> None:
    deadline = time.time() + timeout_sec
    notified = False
    while time.time() < deadline:
        accept_alert_if_present(driver)
        current = driver.current_url
        if "blogger.com/blog/" in current and "accounts.google.com" not in current:
            return
        if ("accounts.google.com" in current or "ServiceLogin" in current) and not notified:
            print("[WAIT] Menunggu validasi login akun Google di Chrome... Selesaikan verifikasi jika diminta.")
            notified = True
        time.sleep(2)
    raise SessionError(
        f"Profil Chrome belum login Blogger setelah {timeout_sec}s (URL: {driver.current_url}). "
        "Jalankan 2_LOGIN_PROFIL.bat sultan, pastikan masuk dashboard Blogger, lalu tutup Chrome."
    )


def open_new_post_editor(driver: webdriver.Chrome, blog_id: str, login_wait: int = 90) -> None:
    accept_alert_if_present(driver)
    driver.get(f"https://www.blogger.com/blog/posts/{blog_id}")
    accept_alert_if_present(driver)
    wait_for_blogger_session(driver, timeout_sec=login_wait)
    if is_editor_url(driver.current_url):
        return

    # Hanya tombol New Post, bukan link /post/edit/ (itu postingan lama).
    try:
        button = WebDriverWait(driver, 30).until(lambda d: d.execute_script(FIND_NEW_POST_JS))
    except TimeoutException:
        raise SessionError(f"Tombol New Post tidak ditemukan. {save_diagnostics(driver)}")
    try:
        button.click()  # klik asli; JS click hanya cadangan
    except WebDriverException:
        js_click(driver, button)
    try:
        WebDriverWait(driver, 25).until(
            lambda d: is_editor_url(d.current_url) or find_visible(d, TITLE_SELECTORS)
        )
    except TimeoutException:
        raise SessionError(f"New Post diklik tetapi editor tidak terbuka. {save_diagnostics(driver)}")


def save_diagnostics(driver: webdriver.Chrome) -> str:
    """Simpan screenshot dan daftar tombol untuk dianalisis."""
    driver.switch_to.default_content()
    shot = LOCK_FILE.parent / "debug_blogger.png"
    info = LOCK_FILE.parent / "debug_blogger.txt"
    driver.save_screenshot(str(shot))
    buttons = driver.execute_script(
        "return [...document.querySelectorAll('button, [role=button]')]"
        ".filter(e => e.getClientRects().length)"
        ".map(e => (e.getAttribute('aria-label') || '') + ' | ' + (e.innerText || '').slice(0, 60))"
        ".concat([...document.querySelectorAll('input, textarea')].map(e => e.tagName + ' ' + (e.getAttribute('aria-label') || e.type)),"
        " [...document.querySelectorAll('iframe')].map(f => 'IFRAME ' + f.src.split('?')[0]))"
    )
    info.write_text("\n".join([driver.current_url, *buttons]), encoding="utf-8")
    return f"Lihat {shot.name} dan {info.name}."


def is_editor_url(url: str) -> bool:
    return "/post/edit/" in url or "/post/create/" in url


def load_history(blog_id: str) -> Dict[str, str]:
    if not HISTORY_PATH.exists():
        return {}
    # File rusak sengaja dibiarkan error: menganggapnya kosong akan membuat postingan ganda.
    return json.loads(HISTORY_PATH.read_text(encoding="utf-8")).get(blog_id, {})


def save_history(blog_id: str, key: str, status: str) -> None:
    data = json.loads(HISTORY_PATH.read_text(encoding="utf-8")) if HISTORY_PATH.exists() else {}
    data.setdefault(blog_id, {})[key] = status
    tmp = HISTORY_PATH.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, HISTORY_PATH)


def item_key(item: Dict[str, Any]) -> str:
    return str(item.get("code") or item["sku"])


def dismiss_overlays(driver: webdriver.Chrome) -> None:
    accept_alert_if_present(driver)
    for xp in (
        "//button[normalize-space()='Got it' or normalize-space()='Oke' or normalize-space()='OK']",
        "//button[@aria-label='Close' or @aria-label='Tutup']",
    ):
        try:
            click_first(driver, [xp])
        except WebDriverException:
            pass


def fill_title_safely(driver: webdriver.Chrome, title: str) -> None:
    target = find_visible(driver, TITLE_SELECTORS, timeout=25)
    if target is None:
        raise RuntimeError("Kolom judul tidak ditemukan.")
    try:
        replace_text(target, title)
    except WebDriverException:
        driver.execute_script(
            "arguments[0].focus(); arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            target,
            title,
        )


def is_html_mode_active(driver: webdriver.Chrome) -> bool:
    return find_visible(driver, [".CodeMirror", "textarea[aria-label*='HTML']"]) is not None


def switch_to_html_editor(driver: webdriver.Chrome, retries: int = 3) -> bool:
    for _ in range(retries):
        try:
            if is_html_mode_active(driver):
                return True
            click_first(driver, VIEW_MENU_XPATHS, timeout=3)
            if click_first(driver, HTML_OPTION_XPATHS, timeout=3):
                WebDriverWait(driver, 5).until(is_html_mode_active)
                return True
        except TimeoutException:
            pass
        except WebDriverException:
            accept_alert_if_present(driver)
    return is_html_mode_active(driver)


def fill_html_body(driver: webdriver.Chrome, html_content: str) -> None:
    accept_alert_if_present(driver)
    ok = driver.execute_script(
        """
        const el = [...document.querySelectorAll('.CodeMirror')].find(e => e.getClientRects().length);
        if (!el) return false;
        const cm = el.CodeMirror;
        cm.setValue(arguments[0]);
        cm.save();
        cm.focus();
        cm.setCursor(cm.lineCount(), 0);
        return cm.getValue().length > 0;
        """,
        html_content,
    )
    if not ok:
        raise RuntimeError("Editor HTML tidak ditemukan.")
    ActionChains(driver).send_keys(Keys.ENTER).perform()  # ketikan asli agar Blogger menyimpan
    time.sleep(1)


def resolve_image_paths(item: Dict[str, Any]) -> list:
    base = Path(__file__).resolve().parent
    found = []
    for raw in item.get("images") or [item.get("image")]:
        if not raw:
            continue
        p = Path(raw)
        match = next((c for c in (base / p, IMAGES_DIR / p.name) if c.is_file()), None)
        if match is None:
            raise RuntimeError(f"File gambar tidak ditemukan: {raw}")
        found.append(match.resolve())
    return found


def editor_image_urls(driver: webdriver.Chrome) -> list:
    return driver.execute_script(
        """
        const cm = [...document.querySelectorAll('.CodeMirror')].find(e => e.getClientRects().length);
        if (!cm) return [];
        const doc = new DOMParser().parseFromString(cm.CodeMirror.getValue(), 'text/html');
        return [...doc.querySelectorAll('img')].map(i => i.getAttribute('src')).filter(s => s && s.startsWith('http'));
        """
    )


def in_frames(driver: webdriver.Chrome, action, depth: int = 0):
    """Jalankan action di dalam setiap iframe (dialog upload Blogger ada di iframe)."""
    for frame in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            if not frame.is_displayed():
                continue
            driver.switch_to.frame(frame)
        except WebDriverException:
            continue
        try:
            result = action(driver) or (depth < 2 and in_frames(driver, action, depth + 1))
            if result:
                return result
        except WebDriverException:
            pass
        finally:
            try:
                driver.switch_to.parent_frame()
            except WebDriverException:
                driver.switch_to.default_content()
    return None


def dom_or_codemirror_image_urls(driver: webdriver.Chrome) -> list:
    return driver.execute_script(
        """
        const urls = new Set();
        const cm = [...document.querySelectorAll('.CodeMirror')].find(e => e.getClientRects().length);
        if (cm) {
            const doc = new DOMParser().parseFromString(cm.CodeMirror.getValue(), 'text/html');
            for (const i of doc.querySelectorAll('img')) {
                const s = i.getAttribute('src') || '';
                if (s.startsWith('http')) urls.add(s);
            }
        }
        for (const f of document.querySelectorAll('iframe')) {
            try {
                const idoc = f.contentDocument;
                if (!idoc) continue;
                for (const i of idoc.querySelectorAll('img')) {
                    const s = i.getAttribute('src') || '';
                    if (s.includes('googleusercontent.com') || s.includes('bp.blogspot.com')) urls.add(s);
                }
            } catch (e) {}
        }
        return [...urls];
        """
    )


def upload_image_from_compose_or_html(driver: webdriver.Chrome, path: Path) -> str:
    before = set(dom_or_codemirror_image_urls(driver))
    button = find_visible(driver, IMAGE_BUTTON_SELECTORS, timeout=10)
    if button is None:
        raise RuntimeError("Tombol Insert image tidak ditemukan.")
    button.click()
    option = find_visible(driver, UPLOAD_OPTION_XPATHS, timeout=8)
    if option is None:
        raise RuntimeError("Menu 'Upload from computer' tidak muncul.")
    option.click()

    def send_file(d):
        inputs = d.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if inputs:
            inputs[-1].send_keys(str(path))
            return True

    WebDriverWait(driver, 30).until(lambda d: in_frames(d, send_file))

    deadline = time.time() + 90
    while time.time() < deadline:
        new = [u for u in dom_or_codemirror_image_urls(driver) if u not in before]
        if new:
            return re.sub(r"/(s\d+|w\d+-h\d+)(-[a-z0-9-]+)?/", "/s1600/", new[0])
        in_frames(driver, lambda d: click_first(d, SELECT_IMAGE_XPATHS))
        time.sleep(1)
    raise RuntimeError("Gambar tidak masuk ke editor setelah 90 detik.")


def handle_all_layout_dialogs(
    driver: webdriver.Chrome,
    size_value: str = "original",
    align_value: str = "center",
    max_popups: int = 12,
    wait_first: float = 2.5,
) -> int:
    closed = 0
    first_deadline = time.time() + wait_first
    while closed < max_popups:
        visible_ok = None
        poll_end = first_deadline if closed == 0 else (time.time() + 0.8)
        while time.time() < poll_end:
            ok_btns = driver.find_elements(
                By.CSS_SELECTOR,
                "div[role='dialog'] div.XfpsVe div[role='button'][data-id='EBS5u'], "
                "div[role='dialog'] div[role='button'][data-id='EBS5u']",
            )
            for btn in ok_btns:
                try:
                    if btn.is_displayed() and btn.get_attribute("aria-disabled") != "true":
                        visible_ok = btn
                        break
                except WebDriverException:
                    pass
            if visible_ok is not None:
                break
            time.sleep(0.15)
        if visible_ok is None:
            break
        clicked = driver.execute_script(
            """
            const btn = arguments[0];
            const dialog = btn.closest("div[role='dialog']");
            if (dialog) {
                const sizeEl = dialog.querySelector("div[jsname='evgKyf'] div[role='radio'][data-value='" + arguments[1] + "']");
                if (sizeEl) sizeEl.click();
                const alignEl = dialog.querySelector("div[jsname='P70Knb'] div[role='radio'][data-value='" + arguments[2] + "']");
                if (alignEl) alignEl.click();
            }
            btn.click();
            return true;
            """,
            visible_ok,
            size_value,
            align_value,
        )
        if not clicked:
            break
        closed += 1
        time.sleep(0.3)
    return closed


def _finish_upload_select_and_oke(driver: webdriver.Chrome, switched_iframe: bool, timeout: int = 45) -> None:
    xp = (
        "//div[@role='button' and (normalize-space()='Pilih' or normalize-space()='Select')] | "
        "//button[normalize-space()='Pilih' or normalize-space()='Select'] | "
        "//span[normalize-space()='Pilih' or normalize-space()='Select']/ancestor::div[@role='button'][1]"
    )
    wait_end = time.time() + timeout
    clicked_select = False
    while time.time() < wait_end:
        try:
            for btn in driver.find_elements(By.XPATH, xp):
                if btn.is_displayed() and btn.get_attribute("aria-disabled") != "true":
                    js_click(driver, btn)
                    clicked_select = True
                    break
        except WebDriverException:
            pass
        if clicked_select:
            time.sleep(0.4)
            break
        try:
            driver.switch_to.default_content()
            if driver.find_elements(By.CSS_SELECTOR, "div[role='dialog'] div[data-id='EBS5u']"):
                break
            if switched_iframe:
                for fr in reversed(driver.find_elements(By.TAG_NAME, "iframe")):
                    if fr.is_displayed():
                        driver.switch_to.frame(fr)
                        if driver.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                            break
                        driver.switch_to.default_content()
        except WebDriverException:
            pass
        time.sleep(0.25)
    driver.switch_to.default_content()
    handle_all_layout_dialogs(driver, size_value="original", align_value="center", max_popups=12, wait_first=2.5)


def is_google_picker_open(driver: webdriver.Chrome) -> bool:
    """Deteksi apakah modal Google Picker (docs.google.com/picker) sedang terbuka."""
    try:
        driver.switch_to.default_content()
        for fr in driver.find_elements(By.TAG_NAME, "iframe"):
            src = (fr.get_attribute("src") or "").lower()
            if "docs.google.com/picker" in src and fr.is_displayed():
                return True
        # Cek tombol Close di modal picker
        close_btns = driver.find_elements(
            By.XPATH,
            "//button[@aria-label='Close' or @aria-label='Tutup'] | //div[@role='dialog']//button[contains(@aria-label,'Close')]",
        )
        return any(b.is_displayed() for b in close_btns)
    except WebDriverException:
        return False


def close_google_picker_safely(driver: webdriver.Chrome) -> None:
    """Tutup Google Picker jika terbuka agar tidak memblokir editor Blogger."""
    try:
        driver.switch_to.default_content()
        # Coba klik tombol Close di luar iframe picker
        for b in driver.find_elements(By.XPATH, "//button[@aria-label='Close' or @aria-label='Tutup']"):
            if b.is_displayed() and b.is_enabled():
                try:
                    ActionChains(driver).move_to_element(b).pause(0.1).click().perform()
                    time.sleep(0.5)
                    if not is_google_picker_open(driver):
                        return
                except WebDriverException:
                    pass
        # Fallback ESC
        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
        time.sleep(0.5)
    except WebDriverException:
        pass


def _switch_to_add_images_frame(driver: webdriver.Chrome, timeout: float = 12.0) -> bool:
    """Cari iframe upload yang punya input[type='file']; abaikan Google Picker kosong."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        driver.switch_to.default_content()
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        for fr in reversed(frames):
            try:
                if not fr.is_displayed():
                    continue
                src = (fr.get_attribute("src") or "").lower()
                driver.switch_to.frame(fr)
                if driver.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                    return True
                for sub in reversed(driver.find_elements(By.TAG_NAME, "iframe")):
                    try:
                        if not sub.is_displayed():
                            continue
                        driver.switch_to.frame(sub)
                        if driver.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                            return True
                        driver.switch_to.parent_frame()
                    except WebDriverException:
                        pass
                driver.switch_to.default_content()
                if "docs.google.com/picker" in src:
                    continue
            except WebDriverException:
                driver.switch_to.default_content()
        time.sleep(0.3)
    driver.switch_to.default_content()
    return False
def _wait_for_uploaded_image_url(driver: webdriver.Chrome, before: set, timeout: int = 90) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        driver.switch_to.default_content()
        click_first(driver, SELECT_IMAGE_XPATHS)
        in_frames(driver, lambda d: click_first(d, SELECT_IMAGE_XPATHS))
        handle_all_layout_dialogs(driver, size_value="original", align_value="center", max_popups=6, wait_first=0.4)

        driver.switch_to.default_content()
        urls = dom_or_codemirror_image_urls(driver)
        new_urls = [
            u for u in urls
            if u not in before and ("googleusercontent.com" in u or "bp.blogspot.com" in u)
        ]
        if new_urls:
            return re.sub(r"/(s\d+|w\d+-h\d+)(-[a-z0-9-]+)?/", "/s1600/", new_urls[0])
        time.sleep(1.0)
    return ""


def upload_image(driver: webdriver.Chrome, path: Path) -> str:
    """Upload gambar ke Blogger lewat menu Upload from computer -> iframe Add Images."""
    if not path.exists() or not path.is_file():
        raise RuntimeError(f"File gambar tidak ada: {path}")

    driver.switch_to.default_content()
    before = set(dom_or_codemirror_image_urls(driver))

    last_err = ""
    for attempt in range(1, 3):
        try:
            driver.switch_to.default_content()
            button = find_visible(driver, IMAGE_BUTTON_SELECTORS, timeout=12)
            if button is None:
                raise RuntimeError("Tombol Insert image tidak ditemukan.")
            js_click(driver, button)
            time.sleep(0.6)

            option = find_visible(driver, UPLOAD_OPTION_XPATHS, timeout=10)
            if option is None:
                raise RuntimeError("Menu 'Upload from computer' tidak muncul.")
            try:
                ActionChains(driver).move_to_element(option).pause(0.15).click().perform()
            except WebDriverException:
                try:
                    option.click()
                except WebDriverException:
                    js_click(driver, option)
            time.sleep(1.2)

            switched_iframe = _switch_to_add_images_frame(driver, timeout=10)
            if not switched_iframe and is_google_picker_open(driver):
                print(f"      [PICKER] Google Picker terbuka tanpa input file untuk {path.name}; tutup & coba ulang...")
                close_google_picker_safely(driver)
                time.sleep(0.6)
                continue
            file_input = None
            if switched_iframe:
                inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                if inputs:
                    file_input = inputs[-1]

            if file_input is None:
                driver.switch_to.default_content()
                inputs = [el for el in driver.find_elements(By.CSS_SELECTOR, "input[type='file']") if el.is_enabled()]
                if inputs:
                    file_input = inputs[-1]

            if file_input is None:
                driver.switch_to.default_content()
                shadow_el = driver.execute_script(
                    """
                    function walk(root) {
                        for (const el of root.querySelectorAll('*')) {
                            if (el.tagName === 'INPUT' && el.type === 'file') return el;
                            if (el.shadowRoot) {
                                const r = walk(el.shadowRoot);
                                if (r) return r;
                            }
                        }
                        return null;
                    }
                    return walk(document);
                    """
                )
                if shadow_el is None:
                    raise RuntimeError("Input file upload Blogger tidak muncul di frame Add Images.")
                shadow_el.send_keys(str(path.resolve()))
            else:
                file_input.send_keys(str(path.resolve()))

            print(f"      [IMG-SEND] {path.name} dikirim ke frame Add Images (percobaan {attempt}/2)...")
            time.sleep(2.5)

            # Klik tombol Select / Pilih / Add / Insert di dalam iframe Add Images jika muncul
            select_deadline = time.time() + 45
            while time.time() < select_deadline:
                clicked_any = False
                if switched_iframe:
                    clicked_any = click_first(driver, SELECT_IMAGE_XPATHS)
                if not clicked_any:
                    driver.switch_to.default_content()
                    clicked_any = click_first(driver, SELECT_IMAGE_XPATHS)
                if not clicked_any:
                    clicked_any = bool(in_frames(driver, lambda d: click_first(d, SELECT_IMAGE_XPATHS)))
                if clicked_any:
                    time.sleep(1.2)
                    break
                time.sleep(0.8)

            driver.switch_to.default_content()
            handle_all_layout_dialogs(driver, size_value="original", align_value="center", max_popups=12, wait_first=2.5)

            url = _wait_for_uploaded_image_url(driver, before=before, timeout=60)
            if url:
                return url

            switch_to_html_editor(driver, retries=2)
            url_html = _wait_for_uploaded_image_url(driver, before=before, timeout=15)
            if url_html:
                return url_html

            last_err = f"Upload {path.name} terkirim tapi URL Blogger tidak muncul."
        except WebDriverException as exc:
            last_err = (getattr(exc, "msg", None) or str(exc) or type(exc).__name__).splitlines()[0]
        try:
            driver.switch_to.default_content()
            ActionChains(driver).send_keys(Keys.ESCAPE).perform()
        except WebDriverException:
            pass
        time.sleep(1.0)

    raise RuntimeError(last_err or f"Gagal mengunggah gambar {path.name}.")


def fill_field(driver, selectors, value: str, sections=(), before_input=()) -> bool:
    field = find_visible(driver, selectors, timeout=1)
    if field is None:
        headers = [f"//*[normalize-space(text())='{name}']" for name in sections]
        click_first(driver, headers, timeout=5)
        if before_input:
            click_first(driver, before_input, timeout=5)
        field = find_visible(driver, selectors, timeout=5)
    if field is None:
        return False
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", field)
    replace_text(field, value)
    return True


def fill_labels_and_slug(driver: webdriver.Chrome, item: Dict[str, Any]) -> list:
    """Isi Label saja; Permalink dilewati sementara sesuai instruksi."""
    failed = []
    label_val = ", ".join(item.get("labels") or [item["label"]])
    try:
        if not fill_field(driver, LABEL_SELECTORS, label_val, ("Labels", "Label"), ()):
            failed.append("Label")
        else:
            ActionChains(driver).send_keys(Keys.TAB).perform()
    except WebDriverException:
        failed.append("Label")
    return failed
def click_publish(driver: webdriver.Chrome, publish: bool) -> str:
    if not publish:
        time.sleep(3)  # beri waktu autosave draft sebelum pindah halaman
        return "DRAFT_READY"
    if not click_first(driver, PUBLISH_XPATHS, timeout=10):
        return "PUBLISH_NOT_FOUND"
    if not click_first(driver, CONFIRM_XPATHS, timeout=10):
        return "PUBLISH_UNCONFIRMED"
    try:
        WebDriverWait(driver, 20).until(lambda d: not is_editor_url(d.current_url))
    except TimeoutException:
        return "PUBLISH_UNCONFIRMED"
    return "PUBLISHED"


def cut_editor_html_to_clipboard(driver: webdriver.Chrome) -> str:
    """Pilih semua isi editor HTML (CodeMirror/textarea), Cut (Ctrl+A -> Ctrl+X), dan kembalikan HTML yang di-cut."""
    accept_alert_if_present(driver)
    # Ambil HTML saat ini dari CodeMirror atau textarea
    current_html = driver.execute_script(
        """
        const el = [...document.querySelectorAll('.CodeMirror')].find(e => e.getClientRects().length);
        if (el && el.CodeMirror) {
            const val = el.CodeMirror.getValue();
            el.CodeMirror.focus();
            el.CodeMirror.execCommand('selectAll');
            return val;
        }
        const ta = document.querySelector("textarea[aria-label*='HTML'], textarea.CodeMirror, textarea");
        if (ta) {
            const val = ta.value || '';
            ta.focus();
            ta.select();
            return val;
        }
        return '';
        """
    ) or ""
    try:
        ActionChains(driver).key_down(Keys.CONTROL).send_keys("a").send_keys("x").key_up(Keys.CONTROL).perform()
        time.sleep(0.3)
    except WebDriverException:
        pass
    # Kosongkan paksa di CodeMirror/textarea agar benar-benar ter-cut
    driver.execute_script(
        """
        const el = [...document.querySelectorAll('.CodeMirror')].find(e => e.getClientRects().length);
        if (el && el.CodeMirror) {
            el.CodeMirror.setValue('');
            el.CodeMirror.save();
        }
        const ta = document.querySelector("textarea[aria-label*='HTML'], textarea.CodeMirror, textarea");
        if (ta) {
            ta.value = '';
            ta.dispatchEvent(new Event('input', {bubbles: true}));
        }
        """
    )
    return current_html


def extract_image_urls_from_html_snippet(snippet: str) -> list:
    if not snippet:
        return []
    found = re.findall(r"""<img[^>]+src=["']([^"']+)["']""", snippet, flags=re.I)
    cleaned = []
    for u in found:
        if "googleusercontent.com" in u or "bp.blogspot.com" in u or u.startswith("http"):
            norm = re.sub(r"/(s\d+|w\d+-h\d+)(-[a-z0-9-]+)?/", "/s1600/", u)
            if norm not in cleaned:
                cleaned.append(norm)
    return cleaned


def rename_image_for_seo(img_path: Path, item: Dict[str, Any], index: int = 1) -> Path:
    """Ubah nama file gambar menjadi SEO-friendly berdasarkan nama produk + keyword sebelum diunggah."""
    base_name = item.get("product_name") or item.get("title") or img_path.stem
    primary_kw = item.get("primary_keyword") or ""
    raw = f"{base_name} {primary_kw}".strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")[:60] or img_path.stem.lower()
    suffix = f"-{index}" if index > 1 else ""
    # Salinan disimpan di folder temp agar tidak ikut ter-push dan di-scan sebagai produk baru.
    out_dir = Path(tempfile.gettempdir()) / "skf_seo_images"
    out_dir.mkdir(exist_ok=True)
    target = out_dir / f"{slug}{suffix}{img_path.suffix.lower()}"
    if target.resolve() == img_path.resolve():
        return img_path
    if target.exists():
        # Jika nama sudah dipakai, tambahkan potongan hash singkat agar unik
        short = uuid.uuid4().hex[:4]
        target = out_dir / f"{slug}{suffix}-{short}{img_path.suffix.lower()}"
    try:
        shutil.copy2(img_path, target)
        print(f"[RENAME] {img_path.name} -> {target.name}")
        return target
    except OSError as exc:
        print(f"[WARN] Gagal rename gambar {img_path.name}: {exc}")
        return img_path


def merge_image_urls_into_full_html(
    full_html: str,
    uploaded_urls: list,
    item: Dict[str, Any] = None,
) -> str:
    """Gabungkan URL gambar hasil upload ke dalam HTML Blogger penuh lengkap dengan alt & title."""
    urls = [re.sub(r"/(s\d+|w\d+-h\d+)(-[a-z0-9-]+)?/", "/s1600/", u) for u in uploaded_urls if u]
    urls = list(dict.fromkeys(urls))
    if not urls:
        return full_html

    item = item or {}
    prod_name = (item.get("product_name") or item.get("title") or "Sultan Klasik Furniture").replace('"', "'")
    primary_kw = (item.get("primary_keyword") or item.get("label") or "Furniture Jepara").replace('"', "'")
    longtails = item.get("longtail_keywords") or []

    def _build_alt_title(i: int) -> tuple:
        kw = str(longtails[i - 1]).replace('"', "'") if i - 1 < len(longtails) else primary_kw
        alt_txt = f"{prod_name} - {kw} - Sultan Klasik Furniture Jepara"
        title_txt = f"{prod_name} | {kw} | Foto {i}"
        return alt_txt, title_txt

    idx = 0

    def _repl(match):
        nonlocal idx
        idx += 1
        tag = match.group(0)
        url = urls[min(idx - 1, len(urls) - 1)]
        alt_txt, title_txt = _build_alt_title(idx)
        if re.search(r"""src=["'][^"']*["']""", tag, flags=re.I):
            tag = re.sub(r"""src=["'][^"']*["']""", f'src="{url}"', tag, count=1, flags=re.I)
        if re.search(r"""alt=["'][^"']*["']""", tag, flags=re.I):
            tag = re.sub(r"""alt=["'][^"']*["']""", f'alt="{alt_txt}"', tag, count=1, flags=re.I)
        else:
            tag = tag[:-1] + f' alt="{alt_txt}">'
        if re.search(r"""title=["'][^"']*["']""", tag, flags=re.I):
            tag = re.sub(r"""title=["'][^"']*["']""", f'title="{title_txt}"', tag, count=1, flags=re.I)
        else:
            tag = tag[:-1] + f' title="{title_txt}">'
        return tag

    updated = re.sub(r"""<img\b[^>]*>""", _repl, full_html, flags=re.I)
    if idx > 0:
        return updated

    img_blocks = []
    for i, u in enumerate(urls, start=1):
        alt_txt, title_txt = _build_alt_title(i)
        img_blocks.append(
            f'<div style="margin:0 0 14px;text-align:center;"><a href="{u}" target="_blank" rel="noopener">'
            f'<img src="{u}" alt="{alt_txt}" title="{title_txt}" '
            f'style="max-width:100%;height:auto;border-radius:8px;border:1px solid #e5e7eb;" /></a></div>'
        )
    return "\n".join(img_blocks) + "\n" + full_html



def switch_to_compose_editor(driver: webdriver.Chrome) -> None:
    if not is_html_mode_active(driver):
        return
    click_first(driver, VIEW_MENU_XPATHS, timeout=3)
    click_first(driver, COMPOSE_OPTION_XPATHS, timeout=3)
    time.sleep(0.8)


def upload_single_post(
    driver: webdriver.Chrome,
    blog_id: str,
    item: Dict[str, Any],
    login_wait: int = 90,
    publish: bool = False,
) -> str:
    raw_paths = resolve_image_paths(item)
    paths = [rename_image_for_seo(p, item, i) for i, p in enumerate(raw_paths, start=1)]
    open_new_post_editor(driver, blog_id, login_wait=login_wait)
    dismiss_overlays(driver)
    fill_title_safely(driver, item["title"])

    # 1. Isi gambar terlebih dahulu (di mode Compose agar dialog upload Blogger stabil)
    switch_to_compose_editor(driver)
    urls = []
    for path in paths:
        try:
            uploaded_url = upload_image(driver, path)
            if not uploaded_url:
                raise RuntimeError(f"URL gambar kosong setelah upload {path.name}.")
            urls.append(uploaded_url)
            print(f"[IMG] {path.name} OK -> {uploaded_url}")
        except (WebDriverException, RuntimeError) as e:
            reason = (getattr(e, "msg", None) or str(e) or type(e).__name__).splitlines()[0]
            print(f"[WARN] Upload {path.name} gagal ({reason}); lanjut isi HTML & Label sebagai draft.")
            close_google_picker_safely(driver)
            break

    # 2. Alihkan ke HTML, Ctrl+A -> Cut isi editor (termasuk tag gambar hasil upload), lalu edit & timpa bersamaan
    if not switch_to_html_editor(driver):
        raise SessionError("Gagal pindah ke mode HTML.")

    cut_snippet = cut_editor_html_to_clipboard(driver)
    cut_urls = extract_image_urls_from_html_snippet(cut_snippet)
    merged_urls = list(dict.fromkeys([u for u in (*urls, *cut_urls) if u]))
    if paths and not merged_urls:
        print(f"[WARN] Tidak ada URL gambar terupload untuk {item['sku']}; HTML tetap di-cut & ditimpa.")

    # HTML & schema selalu dibuat SETELAH upload, supaya Product memakai URL gambar asli.
    final_html = render_html(item, merged_urls)

    # Timpa langsung isi editor HTML penuh (CodeMirror / textarea)
    fill_html_body(driver, final_html)
    print(f"[HTML] Cut & Timpa penuh OK ({len(final_html)} chars, img_urls={len(merged_urls)})")

    # 3. Isi Label & Custom Permalink
    failed = fill_labels_and_slug(driver, item)
    if failed:
        print(f"[WARN] Kolom gagal diisi: {', '.join(failed)}. {save_diagnostics(driver)}")

    status = click_publish(driver, publish=publish and bool(merged_urls))
    if not merged_urls:
        status = "DRAFT_NO_IMAGE"
    elif failed:
        status = "DRAFT_CHECK_FIELDS"
    print(f"[{status}] {item['sku']} | {item['title']} | gambar={len(merged_urls)}")
    return status


def main():
    parser = argparse.ArgumentParser(description="Sultan Klasik Furniture Blogger Selenium Uploader ")
    parser.add_argument("--profile", choices=list(MASTER_PROFILES.keys()), default="sultan")
    parser.add_argument("--show-browser", action="store_true")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--login-wait", type=int, default=90)
    parser.add_argument("--publish", action="store_true", default=True, help="Langsung Publish & Confirm otomatis")
    parser.add_argument("--keep-open-on-error", action="store_true", help="Jeda saat ada error agar Chrome bisa diperiksa")
    parser.add_argument("--ulang", action="store_true", help="Upload lagi walau sudah tercatat di riwayat")
    args = parser.parse_args()

    if not BLOG_ID:
        raise ValueError("BLOG_ID kosong. Isi BLOG_ID di D:\\furniture\\Sultan Furniture\\.env terlebih dahulu.")

    if not PLAN_JSON_PATH.exists():
        raise FileNotFoundError(f"File plan tidak ditemukan: {PLAN_JSON_PATH}")

    lock = acquire_lock(args.profile, timeout_sec=10)
    run_profile = None
    driver = None
    problems = []
    try:
        # Dibaca setelah lock; yang sudah ter-upload disaring SEBELUM --limit.
        plan = json.loads(PLAN_JSON_PATH.read_text(encoding="utf-8"))
        if not args.ulang:
            done = {k for k, v in load_history(BLOG_ID).items() if v != "DRAFT_NO_IMAGE"}
            plan = [item for item in plan if item_key(item) not in done]
        plan = plan[: max(args.limit, 0)]
        if not plan:
            print("[SELESAI] Tidak ada produk baru untuk di-upload.")
            return
        profile_order = get_profile_rotation_order(args.profile)
        active_profile_idx = 0
        current_profile_key = profile_order[active_profile_idx]
        current_lock = lock

        def _cleanup_driver_and_profile(drv, prof_dir):
            try:
                if drv:
                    drv.quit()
            except Exception:
                pass
            if prof_dir and Path(prof_dir).exists():
                shutil.rmtree(prof_dir, ignore_errors=True)

        def _switch_to_profile(target_key: str):
            nonlocal current_lock, run_profile, driver, current_profile_key
            _cleanup_driver_and_profile(driver, run_profile)
            driver = None
            run_profile = None
            try:
                current_lock.close()
            except Exception:
                pass
            current_lock = acquire_lock(target_key, timeout_sec=10)
            current_profile_key = target_key
            run_profile = prepare_isolated_profile(MASTER_PROFILES[target_key])
            driver = create_driver(run_profile, headless=not args.show_browser and HEADLESS)
            print(f"[PROFILE-SWITCH] Pindah ke profil Chrome '{current_profile_key}' ({MASTER_PROFILES[target_key]}).")

        run_profile = prepare_isolated_profile(MASTER_PROFILES[current_profile_key])
        driver = create_driver(run_profile, headless=not args.show_browser and HEADLESS)

        def _is_driver_alive(drv) -> bool:
            if drv is None:
                return False
            try:
                _ = drv.current_url
                _ = drv.window_handles
                return True
            except Exception:
                return False

        for idx, item in enumerate(plan, start=1):
            name = item.get("sku") or item.get("code") or f"item-{idx}"
            print(f"--- [{idx}/{len(plan)}] {name} [profil={current_profile_key}] ---")
            if not _is_driver_alive(driver):
                print("[RECOVER] Sesi Chrome tertutup/crash, membuat ulang sesi Chrome...")
                _cleanup_driver_and_profile(driver, run_profile)
                run_profile = prepare_isolated_profile(MASTER_PROFILES[current_profile_key])
                driver = create_driver(run_profile, headless=not args.show_browser and HEADLESS)

            item_done = False
            for _attempt in range(len(profile_order) + 1):
                try:
                    status = upload_single_post(driver, BLOG_ID, item, login_wait=args.login_wait, publish=args.publish)
                    save_history(BLOG_ID, item_key(item), status)
                    if status not in ("PUBLISHED", "DRAFT_READY"):
                        problems.append(f"{name}: {status}")
                    item_done = True
                    break
                except SessionError as e:
                    msg = str(e)
                    print(f"[SESSION/LIMIT] {name} di profil '{current_profile_key}': {msg}")
                    if active_profile_idx + 1 < len(profile_order):
                        active_profile_idx += 1
                        next_key = profile_order[active_profile_idx]
                        try:
                            _switch_to_profile(next_key)
                            continue
                        except Exception as sw_err:
                            print(f"[ERROR] Gagal pindah ke profil '{next_key}': {sw_err}")
                    problems.append(f"{name}: SessionError")
                    break
                except Exception as e:
                    msg = str(e)
                    print(f"[ERROR] {name}: {e}")
                    if is_limit_or_session_block(msg) and active_profile_idx + 1 < len(profile_order):
                        active_profile_idx += 1
                        next_key = profile_order[active_profile_idx]
                        try:
                            _switch_to_profile(next_key)
                            continue
                        except Exception as sw_err:
                            print(f"[ERROR] Gagal pindah ke profil '{next_key}': {sw_err}")
                    problems.append(f"{name}: {type(e).__name__}")
                    if "no such window" in msg.lower() or "target window already closed" in msg.lower():
                        _cleanup_driver_and_profile(driver, run_profile)
                        driver = None
                        run_profile = None
                    if args.keep_open_on_error:
                        input("Periksa Chrome, lalu tekan Enter untuk lanjut...")
                    break
            if not item_done and name not in [p.split(":")[0] for p in problems]:
                problems.append(f"{name}: FAILED")
    finally:
        try:
            if driver:
                driver.quit()
        finally:
            if run_profile and Path(run_profile).exists():
                shutil.rmtree(run_profile, ignore_errors=True)
            try:
                current_lock.close()
            except Exception:
                pass

    print(f"[SELESAI] {len(plan) - len(problems)}/{len(plan)} berhasil.")
    if problems:
        print("Perlu dicek:\n  " + "\n  ".join(problems))
        sys.exit(1)


if __name__ == "__main__":
    main()