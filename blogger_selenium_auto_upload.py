# -*- coding: utf-8 -*-
"""
BLOGGER SELENIUM AUTO IMAGE UPLOAD + FULL SEO PUBLISHER (v1.0 — Sultan Klasik Furniture)
Solusi 100% BEBAS BLOKIR EMAIL (tanpa Post-by-Email / SMTP Gmail):
1. Membuka Blogger Editor langsung memakai profil bot terpisah `chrome_bot_profile_sultan` (kloning 1x dari `Profile 37`) milik Anda.
2. Otomatis rename file gambar ke slug SEO (`pintu (1).webp` -> `daun-pintu-kayu-jati-ukir.webp`).
3. Klik New Post -> Insert Image -> Upload from Computer -> kirim file langsung ke `<input type="file">`
   di dalam iframe Google Picker -> klik Select -> tunggu gambar masuk ke editor.
4. Ekstrak URL asli server Blogger (`blogger.googleusercontent.com/...`), susun HTML Full SEO
   Sultan Klasik Furniture (Alt/Title produk, Tabel Spesifikasi, Schema.org, WhatsApp 0812-2990-9657,
   link Sultan Klasik Furniture -> https://www.furnituresultan.com/), isi Judul & Label
   khusus nama barang saja (`Pintu`, `Lemari`, `Meja Makan`, dll.), lalu Publish (atau Draft).
5. Pindahkan foto ke `images_posted/` & catat ke `posted_log.json`, `image_urls_map.json`, dan `posted_manifest.json`.
"""

import argparse
import datetime
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import full_auto_blogger as fab

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_USER_DATA_DIR = str(BASE_DIR / "chrome_bot_profile_sultan")
DEFAULT_SEED_PROFILE = ""
DEFAULT_CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
MANIFEST_FILE = BASE_DIR / "posted_manifest.json"
SLUG_COUNTERS_FILE = BASE_DIR / "slug_counters.json"

# Daftar lokasi acak kawasan elit, perumahan super kaya, apartemen mewah, & hotel bintang 5 SELURUH INDONESIA
LUXURY_LOCATIONS = [
    # DKI Jakarta (Kawasan Elit, Residence & Hotel Bintang 5)
    "Menteng, Jakarta Pusat",
    "Pondok Indah, Jakarta Selatan",
    "Kebayoran Baru, Jakarta Selatan",
    "Dharmawangsa, Jakarta Selatan",
    "Senopati, Jakarta Selatan",
    "Kemang, Jakarta Selatan",
    "SCBD, Jakarta Selatan",
    "Mega Kuningan, Jakarta Selatan",
    "Permata Hijau, Jakarta Selatan",
    "Cilandak, Jakarta Selatan",
    "Pantai Indah Kapuk, Jakarta Utara",
    "Pantai Mutiara, Jakarta Utara",
    "Kelapa Gading, Jakarta Utara",
    "Puri Indah, Jakarta Barat",
    "The Pakubuwono Residence, Jakarta Selatan",
    "Pacific Place Residence, Jakarta Selatan",
    "Anandamaya Residences, Jakarta Pusat",
    "Kempinski Residences, Jakarta Pusat",
    "Dharmawangsa Residence, Jakarta Selatan",
    "Pondok Indah Residences, Jakarta Selatan",
    "Langham Residence, SCBD Jakarta",
    "St. Regis Residence, Jakarta Selatan",
    "Casa Domaine, Jakarta Pusat",
    "The Ritz-Carlton Jakarta, Pacific Place",
    "Four Seasons Hotel Jakarta",
    "Raffles Jakarta",
    "The Langham, Jakarta",
    "Hotel Mulia Senayan, Jakarta",
    "The St. Regis Jakarta",
    "Park Hyatt Jakarta",
    "Fairmont Jakarta",
    "The Dharmawangsa Jakarta",
    # Banten & Jawa Barat (Tangerang, BSD, PIK 2, Bogor, Bekasi, Bandung, Cirebon)
    "PIK 2, Tangerang",
    "BSD City, Tangerang",
    "The Zora BSD City, Tangerang",
    "Navapark BSD City, Tangerang",
    "Alam Sutera, Tangerang",
    "Gading Serpong, Tangerang",
    "Lippo Karawaci, Tangerang",
    "Sentul City, Bogor",
    "Kota Wisata Cibubur, Bogor",
    "Summarecon Bekasi",
    "Dago Pakar, Bandung",
    "Setiabudi, Bandung",
    "Ciumbuleuit, Bandung",
    "Kota Baru Parahyangan, Bandung",
    "Padma Hotel Bandung",
    "The Trans Luxury Hotel Bandung",
    "InterContinental Bandung Dago Pakar",
    "CSB Mall & Residence, Cirebon",
    # Jawa Tengah & DIY (Semarang, Solo, Yogyakarta)
    "CitraSun Garden, Semarang",
    "Bukit Sari, Semarang",
    "Graha Candi Golf, Semarang",
    "Padma Hotel Semarang",
    "Hotel Tentrem Semarang",
    "PO Hotel Semarang",
    "Solo Baru, Sukoharjo",
    "Alila Solo",
    "The Royal Surakarta Heritage, Solo",
    "Palagan, Sleman, Yogyakarta",
    "Kaliurang, Yogyakarta",
    "Hotel Tentrem Yogyakarta",
    "The Phoenix Hotel Yogyakarta",
    "Yogyakarta Marriott Hotel",
    # Jawa Timur (Surabaya, Malang, Batu)
    "Pakuwon Indah, Surabaya",
    "Pakuwon City, Surabaya",
    "CitraLand, Surabaya",
    "Graha Famili, Surabaya",
    "Darmo, Surabaya",
    "Ciputra World Surabaya",
    "JW Marriott Hotel Surabaya",
    "Shangri-La Surabaya",
    "The Westin Surabaya",
    "Araya, Malang",
    "Ijen Boulevard, Malang",
    "Hotel Tugu Malang",
    "Golden Tulip Holland Resort Batu",
    # Bali, Lombok (NTB) & Labuan Bajo (NTT)
    "Nusa Dua, Bali",
    "Seminyak, Bali",
    "Uluwatu, Bali",
    "Canggu, Bali",
    "Ubud, Bali",
    "Sanur, Bali",
    "The Apurva Kempinski Bali",
    "AYANA Resort Bali, Jimbaran",
    "Bvlgari Resort Bali, Uluwatu",
    "Mandapa, a Ritz-Carlton Reserve, Ubud",
    "The St. Regis Bali Resort, Nusa Dua",
    "Four Seasons Resort Bali at Jimbaran Bay",
    "Senggigi, Lombok",
    "Mandalika, Lombok",
    "The Oberoi Beach Resort, Lombok",
    "AYANA Komodo Waecicu Beach, Labuan Bajo",
    # Sumatera (Medan, Batam, Pekanbaru, Padang, Palembang, Lampung)
    "Cemara Asri, Medan",
    "CitraGarden Medan",
    "JW Marriott Hotel Medan",
    "Cambridge Hotel & Condominium, Medan",
    "Sukajadi, Batam",
    "Nongsa Point Marina & Resort, Batam",
    "Montigo Resorts Nongsa, Batam",
    "CitraGarden Pekanbaru",
    "The Zuri Pekanbaru",
    "The ZHM Premiere Hotel, Padang",
    "CitraGrand City Palembang",
    "The Excelton Hotel Palembang",
    "CitraGarden Lampung",
    "Novotel Lampung",
    # Kalimantan (Balikpapan, Samarinda, Pontianak, Banjarmasin, IKN)
    "Balikpapan Baru, Balikpapan",
    "Grand City Balikpapan",
    "Grand Jatra Hotel Balikpapan",
    "CitraLand City Samarinda",
    "Mercure Samarinda",
    "CitraGarden Aneka, Pontianak",
    "Golden Tulip Pontianak",
    "CitraLand Banjarmasin",
    "Fugo Hotel Banjarmasin",
    "Nusantara, Kalimantan Timur",
    # Sulawesi (Makassar, Manado)
    "CitraLand City Losari, Makassar",
    "Tanjung Bunga, Makassar",
    "The Rinra Makassar",
    "Claro Makassar",
    "CitraLand Winangun, Manado",
    "Four Points by Sheraton Manado",
    # Maluku & Papua (Ambon, Jayapura)
    "The Natsepa Resort, Ambon",
    "Swiss-Belhotel Ambon",
    "Swiss-Belhotel Papua, Jayapura",
    "Aston Jayapura Hotel",
]


def seed_bot_profile_from_source(bot_user_data_dir: str, source_profile_path: str, target_profile_name: str = "Default") -> None:
    """
    Menyalin data profil Chrome sumber (mis. Profile 37) SEKALI SAJA ke folder bot terpisah
    (`chrome_bot_profile_sultan`) agar:
    1. Chrome utama tetap bebas dipakai seharian tanpa terganggu.
    2. Bisa menjalankan 2+ proses Selenium sekaligus secara paralel tanpa bentrok.
    3. Sesi login & data tersimpan permanen di folder bot tanpa logout.
    """
    bot_root = Path(bot_user_data_dir)
    target_dir = bot_root / target_profile_name
    marker = bot_root / ".profile_seeded"
    if marker.exists() or (target_dir / "Preferences").exists():
        return

    src_profile = Path(source_profile_path)
    if not source_profile_path or not src_profile.exists():
        bot_root.mkdir(parents=True, exist_ok=True)
        return

    print(f"[PROFIL BOT] Menyiapkan profil baru terpisah dari: {src_profile}")
    bot_root.mkdir(parents=True, exist_ok=True)
    target_dir.mkdir(parents=True, exist_ok=True)

    # Salin Local State dari folder User Data induk jika ada
    local_state_src = src_profile.parent / "Local State"
    if local_state_src.exists():
        try:
            shutil.copy2(local_state_src, bot_root / "Local State")
        except Exception:
            pass

    skip_dirs = {
        "Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache",
        "Service Worker", "Crashpad", "Safe Browsing", "OptimizationHints",
    }
    skip_files = {
        "LOCK", "SingletonLock", "SingletonCookie", "SingletonSocket",
        "Current Session", "Current Tabs", "Last Session", "Last Tabs",
    }

    for root, dirs, files in os.walk(src_profile):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        rel_dir = Path(root).relative_to(src_profile)
        dest_dir = target_dir / rel_dir
        dest_dir.mkdir(parents=True, exist_ok=True)
        for fn in files:
            if fn in skip_files or fn.endswith((".lock", ".tmp", ".log")):
                continue
            src_f = Path(root) / fn
            dst_f = dest_dir / fn
            try:
                shutil.copy2(src_f, dst_f)
            except Exception:
                # Abaikan file yang sedang dikunci Chrome utama agar Chrome utama tidak terganggu
                pass

    marker.write_text(f"seeded_from={src_profile}\n", encoding="utf-8")
    print(f"[PROFIL BOT] Profil baru siap di: {bot_root} (terpisah penuh dari Chrome utama).")


def get_display_work_area(monitor_mode: str = "left") -> tuple[int, int, int, int] | None:
    """
    Mendeteksi koordinat area kerja monitor Windows (built-in ctypes, tanpa install modul tambahan).
    - monitor_mode='left' (default): otomatis memilih Display 2 (monitor vertikal di kiri layar utama, x < 0).
    - monitor_mode='right': memilih monitor di kanan layar utama (x > 0).
    - monitor_mode='primary': memilih layar utama.
    Mengembalikan (left, top, width, height) agar Chrome bot langsung muncul di Display 2
    tanpa pernah muncul/menghalangi layar utama saat main game.
    """
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_ulong),
                ("rcMonitor", RECT),
                ("rcWork", RECT),
                ("dwFlags", ctypes.c_ulong),
            ]

        monitors = []
        MONITORENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM)

        def _cb(hMonitor, hdcMonitor, lprcMonitor, dwData):
            mi = MONITORINFO()
            mi.cbSize = ctypes.sizeof(MONITORINFO)
            if ctypes.windll.user32.GetMonitorInfoW(hMonitor, ctypes.byref(mi)):
                w = mi.rcWork.right - mi.rcWork.left
                h = mi.rcWork.bottom - mi.rcWork.top
                monitors.append({
                    "left": mi.rcWork.left,
                    "top": mi.rcWork.top,
                    "width": w,
                    "height": h,
                    "is_primary": bool(mi.dwFlags & 1),
                    "is_portrait": h > w,
                })
            return 1

        ctypes.windll.user32.EnumDisplayMonitors(0, 0, MONITORENUMPROC(_cb), 0)
        if not monitors:
            return None

        mode = (monitor_mode or "left").strip().lower()
        picked = None
        if mode == "left":
            # Prioritaskan monitor di sebelah kiri layar utama (Display 2 portrait, left < 0)
            left_mons = [m for m in monitors if m["left"] < 0]
            if left_mons:
                picked = sorted(left_mons, key=lambda m: m["left"])[0]
            else:
                non_prim = [m for m in monitors if not m["is_primary"]]
                picked = non_prim[0] if non_prim else monitors[0]
        elif mode == "right":
            right_mons = [m for m in monitors if not m["is_primary"] and m["left"] > 0]
            picked = sorted(right_mons, key=lambda m: m["left"])[0] if right_mons else monitors[0]
        elif mode == "primary":
            prim = [m for m in monitors if m["is_primary"]]
            picked = prim[0] if prim else monitors[0]
        else:
            non_prim = [m for m in monitors if not m["is_primary"]]
            picked = non_prim[0] if non_prim else monitors[0]

        return (int(picked["left"]), int(picked["top"]), int(picked["width"]), int(picked["height"]))
    except Exception:
        return None


def place_chrome_on_monitor_no_focus(driver: webdriver.Chrome, rect: tuple[int, int, int, int] | None) -> None:
    """Memastikan jendela Chrome berada di Display 2 dengan ukuran besar 1 layar penuh."""
    if not rect:
        return
    left, top, width, height = rect
    try:
        driver.set_window_rect(x=left, y=top, width=width, height=height)
        driver.maximize_window()
    except Exception:
        pass


def build_chrome_driver(
    user_data_dir: str,
    profile_dir: str,
    debugger_address: str = "",
    headless: bool = False,
    seed_profile: str = DEFAULT_SEED_PROFILE,
    monitor_mode: str = "left",
) -> webdriver.Chrome:
    opts = Options()
    if debugger_address:
        opts.add_experimental_option("debuggerAddress", debugger_address)
        return webdriver.Chrome(options=opts)

    if os.path.exists(DEFAULT_CHROME_EXE):
        opts.binary_location = DEFAULT_CHROME_EXE

    seed_bot_profile_from_source(user_data_dir, seed_profile, target_profile_name=profile_dir)
    Path(user_data_dir).mkdir(parents=True, exist_ok=True)

    # Profil terpisah + port debugging acak otomatis agar aman jalan 2+ Selenium & tidak mengganggu Chrome utama
    opts.add_argument(f"--user-data-dir={user_data_dir}")
    opts.add_argument(f"--profile-directory={profile_dir}")
    opts.add_argument("--no-first-run")
    opts.add_argument("--no-default-browser-check")
    mon_rect = None if headless else get_display_work_area(monitor_mode)
    if mon_rect:
        m_left, m_top, m_w, m_h = mon_rect
        win_w = m_w
        win_h = m_h
        opts.add_argument(f"--window-position={m_left},{m_top}")
        opts.add_argument(f"--window-size={win_w},{win_h}")
        print(f"[DISPLAY 2] Menempatkan Chrome bot di monitor '{monitor_mode}' (x={m_left}, y={m_top}, {win_w}x{win_h})")
    else:
        opts.add_argument("--window-size=1080,1000")
    # Matikan akselerasi GPU agar tidak mengganggu performa FPS game di layar utama
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-extensions")
    opts.add_argument("--disable-background-networking")
    opts.add_argument("--disable-sync")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    if headless:
        opts.add_argument("--headless=new")

    try:
        drv = webdriver.Chrome(options=opts)
        if mon_rect:
            place_chrome_on_monitor_no_focus(drv, mon_rect)
        return drv
    except WebDriverException as exc:
        raise RuntimeError(
            f"Gagal membuka Chrome Bot Profile di '{user_data_dir}'. "
            "Pastikan tidak ada proses bot lain yang memakai folder profil YANG SAMA persis. "
            f"Detail: {exc}"
        ) from exc


def safe_click(driver: webdriver.Chrome, elem) -> None:
    try:
        elem.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", elem)


def find_first_visible(driver: webdriver.Chrome, locators: list[tuple[str, str]], timeout: int = 12):
    deadline = time.time() + timeout
    while time.time() < deadline:
        for by, sel in locators:
            try:
                elems = driver.find_elements(by, sel)
                for el in elems:
                    if el.is_displayed():
                        return el
            except Exception:
                pass
        time.sleep(0.4)
    return None


def click_new_post(driver: webdriver.Chrome, blog_id: str) -> None:
    posts_url = f"https://www.blogger.com/blog/posts/{blog_id}"
    driver.get(posts_url)
    time.sleep(3)

    if "accounts.google.com" in (driver.current_url or "") or "blogger.com/about" in (driver.current_url or ""):
        print("\n[LOGIN 1 KALI SAJA] Silakan login ke akun Google Blogger di jendela Chrome yang terbuka.")
        print("                   Sesi login akan tersimpan permanen di chrome_bot_profile (maks. tunggu 3 menit)...")
        WebDriverWait(driver, 180).until(lambda d: "blogger.com/blog/" in (d.current_url or ""))
        driver.get(posts_url)
        time.sleep(3)

    new_post_btn = find_first_visible(
        driver,
        [
            (By.XPATH, "//span[contains(., 'Postingan Baru') or contains(., 'New Post')]/ancestor::div[@role='button'][1]"),
            (By.XPATH, "//div[@role='button' and (@aria-label='Postingan Baru' or @aria-label='New Post')]"),
            (By.CSS_SELECTOR, "div[role='button'][aria-label*='Post'], div[role='button'][aria-label*='Postingan']"),
        ],
        timeout=20,
    )
    if new_post_btn is None:
        raise RuntimeError("Tombol 'Postingan Baru / New Post' tidak ditemukan di dashboard Blogger.")
    safe_click(driver, new_post_btn)

    # Tunggu halaman editor terbuka
    WebDriverWait(driver, 25).until(lambda d: "/blog/post/edit/" in (d.current_url or ""))
    time.sleep(2.5)


def upload_image_in_blogger_editor(driver: webdriver.Chrome, image_path: Path, timeout: int = 60) -> None:
    """Klik Sisipkan Gambar -> Upload dari Komputer -> kirim path file ke input[type=file] di iframe Picker -> klik Pilih."""
    abs_path = str(image_path.resolve())

    # 1. Klik tombol Insert image di toolbar editor
    insert_img_btn = find_first_visible(
        driver,
        [
            (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Sisipkan gambar') or contains(@aria-label,'Insert image'))]"),
            (By.XPATH, "//button[contains(@aria-label,'Sisipkan gambar') or contains(@aria-label,'Insert image')]"),
            (By.CSS_SELECTOR, "[data-tooltip*='gambar'], [data-tooltip*='image']"),
        ],
        timeout=15,
    )
    if insert_img_btn is None:
        raise RuntimeError("Tombol 'Sisipkan gambar / Insert image' tidak ditemukan di toolbar Blogger.")
    safe_click(driver, insert_img_btn)
    time.sleep(1.0)

    # 2. Klik menu "Upload dari komputer / Upload from computer"
    upload_menu = find_first_visible(
        driver,
        [
            (By.XPATH, "//*[self::span or self::div][contains(text(),'Upload dari komputer') or contains(text(),'Upload from computer')]"),
            (By.XPATH, "//div[@role='menuitem'][contains(.,'komputer') or contains(.,'computer')]"),
        ],
        timeout=12,
    )
    if upload_menu is None:
        raise RuntimeError("Menu 'Upload dari komputer / Upload from computer' tidak muncul.")
    safe_click(driver, upload_menu)
    time.sleep(2.0)

    # 3. Cari <input type="file"> di dokumen utama maupun di dalam iframe Google Picker
    file_input = None
    switched_iframe = False
    deadline = time.time() + 20
    while time.time() < deadline and file_input is None:
        driver.switch_to.default_content()
        inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if inputs:
            file_input = inputs[0]
            break

        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        for fr in iframes:
            try:
                driver.switch_to.default_content()
                driver.switch_to.frame(fr)
                sub_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
                if sub_inputs:
                    file_input = sub_inputs[0]
                    switched_iframe = True
                    break
            except Exception:
                continue
        if file_input is None:
            time.sleep(0.6)

    if file_input is None:
        driver.switch_to.default_content()
        raise RuntimeError("Elemen <input type='file'> di dialog Upload Blogger tidak ditemukan.")

    print(f"      [SELENIUM] Mengunggah file: {image_path.name} ...")
    file_input.send_keys(abs_path)

    # 4. Tunggu tombol "Pilih / Select" aktif setelah upload selesai, lalu klik
    select_btn = None
    wait_end = time.time() + timeout
    while time.time() < wait_end:
        # Cek di frame saat ini dulu, lalu default_content
        candidates = driver.find_elements(
            By.XPATH,
            "//div[@role='button' and (normalize-space()='Pilih' or normalize-space()='Select')] | "
            "//button[normalize-space()='Pilih' or normalize-space()='Select'] | "
            "//span[normalize-space()='Pilih' or normalize-space()='Select']/ancestor::div[@role='button'][1]",
        )
        for btn in candidates:
            try:
                disabled = btn.get_attribute("aria-disabled")
                if btn.is_displayed() and disabled != "true":
                    select_btn = btn
                    break
            except Exception:
                pass
        if select_btn is not None:
            break
        time.sleep(0.8)

    if select_btn is not None:
        safe_click(driver, select_btn)
        time.sleep(2.5)
    elif switched_iframe:
        driver.switch_to.default_content()
        # Cek jika tombol Pilih berada di luar iframe
        outer_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Pilih' or normalize-space()='Select']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//button[normalize-space()='Pilih' or normalize-space()='Select']"),
            ],
            timeout=10,
        )
        if outer_btn is not None:
            safe_click(driver, outer_btn)
            time.sleep(2.5)

    driver.switch_to.default_content()
    time.sleep(1.2)

    # 5. Jika editor sudah di mode Tampilan HTML, Blogger menampilkan popup "Pilih tata letak." -> pilih Ukuran asli & klik Oke (data-id="EBS5u")
    layout_ok_btn = find_first_visible(
        driver,
        [
            (By.CSS_SELECTOR, "div[role='dialog'] div[role='button'][data-id='EBS5u']"),
            (By.XPATH, "//div[@role='dialog']//span[normalize-space()='Oke' or normalize-space()='OKE' or normalize-space()='OK']/ancestor::div[@role='button'][1]"),
            (By.XPATH, "//button[normalize-space()='Oke' or normalize-space()='OKE' or normalize-space()='OK']"),
        ],
        timeout=8,
    )
    if layout_ok_btn is not None:
        # Opsional pilih Ukuran asli (data-value="original") dan Tengah (data-value="center")
        for radio_sel in ("div[role='dialog'] div[role='radio'][data-value='original']", "div[role='dialog'] div[role='radio'][data-value='center']"):
            radio_el = find_first_visible(driver, [(By.CSS_SELECTOR, radio_sel)], timeout=2)
            if radio_el is not None:
                safe_click(driver, radio_el)
                time.sleep(0.2)
        print("      [SELENIUM] Klik 'Oke' (data-id=EBS5u) pada dialog Pilih tata letak...")
        safe_click(driver, layout_ok_btn)
        time.sleep(2.0)


def switch_to_html_view_and_extract_urls(driver: webdriver.Chrome) -> tuple[list[str], object]:
    """Beralih ke mode Tampilan HTML (jika belum), ambil URL googleusercontent.com, dan kembalikan (urls, editor)."""
    already_html = driver.execute_script("return Boolean(document.querySelector('.CodeMirror'));")
    if not already_html:
        # Klik tombol dropdown mode tampilan (ikon pensil di kiri toolbar)
        mode_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Tampilan') or contains(@aria-label,'view') or contains(@aria-label,'Compose'))]"),
                (By.CSS_SELECTOR, "div[role='button'][aria-label*='HTML'], div[role='button'][aria-label*='Tampilan']"),
            ],
            timeout=10,
        )
        if mode_btn is not None:
            safe_click(driver, mode_btn)
            time.sleep(0.8)
            html_opt = find_first_visible(
                driver,
                [
                    (By.XPATH, "//*[contains(text(),'Tampilan HTML') or contains(text(),'HTML view')]"),
                ],
                timeout=6,
            )
            if html_opt is not None:
                safe_click(driver, html_opt)
                time.sleep(1.5)

    # Ambil isi HTML dari CodeMirror / textarea
    raw_html = ""
    editor_el = None
    for _ in range(15):
        raw_html = driver.execute_script(
            """
            const cm = document.querySelector('.CodeMirror');
            if (cm && cm.CodeMirror) return cm.CodeMirror.getValue();
            const ta = document.querySelector('textarea[aria-label*="HTML"], textarea.editable');
            if (ta) return ta.value;
            return document.body.innerHTML;
            """
        ) or ""
        urls = fab.extract_blogger_image_urls(raw_html, raise_if_empty=False)
        if urls:
            return urls, editor_el
        time.sleep(1.0)

    raise RuntimeError("URL gambar googleusercontent.com belum ditemukan di Tampilan HTML Blogger.")


def set_html_content_in_editor(driver: webdriver.Chrome, html_str: str) -> None:
    ok = driver.execute_script(
        """
        const html = arguments[0];
        const cm = document.querySelector('.CodeMirror');
        if (cm && cm.CodeMirror) {
            cm.CodeMirror.setValue(html);
            cm.CodeMirror.save();
            return true;
        }
        const ta = document.querySelector('textarea[aria-label*="HTML"], textarea');
        if (ta) {
            ta.focus();
            ta.value = html;
            ta.dispatchEvent(new Event('input', { bubbles: true }));
            ta.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        }
        return false;
        """,
        html_str,
    )
    if not ok:
        raise RuntimeError("Gagal menyisipkan HTML SEO ke editor Blogger.")
    time.sleep(1.0)


def next_sequential_label_slug(labels: list[str], log_data: dict, category: str = "", title: str = "") -> str:
    """
    Membuat slug hybrid jangka panjang ramah SEO (3-4 kata kunci utama + nomor urut per label):
    contoh: pintu-klasik-ukir-mahoni-1, pintu-klasik-jati-ukir-2, lemari-pintu-klasik-mahoni-1.
    Nomor urut per kategori disimpan di slug_counters.json (ikut disinkronkan ke GitHub)
    dan dicek terhadap posted_log.json agar tidak pernah duplikat selamanya.
    """
    raw_lbl = (labels[0] if labels else "") or category or "produk"
    bucket = fab.slugify(raw_lbl, limit=30) or "produk"

    counters = {}
    if SLUG_COUNTERS_FILE.exists():
        try:
            loaded = json.loads(SLUG_COUNTERS_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                counters = loaded
        except Exception:
            counters = {}

    max_n = int(counters.get(bucket, 0) or 0)
    pat = re.compile(rf"^{re.escape(bucket)}(?:-[a-z0-9]+)*-(\d+)$", re.I)
    for entry in (log_data.get("posted") or []):
        for field in ("slug", "live_url"):
            val = str(entry.get(field) or "").strip()
            if not val:
                continue
            if "/" in val:
                val = val.rstrip("/").split("/")[-1]
            val = re.sub(r"\.html$", "", val, flags=re.I)
            m = pat.match(val)
            if m:
                max_n = max(max_n, int(m.group(1)))

    next_n = max_n + 1
    counters[bucket] = next_n
    try:
        SLUG_COUNTERS_FILE.write_text(json.dumps(counters, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

    # Susun basis 3-4 kata kunci utama (label + kata kunci spesifik dari judul, tanpa stopword)
    stopwords = {"jual", "kayu", "dan", "yang", "dengan", "untuk", "dari", "di", "cat", "sultan", "furniture", "jepara", "mewah"}
    base_tokens = bucket.split("-")
    seen = set(base_tokens)
    title_slug = fab.slugify(title, limit=80)
    for tok in title_slug.split("-"):
        if not tok or tok in seen or tok in stopwords or tok.isdigit():
            continue
        base_tokens.append(tok)
        seen.add(tok)
        if len(base_tokens) >= 4:
            break

    base_slug = "-".join(base_tokens)[:52].strip("-") or bucket
    return f"{base_slug}-{next_n}"


def wait_for_blogger_saved(driver: webdriver.Chrome, min_wait: float = 3.5, max_wait: float = 9.0) -> None:
    """
    Memberi jeda & menunggu indikator auto-save Blogger selesai ('Perubahan disimpan' / 'Saved')
    agar Custom Permalink (slug) benar-benar tersimpan di server Blogger sebelum Publish.
    """
    try:
        # Pemicu simpan draf ringan (Ctrl+S) bila fokus di luar input
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.CONTROL + "s")
    except Exception:
        pass

    time.sleep(min_wait)
    deadline = time.time() + max(0.0, max_wait - min_wait)
    while time.time() < deadline:
        try:
            is_saving = driver.execute_script(
                """
                const els = document.querySelectorAll('[aria-label], [data-tooltip], span, div');
                for (const el of els) {
                    const t = ((el.getAttribute('aria-label') || '') + ' ' + (el.getAttribute('data-tooltip') || '')).toLowerCase();
                    if (t.includes('menyimpan') || t.includes('saving')) return true;
                }
                return false;
                """
            )
            if not is_saving:
                break
        except Exception:
            break
        time.sleep(0.5)
    time.sleep(1.0)


def set_blogger_permalink_slug(driver: webdriver.Chrome, slug: str) -> bool:
    """
    Mengisi Link permanen khusus / Custom Permalink (slug SEO) di panel kanan editor Blogger
    dengan pengaman 3 lapis anti 'blog-post.html':
    1. Buka panel Setelan postingan jika tertutup.
    2. Pilih Link permanen khusus & isi slug bersih (dengan fallback native setter).
    3. Verifikasi nilai input & preview URL tidak mengandung 'blog-post' sebelum publish.
    """
    clean_slug = fab.slugify(slug, limit=65)
    if not clean_slug:
        return False

    for attempt in (1, 2):
        try:
            # 1. Pastikan panel kanan "Setelan postingan / Post settings" terbuka
            perm_toggle = find_first_visible(
                driver,
                [
                    (By.XPATH, "//*[self::span or self::div][normalize-space()='Link permanen' or normalize-space()='Permalink']"),
                    (By.XPATH, "//*[contains(text(),'Link permanen') or contains(text(),'Permalink')]"),
                ],
                timeout=5,
            )
            if perm_toggle is None:
                sidebar_btn = find_first_visible(
                    driver,
                    [
                        (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Setelan') or contains(@aria-label,'settings') or contains(@aria-label,'Settings'))]"),
                        (By.CSS_SELECTOR, "div[role='button'][aria-label*='Setelan'], div[role='button'][aria-label*='settings' i]"),
                    ],
                    timeout=4,
                )
                if sidebar_btn is not None:
                    safe_click(driver, sidebar_btn)
                    time.sleep(0.8)
                perm_toggle = find_first_visible(
                    driver,
                    [
                        (By.XPATH, "//*[self::span or self::div][normalize-space()='Link permanen' or normalize-space()='Permalink']"),
                        (By.XPATH, "//*[contains(text(),'Link permanen') or contains(text(),'Permalink')]"),
                    ],
                    timeout=6,
                )

            if perm_toggle is None:
                print(f"      [SLUG WARN #{attempt}] Menu 'Link permanen / Permalink' tidak terlihat.")
                continue

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", perm_toggle)

            # 2. Cari & pilih radio "Link permanen khusus / Custom Permalink"
            radio_locators = [
                (By.XPATH, "//div[@role='radio' and (contains(@aria-label,'khusus') or contains(@aria-label,'Custom'))]"),
                (By.XPATH, "//*[contains(text(),'Link permanen khusus') or contains(text(),'Custom Permalink')]/ancestor::*[@role='radio'][1]"),
                (By.XPATH, "//*[contains(text(),'Link permanen khusus') or contains(text(),'Custom Permalink')]"),
            ]
            custom_radio = find_first_visible(driver, radio_locators, timeout=2)
            if custom_radio is None:
                safe_click(driver, perm_toggle)
                time.sleep(0.8)
                custom_radio = find_first_visible(driver, radio_locators, timeout=6)

            if custom_radio is None:
                print(f"      [SLUG WARN #{attempt}] Opsi 'Link permanen khusus / Custom Permalink' tidak ditemukan.")
                continue

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", custom_radio)
            safe_click(driver, custom_radio)
            time.sleep(0.8)

            # 3. Isi kotak input teks slug kustom (tanpa .html) — dukung <input> tanpa atribut type="text"
            slug_input = find_first_visible(
                driver,
                [
                    (By.XPATH, "//*[contains(text(),'Link permanen khusus') or contains(text(),'Custom Permalink')]/following::input[not(@type) or @type='text' or @type='search'][1]"),
                    (By.XPATH, "//*[contains(text(),'.html')]/preceding::input[not(@type) or @type='text' or @type='search'][1]"),
                    (By.XPATH, "//input[contains(@aria-label,'Link permanen') or contains(@aria-label,'Permalink') or contains(@aria-label,'khusus') or contains(@aria-label,'Custom')]"),
                    (By.CSS_SELECTOR, "input[aria-label*='permalink' i], input[aria-label*='permanen' i]"),
                ],
                timeout=6,
            )
            if slug_input is None:
                # Fallback JS: cari input yang terlihat di dekat teks '.html' atau 'Link permanen khusus'
                slug_input = driver.execute_script(
                    """
                    const inputs = Array.from(document.querySelectorAll('input'));
                    for (const inp of inputs) {
                        const rect = inp.getBoundingClientRect();
                        if (rect.width < 30 || rect.height < 10) continue;
                        const aria = (inp.getAttribute('aria-label') || '').toLowerCase();
                        if (aria.includes('judul') || aria.includes('title') || aria.includes('telusuri') || aria.includes('search')) continue;
                        const parentTxt = (inp.parentElement && inp.parentElement.parentElement) ? inp.parentElement.parentElement.innerText : '';
                        if (parentTxt.includes('.html') || parentTxt.toLowerCase().includes('permanen') || parentTxt.toLowerCase().includes('permalink')) {
                            return inp;
                        }
                    }
                    return null;
                    """
                )
            if slug_input is None:
                print(f"      [SLUG WARN #{attempt}] Kolom input slug khusus tidak muncul.")
                continue

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", slug_input)
            safe_click(driver, slug_input)
            slug_input.send_keys(Keys.CONTROL + "a")
            slug_input.send_keys(Keys.BACKSPACE)
            slug_input.send_keys(clean_slug)
            driver.execute_script(
                "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));"
                "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
                slug_input,
            )
            time.sleep(0.4)

            # Verifikasi nilai input; jika masih kosong/berbeda, pakai native HTMLInputElement value setter
            cur_val = (slug_input.get_attribute("value") or "").strip().lower()
            if clean_slug.lower() not in cur_val:
                driver.execute_script(
                    """
                    const el = arguments[0];
                    const val = arguments[1];
                    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    setter.call(el, val);
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true }));
                    """,
                    slug_input,
                    clean_slug,
                )
                time.sleep(0.4)

            slug_input.send_keys(Keys.TAB)
            driver.execute_script("arguments[0].dispatchEvent(new Event('blur', {bubbles:true}));", slug_input)
            time.sleep(1.2)

            final_val = (slug_input.get_attribute("value") or "").strip()
            if final_val and "blog-post" not in final_val.lower():
                print(f"      [SELENIUM SLUG OK] Custom Permalink terverifikasi: {final_val}.html — menunggu Blogger menyimpan...")
                wait_for_blogger_saved(driver, min_wait=4.0, max_wait=10.0)
                return True
            print(f"      [SLUG RETRY #{attempt}] Nilai slug terbaca '{final_val}', mencoba ulang...")
        except Exception as exc:
            print(f"      [SLUG WARN #{attempt}] Gagal mengisi Custom Permalink ({exc}).")
            time.sleep(0.8)

    return False


def set_blogger_location(driver: webdriver.Chrome, location_name: str) -> bool:
    """Mengisi panel 'Lokasi / Location' di sidebar kanan editor Blogger dengan nama kawasan/hotel/apartemen mewah."""
    loc = fab.clean(location_name)
    if not loc:
        return False
    try:
        loc_toggle = find_first_visible(
            driver,
            [
                (By.XPATH, "//*[self::span or self::div][normalize-space()='Lokasi' or normalize-space()='Location']"),
                (By.XPATH, "//*[contains(text(),'Lokasi') or contains(text(),'Location')]"),
            ],
            timeout=5,
        )
        if loc_toggle is None:
            print("      [LOKASI WARN] Menu 'Lokasi / Location' tidak ditemukan di sidebar.")
            return False

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", loc_toggle)

        loc_input_locators = [
            (By.XPATH, "//input[contains(@aria-label,'Telusuri') or contains(@aria-label,'Search') or contains(@aria-label,'Lokasi') or contains(@aria-label,'Location')]"),
            (By.XPATH, "//*[self::span or self::div][normalize-space()='Lokasi' or normalize-space()='Location']/following::input[@type='text'][1]"),
            (By.CSS_SELECTOR, "input[placeholder*='Telusuri' i], input[placeholder*='Search' i], input[placeholder*='location' i]"),
        ]
        loc_input = find_first_visible(driver, loc_input_locators, timeout=2)
        if loc_input is None:
            safe_click(driver, loc_toggle)
            time.sleep(0.8)
            loc_input = find_first_visible(driver, loc_input_locators, timeout=6)

        if loc_input is None:
            print("      [LOKASI WARN] Kolom input pencarian Lokasi tidak muncul.")
            return False

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", loc_input)
        safe_click(driver, loc_input)
        loc_input.send_keys(Keys.CONTROL + "a")
        loc_input.send_keys(Keys.BACKSPACE)
        loc_input.send_keys(loc)
        time.sleep(0.4)
        loc_input.send_keys(Keys.ENTER)
        time.sleep(1.5)

        # Jika ada tombol Telusuri / Search di sebelah input lokasi, klik juga sebagai cadangan
        search_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//*[self::span or self::div][normalize-space()='Lokasi' or normalize-space()='Location']/following::div[@role='button'][contains(@aria-label,'Telusuri') or contains(@aria-label,'Search')][1]"),
            ],
            timeout=2,
        )
        if search_btn is not None:
            safe_click(driver, search_btn)
            time.sleep(1.2)

        print(f"      [SELENIUM LOKASI OK] Lokasi postingan disetel: {loc}")
        return True
    except Exception as exc:
        print(f"      [LOKASI WARN] Gagal mengisi Lokasi ({exc}), lanjut publish.")
        return False


def fill_title_and_labels(driver: webdriver.Chrome, title: str = "", labels: list[str] | None = None, meta_desc: str = "", slug: str = "", location_name: str = "") -> None:
    # 1. Isi Judul hanya jika belum diisi pada langkah awal
    if title:
        title_input = find_first_visible(
            driver,
            [
                (By.CSS_SELECTOR, "input[aria-label='Judul'], input[aria-label='Title']"),
                (By.XPATH, "//input[contains(@aria-label,'Judul') or contains(@aria-label,'Title')]"),
            ],
            timeout=12,
        )
        if title_input is None:
            raise RuntimeError("Kolom Judul artikel Blogger tidak ditemukan.")
        safe_click(driver, title_input)
        title_input.send_keys(Keys.CONTROL + "a")
        title_input.send_keys(title)
        time.sleep(0.5)

    # 2. Isi Label (khusus nama barang saja, dipisah koma)
    if labels:
        label_str = ", ".join(labels)
        label_input = find_first_visible(
            driver,
            [
                (By.CSS_SELECTOR, "textarea[aria-label*='Label'], input[aria-label*='Label']"),
                (By.XPATH, "//*[contains(@aria-label,'Pisahkan label') or contains(@aria-label,'Separate labels')]"),
            ],
            timeout=8,
        )
        if label_input is not None:
            safe_click(driver, label_input)
            label_input.send_keys(Keys.CONTROL + "a")
            label_input.send_keys(label_str)
            time.sleep(0.5)

    # 2b. Isi Link Permanen Khusus / Custom Permalink (Slug SEO)
    if slug:
        set_blogger_permalink_slug(driver, slug)

    # 3. Isi Deskripsi Penelusuran (Search Description) jika panelnya tersedia
    if meta_desc:
        desc_toggle = find_first_visible(
            driver,
            [(By.XPATH, "//*[contains(text(),'Deskripsi Penelusuran') or contains(text(),'Search Description')]")],
            timeout=4,
        )
        if desc_toggle is not None:
            try:
                safe_click(driver, desc_toggle)
                time.sleep(0.5)
                desc_box = find_first_visible(
                    driver,
                    [(By.XPATH, "//textarea[contains(@aria-label,'Deskripsi') or contains(@aria-label,'Search')]")],
                    timeout=4,
                )
                if desc_box is not None:
                    safe_click(driver, desc_box)
                    desc_box.send_keys(Keys.CONTROL + "a")
                    safe_desc = meta_desc if len(meta_desc) <= 150 else meta_desc[:147].rsplit(" ", 1)[0].rstrip(",;:") + "."
                    desc_box.send_keys(safe_desc)
            except Exception:
                pass

    # 4. Isi Lokasi (kawasan elit / perumahan mewah / hotel / apartemen)
    if location_name:
        set_blogger_location(driver, location_name)


def publish_or_save_post(driver: webdriver.Chrome, publish: bool = True) -> None:
    if publish:
        # Jeda ekstra sebelum Publish agar semua perubahan (slug, label, lokasi, HTML) tuntas tersimpan
        wait_for_blogger_saved(driver, min_wait=3.0, max_wait=8.0)
        pub_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Publikasikan' or normalize-space()='Publish']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//div[@role='button' and (@aria-label='Publikasikan' or @aria-label='Publish')]"),
            ],
            timeout=12,
        )
        if pub_btn is None:
            raise RuntimeError("Tombol 'Publikasikan / Publish' tidak ditemukan.")
        safe_click(driver, pub_btn)
        time.sleep(1.2)

        # Klik Konfirmasi pada popup konfirmasi publikasi
        confirm_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Konfirmasi' or normalize-space()='Confirm']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//button[normalize-space()='Konfirmasi' or normalize-space()='Confirm']"),
            ],
            timeout=10,
        )
        if confirm_btn is not None:
            safe_click(driver, confirm_btn)
        time.sleep(4.0)
    else:
        # Simpan draft (Ctrl+S)
        driver.find_element(By.TAG_NAME, "body").send_keys(Keys.CONTROL + "s")
        time.sleep(3.0)


def revert_current_editor_to_draft(driver: webdriver.Chrome) -> bool:
    """Klik 'Kembalikan ke draf / Revert to draft' di toolbar editor Blogger."""
    direct_btn = find_first_visible(
        driver,
        [
            (By.XPATH, "//span[contains(normalize-space(),'Kembalikan ke draf') or contains(normalize-space(),'Revert to draft')]/ancestor::div[@role='button'][1]"),
            (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Kembalikan ke draf') or contains(@aria-label,'Revert to draft'))]"),
        ],
        timeout=3,
    )
    if direct_btn is not None:
        safe_click(driver, direct_btn)
        time.sleep(2.5)
        return True

    dropdown_btn = find_first_visible(
        driver,
        [
            (By.XPATH, "//div[@role='button' and (contains(@aria-label,'Opsi publikasi') or contains(@aria-label,'Publish options') or contains(@aria-label,'Opsi lainnya') or contains(@aria-label,'More options'))]"),
            (By.XPATH, "//span[normalize-space()='Perbarui' or normalize-space()='Update']/ancestor::div[@role='button'][1]/following-sibling::div[@role='button'][1]"),
        ],
        timeout=6,
    )
    if dropdown_btn is not None:
        safe_click(driver, dropdown_btn)
        time.sleep(0.8)
        menu_item = find_first_visible(
            driver,
            [
                (By.XPATH, "//*[@role='menuitem'][contains(.,'Kembalikan ke draf') or contains(.,'Revert to draft')]"),
                (By.XPATH, "//*[self::span or self::div][contains(text(),'Kembalikan ke draf') or contains(text(),'Revert to draft')]"),
            ],
            timeout=6,
        )
        if menu_item is not None:
            safe_click(driver, menu_item)
            time.sleep(2.5)
            return True
    return False


def get_latest_published_post_url(driver: webdriver.Chrome, blog_id: str, post_id: str = "") -> str:
    """Membuka daftar postingan Blogger untuk membaca URL tayang asli (tombol Lihat / View) dari artikel terbaru."""
    posts_url = f"https://www.blogger.com/blog/posts/{blog_id}"
    driver.get(posts_url)
    time.sleep(3.0)
    live_url = driver.execute_script(
        """
        const postId = arguments[0] || '';
        // 1. Jika postId diketahui, cari baris yang memuat link edit postId lalu ambil link .html di baris yang sama
        if (postId) {
            const editA = document.querySelector(`a[href*="/blog/post/edit/"][href*="${postId}"]`);
            if (editA) {
                let row = editA.closest('[role="listitem"], li, div[data-post-id], div');
                for (let up = 0; up < 6 && row; up++) {
                    const viewA = row.querySelector('a[href*=".html"][target="_blank"], a[aria-label*="Lihat"][href*="http"], a[aria-label*="View"][href*="http"]');
                    if (viewA && viewA.href) return viewA.href;
                    row = row.parentElement;
                }
            }
        }
        // 2. Fallback: ambil link tombol Lihat / View postingan paling atas (terbaru)
        const firstView = document.querySelector('a[aria-label*="Lihat"][href*=".html"], a[aria-label*="View"][href*=".html"], a[href*=".html"][target="_blank"]');
        return firstView ? firstView.href : '';
        """,
        post_id,
    )
    return str(live_url or "").strip()


def verify_or_revert_blogpost_slug(
    driver: webdriver.Chrome,
    make_driver,
    blog_id: str,
    edit_url: str,
    target_slug: str,
) -> tuple[webdriver.Chrome, str]:
    """
    Melihat URL tayang asli postingan setelah publish:
    - Jika URL sudah rapi (bukan 'blog-post*.html'), selesai.
    - Jika masih 'blog-post*.html':
      1. Tutup browser & tunggu 1 menit (60 detik).
      2. Buka browser lagi -> buka editor -> Revert to Draft (Kembalikan ke draf).
      3. Tutup browser lagi.
      4. Buka browser lagi -> buka editor -> isi Link permanen khusus (slug) -> tunggu simpan -> Publish.
    """
    if not edit_url or "/blog/post/edit/" not in edit_url or not target_slug:
        return driver, ""

    post_id = edit_url.rstrip("/").split("/")[-1].split("?")[0]
    live_url = ""

    for attempt in (1, 2):
        try:
            live_url = get_latest_published_post_url(driver, blog_id, post_id=post_id)
            print(f"      [CEK URL TAYANG #{attempt}] {live_url or '(URL tayang belum terbaca)'}")

            if live_url and "blog-post" not in live_url.lower():
                print(f"      [SLUG TERVERIFIKASI OK] URL tayang sudah sesuai: {live_url}")
                return driver, live_url

            if attempt == 1:
                slug_to_try = target_slug
            else:
                m_seq = re.match(r"^(.+)-(\d+)$", target_slug)
                slug_to_try = f"{m_seq.group(1)}-{int(m_seq.group(2)) + 1}" if m_seq else f"{target_slug}-2"

            # 1. Tutup browser & tunggu 1 menit (60 detik)
            print(f"      [AUTO-FIX SLUG #{attempt}] URL masih 'blog-post'. Menutup browser lalu menunggu 60 detik...")
            try:
                driver.quit()
            except Exception:
                pass
            time.sleep(60)

            # 2. Buka browser lagi -> buka editor -> Revert to Draft
            print(f"      [AUTO-FIX SLUG #{attempt}] Membuka browser kembali untuk Revert to Draft...")
            driver = make_driver()
            driver.get(edit_url)
            time.sleep(4.0)
            reverted = revert_current_editor_to_draft(driver)
            if reverted:
                print(f"      [AUTO-FIX SLUG #{attempt}] Berhasil Revert to Draft. Menunggu 3 detik lalu menutup browser...")
            else:
                print(f"      [AUTO-FIX SLUG #{attempt}] Status sudah Draf / tombol Revert tidak terlihat. Menutup browser...")
            time.sleep(3.0)

            # 3. Tutup browser lagi setelah Revert to Draft
            try:
                driver.quit()
            except Exception:
                pass
            time.sleep(5.0)

            # 4. Buka browser lagi -> buka editor -> beri slug -> tunggu simpan -> Publish
            print(f"      [AUTO-FIX SLUG #{attempt}] Membuka browser lagi untuk mengisi slug '{slug_to_try}.html'...")
            driver = make_driver()
            driver.get(edit_url)
            time.sleep(5.0)

            if set_blogger_permalink_slug(driver, slug_to_try):
                print(f"      [AUTO-FIX SLUG #{attempt}] Slug '{slug_to_try}.html' terkirim -> tunggu 6-12 detik agar tersimpan...")
                wait_for_blogger_saved(driver, min_wait=6.0, max_wait=12.0)
                publish_or_save_post(driver, publish=True)
                time.sleep(3.5)
            else:
                wait_for_blogger_saved(driver, min_wait=3.0, max_wait=8.0)
                publish_or_save_post(driver, publish=True)
                print(f"      [AUTO-FIX SLUG WARN #{attempt}] Input slug belum terverifikasi, artikel dipublikasikan kembali.")
        except Exception as exc:
            print(f"      [AUTO-FIX SLUG WARN #{attempt}] Gangguan saat cek/perbaiki URL ({exc}).")
            break

    try:
        live_url = get_latest_published_post_url(driver, blog_id, post_id=post_id)
        if live_url:
            print(f"      [URL AKHIR] {live_url}")
    except Exception:
        pass
    return driver, live_url


def update_published_post_title(driver: webdriver.Chrome, edit_url: str, full_title: str) -> bool:
    """
    Cara super simple mengunci slug di Blogger tanpa API & tanpa sentuh panel Link permanen khusus:
    Setelah publish pertama dengan judul=slug (mis. 'pintu klasik ukir mahoni 1') agar URL terkunci
    otomatis ke 'pintu-klasik-ukir-mahoni-1.html', buka kembali editor -> ganti Judul ke judul lengkap ->
    klik 'Perbarui / Update' (URL permanen tetap terkunci, tidak berubah!).
    """
    if not edit_url or "/blog/post/edit/" not in edit_url or not full_title:
        return False
    try:
        driver.get(edit_url)
        time.sleep(3.0)
        title_el = find_first_visible(
            driver,
            [
                (By.CSS_SELECTOR, "input[aria-label='Judul'], input[aria-label='Title']"),
                (By.XPATH, "//input[contains(@aria-label,'Judul') or contains(@aria-label,'Title')]"),
            ],
            timeout=12,
        )
        if title_el is None:
            print("      [UPDATE JUDUL WARN] Kolom Judul tidak ditemukan saat update judul.")
            return False

        safe_click(driver, title_el)
        title_el.send_keys(Keys.CONTROL + "a")
        title_el.send_keys(Keys.BACKSPACE)
        title_el.send_keys(full_title)
        title_el.send_keys(Keys.TAB)
        time.sleep(1.5)

        upd_btn = find_first_visible(
            driver,
            [
                (By.XPATH, "//span[normalize-space()='Perbarui' or normalize-space()='Update']/ancestor::div[@role='button'][1]"),
                (By.XPATH, "//div[@role='button' and (@aria-label='Perbarui' or @aria-label='Update')]"),
            ],
            timeout=10,
        )
        if upd_btn is None:
            print("      [UPDATE JUDUL WARN] Tombol 'Perbarui / Update' tidak ditemukan.")
            return False

        safe_click(driver, upd_btn)
        time.sleep(3.5)
        print(f"      [UPDATE JUDUL OK] Judul diubah ke judul lengkap: {full_title}")
        return True
    except Exception as exc:
        print(f"      [UPDATE JUDUL WARN] Gagal update judul lengkap ({exc}).")
        return False


def update_manifest_from_posted_log(log_data: dict) -> None:
    names: set[str] = set()
    for entry in log_data.get("posted", []):
        for key in ("original_images", "source_images", "moved_images"):
            for v in entry.get(key) or []:
                n = Path(str(v)).name.strip().lower()
                if n:
                    names.add(n)
    MANIFEST_FILE.write_text(
        json.dumps(
            {
                "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
                "posted_images": sorted(names),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    fab.load_dotenv()
    parser = argparse.ArgumentParser(
        description="Blogger Selenium Auto Image Upload + Full SEO Publisher (Sultan Klasik Furniture)"
    )
    parser.add_argument("--plan", default="products_plan_ai.json", help="File JSON hasil AI")
    parser.add_argument("--image", default="", help="Opsional: nama file/slug spesifik di images/ untuk langsung diupload")
    parser.add_argument("--profile", default="sultan", help="Profil penjual (default: sultan)")
    parser.add_argument("--blog-id", default="", help="Override BLOG_ID")
    parser.add_argument("--chrome-user-data", default=DEFAULT_USER_DATA_DIR, help="Path User Data Chrome")
    parser.add_argument("--chrome-profile", default="Default", help="Nama profil di dalam chrome_bot_profile_sultan (default: Default)")
    parser.add_argument("--seed-profile", default=DEFAULT_SEED_PROFILE, help="Path profil Chrome sumber untuk kloning 1x (default: Profile 37)")
    parser.add_argument("--slug", default="", help="Opsional: paksa Custom Permalink / slug SEO tertentu")
    parser.add_argument("--location", default="", help="Opsional: paksa lokasi Blogger tertentu (kosong = acak kawasan elit/hotel/apartemen)")
    parser.add_argument("--debugger-address", default="", help="Opsional: attach Chrome aktif, mis. 127.0.0.1:9222")
    parser.add_argument("--images-dir", default=str(fab.DEFAULT_IMAGES_DIR), help="Folder gambar sumber")
    parser.add_argument("--posted-images-dir", default=str(fab.DEFAULT_POSTED_IMAGES_DIR), help="Folder arsip foto tayang")
    parser.add_argument("--limit", type=int, default=1, help="Jumlah artikel per eksekusi (default: 1)")
    parser.add_argument("--draft-only", action="store_true", help="Simpan sebagai Draft (tanpa flag = langsung Publish)")
    parser.add_argument("--monitor", default="left", choices=["left", "right", "primary", "auto"], help="Target monitor Chrome bot (default: left = Display 2)")
    parser.add_argument("--headless", action="store_true", help="Jalankan Chrome tanpa jendela (100% latar belakang)")
    args = parser.parse_args()

    blog_id = fab.sanitize_env_value(args.blog_id or os.getenv("BLOG_ID") or "")
    if not blog_id:
        raise ValueError("BLOG_ID belum diatur! Buat file .env di folder proyek berisi: BLOG_ID=angka_id_blog_anda")

    plan_path = Path(args.plan)
    if not plan_path.is_absolute():
        plan_path = BASE_DIR / plan_path
    if not plan_path.exists():
        raise FileNotFoundError(f"File plan tidak ditemukan: {plan_path}")

    raw_plan = json.loads(plan_path.read_text(encoding="utf-8"))
    items = raw_plan.get("items", raw_plan) if isinstance(raw_plan, dict) else raw_plan
    if not isinstance(items, list) or not items:
        print("[INFO] Tidak ada item di plan JSON.")
        return

    seller = fab.load_seller_profile(args.profile)
    url_map = fab.load_url_map()
    log_data = fab.load_posted_log()
    done_image_names = fab.extract_used_image_names(log_data)
    images_dir = Path(args.images_dir)
    posted_images_dir = Path(args.posted_images_dir)
    drafts_dir = fab.DEFAULT_DRAFTS_DIR
    drafts_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(random.SystemRandom().getrandbits(64))

    def find_matching_local_file(item_dict: dict) -> Path | None:
        img_list = item_dict.get("image_files") or []
        candidates: list[str] = []
        if img_list:
            candidates.append(str(img_list[0]).strip())
        slug_val = fab.slugify(fab.clean(item_dict.get("seo_slug")) or fab.clean(item_dict.get("title")), limit=60)
        if slug_val:
            for ext in (".webp", ".jpg", ".jpeg", ".png", ".gif"):
                candidates.append(f"{slug_val}{ext}")
        for cand in candidates:
            fp = images_dir / cand
            if fp.exists() and fp.is_file():
                return fp
        return None

    queue: list[tuple[dict, Path]] = []
    if args.image.strip():
        target_raw = args.image.strip()
        target_path = Path(target_raw)
        if not target_path.exists():
            target_path = images_dir / target_raw
        if not target_path.exists():
            for ext in (".webp", ".jpg", ".jpeg", ".png", ".gif"):
                cand = images_dir / f"{target_raw}{ext}"
                if cand.exists():
                    target_path = cand
                    break
        if not target_path.exists():
            raise FileNotFoundError(f"File gambar '{target_raw}' tidak ditemukan di {images_dir}.")

        matched_item = None
        t_stem = target_path.stem.lower()
        t_name = target_path.name.lower()
        for it in items:
            it_slug = fab.slugify(fab.clean(it.get("seo_slug")) or fab.clean(it.get("title")), limit=60)
            it_files = [str(x).strip().lower() for x in (it.get("image_files") or [])]
            if t_name in it_files or t_stem == it_slug or t_stem in it_slug:
                matched_item = dict(it)
                break
        if matched_item is None:
            readable_title = target_path.stem.replace("-", " ").replace("_", " ").strip().title()
            matched_item = {
                "title": readable_title,
                "seo_slug": target_path.stem,
                "image_files": [target_path.name],
            }
        queue.append((matched_item, target_path))
    else:
        # Pilih item yang fotonya ada di folder images/ (baik nama asli maupun yang sudah di-rename SEO)
        for item in items:
            img_path = find_matching_local_file(item)
            if img_path is None:
                continue
            orig_names = [str(x).strip().lower() for x in (item.get("image_files") or [])]
            if img_path.name.lower() in done_image_names or any(n in done_image_names for n in orig_names):
                continue
            queue.append((dict(item), img_path))
            if len(queue) >= max(1, args.limit):
                break

    if not queue:
        print("[SELESAI] Tidak ada foto baru yang siap diposting (semua sudah tayang atau belum ada di images/).")
        return

    print(f"[SELENIUM] Membuka Google Chrome ({args.chrome_profile}) untuk memproses {len(queue)} artikel...")
    def make_driver() -> webdriver.Chrome:
        return build_chrome_driver(
            user_data_dir=args.chrome_user_data,
            profile_dir=args.chrome_profile,
            debugger_address=args.debugger_address,
            headless=args.headless,
            seed_profile=args.seed_profile,
            monitor_mode=args.monitor,
        )

    driver = make_driver()

    try:
        for idx, (item, orig_img_path) in enumerate(queue, start=1):
            title = fab.clean(item.get("title"))
            orig_name = orig_img_path.name
            seo_slug = fab.slugify(fab.clean(item.get("seo_slug")) or re.sub(r"^jual\s+", "", title, flags=re.I), limit=60)
            renamed_path = fab.rename_image_for_seo(orig_img_path, seo_slug=seo_slug, index=0)

            # Siapkan label & slug hybrid SEO terlebih dahulu sebelum membuka editor
            early_labels = fab.build_product_item_labels(item, title, fab.clean(item.get("category")))
            custom_slug = (
                fab.slugify(args.slug.strip(), limit=65)
                if args.slug.strip()
                else next_sequential_label_slug(early_labels, log_data, category=fab.clean(item.get("category")), title=title)
            )

            print(f"\n[{idx}/{len(queue)}] Memproses: {title} ({renamed_path.name})")
            print(f"      [TARGET SLUG] {custom_slug}.html")
            click_new_post(driver, blog_id)

            # LANGKAH 1 (CARA SIMPLE): ISI JUDUL DENGAN SLUG DULU (mis. 'pintu klasik ukir mahoni 1')
            # Biarkan Link permanen di mode Otomatis agar Blogger otomatis mengunci URL menjadi '<slug>.html'
            slug_seed_title = custom_slug.replace("-", " ") if not args.draft_only else title
            early_title_el = find_first_visible(
                driver,
                [
                    (By.CSS_SELECTOR, "input[aria-label='Judul'], input[aria-label='Title']"),
                    (By.XPATH, "//input[contains(@aria-label,'Judul') or contains(@aria-label,'Title')]"),
                ],
                timeout=12,
            )
            if early_title_el is None:
                raise RuntimeError("Kolom Judul artikel Blogger tidak ditemukan.")
            safe_click(driver, early_title_el)
            early_title_el.send_keys(Keys.CONTROL + "a")
            early_title_el.send_keys(slug_seed_title)
            early_title_el.send_keys(Keys.TAB)
            driver.execute_script(
                "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));"
                "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));"
                "arguments[0].dispatchEvent(new Event('blur', {bubbles:true}));",
                early_title_el,
            )
            print(f"      [KUNCI SLUG SIMPLE] Judul awal diisi '{slug_seed_title}' -> menunggu auto-save Blogger...")
            wait_for_blogger_saved(driver, min_wait=3.0, max_wait=7.0)

            # LANGKAH 3: UPLOAD GAMBAR KE EDITOR & EKSTRAK URL BLOGGER
            upload_image_in_blogger_editor(driver, renamed_path)
            image_urls, _ = switch_to_html_view_and_extract_urls(driver)
            print(f"      [URL BLOGGER OK] {image_urls[0]}")

            # LANGKAH 4: SUSUN & MASUKKAN KODE HTML SEO
            used_skus_set = {fab.clean(e.get("sku")).upper() for e in log_data.get("posted", []) if fab.clean(e.get("sku"))}
            cur_sku = fab.clean(item.get("sku"))
            if not cur_sku or cur_sku.upper() in used_skus_set or cur_sku.isdigit():
                item["sku"] = fab.generate_unique_random_sku(used_skus_set, prefix=fab.clean(seller.get("sku_brand")) or "SKF")
            if not item.get("live_url") and custom_slug:
                _now_dt = datetime.datetime.now()
                _site_base = (fab.clean(seller.get("website")) or "https://www.furnituresultan.com").rstrip("/")
                item["live_url"] = f"{_site_base}/{_now_dt.year}/{_now_dt.month:02d}/{custom_slug}.html"
            posted_entries = log_data.get("posted", [])
            used_titles_set = {fab.clean(e.get("title")) for e in posted_entries if fab.clean(e.get("title"))}
            html_str, html_warns, meta_bundle = fab.build_product_html(
                item, seller, image_urls, rng, posted_items=posted_entries, used_titles=used_titles_set
            )
            meta_bundle["warnings"] = html_warns
            meta_bundle["slug"] = custom_slug
            html_path, json_path = fab.save_draft_files(drafts_dir, html_str, meta_bundle)

            set_html_content_in_editor(driver, html_str)

            # LANGKAH 5: ISI LABEL, DESKRIPSI PENELUSURAN & LOKASI (Judul & Slug tidak disentuh lagi!)
            picked_location = args.location.strip() if args.location.strip() else rng.choice(LUXURY_LOCATIONS)
            fill_title_and_labels(
                driver,
                title="",
                labels=meta_bundle["labels"],
                meta_desc=meta_bundle["meta_description"],
                slug="",
                location_name=picked_location,
            )
            post_edit_url = driver.current_url or ""
            publish_or_save_post(driver, publish=not args.draft_only)
            live_post_url = ""
            if not args.draft_only:
                # LANGKAH 6 (CARA SIMPLE): URL sudah terkunci ke '<slug>.html', sekarang ganti Judul ke judul lengkap & klik Perbarui!
                update_published_post_title(driver, post_edit_url, meta_bundle["title"])
                post_id = post_edit_url.rstrip("/").split("/")[-1].split("?")[0] if "/blog/post/edit/" in post_edit_url else ""
                live_post_url = get_latest_published_post_url(driver, blog_id, post_id=post_id)
                print(f"      [URL TAYANG FINAL] {live_post_url or '(cek di dashboard Blogger)'}")

            # Simpan map, log, dan pindahkan file gambar
            url_map[renamed_path.name] = image_urls[0]
            fab.save_url_map(url_map)
            moved_paths = fab.move_posted_images([renamed_path], posted_images_dir)

            record = {
                "title": meta_bundle["title"],
                "sku": meta_bundle["sku"],
                "slug": meta_bundle["slug"],
                "live_url": live_post_url,
                "location": picked_location,
                "labels": meta_bundle["labels"],
                "original_images": [orig_name],
                "source_images": [renamed_path.name],
                "moved_images": moved_paths,
                "images": image_urls,
                "html_file": str(html_path),
                "is_draft": bool(args.draft_only),
                "method": "selenium_chrome_bot_sultan",
                "posted_at": datetime.datetime.now().isoformat(timespec="seconds"),
            }
            log_data["posted"].append(record)
            fab.save_posted_log(log_data)
            update_manifest_from_posted_log(log_data)
            fab.append_text_log(
                f"SELENIUM_{'DRAFT' if args.draft_only else 'PUBLISHED'} | "
                f"Title={meta_bundle['title']} | SKU={meta_bundle['sku']} | Labels={','.join(meta_bundle['labels'])}"
            )
            print(f"      [BERHASIL] '{meta_bundle['title']}' selesai ({'Draft' if args.draft_only else 'Published'})!")
    finally:
        try:
            if driver is not None:
                driver.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()