# Panduan Kontribusi (`agy-blender-demo`)

Terima kasih tertarik membantu mengembangkan **Blender Guided Demo Studio**!

## Prinsip Utama Repositori

1. **Zero External Dependencies:** tidak ada `npm install`, `pip install`, Blender add-on, maupun MCP server eksternal. Semua berjalan memakai Node.js bawaan, Python bawaan Blender, serta PowerShell/Windows native.
2. **100% Portabel:** folder demo yang dihasilkan harus tetap berjalan mandiri di PC Windows lain tanpa perlu menginstal plugin ini.
3. **Headless-First:** seluruh verifikasi otomatis tidak boleh membuka jendela GUI Blender atau menggerakkan kursor OS pengguna tanpa izin eksplisit.

## Alur Pengembangan Lokal

1. Clone repositori dan lakukan perubahan langsung di folder repo lokal (jangan edit di `%USERPROFILE%\.gemini\config\plugins\`).
2. Sinkronkan ke plugin aktif lokal untuk uji coba:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\sync-plugin.ps1
   ```
   *(Pengaturan Anda di `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` tetap aman dan server background Studio otomatis di-restart bila sedang aktif.)*
3. Jalankan pemeriksaan lokal sebelum membuat Pull Request:
   - **JS Syntax:** `node --check sidecars\blender_studio\main.mjs`
   - **Python Syntax:** `python -m py_compile skills\blender-guided-demo\scripts\*.py skills\blender-guided-demo\templates\*.py`
   - **Headless QA:** jalankan `skills\blender-guided-demo\scripts\run_headless_check.py` pada proyek uji Anda.
4. Perbarui `CHANGELOG.md` bila menambah fitur atau memperbaiki bug yang terlihat pengguna.
