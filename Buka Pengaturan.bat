@echo off
setlocal DisableDelayedExpansion
title Blender Demo Studio - Pengaturan

set "ROOT=%~dp0"
set "STUDIO_JS=%ROOT%sidecars\blender_studio\main.mjs"

if not exist "%STUDIO_JS%" (
    echo [ERROR] Tidak menemukan "%STUDIO_JS%"
    pause
    exit /b 1
)

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js tidak ditemukan di PATH. Install Node.js 18+ dari https://nodejs.org/
    pause
    exit /b 1
)

node "%STUDIO_JS%" --standalone --open
if errorlevel 1 pause
exit /b 0
