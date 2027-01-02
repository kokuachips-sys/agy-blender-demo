<div align="center">
  <a href="https://github.com/kokuachips-sys/agy-blender-demo">
    <img src="./assets/banner.png" alt="agy-blender-demo — Blender Guided Demo Studio" width="100%" />
  </a>

  <br /><br />

  <p>
    <a href="https://github.com/kokuachips-sys/agy-blender-demo/releases/latest"><img src="https://img.shields.io/github/v/tag/kokuachips-sys/agy-blender-demo?style=flat-square&sort=semver&label=release&color=0ea5e9" alt="Latest Release" /></a>
    <a href="https://github.com/kokuachips-sys/agy-blender-demo/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/kokuachips-sys/agy-blender-demo/ci.yml?branch=main&style=flat-square&label=CI" alt="CI Status" /></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-22a06b?style=flat-square" alt="MIT License" /></a>
    <img src="https://img.shields.io/badge/Blender-4.x%20%7C%205.x-f97316?style=flat-square" alt="Blender 4.x / 5.x" />
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-1d4ed8?style=flat-square" alt="Windows 10/11" />
    <img src="https://img.shields.io/badge/Dependencies-Zero-64748b?style=flat-square" alt="Zero Dependencies" />
  </p>

  <p>
    <strong>Plugin Antigravity zero-dependency</strong> untuk membangun demo modeling 3D terpandu yang siap rekam (<em>record-ready</em>) langsung <strong>di dalam Blender</strong> — lengkap dengan panel <strong>Blender Demo Studio</strong>, preset <code>Low → Ultra</code>, kursor Win32 presisi, Edit Mode nyata, cat PBR bertahap, dan verifikasi <strong>Headless-First</strong>.
  </p>

  <p>
    <a href="#showcase-hasil-nyata">Showcase</a> &middot;
    <a href="#fitur-utama">Fitur</a> &middot;
    <a href="#preset-tingkat-detail">Preset</a> &middot;
    <a href="#arsitektur-sistem">Arsitektur</a> &middot;
    <a href="#instalasi-cepat-windows">Instalasi</a> &middot;
    <a href="#kontrol-live--cli-lanjutan">Kontrol &amp; CLI</a> &middot;
    <a href="#roadmap">Roadmap</a>
  </p>
</div>

---

> **Nol dependensi eksternal:** tanpa Blender add-on, tanpa MCP server, tanpa `pip install`, dan tanpa `npm install`. Setiap folder demo yang dihasilkan tetap **100% portabel** di PC Windows lain.

---

## Showcase Hasil Nyata

Semua gambar berikut dihasilkan secara prosedural langsung di Blender 5.3 melalui engine `agy-blender-demo` (diaudit headless sebelum dibuka):

| Ultra-Detail — Suzuki Jimny 5-Door (90 Langkah) | Medium — Kursi Gamers Ergonomis (25 Langkah) |
| :---: | :---: |
| <img src="./assets/showcase/jimny_5door_ultra.jpg" alt="Suzuki Jimny 5-Door 4-Angle PBR Contact Sheet" width="100%" /> | <img src="./assets/showcase/kursi_gamers_medium.jpg" alt="Kursi Gamers 4-Angle PBR Contact Sheet" width="100%" /> |
| **116 objek** · **8 Bab** · **5× Edit Mode** · **Uji Belok 26°** · **6-Tahap PBR** · **Studio 4-Lampu** · `8/8 Dimensi Resmi PASS` | **48 objek** · **Boolean Cut Lubang Sabuk** · **2× Edit Mode** · **Curve Armrest 4D** · **PBR Kulit Racing & Krom** · `[AUDIT] PASS` |

---

## Fitur Utama

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>Panel Blender Demo Studio</h3>
      <ul>
        <li>Jalan otomatis sebagai <strong>Sidecar Panel</strong> Antigravity <em>dan</em> server mandiri (<code>http://127.0.0.1:24280</code>) via shortcut Desktop / <a href="./Buka%20Pengaturan.bat">Buka Pengaturan.bat</a>.</li>
        <li>Pilih preset <strong>Low / Medium / High / Ultra</strong> satu klik, slider kecepatan (<code>0.5×–3.0×</code>), GPU backend (<code>OpenGL</code>/<code>Vulkan</code>), bahasa HUD (<code>ID</code>/<code>EN</code>), <strong>Gaya Studio Sinematik</strong> (<code>Auto</code>/<code>Clean</code>/<code>Moody</code>/<code>Blueprint</code>), serta <strong>13 sakelar fitur</strong>.</li>
        <li><strong>Galeri Demo Lokal:</strong> <strong>+ Import Model 3D Universal (Cinematic Auto-Director)</strong> (<code>.blend</code>/<code>.glb</code>/<code>.gltf</code>/<code>.fbx</code>/<code>.obj</code>/<code>.stl</code> — otomatis multi-bab semantik, 1–5 Edit Mode hero, Modifier Ramp, Uji Mekanis roda/pintu/laci, PBR 6-tahap, <strong>Sym-Explode Kiri/Kanan</strong>, Mesh Build, <strong>360° Curved Infinity Cyclorama</strong>, <strong>Final Beauty Close-Up Montage</strong>, &amp; <strong>Hero Crane Orbit</strong>), <strong>Editor Bab Drag-and-Drop</strong>, <strong>+ Demo Contoh 1-Klik</strong>, <strong>Export ZIP Portabel</strong>, <strong>Update Thumbnail</strong>, <strong>Cinematic Product Reel &amp; Turntable MP4</strong> (16:9 &amp; 9:16 Shorts dengan DOF &amp; 4-beat Crane), <strong>Render HQ</strong>, <strong>Export GLB/SRT</strong>, <strong>Backup/Restore Pengaturan JSON</strong>, <strong>Self-Update 1-Klik</strong>, &amp; <strong>Kalibrasi UI Global</strong>.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>Core Engine v0.31.0 &amp; PBR v0.5.1</h3>
      <ul>
        <li>Proyeksi kursor 3D &amp; tombol UI sadar <strong>Per-Monitor DPI v2</strong> dengan <strong>kalibrasi 3 lapis</strong>, <strong>i18n HUD (ID/EN)</strong>, <strong>Kartu Judul Bab Sinematik</strong>, <strong>Pin Callout 3D + Leader Line</strong>, generator subtitle <strong>.SRT &amp; YouTube Chapters</strong>, rotasi <code>QUATERNION</code>, serta NumPy calibration &amp; O(N) audit.</li>
        <li>Animasi sinematik lengkap: <strong>Living Camera Micro-Drift</strong>, <strong>Hero Crane Orbit + Dolly</strong>, <strong>360° Curved Infinity Cyclorama + Light Dimmer Fade-In</strong>, <strong>AgX Studio Moods</strong> (<code>Clean</code>/<code>Moody</code>/<code>Blueprint</code>), Scale Reveal (<code>click_each</code>), Slide Assembly &amp; <strong>Sym-Explode</strong>, Mesh Build per-face, Tube/Curve, Modifier Ramp, Boolean Multi-Cutter, <strong>Real Edit Mode</strong>, Uji Mekanis, Wireframe, &amp; PBR Bertahap.</li>
        <li>Library PBR <code>v0.5.1</code>: kayu, logam (termasuk <code>brushed_aluminum</code> &amp; <code>brushed_steel</code>), <strong>serat karbon twill</strong> (<code>make_carbon_fiber</code>), cat mobil clearcoat + orange-peel + <code>metallic_flakes</code>, kaca EEVEE 5.x, karet, plastik grain, kain, kulit, beton, keramik, &amp; emisi.</li>
      </ul>
    </td>
  </tr>
</table>

---

## Preset Tingkat Detail

| Preset | Target Langkah | Objek | Bab | Edit Mode | Cat PBR | Studio | Estimasi Durasi |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Low** | `12–20` | `15–35` | `2–3` | `1×` | 1 tahap | 1 langkah | ~45–60 detik |
| **Medium** | `25–45` | `35–60` | `3–5` | `2×` | 2–3 tahap | 1 langkah | ~1,5–2,5 menit |
| **High** | `50–75` | `60–85` | `5–6` | `3–4×` | 4 tahap | Bertahap | ~3–4 menit |
| **Ultra** *(default)* | `80–120+` | `80–140` | `6–8` | `4–6×` | 5–6 tahap | 4-lampu bertahap | ~4,5–7 menit |

---

## Arsitektur Sistem

```mermaid
flowchart LR
    U["Pengguna / Prompt Antigravity"] --> R["rules/AGENTS.md + SKILL.md"]
    S["Blender Demo Studio (Sidecar / Browser :24280)"] <--> CFG["~/.gemini/config/agy-blender-demo.settings.json"]
    R --> CFG
    R --> GEN["Generasi model_geometry.py & model_demo.py"]
    GEN --> QA["Headless-First QA (run_headless_check.py + Contact Sheet)"]
    QA -->|AUDIT PASS| OUT["Folder Demo 100% Portabel (Jalankan Demo.bat + Core v0.31.0)"]
    OUT --> BL["Blender 4.x / 5.x + Win32 Cursor & HUD + .blend"]
```

---

## Instalasi Cepat (Windows)

### Persyaratan
- **Windows 10 / 11**
- **[Blender 4.x / 5.x](https://www.blender.org/download/)** *(teruji penuh di Blender 5.3)*
- **[Node.js 18+](https://nodejs.org/)** *(untuk sidecar & panel Blender Demo Studio)*
- **Antigravity**

### 1. Install Pertama Kali (Rekomendasi — Lengkap Shortcut Desktop & Auto-Start)
```powershell
git clone https://github.com/kokuachips-sys/agy-blender-demo.git
cd agy-blender-demo
powershell -ExecutionPolicy Bypass -File .\install.ps1 -WithDesktopAndAutoStart
```

Installer otomatis melakukan:
1. Memasang plugin ke `%USERPROFILE%\.gemini\config\plugins\agy-blender-demo\`.
2. Membuat pengaturan awal di `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` *(update berikutnya tidak pernah menimpa pengaturan Anda)*.
3. Memasang **shortcut Desktop `Blender Demo Studio`** berikon kustom + **auto-start background** saat login Windows (tanpa jendela hitam).
4. Membersihkan duplikat skill standalone lama bila ada.

### 2. Ambil Update Terbaru (atau Sync Pengembangan)
```powershell
cd agy-blender-demo
git pull
powershell -ExecutionPolicy Bypass -File .\sync-plugin.ps1
```
*(Bila server background Blender Demo Studio sedang aktif, `sync-plugin.ps1` otomatis me-restart diam-diam agar pembaruan langsung berlaku.)*

### 3. Copot Shortcut Desktop & Auto-Start (Opsional)
```powershell
powershell -ExecutionPolicy Bypass -File .\setup-desktop-autostart.ps1 -Uninstall
```

---

## Kontrol Live & CLI Lanjutan

Saat demo sedang berjalan di dalam Blender (rekam pakai **OBS** atau **Win+G**):

| Tombol | Fungsi |
| :---: | :--- |
| **`SPACE`** | Pause / Lanjutkan dengan kompensasi timer mulus |
| **`→`** | Lewati / selesaikan cepat langkah yang sedang aktif |
| **`↑` / `↓`** | Naikkan / turunkan kecepatan langsung (`0.5× – 3.0×`) |
| **`ESC`** | Stop darurat kapan saja *(otomatis merapikan Edit Mode & modifier)* |

<details>
<summary><strong>Opsi CLI <code>Jalankan Demo.bat</code> &amp; Kalibrasi UI Multi-DPI</strong></summary>

```bat
:: Jalankan normal (OpenGL aman semua GPU, kecepatan mengikuti settings.json)
"Jalankan Demo.bat"

:: Paksa kecepatan khusus (override settings.json)
"Jalankan Demo.bat" --speed=1.8

:: Gunakan Vulkan pada GPU modern
"Jalankan Demo.bat" vulkan --speed=1.5

:: Jalankan kalibrasi crosshair tombol UI Blender (hasil: ui_calibration_preview.png)
"Jalankan Demo.bat" calibrate

:: Uji tanpa menggerakkan mouse OS
"Jalankan Demo.bat" --no-move-mouse --speed=2.5
```

Jika pada tema/DPI/versi Blender tertentu crosshair sedikit bergeser, salin `skills/blender-guided-demo/templates/ui_calibration.example.json` menjadi `ui_calibration.json` di folder demo Anda dan sesuaikan offset piksel tanpa mengubah skrip Python.

</details>

<details>
<summary><strong>FAQ &amp; Troubleshooting Singkat</strong></summary>

- **Muncul popup Vulkan saat membuka Blender 5.x di GPU lama (misal GT 710)?**
  Pastikan di **Blender Demo Studio** pilihan GPU Backend tetap **`OpenGL`** (default). `Jalankan Demo.bat` otomatis meneruskan `--gpu-backend opengl`.
- **Apakah folder demo bisa dikirim ke PC teman yang tidak punya Antigravity / Node.js?**
  **Bisa!** Setiap folder demo membawa salinan `blender_demo_core.py`, `blender_demo_materials.py`, dan `Jalankan Demo.bat`. Selama ada Blender di Windows, klik ganda `Jalankan Demo.bat` langsung berjalan.
- **Apakah pengujian otomatis akan membuka jendela Blender atau mengganggu mouse saya?**
  **Tidak.** Fitur **Headless-First** aktif secara default: semua audit geometri, render contact sheet, dan tombol **Cek Headless** berjalan 100% di background (`--background`).

</details>

---

## Struktur Repositori

```text
agy-blender-demo/
├── .github/
│   ├── workflows/ci.yml                     # CI otomatis Windows (JSON, JS, Python, PS1 AST, API smoke)
│   ├── ISSUE_TEMPLATE/                      # Form Bug Report & Feature Request
│   └── PULL_REQUEST_TEMPLATE.md
├── plugin.json                              # Manifest plugin Antigravity
├── settings.default.json                    # Skema pengaturan default
├── Buka Pengaturan.bat                      # Launcher standalone UI (browser)
├── Upload ke GitHub.bat                     # Helper 1-klik sync, commit & push ke GitHub
├── install.ps1                              # Installer / updater Windows (smart auto-restart)
├── sync-plugin.ps1                          # Sync cepat untuk pengembangan
├── setup-desktop-autostart.ps1              # Pemasang shortcut Desktop, ikon .ico & auto-start
├── assets/
│   ├── banner.png                           # Hero Banner & GitHub Social Preview (1280×640)
│   ├── agy-blender-demo.ico                 # Ikon Windows multi-resolusi (16px–256px)
│   ├── logo.png                             # Ikon PNG plugin & favicon (256×256)
│   ├── logo.svg                             # Sumber vektor ikon
│   └── showcase/                            # Render 3D nyata (Jimny 5-Door & Kursi Gamers)
├── rules/
│   └── AGENTS.md                            # Aturan always-on pembacaan settings.json
├── sidecars/
│   └── blender_studio/
│       ├── sidecar.json                     # Manifest sidecar Antigravity
│       ├── main.mjs                         # Backend dual-mode (SidecarApp + node:http)
│       └── ui.html                          # Antarmuka host-native Blender Demo Studio
└── skills/
    └── blender-guided-demo/
        ├── SKILL.md                         # Panduan workflow engine v0.31.0
        ├── references/blender5-notes.md
        ├── scripts/
        │   ├── blender_demo_core.py         # Core engine v0.31.0 (Cinema Grade, HUD, i18n, SRT)
        │   ├── blender_demo_materials.py    # Library PBR v0.5.1 (Carbon, Brushed, Flakes)
        │   ├── Jalankan Demo.bat            # Launcher portabel tiap proyek demo
        │   ├── run_headless_check.py        # Runner QA headless + generator --export-srt
        │   ├── import_blend_to_demo.py      # Konverter universal + Cinematic Auto-Director 3D
        │   ├── export_glb.py                # Exporter glTF 2.0 (.glb) headless (cutaway + rig safe)
        │   ├── render_hq.py                 # Renderer Cycles HQ Auto-GPU/CPU denoised headless
        │   ├── render_sheet.py              # Re-renderer cepat contact_sheet.png 4 sudut headless
        │   └── render_turntable.py          # Renderer video Turntable & Cinematic Product Reel MP4 (16:9 & 9:16)
        └── templates/
            ├── model_geometry_template.py
            ├── model_demo_template.py
            └── ui_calibration.example.json
```

---

## Roadmap

- [x] Engine multi-bab `Low / Medium / High / Ultra` hingga 120+ langkah + real Edit Mode
- [x] Panel **Blender Demo Studio** dual-mode (Sidecar + Standalone browser) dengan shortcut Desktop & auto-start
- [x] **+ Import `.blend` Sendiri v0.10.0** (konverter universal dengan 10 proteksi edge-case: auto-pack tekstur anti-pink, bake Empty FBX/GLB & preservasi Armature/pose, auto-split single mesh / face-by-face Mesh Build, auto-center XY + auto-clip, multi-material `OBJECT`/`DATA` & scale negatif aman, Collection Instances & Geometry Nodes, bersih Action/Constraint, batas aman Edit Mode ≤25k poly, mode Interior Cutaway, & deteksi `front_axis` otomatis)
- [x] Galeri multi-sudut Lightbox, **Cek Headless**, **Export GLB**, **Export SRT & YouTube Chapters**, **Render HQ Cycles**, **Update Engine Massal**, **Self-Update 1-Klik**, & **Kalibrasi UI Global**
- [x] CI GitHub Actions otomatis (validasi JSON, JS, Python, PowerShell AST, & Studio API smoke test — Node 22 native)
- [x] **Render turntable & Cinematic Product Reel MP4 (H.264 bawaan Blender, nol FFmpeg eksternal)** langsung dari Galeri Demo Studio + **Salin Chapters** 1-klik + **Hapus Proyek Aman** + **Cycles HQ Auto-GPU**
- [x] **Universal 3D Importer (`+ Import Model 3D`)** — dukung penuh `.blend`, `.glb`, `.gltf`, `.fbx`, `.obj`, & `.stl` dengan 10 proteksi edge-case otomatis & **Cinematic Auto-Director**
- [x] **Onboarding 1-Klik `+ Demo Contoh`** (`meja-minimalis-contoh`) & **1-Klik `Update Thumbnail`** (`render_sheet.py`) langsung dari Galeri Demo Studio
- [x] **Editor Bab & Timeline Drag-and-Drop (`Edit Bab`)**, **1-Klik `Export ZIP Portabel`**, & **Backup/Restore Pengaturan JSON** langsung di Blender Demo Studio
- [x] **Cinema Grade Edition (`v0.31.0`)** — 360° Seamless Curved Infinity Cyclorama, 3 AgX Studio Moods (`Clean`/`Moody`/`Blueprint`), Light Dimmer Fade-In, Living Camera Micro-Drift & Hero Crane Orbit, Sym-Explode Kiri/Kanan, Chapter Title Cards, 3D Part Callouts, Final Beauty Close-Up Montage, & Cinematic Product Reel 4-Beat + DOF *(seluruh Roadmap tuntas!)*

---

## Transparansi, Keamanan & Kontribusi

- Pergerakan kursor mouse menggunakan Win32 `SetCursorPos` asli yang diproyeksikan dari koordinat 3D & tombol UI Blender; widget `KEYS / MOUSE` adalah **overlay visual** tersinkronisasi dengan langkah `bpy` (bukan injeksi input global `SendInput`).
- Baca [SECURITY.md](./SECURITY.md) untuk detail keamanan lokal (`127.0.0.1`, proteksi path traversal), [CONTRIBUTING.md](./CONTRIBUTING.md) untuk panduan kontribusi, dan [CHANGELOG.md](./CHANGELOG.md) untuk riwayat versi.

## Lisensi

Dirilis di bawah lisensi [MIT](./LICENSE).
