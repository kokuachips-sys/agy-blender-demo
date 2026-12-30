# Changelog

Semua perubahan penting pada **agy-blender-demo** dicatat di dokumen ini.

## [0.6.2] — 2026-12-30

### Added
- **Tombol `Cek Headless` langsung di Galeri Demo Studio** (`POST /api/projects/check`): menjalankan `run_headless_check.py` secara diam-diam di background (nol jendela GUI, nol gerak mouse) dengan concurrency lock per proyek, lalu menampilkan badge hasil `[AUDIT] PASS` langsung di kartu proyek.
- **Galeri Multi-Sudut di Lightbox (`ui.html`)**: kini Anda bisa berpindah langsung antar `contact_sheet.png`, `detail_front.png`, `detail_rear.png`, `detail_wheel.png`, `detail_interior.png`, dan `clay_sheet.png` di dalam modal zoom.
- **Peringatan Path `blender.exe` Kustom Tidak Valid (`custom_missing`)** di Blender Demo Studio bila path kustom yang dimasukkan tidak ditemukan.
- **Auto-Restart Smart di `install.ps1` / `sync-plugin.ps1`**: jika layanan background `Blender Demo Studio` (`port 24280`) sedang berjalan saat update, otomatis di-restart diam-diam agar kode backend terbaru langsung aktif.
- **Persistensi Tema Terang/Gelap (`localStorage` aman `try/catch`)** pada mode browser standalone tanpa mengganggu sandbox sidecar Antigravity.

### Fixed
- **Custom `blender.exe` kini diteruskan ke `Jalankan Demo.bat`** lewat variabel lingkungan `BLENDER_EXE_OVERRIDE`.
- **`scanProjects()` kini mendukung fallback `*_demo.py`** (selaras dengan `Jalankan Demo.bat` dan `run_headless_check.py`).
- **Escape `^&` pada judul jendela `Upload ke GitHub.bat`** dan pembaruan header template ke `v0.6.2` (`yaw=None, pitch=None`).

## [0.6.1] — 2026-12-30

### Added
- **Plugin Antigravity GitHub-Ready (`agy-blender-demo`)** lengkap dengan `plugin.json`, `rules/AGENTS.md`, `skills/blender-guided-demo/`, `assets/logo.svg`, `install.ps1`, dan `sync-plugin.ps1`.
- **Panel Pengaturan `Blender Demo Studio`** (`sidecars/blender_studio/`):
  - Dual-mode backend zero-dependency (`SidecarApp` di dalam Antigravity + server `node:http` mandiri pada `http://127.0.0.1:24280` lewat `Buka Pengaturan.bat`).
  - Pemilih preset **Low / Medium / High / Ultra**, slider kecepatan (`0.5×–3.0×`), pilihan GPU backend (`OpenGL` / `Vulkan`), bahasa HUD (`ID` / `EN`), folder output, path `blender.exe` opsional, dan 9 sakelar fitur.
  - **Galeri Demo Lokal** otomatis membaca folder output, memuat pratinjau `contact_sheet.png` dengan lightbox zoom, badge jumlah langkah/versi core/`DIM PASS`, serta tombol Jalankan, Kalibrasi UI, dan Buka Folder.
- **Penyimpanan Pengaturan Terpisah**: `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` agar update plugin tidak menimpa preferensi pengguna.
- **Integrasi Runtime `blender_demo_core.py` v0.6.1**: `DemoDirector` otomatis membaca `speed`, `show_hud`, dan `show_screencast` dari pengaturan plugin (dengan override penuh via flag CLI `--speed` dan fallback bersih untuk portabilitas PC lain).

## [0.6.0] — 2026-12-30

### Added
- Dukungan **Ultra-Detail Multi-Chapter** hingga `80–120+` langkah detail per model.
- `add_mesh_build_phase` (pembangunan mesh face-by-face dengan pembersihan modifier `DemoBuild` otomatis).
- `add_studio_stage_phase` (pembangunan studio bertahap: lantai → lampu Key → Fill → Rim).
- `click_each=True` pada `add_scale_reveal_phase` & `add_slide_assembly_phase` untuk klik ripple per-komponen.
- `validate_dimensions()` dengan output `validation_report.json` untuk validasi toleransi milimeter.

## [0.5.1] — 2026-12-29

### Fixed
- Perbaikan cap kecepatan `move_cursor_smooth` + glide-in halus (`t < 0.20`) agar kursor tidak pernah teleport pada sweep 3D polyline.
- `add_material_apply_phase(..., switch_to_material_preview=False)` kini otomatis memilih objek target di tab Material Properties.
- Validasi 0-match pada `add_edit_mode_phase` dan pemeriksaan urutan langkah ketat (`1..total_steps`) di `run_headless_check.py`.
- `add_save_and_finish` mempertahankan sudut hero kamera secara default (`yaw=None, pitch=None`).

## [0.5.0] — 2026-12-28

### Added
- PID-exact Win32 window targeting (`find_blender_hwnd()`), dukungan `front_axis` (`-Y`, `+Y`, `+X`, `-X`), HiDPI 4K scaling, dan `blender_demo_materials.py` v0.4.0 (`make_car_paint`, `make_glass` mode `thin`/`solid`, `make_leather`, `make_concrete`, `make_ceramic`).
