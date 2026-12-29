@echo off
setlocal
cd /d "%~dp0"
set "PROFILE_KEY=sultan"
if not "%~1"=="" set "PROFILE_KEY=%~1"
set "BLOG_LIMIT=50"
if not "%~2"=="" set "BLOG_LIMIT=%~2"

set "BLOG_LIMIT=%BLOG_LIMIT:.=%"
if "%BLOG_LIMIT%"=="" set "BLOG_LIMIT=50"

echo ==================================================
echo  SULTAN KLASIK FURNITURE - FULL SYNC DAN UPLOAD
echo  Profil : %PROFILE_KEY%
echo  Limit  : %BLOG_LIMIT%
echo ==================================================

echo [1/3] Sinkronisasi GitHub...
call 4_SYNC_GITHUB.bat --no-pause
if errorlevel 1 echo [PERINGATAN] Sinkronisasi gagal, memakai data lokal yang ada.

echo [2/3] Membangun SEO Plan...
python local_seo_builder.py
if errorlevel 1 (
    echo [ERROR] Gagal membangun products_plan_local.json.
    pause
    exit /b 1
)

echo [3/3] Menjalankan Upload Selenium...
python blogger_selenium_auto_upload.py --profile %PROFILE_KEY% --limit %BLOG_LIMIT% --login-wait 90 --show-browser
pause
