# Kebijakan Keamanan (`SECURITY.md`)

## Model Keamanan & Transparansi Teknis (`v0.16.0`)

`agy-blender-demo` dirancang dengan prinsip keamanan lokal berlapis tanpa ketergantungan server pihak ketiga:

- **Bind Lokal Saja (`127.0.0.1`):** server standalone **Blender Demo Studio** hanya mendengarkan antarmuka loopback `127.0.0.1` (default port `24280`) dan tidak mengekspos port ke jaringan LAN maupun internet.
- **Proteksi CSRF Cross-Origin & DNS-Rebinding (`Host` / `Origin` / `Sec-Fetch-Site` Guard):** server HTTP standalone menolak header `Host` non-loopback, menolak header `Origin` lintas-situs, serta menolak `Sec-Fetch-Site: cross-site` (`HTTP 403`) pada seluruh request mutasi (`POST`/`PUT`/`DELETE`/`PATCH`), mencegah tab browser asing memicu aksi lokal.
- **Hardening HTTP Parser & Streaming RFC 9110:** body JSON rusak dibalas `HTTP 400`, payload > 1 MB dibalas `HTTP 413`, header `Range` video tidak valid/terbalik dibalas `HTTP 416` (`parseByteRange()`), mendukung `HEAD /api/video`, dan stream/server dilindungi handler error anti-crash.
- **Proteksi Path Traversal, Reserved Device Name Windows & Integritas Input Menyeluruh:** seluruh endpoint operasional (`/api/project-preview`, `/api/preview`, `/api/video`, `/api/project-video`, `/api/projects/launch`, `/api/projects/check`, `/api/projects/export-glb`, `/api/projects/export-srt`, `/api/projects/render-hq`, `/api/projects/render-turntable`, `/api/projects/render-sheet`, `/api/projects/chapters`, `/api/projects/plan-get`, `/api/projects/plan`, `/api/projects/export-zip`, `/api/projects/delete`, `/api/projects/sync-runtime`, `/api/projects/create-sample`, `/api/projects/import-blend`, `/api/config/export`, `/api/config/import`, dan `/api/projects/open-folder`) memvalidasi slug/path ketat di dalam `output_dir`, menolak nama perangkat khusus Windows (`CON`/`PRN`/`AUX`/`NUL`/`COM1`–`9`/`LPT1`–`9`) dengan `400`, menolak bab kosong atau duplikasi objek di `Edit Bab` (`400`), menggunakan fungsi replacer literal anti-ekspansi `$` saat sinkronisasi `model_demo.py`, membersihkan path PC lokal saat ekspor backup JSON, & menjalankan launcher via `cwd` proyek agar bebas injeksi karakter shell `&`/`( )`/`!`.
- **Proteksi Kontensi GPU/VRAM:** operasi render berat EEVEE/Cycles dilindungi lock antrean tunggal (`HTTP 409`) agar GPU ber-VRAM kecil tetap stabil.
- **Self-Updater Terkunci pada Repositori Resmi:** endpoint `POST /api/update-apply` menolak override repositori tidak resmi (`HTTP 400`), hanya mengunduh arsip tag resmi dari `kokuachips-sys/agy-blender-demo`, serta memverifikasi `plugin.json` sebelum instalasi.
- **Penghapusan Proyek Terproteksi:** endpoint `POST /api/projects/delete` mewajibkan konfirmasi eksplisit (`confirm: true`), menolak penghapusan saat proses Blender aktif berjalan pada proyek tersebut (`HTTP 409`), dan tidak dapat menghapus folder di luar `output_dir`.
- **Transparansi Kontrol Kursor:** saat demo berjalan di Blender, pergerakan kursor menggunakan Win32 `SetCursorPos` asli yang diproyeksikan dari koordinat 3D & tombol UI Blender; widget `KEYS / MOUSE` adalah overlay visual tersinkronisasi (bukan global `SendInput`). Tekan **`ESC`** kapan saja untuk berhenti seketika.
- **Headless-First:** seluruh proses verifikasi, import model 3D, ekspor GLB/SRT/ZIP, render Cycles HQ, render thumbnail, & render Turntable MP4 berjalan dengan `--background` tanpa menyentuh GUI maupun kursor pengguna.

## Melaporkan Kerentanan

Jika Anda menemukan celah keamanan (misalnya path traversal, command injection pada launcher, celah CSRF, atau kebocoran data lokal), mohon laporkan melalui tab **Security Advisories** atau buka issue tanpa menyertakan kredensial/data pribadi.
