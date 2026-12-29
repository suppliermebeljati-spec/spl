@echo off
setlocal
set "NO_PAUSE=%~1"
echo =========================================
echo  AUTO PUSH DAN SINKRONISASI GITHUB
echo =========================================
git status -s
echo [1/3] Menarik perubahan terbaru dari GitHub (rebase)...
git pull --rebase --autostash origin main
if errorlevel 1 (
    echo [PERINGATAN] Gagal pull otomatis. Cek konflik git atau koneksi internet.
    if /I not "%NO_PAUSE%"=="--no-pause" pause
    exit /b 1
)
echo [2/3] Menambahkan perubahan lokal...
git add -A
git diff --staged --quiet
if errorlevel 1 (
    git commit -m "auto-sync: %DATE% %TIME%"
    echo [3/3] Push ke GitHub...
    git push origin main
    if errorlevel 1 (
        echo [PERINGATAN] Push gagal.
        if /I not "%NO_PAUSE%"=="--no-pause" pause
        exit /b 1
    )
) else (
    echo [3/3] Tidak ada perubahan lokal untuk di-push.
)
echo Sinkronisasi selesai.
if /I not "%NO_PAUSE%"=="--no-pause" pause
