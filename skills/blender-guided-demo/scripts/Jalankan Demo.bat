@echo off
setlocal DisableDelayedExpansion
title Demo Blender Terpandu

set "SCRIPT_DIR=%~dp0"
set "DEMO_SCRIPT=%SCRIPT_DIR%model_demo.py"
if exist "%DEMO_SCRIPT%" goto :found_script
for %%F in ("%SCRIPT_DIR%*_demo.py") do (
    set "DEMO_SCRIPT=%%~fF"
    goto :found_script
)
:found_script

if exist "%DEMO_SCRIPT%" goto :script_ok
echo [ERROR] File model_demo.py tidak ditemukan di folder ini:
echo         "%SCRIPT_DIR%"
pause
exit /b 1
:script_ok

set "BLENDER_EXE="

:: 0. Hormati override dari Blender Demo Studio (BLENDER_EXE_OVERRIDE) bila ada & valid (aman untuk path file maupun folder)
if not defined BLENDER_EXE_OVERRIDE goto :try_program_files
if exist "%BLENDER_EXE_OVERRIDE%\blender.exe" (
    set "BLENDER_EXE=%BLENDER_EXE_OVERRIDE%\blender.exe"
    goto :blender_found
)
if exist "%BLENDER_EXE_OVERRIDE%" if not exist "%BLENDER_EXE_OVERRIDE%\NUL" (
    set "BLENDER_EXE=%BLENDER_EXE_OVERRIDE%"
    goto :blender_found
)

:try_program_files
:: 1. Cari di C:\Program Files\Blender Foundation\Blender* (urut versi terbaru)
if not exist "C:\Program Files\Blender Foundation" goto :try_local_install
for /f "delims=" %%D in ('dir /b /ad /o-n "C:\Program Files\Blender Foundation\Blender*" 2^>nul') do (
    if exist "C:\Program Files\Blender Foundation\%%D\blender.exe" (
        set "BLENDER_EXE=C:\Program Files\Blender Foundation\%%D\blender.exe"
        goto :blender_found
    )
)

:try_local_install
:: 2. Fallback: instalasi per-user (%LOCALAPPDATA%\Programs\Blender Foundation)
if not exist "%LOCALAPPDATA%\Programs\Blender Foundation" goto :try_steam
for /f "delims=" %%D in ('dir /b /ad /o-n "%LOCALAPPDATA%\Programs\Blender Foundation\Blender*" 2^>nul') do (
    if exist "%LOCALAPPDATA%\Programs\Blender Foundation\%%D\blender.exe" (
        set "BLENDER_EXE=%LOCALAPPDATA%\Programs\Blender Foundation\%%D\blender.exe"
        goto :blender_found
    )
)

:try_steam
:: 3. Fallback: Blender versi Steam
set "STEAM_BLENDER=C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
if exist "%STEAM_BLENDER%" set "BLENDER_EXE=%STEAM_BLENDER%"
if defined BLENDER_EXE goto :blender_found

:: 3. Fallback: blender di PATH
for /f "delims=" %%P in ('where blender 2^>nul') do (
    set "BLENDER_EXE=%%P"
    goto :blender_found
)

:: 4. Fallback: asosiasi registry file .blend
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\Classes\blendfile\shell\open\command" /ve 2^>nul') do call :extract_reg_exe %%B
goto :blender_found

:extract_reg_exe
if exist "%~1" set "BLENDER_EXE=%~1"
exit /b 0

:blender_found
if defined BLENDER_EXE goto :blender_ok
echo [ERROR] Blender tidak ditemukan. Install Blender dari https://www.blender.org/download/
pause
exit /b 1
:blender_ok

set "GPU_FLAG=--gpu-backend opengl"
if /i "%~1"=="vulkan" (
    set "GPU_FLAG="
    shift
)

if /i not "%~1"=="calibrate" goto :after_calibrate
echo Menjalankan mode kalibrasi crosshair UI...
"%BLENDER_EXE%" --factory-startup %GPU_FLAG% --python "%DEMO_SCRIPT%" -- --calibrate="%SCRIPT_DIR%ui_calibration_preview.png" --auto-quit
echo Hasil kalibrasi tersimpan di: "%SCRIPT_DIR%ui_calibration_preview.png"
pause
exit /b 0
:after_calibrate

set "EXTRA_ARGS="
:collect_args
if "%~1"=="" goto :args_done
if defined EXTRA_ARGS goto :append_arg
set "EXTRA_ARGS=%1"
shift
goto :collect_args
:append_arg
set "EXTRA_ARGS=%EXTRA_ARGS% %1"
shift
goto :collect_args
:args_done

echo ==============================================================
echo   Blender : "%BLENDER_EXE%"
echo   Script  : "%DEMO_SCRIPT%"
echo   Rekam   : Siapkan OBS / Win+G (hitung mundur 3 detik)
echo   Kontrol : SPACE = Pause/Lanjut  ^|  Panah Kanan = Skip
echo             Panah Atas/Bawah = Kecepatan  ^|  ESC = Stop
echo   Tips    : Jalankan "Jalankan Demo.bat calibrate" utk cek UI
echo ==============================================================
if defined EXTRA_ARGS goto :launch_with_args
start "" "%BLENDER_EXE%" --factory-startup %GPU_FLAG% --python "%DEMO_SCRIPT%"
exit /b 0

:launch_with_args
start "" "%BLENDER_EXE%" --factory-startup %GPU_FLAG% --python "%DEMO_SCRIPT%" -- %EXTRA_ARGS%
exit /b 0
