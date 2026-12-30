@echo off
setlocal DisableDelayedExpansion
title Upload ^& Update agy-blender-demo ke GitHub

set "REPO_DIR=%~dp0"
cd /d "%REPO_DIR%"

echo ==============================================================
echo   Upload ^& Update Plugin: agy-blender-demo -^> GitHub
echo   Folder : "%REPO_DIR%"
echo ==============================================================
echo.

where git >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Git tidak ditemukan di PATH.
    pause
    exit /b 1
)

:: 1. Sinkronkan repo ke plugin aktif Antigravity terlebih dahulu (pengaturan user aman)
if not exist "%REPO_DIR%sync-plugin.ps1" goto :after_sync
echo [1/4] Menyinkronkan perubahan ke plugin aktif Antigravity...
powershell -NoProfile -ExecutionPolicy Bypass -File "%REPO_DIR%sync-plugin.ps1"
if errorlevel 1 echo [WARN] Sync plugin mengalami kendala, tetap melanjutkan proses Git...
echo.
:after_sync

:: 2. Cek apakah ada file baru / perubahan yang perlu di-commit
echo [2/4] Memeriksa perubahan file...
set "HAS_CHANGES="
for /f "delims=" %%L in ('git status --porcelain 2^>nul') do set "HAS_CHANGES=1"

if not defined HAS_CHANGES goto :no_changes

git status --short
echo.
set "COMMIT_MSG="
set /p "COMMIT_MSG=Catatan update (langsung tekan ENTER untuk pesan otomatis): "
if defined COMMIT_MSG goto :do_commit

for /f "delims=" %%T in ('powershell -NoProfile -Command "Get-Date -Format 'yyyy-MM-dd HH:mm'"') do set "NOW_TS=%%T"
for /f "delims=" %%V in ('powershell -NoProfile -Command "(Get-Content 'plugin.json' -Raw | ConvertFrom-Json).version"') do set "PKG_VER=%%V"
set "COMMIT_MSG=chore: update agy-blender-demo v%PKG_VER% (%NOW_TS%)"

:do_commit
git add -A
git commit -m "%COMMIT_MSG%"
if errorlevel 1 (
    echo [ERROR] Gagal membuat commit Git.
    pause
    exit /b 1
)
goto :after_commit

:no_changes
echo [OK] Semua file sudah siap (tidak ada perubahan baru yang belum di-commit).

:after_commit
echo.

:: 3. Pastikan tag versi sesuai plugin.json tersedia
set "PKG_VER="
for /f "delims=" %%V in ('powershell -NoProfile -Command "(Get-Content 'plugin.json' -Raw | ConvertFrom-Json).version"') do set "PKG_VER=%%V"
if not defined PKG_VER goto :do_push
git rev-parse "v%PKG_VER%" >nul 2>&1
if not errorlevel 1 goto :do_push
git tag "v%PKG_VER%"
echo [OK] Tag versi baru dibuat: v%PKG_VER%

:do_push
echo [3/4] Mengunggah ke GitHub (jika muncul jendela login, klik 'Sign in with your browser')...
git push -u origin main
if not errorlevel 1 goto :push_tags

echo.
echo [INFO] Push gagal - biasanya karena repo di GitHub sudah memiliki file bawaan (README/License).
set "DO_REBASE="
set /p "DO_REBASE=Gabungkan otomatis (git pull --rebase) lalu coba upload ulang? [Y/N]: "
if /i not "%DO_REBASE%"=="Y" goto :push_canceled

git pull --rebase origin main
if errorlevel 1 (
    echo [ERROR] Rebase gagal. Cek pesan error di atas.
    pause
    exit /b 1
)
git push -u origin main
if errorlevel 1 (
    echo [ERROR] Push tetap gagal. Pastikan Anda login ke akun GitHub kokuachips-sys.
    pause
    exit /b 1
)
goto :push_tags

:push_canceled
echo Upload dibatalkan.
pause
exit /b 1

:push_tags
echo.
echo [4/4] Mengunggah tag versi ke GitHub...
git push origin --tags

echo.
echo ==============================================================
echo   BERHASIL! Semua file sudah terunggah ke GitHub.
for /f "delims=" %%U in ('git remote get-url origin 2^>nul') do echo   Repo : %%U
echo ==============================================================
echo.
pause
exit /b 0
