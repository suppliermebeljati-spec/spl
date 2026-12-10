@echo off
set SCRIPT_DIR=%~dp0
if "%SCRIPT_DIR:~-1%"=="\" set SCRIPT_DIR=%SCRIPT_DIR:~0,-1%
echo ============================================================
echo   Mendaftarkan Auto-Sync 24 Jam Sultan Klasik Furniture
echo   ke Windows Task Scheduler (Jalan Otomatis Saat PC Nyala)
echo ============================================================
schtasks /create /tn "SultanKlasikFurniture_AutoSync_24Jam" /tr "\"%SCRIPT_DIR%\MULAI_AUTO_24JAM.bat\"" /sc onlogon /rl highest /f
echo.
echo [SELESAI] Auto-start berhasil didaftarkan.
echo Untuk menghapus jadwal: schtasks /delete /tn "SultanKlasikFurniture_AutoSync_24Jam" /f
pause
