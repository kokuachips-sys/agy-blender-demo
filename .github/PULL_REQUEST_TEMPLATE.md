## Ringkasan Perubahan

<!-- Jelaskan secara singkat apa yang ditambahkan atau diperbaiki. -->

## Jenis Perubahan

- [ ] Bug fix (perbaikan non-breaking)
- [ ] Fitur baru (penambahan non-breaking)
- [ ] Peningkatan UI / UX (`Blender Demo Studio`)
- [ ] Dokumentasi / template / CI

## Checklist Verifikasi

- [ ] `node --check sidecars/blender_studio/main.mjs` lulus tanpa error
- [ ] `python -m py_compile` lulus untuk semua skrip `.py` yang diubah
- [ ] Uji headless (`run_headless_check.py`) lulus dengan `[AUDIT] PASS` & `[CHECK] ALL_PASSED!` (bila menyentuh engine/material)
- [ ] Tidak ada path pribadi (`C:\Users\...`), rahasia/token, atau dependensi `pip`/`npm` eksternal yang ditambahkan
- [ ] `CHANGELOG.md` & versi `plugin.json` diperbarui (bila perubahan rilis)
