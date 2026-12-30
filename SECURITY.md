# Kebijakan Keamanan (`SECURITY.md`)

## Model Keamanan & Transparansi Teknis

`agy-blender-demo` dirancang dengan prinsip keamanan lokal ketat:

- **Bind Lokal Saja (`127.0.0.1`):** server standalone **Blender Demo Studio** hanya mendengarkan antarmuka loopback `127.0.0.1` (default port `24280`) dan tidak mengekspos port ke jaringan LAN/internet.
- **Proteksi Path Traversal:** seluruh endpoint pratinjau gambar (`/api/project-preview`, `/api/preview`), peluncuran proyek (`/api/projects/launch`), pemeriksaan headless (`/api/projects/check`), dan pembuka folder (`/api/projects/open-folder`) memvalidasi slug & path relatif agar ketat berada di dalam `output_dir` yang dikonfigurasi.
- **Transparansi Kontrol Kursor:** saat demo berjalan di Blender, pergerakan kursor menggunakan Win32 `SetCursorPos` asli yang diproyeksikan dari koordinat 3D & tombol UI Blender; widget `KEYS / MOUSE` adalah overlay visual tersinkronisasi (bukan global `SendInput`). Tekan **`ESC`** kapan saja untuk berhenti seketika.
- **Headless-First:** seluruh proses verifikasi otomatis berjalan dengan `--background` tanpa menyentuh GUI maupun kursor pengguna.

## Melaporkan Kerentanan

Jika Anda menemukan celah keamanan (misalnya path traversal, command injection pada launcher, atau kebocoran data lokal), mohon laporkan melalui tab **Security Advisories** atau buka issue tanpa menyertakan kredensial/data pribadi.
