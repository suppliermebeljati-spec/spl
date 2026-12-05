@echo off
cd /d "%~dp0"
title AUTO-SYNC 24 JAM v3.0 - SULTAN KLASIK FURNITURE
echo ============================================================
echo   AUTO-SYNC 24 JAM v3.0 - SULTAN KLASIK FURNITURE
echo   GitHub Olah Data AI + Upload Langsung Selenium (30/Hari)
echo ============================================================
echo.
python sync_24jam.py --profile sultan --daily-target 30 --start-hour 0 --end-hour 24 --sync-interval 120
echo.
pause
