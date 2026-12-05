@echo off
cd /d "%~dp0"
title SELENIUM AUTO UPLOAD BLOGGER - SULTAN KLASIK FURNITURE
echo ============================================================
echo   Sultan Klasik Furniture - Upload Otomatis Blogger Selenium
echo   Profil Bot Terpisah (Bebas Bentrok Chrome)
echo ============================================================
echo.
if not exist products_plan_ai.json (
    echo [INFO] File products_plan_ai.json belum ada. Menarik data dari GitHub...
    git pull origin main
)
echo.
python blogger_selenium_auto_upload.py --plan products_plan_ai.json --profile sultan --limit 1
echo.
pause
