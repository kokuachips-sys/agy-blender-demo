<#
.SYNOPSIS
  Install atau update plugin Antigravity "agy-blender-demo" ke %USERPROFILE%\.gemini\config\plugins\agy-blender-demo.
.DESCRIPTION
  - Menyalin seluruh aset plugin (tanpa folder .git).
  - Menjaga file pengaturan pengguna (%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json) agar tidak tertimpa saat update.
  - Secara default membersihkan duplikat skill standalone lama (%USERPROFILE%\.gemini\config\skills\blender-guided-demo) bila ada.
#>
param(
    [switch]$KeepLegacySkill,
    [switch]$ResetSettings,
    [switch]$WithDesktopAndAutoStart,
    [switch]$SkipStudioRestart
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ConfigRoot = Join-Path $env:USERPROFILE ".gemini\config"
$PluginDest = Join-Path $ConfigRoot "plugins\agy-blender-demo"
$SettingsPath = Join-Path $ConfigRoot "agy-blender-demo.settings.json"
$LegacySkillDir = Join-Path $ConfigRoot "skills\blender-guided-demo"

Write-Host "=== Installing agy-blender-demo plugin ===" -ForegroundColor Cyan
Write-Host "Sumber : $RepoRoot"
Write-Host "Tujuan : $PluginDest"

New-Item -ItemType Directory -Force -Path $PluginDest | Out-Null

# Jika bukan -SkipStudioRestart, hentikan server standalone SEBELUM menyalin file agar bebas Windows folder lock!
$StudioWasRunning = $false
if (-not $SkipStudioRestart) {
    $runningStudio = @(Get-CimInstance Win32_Process -Filter "Name='node.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*blender_studio*main.mjs*" -and $_.CommandLine -like "*--standalone*" -and $_.CommandLine -notlike "*--port=*" })
    if ($runningStudio.Count -gt 0) {
        $StudioWasRunning = $true
        foreach ($p in $runningStudio) {
            Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        }
        Start-Sleep -Milliseconds 350
    }
}

# Bersihkan isi lama di tujuan secara terkontrol agar file usang tidak tertinggal (aman bila folder sedang dipakai proses)
$CopyFiles = @(
    "plugin.json",
    "settings.default.json",
    "Buka Pengaturan.bat",
    "setup-desktop-autostart.ps1",
    "README.md",
    "CHANGELOG.md",
    "SECURITY.md",
    "LICENSE"
)
$CopyDirs = @(
    "assets",
    "rules",
    "sidecars",
    "skills"
)

foreach ($dirName in $CopyDirs) {
    $srcDir = Join-Path $RepoRoot $dirName
    $dstDir = Join-Path $PluginDest $dirName
    if (Test-Path -LiteralPath $dstDir) {
        try {
            Remove-Item -LiteralPath $dstDir -Recurse -Force -ErrorAction Stop
        } catch {
            # Jika folder terkunci (misal saat self-update -SkipStudioRestart), timpa file di tempat dengan aman
        }
    }
    if (Test-Path -LiteralPath $srcDir) {
        if (Test-Path -LiteralPath $dstDir) {
            Get-ChildItem -LiteralPath $srcDir -Force | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination $dstDir -Recurse -Force
            }
        } else {
            Copy-Item -LiteralPath $srcDir -Destination $dstDir -Recurse -Force
        }
    }
}

foreach ($fileName in $CopyFiles) {
    $srcFile = Join-Path $RepoRoot $fileName
    if (Test-Path -LiteralPath $srcFile) {
        Copy-Item -LiteralPath $srcFile -Destination (Join-Path $PluginDest $fileName) -Force
    }
}

# Bersihkan __pycache__ jika sempat terbawa (aman untuk path mengandung [kurung siku])
Get-ChildItem -LiteralPath $PluginDest -Directory -Filter "__pycache__" -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Recurse -Force
}

# Seed pengaturan global hanya jika belum ada (atau diminta -ResetSettings)
$DefaultSettingsSrc = Join-Path $RepoRoot "settings.default.json"
if ($ResetSettings -or (-not (Test-Path -LiteralPath $SettingsPath))) {
    Copy-Item -LiteralPath $DefaultSettingsSrc -Destination $SettingsPath -Force
    Write-Host "[OK] Pengaturan awal dibuat: $SettingsPath" -ForegroundColor Green
} else {
    Write-Host "[OK] Pengaturan pengguna dipertahankan: $SettingsPath" -ForegroundColor Green
}

# Hapus duplikat skill standalone lama agar tidak bentrok dengan skill bawaan plugin
if ((-not $KeepLegacySkill) -and (Test-Path -LiteralPath $LegacySkillDir)) {
    Remove-Item -LiteralPath $LegacySkillDir -Recurse -Force
    Write-Host "[OK] Duplikat skill lama dibersihkan: $LegacySkillDir" -ForegroundColor Yellow
}

if ($WithDesktopAndAutoStart) {
    & (Join-Path $PluginDest "setup-desktop-autostart.ps1") -StartNow
} else {
    # Jika ikon lokal sudah terpasang, ikut perbarui agar selalu sinkron & upgrade .vbs lama ke UTF-16 LE Unicode
    $IconsIco = Join-Path $ConfigRoot "icons\agy-blender-demo.ico"
    $NewIco = Join-Path $PluginDest "assets\agy-blender-demo.ico"
    if ((Test-Path -LiteralPath $IconsIco) -and (Test-Path -LiteralPath $NewIco)) {
        Copy-Item -LiteralPath $NewIco -Destination $IconsIco -Force
    }
    $startupDir = [Environment]::GetFolderPath("Startup")
    if (-not $startupDir -and $env:APPDATA) {
        $startupDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup"
    }
    $vbsCandidates = @()
    if ($startupDir) {
        $vbsCandidates += (Join-Path $startupDir "agy-blender-demo.vbs")
    }
    $vbsCandidates += (Join-Path $ConfigRoot "icons\open-blender-studio.vbs")
    foreach ($vbsFile in $vbsCandidates) {
        if (Test-Path -LiteralPath $vbsFile) {
            try {
                $rawB = [System.IO.File]::ReadAllBytes($vbsFile)
                if ($rawB.Length -ge 2 -and -not ($rawB[0] -eq 0xFF -and $rawB[1] -eq 0xFE)) {
                    $vbsTxt = [System.IO.File]::ReadAllText($vbsFile, [System.Text.Encoding]::Default)
                    [System.IO.File]::WriteAllText($vbsFile, $vbsTxt, [System.Text.Encoding]::Unicode)
                }
            } catch {}
        }
    }
    # Smart auto-restart jika Blender Demo Studio standalone sebelumnya sedang aktif di background
    # Pakai Win32_Process.Create agar proses persisten tidak ikut mati saat shell/agent pemanggil selesai!
    if ((-not $SkipStudioRestart) -and $StudioWasRunning) {
        $nodeCmd = Get-Command node -ErrorAction SilentlyContinue
        $nodeExe = if ($nodeCmd) { $nodeCmd.Source } else { "C:\Program Files\nodejs\node.exe" }
        $studioJs = Join-Path $PluginDest "sidecars\blender_studio\main.mjs"
        if ((Test-Path -LiteralPath $nodeExe) -and (Test-Path -LiteralPath $studioJs)) {
            $fullCmd = '"' + $nodeExe + '" "' + $studioJs + '" --standalone'
            $startedDetached = $false
            try {
                $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $fullCmd } -ErrorAction Stop
                if ($r -and $r.ReturnValue -eq 0) { $startedDetached = $true }
            } catch {}
            if (-not $startedDetached) {
                $argLine = '"' + $studioJs + '" --standalone'
                Start-Process -FilePath $nodeExe -ArgumentList $argLine -WindowStyle Hidden
            }
            Write-Host "[OK] Blender Demo Studio background di-restart otomatis dengan versi terbaru." -ForegroundColor Green
        }
    }
}

Write-Host ""
Write-Host "Instalasi selesai!" -ForegroundColor Green
Write-Host "  - Panel Pengaturan (Browser) : $PluginDest\Buka Pengaturan.bat"
Write-Host "  - File Pengaturan Global     : $SettingsPath"
Write-Host "  - Pasang Shortcut+AutoStart  : powershell -ExecutionPolicy Bypass -File `"$PluginDest\setup-desktop-autostart.ps1`" -StartNow"
