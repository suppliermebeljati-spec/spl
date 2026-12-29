@echo off
set PROFILE_KEY=sultan
if not "%~1"=="" set PROFILE_KEY=%~1
if /I "%PROFILE_KEY%"=="sultan_baru" (
    set "PROFILE_DIR=D:\furniture\Sultan Furniture\chrome_bot_profile_sultan_baru"
) else (
    set "PROFILE_DIR=D:\furniture\Sultan Furniture\chrome_bot_profile_sultan"
)
echo Membuka profil Chrome: %PROFILE_DIR%
start "" "chrome.exe" --user-data-dir="%PROFILE_DIR%" "https://www.blogger.com/"
