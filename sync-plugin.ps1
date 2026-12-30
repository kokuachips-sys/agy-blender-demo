<#
.SYNOPSIS
  Sync cepat repo lokal agy-blender-demo ke folder plugin aktif (menjaga pengaturan pengguna).
#>
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
& (Join-Path $RepoRoot "install.ps1")
