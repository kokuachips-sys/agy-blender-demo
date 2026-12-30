# Changelog

Semua perubahan penting pada **agy-blender-demo** dicatat di dokumen ini.

## [0.9.1] — 2026-12-30

### Fixed & Improved
- **Filter Cerdas Aset Game-Ready & Studio pada `import_blend_to_demo.py`**:
  - Otomatis menyaring lantai studio raksasa (`Studio_Ground_Plane`, backdrop, cyclorama, outlier bidang datar >18m / >6× median), koleksi studio/kamera/collision (`13_CAMERA_AND_STUDIO`, `14_COLLISION_HULLS`), collision hull game-engine (`UCX_*`, `UBX_*`, `USP_*`, `UCP_*`, `COL_*`, `*Collision*`), serta objek `hide_render=True` atau `display_type` `WIRE`/`BOUNDS`.
  - Mencegah framing kamera tertarik mundur akibat lantai 80m dan mencegah kotak collision menutupi bodi model!
- **Urutan Rakit `smart` (Default Baru)** di `+ Import .blend Sendiri`:
  - Otomatis menyusun koleksi secara logis (**Sasis/Rangka → Roda → Kabin/Bodi → Struktur/Tower → Detail → Aksen RGB/LED & Logo di akhir** agar lampu tidak melayang sebelum bodinya ada).
- **Framing Hero Ketat (`margin=1.22`), Transisi Kamera Antar-Bab, Pemulihan Material Bertahap (hingga 3 tahap: Bodi → Detail → Emisi RGB), & Pencahayaan Studio Adaptif** agar model penuh lampu RGB tampil dramatis & jelas.

## [0.9.0] — 2026-12-30

### Added
- **Fitur `+ Import .blend Sendiri` di Galeri Demo Studio** (`import_blend_to_demo.py` + `POST /api/pick-blend` + `POST /api/projects/import-blend`):
  - Ubah file `.blend` buatan sendiri atau unduhan apa saja menjadi proyek demo terpandu 100% portabel dengan 1 klik (lengkap dialog pilih file Windows native!).
  - Mempertahankan 100% geometri, UV, modifier, kurva, & material asli via `bpy.data.libraries.load()` — menyusun urutan rakit otomatis (`Bawah → Atas`, `Per Koleksi Outliner`, atau `Besar → Kecil`), gaya animasi (`Campuran`, `Scale Pop`, `Slide`), arah depan (`-Y`/`+Y`/`+X`/`-X`), serta opsi `Auto-Ground z = 0`.
  - Otomatis merender `renders/contact_sheet.png` 4 sudut, menjalankan verifikasi `run_headless_check.py`, membuat `<slug>_hasil.blend`, serta mengekspor subtitle `.srt` & YouTube Chapters sekaligus!
- **Deteksi `.blend` Pintar (`findPrimaryBlendFile`)**: proyek hasil import kini otomatis memprioritaskan `*_hasil.blend` di atas `source_model.blend` untuk Export GLB dan Render HQ.

## [0.8.0] — 2026-12-30

### Added
- **Generator Subtitle YouTube (`.srt`) & Chapter Timestamps (`_chapters.txt`) Otomatis** (`blender_demo_core.py` + `run_headless_check.py --export-srt` + tombol **`Export SRT`** di Galeri Demo Studio): menghasilkan subtitle SubRip presisi milidetik & daftar timestamp Bab siap tempel di deskripsi YouTube sesuai `speed` aktif.
- **Render Hero Cycles HQ (Denoised) 1-Klik** (`render_hq.py` + `POST /api/projects/render-hq` + tombol **`Render HQ`** di Galeri Demo Studio): merender `renders/hero_cycles_hq.png` (`1920×1080`, Cycles OpenImageDenoise + Adaptive Sampling + AgX) secara headless lalu langsung tampil di Lightbox Multi-Sudut.
- **1-Klik `Update Engine Semua Demo`** (`POST /api/projects/sync-runtime`): mendeteksi proyek demo yang masih memakai `blender_demo_core.py` versi lama dan memperbarui runtime (`core`, `materials`, `Jalankan Demo.bat`) secara massal atau per-proyek tanpa menyentuh file model/render.
- **1-Klik Self-Updater dari GitHub Releases** (`POST /api/update-apply` + tombol **`Update Sekarang`** di header Blender Demo Studio): terkunci ketat pada repositori resmi `kokuachips-sys/agy-blender-demo`, memvalidasi `plugin.json`, menjalankan `install.ps1`, dan menjaga `settings.json` tetap utuh.
- **Kalibrasi Tombol UI 3 Lapis + Editor Visual di Blender Demo Studio** (`GET/PUT /api/calibration`, `POST /api/calibration/reset`): `DEFAULT` ← kalibrasi global PC (`~/.gemini/config/agy-blender-demo.ui_calibration.json`) ← `ui_calibration.json` lokal proyek.

### Fixed
- **ASCII-safe `Buka Pengaturan.bat`**: menghilangkan karakter em-dash yang tampil rusak di codepage default `cmd.exe`.
- **Auto-save pengaturan sebelum seluruh aksi proyek** (`Jalankan`, `Kalibrasi`, `Cek Headless`, `Export GLB`, `Export SRT`, `Render HQ`) + teruskan flag `--lang` eksplisit saat launch.
- **`setup-desktop-autostart.ps1 -StartNow`** kini otomatis mendeteksi dan me-restart server background bila versi `/healthz` yang sedang berjalan lebih lama dari `plugin.json`.

## [0.7.0] — 2026-12-30

### Added
- **Dukungan Bahasa HUD Bilingual (`id` / `en`) Penuh** di `blender_demo_core.py`: `DemoDirector` dan `ViewportHUD` kini membaca `language` dari `agy-blender-demo.settings.json` (plus override `--lang=en|id`), menerjemahkan label Langkah/Step, Bab/Chapter, hitungan mundur, PAUSED, toast kecepatan, langkah intro hapus kubus, & banner selesai.
- **PBR Material Library `v0.5.0`** (`blender_demo_materials.py`):
  - `make_carbon_fiber()` (serat karbon 2×2 twill diagonal + roughness map + clearcoat glossy).
  - Preset logam anisotropic `brushed_aluminum` & `brushed_steel` dengan opsi `brushed_axis` (`X`/`Y`/`Z`).
  - Opsi `metallic_flakes` & `flake_scale` pada `make_car_paint()` menggunakan Voronoi micro-flake realistis.
- **Export GLB (glTF 2.0) 1-Klik di Galeri Demo Studio** (`POST /api/projects/export-glb` + `export_glb.py`): mengekspor `.glb` Y-up bersih (menyingkirkan `Studio` & `Cutter_*` tersembunyi, menerapkan modifier) secara headless + badge ukuran `.glb` di kartu proyek.
- **Cek Update GitHub Otomatis (`GET /api/update-check`)** di header **Blender Demo Studio** (read-only, cache 10 menit, aman saat offline) + tombol **`Salin Prompt`** untuk menyalin prompt Antigravity sesuai preset & fitur aktif.

### Fixed & Improved
- **`add_countdown()`** kini otomatis memakai `front_yaw_deg(self.front_axis, 36.0)` saat `yaw=None` (aman untuk model `front_axis="+Y"`).
- **`add_camera_glide()`** kini membersihkan `target_badge` sisa (`✓ Material Preview` / `✓ Rendered`) agar tidak melayang saat transisi kamera.
- **`add_object_transform_phase()`** kini mendukung penuh objek bermode rotasi `QUATERNION` maupun `EULER` (termasuk pemulihan `ping_pong=True`).
- **Optimasi performa:** `audit_scene_geometry()` kini O(N) tanpa memanggil `view_layer.update()` berulang di dalam loop objek; `save_calibration_screenshot()` kini memakai NumPy vectorized (<30 ms di 4K).
- **`run_headless_check.py`** kini juga memverifikasi timeline tidak kosong dan tidak ada objek `CURVE` yang tertinggal setengah tumbuh (`bevel_factor_end < 0.99`).
- **GitHub Actions CI (`ci.yml`)** diperbarui ke `actions/checkout@v7`, `setup-node@v7`, `setup-python@v7` (bebas warning Node 20 deprecated) serta menguji endpoint baru `v0.7.0`.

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
