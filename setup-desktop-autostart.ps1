<#
.SYNOPSIS
  Pasang shortcut Desktop + ikon kustom + Auto-Start Windows (tanpa jendela hitam) untuk Blender Demo Studio.
.DESCRIPTION
  Mengikuti pola yang sama persis dengan BYOM Studio & 9Router di Windows:
  - Ikon & launcher tersembunyi di %USERPROFILE%\.gemini\config\icons\
  - Shortcut Desktop: %USERPROFILE%\Desktop\Blender Demo Studio.lnk
  - Auto-Start login Windows: %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\agy-blender-demo.vbs
#>
param(
    [switch]$NoDesktopShortcut,
    [switch]$NoAutoStart,
    [switch]$StartNow,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"

$ConfigRoot  = Join-Path $env:USERPROFILE ".gemini\config"
$PluginDir   = Join-Path $ConfigRoot "plugins\agy-blender-demo"
$IconsDir    = Join-Path $ConfigRoot "icons"
$DesktopDir  = [Environment]::GetFolderPath("Desktop")
if (-not $DesktopDir -and $env:USERPROFILE) { $DesktopDir = Join-Path $env:USERPROFILE "Desktop" }
$StartupDir  = [Environment]::GetFolderPath("Startup")
if (-not $StartupDir -and $env:APPDATA) { $StartupDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup" }

$IcoSrc      = Join-Path $PluginDir "assets\agy-blender-demo.ico"
$StudioJs    = Join-Path $PluginDir "sidecars\blender_studio\main.mjs"
$IcoDst      = Join-Path $IconsDir "agy-blender-demo.ico"
$OpenPs1     = Join-Path $IconsDir "open-blender-studio.ps1"
$OpenVbs     = Join-Path $IconsDir "open-blender-studio.vbs"
$DesktopLnk  = if ($DesktopDir) { Join-Path $DesktopDir "Blender Demo Studio.lnk" } else { "" }
$StartupVbs  = if ($StartupDir) { Join-Path $StartupDir "agy-blender-demo.vbs" } else { "" }

if ($Uninstall) {
    foreach ($f in @($DesktopLnk, $StartupVbs, $OpenPs1, $OpenVbs, $IcoDst)) {
        if ($f -and (Test-Path -LiteralPath $f)) {
            Remove-Item -LiteralPath $f -Force
            Write-Host "[REMOVED] $f" -ForegroundColor Yellow
        }
    }
    Write-Host "Shortcut Desktop & Auto-Start Blender Demo Studio telah dihapus." -ForegroundColor Green
    exit 0
}

if (-not (Test-Path -LiteralPath $StudioJs)) {
    throw "Plugin agy-blender-demo belum terpasang di $PluginDir. Jalankan install.ps1 terlebih dahulu."
}

$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
$NodeExe = if ($nodeCmd) { $nodeCmd.Source } else { "C:\Program Files\nodejs\node.exe" }
if (-not (Test-Path -LiteralPath $NodeExe)) {
    throw "Node.js tidak ditemukan ($NodeExe). Install Node.js 18+ dari https://nodejs.org/."
}

New-Item -ItemType Directory -Force -Path $IconsDir | Out-Null

if (Test-Path -LiteralPath $IcoSrc) {
    Copy-Item -LiteralPath $IcoSrc -Destination $IcoDst -Force
    Write-Host "[OK] Ikon kustom disalin: $IcoDst" -ForegroundColor Green
}

# 1. Buat helper PowerShell (cek /healthz -> nyalakan hidden jika belum aktif -> buka browser)
$NodeExePs  = $NodeExe.Replace("'", "''")
$StudioJsPs = $StudioJs.Replace("'", "''")
$openPs1Content = @"
`$ErrorActionPreference = 'SilentlyContinue'
`$healthUrl = 'http://127.0.0.1:24280/healthz'
`$studioUrl = 'http://127.0.0.1:24280/'
`$nodeExe   = '$NodeExePs'
`$studioJs  = '$StudioJsPs'

function Test-StudioHealth {
    try {
        `$r = Invoke-WebRequest -Uri `$healthUrl -UseBasicParsing -TimeoutSec 2
        return (`$r.StatusCode -eq 200)
    } catch {
        return `$false
    }
}

if (-not (Test-StudioHealth)) {
    if ((Test-Path -LiteralPath `$nodeExe) -and (Test-Path -LiteralPath `$studioJs)) {
        `$argLine = '"' + `$studioJs + '" --standalone'
        Start-Process -FilePath `$nodeExe -ArgumentList `$argLine -WindowStyle Hidden
        for (`$i = 0; `$i -lt 16; `$i++) {
            Start-Sleep -Milliseconds 350
            if (Test-StudioHealth) { break }
        }
    }
}

Start-Process `$studioUrl
"@
Set-Content -LiteralPath $OpenPs1 -Value $openPs1Content -Encoding UTF8

# 2. Wrapper VBS (UTF-16 LE Unicode agar aman untuk username Windows non-ASCII) agar klik shortcut tidak memunculkan jendela hitam
$openVbsContent = "Set WshShell = CreateObject(""WScript.Shell"")`r`nWshShell.Run ""powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """"$OpenPs1"""""", 0, False`r`n"
[System.IO.File]::WriteAllText($OpenVbs, $openVbsContent, [System.Text.Encoding]::Unicode)

# 3. Shortcut Desktop dengan ikon kustom
if (-not $NoDesktopShortcut -and $DesktopLnk) {
    New-Item -ItemType Directory -Force -Path $DesktopDir | Out-Null
    $wsh = New-Object -ComObject WScript.Shell
    $lnk = $wsh.CreateShortcut($DesktopLnk)
    $lnk.TargetPath = "$env:SystemRoot\System32\wscript.exe"
    $lnk.Arguments = """$OpenVbs"""
    $lnk.WorkingDirectory = $IconsDir
    $lnk.WindowStyle = 1
    $lnk.Description = "Blender Demo Studio - Preset Low/Medium/High/Ultra & Galeri Demo 3D"
    if (Test-Path -LiteralPath $IcoDst) {
        $lnk.IconLocation = "$IcoDst,0"
    }
    $lnk.Save()
    Write-Host "[OK] Shortcut Desktop dibuat: $DesktopLnk" -ForegroundColor Green
}

# 4. Auto-Start saat login Windows (UTF-16 LE Unicode, sama seperti agy-byom.vbs & 9router.vbs)
if (-not $NoAutoStart -and $StartupVbs) {
    New-Item -ItemType Directory -Force -Path $StartupDir | Out-Null
    $startupVbsContent = "Set WshShell = CreateObject(""WScript.Shell"")`r`nWshShell.Run """"""$NodeExe"""" """"$StudioJs"""" --standalone"", 0, False`r`n"
    [System.IO.File]::WriteAllText($StartupVbs, $startupVbsContent, [System.Text.Encoding]::Unicode)
    Write-Host "[OK] Auto-Start Windows dibuat: $StartupVbs" -ForegroundColor Green
}

# 5. Nyalakan (atau restart jika versi lama) layanan background sekarang jika diminta
if ($StartNow) {
    $expectedVer = ""
    $pJson = Join-Path $PluginDir "plugin.json"
    if (Test-Path -LiteralPath $pJson) {
        try { $expectedVer = (Get-Content -LiteralPath $pJson -Raw | ConvertFrom-Json).version } catch {}
    }

    $running = $false
    $runningVer = ""
    try {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:24280/healthz" -TimeoutSec 2
        if ($r -and $r.ok) {
            $running = $true
            $runningVer = [string]$r.version
        }
    } catch {}

    if ($running -and $expectedVer -and ($runningVer -ne $expectedVer)) {
        Write-Host "[INFO] Versi lama berjalan (v$runningVer -> v$expectedVer), me-restart server background..." -ForegroundColor Yellow
        $stale = @(Get-CimInstance Win32_Process -Filter "Name='node.exe'" -ErrorAction SilentlyContinue |
            Where-Object { $_.CommandLine -like "*blender_studio*main.mjs*" -and $_.CommandLine -like "*--standalone*" -and $_.CommandLine -notlike "*--port=*" })
        foreach ($p in $stale) {
            Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        }
        Start-Sleep -Milliseconds 350
        $running = $false
    }

    if (-not $running) {
        $fullCmd = '"' + $NodeExe + '" "' + $StudioJs + '" --standalone'
        $startedDetached = $false
        try {
            $cr = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $fullCmd } -ErrorAction Stop
            if ($cr -and $cr.ReturnValue -eq 0) { $startedDetached = $true }
        } catch {}
        if (-not $startedDetached) {
            $argLine = '"' + $StudioJs + '" --standalone'
            Start-Process -FilePath $NodeExe -ArgumentList $argLine -WindowStyle Hidden
        }
        for ($i = 0; $i -lt 16; $i++) {
            Start-Sleep -Milliseconds 350
            try {
                $r = Invoke-WebRequest -Uri "http://127.0.0.1:24280/healthz" -UseBasicParsing -TimeoutSec 2
                if ($r.StatusCode -eq 200) { $running = $true; break }
            } catch {}
        }
    }

    if ($running) {
        Write-Host "[OK] Blender Demo Studio aktif di background: http://127.0.0.1:24280/" -ForegroundColor Green
    } else {
        Write-Warning "Server background belum merespons di http://127.0.0.1:24280/healthz"
    }
}
