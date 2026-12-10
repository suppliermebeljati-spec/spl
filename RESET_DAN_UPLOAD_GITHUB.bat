@echo off
cd /d "%~dp0"
title RESET DAN UPLOAD GITHUB - SULTAN KLASIK FURNITURE
echo ============================================================
echo   ROMBAK DAN UPLOAD ULANG TOTAL - SULTAN KLASIK FURNITURE
echo ============================================================
echo.
git checkout --orphan clean-sultan-klasik-gemma3
git add -A
git commit -m "rebuild: Sultan Klasik Furniture (Kayu Jati dan Mahoni + Estafet AI + Selenium)"
git branch -D main >nul 2>nul
git branch -m main
git push -f origin main
echo.
echo [SELESAI] Repositori GitHub berhasil diperbarui untuk Sultan Klasik Furniture.
pause
