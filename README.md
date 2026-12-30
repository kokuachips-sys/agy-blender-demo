<div align="center">
  <img src="./assets/logo.png" alt="Blender Guided Demo Studio Logo" width="96" height="96" />
  <h1>agy-blender-demo — Blender Guided Demo Studio</h1>
  <p>
    <a href="https://github.com/kokuachips-sys/agy-blender-demo/releases/latest"><img src="https://img.shields.io/github/v/release/kokuachips-sys/agy-blender-demo?style=flat-square&color=0ea5e9" alt="Latest Release" /></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-22a06b?style=flat-square" alt="MIT License" /></a>
    <img src="https://img.shields.io/badge/Blender-4.x%20%7C%205.x-f97316?style=flat-square" alt="Blender 4.x / 5.x" />
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-1d4ed8?style=flat-square" alt="Windows 10/11" />
    <img src="https://img.shields.io/badge/Dependencies-Zero-64748b?style=flat-square" alt="Zero Dependencies" />
  </p>
</div>

Plugin Antigravity **zero-dependency** untuk membangun demo modeling 3D terpandu yang siap rekam (**record-ready**) langsung **di dalam Blender** (Windows), lengkap dengan panel pengaturan **Blender Demo Studio** (`Low` / `Medium` / `High` / `Ultra`), gerakan kursor mouse Win32 presisi, real Edit Mode, cat PBR bertahap, studio 3-lampu, dan verifikasi **Headless-First** yang aman saat Anda tetap bekerja.

> Tanpa Blender add-on, tanpa MCP server, tanpa `pip install`, dan tanpa `npm install`.

---

## Fitur Utama

- **Panel Pengaturan Visual (`Blender Demo Studio`)**
  - Jalan otomatis sebagai **Sidecar Panel** di Antigravity Desktop, **dan** bisa dibuka langsung lewat browser (CLI / standalone) via [`Buka Pengaturan.bat`](./Buka%20Pengaturan.bat).
  - Pilih preset detail **Low / Medium / High / Ultra**, atur kecepatan pemutaran (`0.5× – 3.0×`), GPU backend (`OpenGL` / `Vulkan`), bahasa HUD (`Indonesia` / `English`), folder output, serta **9 sakelar fitur modeling & HUD**.
  - **Galeri Demo Lokal**: otomatis memindai proyek demo di folder output, menampilkan pratinjau multi-sudut di Lightbox zoom (`contact_sheet.png`, `detail_*.png`, `clay_sheet.png`), jumlah langkah, versi engine, ukuran `.blend`, status `DIM PASS`, serta tombol cepat **Jalankan Demo**, **Cek Headless**, **Kalibrasi UI**, dan **Buka Folder**.
- **Engine Reusable `v0.6.2` (`blender_demo_core.py`)**
  - Proyeksi koordinat 3D & tombol UI Blender yang sadar **Per-Monitor DPI v2** (1080p / 1440p / 4K) dengan **PID-exact Win32 window matching**.
  - Kursor anti-teleport (velocity-capped ease-out + glide polyline 3D mulus), sistem **Bab (Chapter)**, HUD anti-overflow, widget **Screencast Keys & Mouse**, serta klik ripple per komponen (`click_each=True`).
  - Preset lengkap: Scale Reveal, Slide Assembly, Mesh Build per-face, Tube/Curve, Modifier Ramp, Boolean Multi-Cutter, **Real Edit Mode** (validasi 0-match), Uji Gerak Mekanis, Inspeksi Wireframe, Cat PBR Bertahap, Studio 3-Lampu Bertahap, dan Orbit Showcase 360°.
  - Otomatis membaca `speed`, `show_hud`, dan `show_screencast` dari `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` (tetap 100% portabel bila folder demo disalin ke PC lain).
- **Library Material PBR Prosedural `v0.4.0` (`blender_demo_materials.py`)**
  - Preset kayu, logam, cat otomotif clearcoat + orange-peel, kaca tipis/padat EEVEE 5.x, karet, plastik bertekstur, kain, kulit, beton, keramik, dan emisi.
- **Verifikasi Headless-First**
  - Audit geometri otomatis (`[AUDIT] PASS`), validasi toleransi dimensi milimeter (`validation_report.json`), contact sheet 4 sudut + close-up detail, serta dry-run timeline penuh (`run_headless_check.py`) **tanpa membuka GUI Blender atau menggerakkan mouse Anda**.

---

## Tabel Preset Detail

| Preset | Langkah | Objek | Bab | Edit Mode | Cat PBR | Studio | Estimasi Durasi |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Low** | 12–20 | 15–35 | 2–3 | 1× | 1 tahap | 1 langkah | ~45–60 detik |
| **Medium** | 25–45 | 35–60 | 3–5 | 2× | 2–3 tahap | 1 langkah | ~1,5–2,5 menit |
| **High** | 50–75 | 60–85 | 5–6 | 3–4× | 4 tahap | Bertahap | ~3–4 menit |
| **Ultra** | 80–120+ | 80–140 | 6–8 | 4–6× | 5–6 tahap | 4-lampu bertahap | ~4,5–7 menit |

---

## Instalasi Cepat (Windows)

### Persyaratan
- Windows 10 / 11
- [Blender 4.x / 5.x](https://www.blender.org/download/) (teruji penuh di Blender 5.3)
- [Node.js 18+](https://nodejs.org/) (untuk menjalankan sidecar UI `Blender Demo Studio`)
- Antigravity

### Langkah Install / Update
```powershell
git clone https://github.com/kokuachips-sys/agy-blender-demo.git
cd agy-blender-demo
powershell -ExecutionPolicy Bypass -File .\install.ps1 -WithDesktopAndAutoStart
```

Flag `-WithDesktopAndAutoStart` (opsional) akan sekalian memasang **shortcut Desktop berikon kustom (`Blender Demo Studio`)** dan **auto-start background** saat login Windows (tanpa jendela hitam, langsung aktif di `http://127.0.0.1:24280`). Untuk mencopot shortcut & auto-start kapan saja:
```powershell
powershell -ExecutionPolicy Bypass -File .\setup-desktop-autostart.ps1 -Uninstall
```

Script `install.ps1` akan:
1. Menyalin plugin ke `%USERPROFILE%\.gemini\config\plugins\agy-blender-demo\`.
2. Membuat pengaturan awal di `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` (jika belum ada — update berikutnya **tidak pernah** menimpa pengaturan Anda).
3. Membersihkan duplikat skill lama `%USERPROFILE%\.gemini\config\skills\blender-guided-demo` bila ada agar tidak bentrok.

Untuk update cepat saat mengembangkan repo lokal:
```powershell
powershell -ExecutionPolicy Bypass -File .\sync-plugin.ps1
```

---

## Cara Menggunakan

1. **Buka Pengaturan (Opsional — kapan saja):**
   - Di Antigravity Desktop: buka panel sidecar **Blender Demo Studio**.
   - Di terminal / Windows Explorer: klik ganda [`Buka Pengaturan.bat`](./Buka%20Pengaturan.bat) untuk membuka panel pengaturan di browser (`http://127.0.0.1:24280`).
2. **Minta Agent Membuat Model 3D:**
   - Contoh: *"Buatkan demo modeling 3D Blender Suzuki Jimny 5-Door"* atau *"Buatkan demo 3D Blender meja kerja minimalis"*.
   - Agent otomatis membaca preset aktif (`Low` / `Medium` / `High` / `Ultra`), sakelar fitur, bahasa, dan folder output Anda, lalu memverifikasi seluruh model & timeline secara headless.
3. **Jalankan & Rekam Demo:**
   - Buka folder demo Anda dan klik ganda `Jalankan Demo.bat` (atau klik **Jalankan Demo** dari Galeri Demo Lokal di Blender Demo Studio).
   - Kontrol live saat demo berjalan:
     - **`SPACE`** — Pause / Lanjutkan
     - **`→`** — Lewati / selesaikan cepat langkah aktif
     - **`↑` / `↓`** — Ubah kecepatan langsung (`0.5× – 3.0×`)
     - **`ESC`** — Stop darurat kapan saja

---

## Struktur Repositori

```text
agy-blender-demo/
├── plugin.json                              # Manifest plugin Antigravity
├── settings.default.json                    # Skema pengaturan default
├── Buka Pengaturan.bat                      # Launcher standalone UI (browser)
├── Upload ke GitHub.bat                     # Helper 1-klik sync, commit & push ke GitHub
├── install.ps1                              # Installer / updater Windows (smart auto-restart)
├── sync-plugin.ps1                          # Sync cepat untuk pengembangan
├── setup-desktop-autostart.ps1              # Pemasang shortcut Desktop, ikon .ico & auto-start
├── assets/
│   ├── agy-blender-demo.ico                 # Ikon Windows multi-resolusi (16px–256px)
│   ├── logo.png                             # Ikon PNG plugin & favicon (256x256)
│   └── logo.svg                             # Sumber vektor ikon
├── rules/
│   └── AGENTS.md                            # Aturan always-on pembacaan settings.json
├── sidecars/
│   └── blender_studio/
│       ├── sidecar.json                     # Manifest sidecar Antigravity
│       ├── main.mjs                         # Backend dual-mode (SidecarApp + node:http)
│       └── ui.html                          # Antarmuka host-native Blender Demo Studio
└── skills/
    └── blender-guided-demo/
        ├── SKILL.md                         # Panduan workflow engine v0.6.2
        ├── references/blender5-notes.md
        ├── scripts/
        │   ├── blender_demo_core.py         # Core engine v0.6.2
        │   ├── blender_demo_materials.py    # Library PBR v0.4.0
        │   ├── Jalankan Demo.bat            # Launcher portabel tiap proyek demo
        │   └── run_headless_check.py        # Runner QA headless ketat
        └── templates/
            ├── model_geometry_template.py
            ├── model_demo_template.py
            └── ui_calibration.example.json
```

---

## Transparansi Teknis

- Pergerakan kursor mouse di layar menggunakan Win32 `SetCursorPos` asli yang diproyeksikan langsung dari posisi objek 3D & tombol UI Blender.
- Tampilan tombol `KEYS / MOUSE` di kiri bawah viewport adalah **overlay visual** yang tersinkronisasi dengan setiap langkah `bpy` (bukan injeksi input global `SendInput`).
- Setiap folder demo yang dihasilkan bersifat **100% portabel**: menyertakan salinan `blender_demo_core.py`, `blender_demo_materials.py`, dan `Jalankan Demo.bat` sehingga langsung berjalan di PC Windows lain tanpa perlu menginstal plugin ini.

## Lisensi

[MIT](./LICENSE)
