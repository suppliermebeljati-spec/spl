@echo off
echo Membersihkan file lock sisa di folder temp Selenium...
if exist "upload.lock" del /f /q "upload.lock"
if exist "C:\Temp\skf_chrome_runs" rmdir /s /q "C:\Temp\skf_chrome_runs"
echo Selesai.
pause
