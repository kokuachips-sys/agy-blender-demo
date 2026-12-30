# Kebijakan Keamanan (`SECURITY.md`)

## Model Keamanan & Transparansi Teknis (`v0.13.0`)

`agy-blender-demo` dirancang dengan prinsip keamanan lokal berlapis tanpa ketergantungan server pihak ketiga:

- **Bind Lokal Saja (`127.0.0.1`):** server standalone **Blender Demo Studio** hanya mendengarkan antarmuka loopback `127.0.0.1` (default port `24280`) dan tidak mengekspos port ke jaringan LAN maupun internet.
- **Proteksi CSRF Cross-Origin & DNS-Rebinding (`Host` / `Origin` Guard):** server HTTP standalone menolak header `Host` non-loopback dan menolak header `Origin` lintas-situs (`HTTP 403`) pada seluruh request mutasi (`POST`/`PUT`/`DELETE`/`PATCH`), mencegah tab browser asing memicu aksi lokal.
- **Proteksi Path Traversal Menyeluruh:** seluruh endpoint operasional (`/api/project-preview`, `/api/preview`, `/api/video`, `/api/project-video`, `/api/projects/launch`, `/api/projects/check`, `/api/projects/export-glb`, `/api/projects/export-srt`, `/api/projects/render-hq`, `/api/projects/render-turntable`, `/api/projects/render-sheet`, `/api/projects/chapters`, `/api/projects/delete`, `/api/projects/sync-runtime`, `/api/projects/create-sample`, dan `/api/projects/open-folder`) memvalidasi slug & path relatif agar ketat berada di dalam `output_dir` yang dikonfigurasi.
- **Self-Updater Terkunci pada Repositori Resmi:** endpoint `POST /api/update-apply` menolak override repositori tidak resmi (`HTTP 400`), hanya mengunduh arsip tag resmi dari `kokuachips-sys/agy-blender-demo`, serta memverifikasi `plugin.json` sebelum instalasi.
- **Penghapusan Proyek Terproteksi:** endpoint `POST /api/projects/delete` mewajibkan konfirmasi eksplisit (`confirm: true`), menolak penghapusan saat proses Blender aktif berjalan pada proyek tersebut (`HTTP 409`), dan tidak dapat menghapus folder di luar `output_dir`.
- **Transparansi Kontrol Kursor:** saat demo berjalan di Blender, pergerakan kursor menggunakan Win32 `SetCursorPos` asli yang diproyeksikan dari koordinat 3D & tombol UI Blender; widget `KEYS / MOUSE` adalah overlay visual tersinkronisasi (bukan global `SendInput`). Tekan **`ESC`** kapan saja untuk berhenti seketika.
- **Headless-First:** seluruh proses verifikasi, import model 3D, ekspor GLB/SRT, render Cycles HQ, render thumbnail, & render Turntable MP4 berjalan dengan `--background` tanpa menyentuh GUI maupun kursor pengguna.

## Melaporkan Kerentanan

Jika Anda menemukan celah keamanan (misalnya path traversal, command injection pada launcher, celah CSRF, atau kebocoran data lokal), mohon laporkan melalui tab **Security Advisories** atau buka issue tanpa menyertakan kredensial/data pribadi.
