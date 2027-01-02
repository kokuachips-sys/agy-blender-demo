# Changelog

Semua perubahan penting pada **agy-blender-demo** dicatat di dokumen ini.

## [0.31.0] — 2027-01-02

### Added — Cinema Grade Edition (7 Upgrade Sinematik Studio, Kamera, Koreografi, HUD & Cinematic Product Reel)
Mengangkat tampilan demo live dan hasil ekspor video menjadi kualitas showcase iklan komersial / YouTube / Reels:
1. **360° Seamless Curved Infinity Cyclorama, AgX Studio Moods, & Light Dimmer Fade-In (`blender_demo_core.py` `v0.31.0`, `import_blend_to_demo.py`, `render_hq.py`):**
   - `_create_curved_cyclorama_mesh()` membangun lantai mangkuk *infinity sweep* 360° mulus (624 poligon *smooth-shaded*, normal lantai ke `+Z` & dinding melengkung ke dalam) tanpa garis potong horizon dan tanpa menghalangi kamera dari seluruh sudut 360°.
   - `resolve_studio_mood()` & `apply_studio_mood()` menyediakan 3 mood studio (`clean` — AgX Medium High Contrast, `moody` — showroom obsidian gelap dengan AgX High Contrast, `blueprint` — CAD biru teknis) yang otomatis terjaga di `sanitize_render_scene()` + memperbaiki *dynamic OCIO enum* `AgX` di Blender 5.3 (`blender_demo_core.py` & `render_hq.py`).
   - `add_studio_stage_phase()` menganimasikan ekspansi skala cyclorama (`0.25 → 1.0`) serta *dimmer fade-in* lampu (`0.04× → 1.0×`) dengan pemulihan presisi `1.0×` di akhir fase.
2. **Living Camera Micro-Drift & Hero Crane Orbit (`blender_demo_core.py` `v0.31.0`, `import_blend_to_demo.py`):**
   - `_begin_living_drift()` & `_tick_living_drift()` memberi kamera dorongan *dolly/yaw* hidup yang halus sepanjang langkah rakit, edit mode, modifier ramp, dan uji mekanis (dapat dinonaktifkan lewat sakelar `features.living_camera`).
   - `add_orbit_phase()` mendukung gelombang elevasi crane (`crane_pitch_wave`, dibatasi aman `[22°, 84°]`) dan nafas dolly (`dolly_zoom_ratio`) untuk `Showcase 360° Hero Crane`.
3. **True Symmetrical Exploded-View Assembly (`per_obj_offsets`) (`blender_demo_core.py`, `import_blend_to_demo.py`):**
   - `add_slide_assembly_phase()` menerima `per_obj_offsets` (dict objek/nama atau list, otomatis dikonversi ke ruang parent jika ber-parent), sehingga pasangan komponen kiri/kanan (roda, spion, jok, overfender, lengan) kini masuk bersamaan dari `-X` dan `+X` secara simetris (`G+X ↔ Sym-Explode`).
4. **Cinematic Chapter Title Cards (`blender_demo_core.py`):**
   - `ViewportHUD.show_chapter_card()` menampilkan kartu judul bab kaca *frosted* di atas-tengah dengan garis aksen melebar & transisi slide/fade saat `DemoDirector.add_chapter()` berpindah bab.
5. **3D-Tracked Floating Part Callouts (`blender_demo_core.py`):**
   - `ViewportHUD.set_callout_3d()` & `_draw_line()` menggambar pin label teknis 3D + *leader line* yang mengikuti posisi komponen aktif di viewport (ter-clamp aman di tepi layar) pada langkah rakit, edit mode, modifier ramp, studio, & uji mekanis.
6. **Final Beauty Close-Up Montage (`import_blend_to_demo.py` `v0.13.0`):**
   - Pada preset `High` / `Ultra` (saat `living_camera` aktif), sutradara otomatis menyisipkan 3 sorotan *beauty close-up* mulus (`add_camera_glide`, 0 perubahan `total_steps` `schema_version: 4`) sebelum masuk ke `360° Hero Crane Orbit`.
7. **Cinematic Product Reel MP4 & Kontrol Studio (`render_turntable.py`, `settings.default.json`, `main.mjs`, `ui.html`):**
   - `render_turntable.py` mendukung `--mode=cinematic --mood=auto|clean|moody|blueprint`: otomatis meng-upgrade lantai datar ke 360° curved cyclorama, memasang `TRACK_TO` pivot + Depth of Field (`f/4.5`) + lensa `58mm`, dan koreografi 4-beat `BEZIER` seamless loop (*Low-Angle Hero 10° → Side Rise 20° → High Crane 32° → Loop*).
   - **Blender Demo Studio** menambahkan pemilih **Gaya Studio Sinematik** (`#cinemaSegment`), 4 sakelar fitur baru (`curved_cyclorama`, `living_camera`, `chapter_cards`, `part_callouts`), serta 3 preset **Cinematic Reel** (`16:9 HD`, `9:16 Shorts`, `1080p 30fps`) di tab Galeri.

## [0.30.1] — 2027-01-02

### Fixed & Hardened (4 Perbaikan Paritas Ekspor GLB, Restorasi Engine/Clip, Lightbox/Edit-Bab UI & Konsistensi Overwrite)
- **Filter `Lantai_Studio` & Pemulihan `cutaway_objects` `import_plan.json` (`export_glb.py`):** mengecualikan `Lantai_Studio*` secara eksplisit meski berada di luar koleksi `Studio` (konsisten dengan `render_hq.py`, `render_sheet.py`, & `render_turntable.py`) serta membaca `cutaway_objects` dari `import_plan.json` agar plafon/atap tetap utuh walau mengekspor `source_model.blend`.
- **Restorasi `sc.render.engine` & `cam.data.clip_start/clip_end` (`blender_demo_core.py` `v0.30.1`):** `render_4angle_contact_sheet()` dan `render_detail_shot()` kini turut memulihkan render engine asli (mis. `CYCLES`) serta jarak clip kamera di blok `finally`.
- **Anti-Flash Async Lightbox, Anti-Macet Drag `Edit Bab`, & Bersih Banner Status (`sidecars/blender_studio/ui.html`):** menambahkan token pembatalan `state.lightboxToken` + `imgEl.removeAttribute('src')` saat menutup/berpindah proyek di Lightbox, menambahkan guard `pointercancel`/`mouseleave`/input `pointerdown` agar `row.draggable` tidak macet pada `<input data-ctitle>`, serta menghapus banner `checkResults`/`srtResults` usang setelah perubahan bab disimpan.
- **Konsistensi `--lang` Import Step 2 & Bersih Artefak Root Overwrite (`sidecars/blender_studio/main.mjs`):** meneruskan `--lang=${settings.language || 'id'}` ke langkah `run_headless_check.py --export-srt` di `handleImportBlend()` serta menghapus sisa legacy root (`contact_sheet.png`, `contact_sheet_detail.png`, `ui_calibration_preview.png`) di `cleanupStaleProjectArtifacts()`.

## [0.30.0] — 2027-01-02

### Fixed & Hardened (8 Perbaikan Auto-Director: Anti Emisi Hitam `.obj`, Rotasi Mekanis Ruang Dunia, 6 Sakelar Studio, Shader Cycles, Kurva 2D/Shared & UI `Edit Bab`)
- **Anti False-Positive Emisi Hitam pada Semua File `.obj` (`import_blend_to_demo.py`):** menambahkan `_color_is_nonblack()` dan traversal Shader `GROUP` di `_material_is_emissive()`, mencegah material `.obj`/`.mtl` (`Ke 0 0 0` → `Emission Strength = 1.0`, `Emission Color = (0,0,0)`) salah dicap lampu menyala yang sebelumnya meruntuhkan 6 bab menjadi 1 bab, 5 tahap PBR menjadi 2, serta menggelapkan studio (`has_rich_emissive`).
- **Uji Mekanis Ruang Dunia Anti-Oleng (`blender_demo_core.py` `v0.30.0`, `import_blend_to_demo.py`):** menambahkan parameter `space="WORLD"` pada `add_object_transform_phase()` (komposisi kuaternion dunia `dq @ q0` untuk `Euler`, `QUATERNION`, & `AXIS_ANGLE`, serta dukungan parent), menghilangkan oleng poros `45° → 0.00°` pada roda silinder ber-`rot_y=90°` & menyamakan arah putar roda kiri/kanan ber-`rot_z=180°` (seperti Jimny), sekaligus menyelaraskan sumbu engsel kap/sandaran terhadap `front_axis` (`±X` → sumbu Y).
- **Paritas Rumus Langkah `schema_version: 4` di Modal `Edit Bab` (`sidecars/blender_studio/ui.html`):** memperbarui `updatePlanSummary()` agar menyertakan `edit_heroes`, `modifier_ramps`, `mechanical_tests`, `focus_steps`, dan `staged_studio` (`5` vs `1`), cocok 100% dengan `handlePutProjectPlan()`.
- **Kepatuhan Penuh 6 Sakelar Fitur Studio saat `+ Import Model 3D` (`import_blend_to_demo.py`):** membaca `features` dari `agy-blender-demo.settings.json` (`edit_mode`, `wireframe_inspect`, `mechanical_test`, `staged_materials`, `staged_studio_lights`, & `click_each_ripples` termasuk cek dinamis saat runtime).
- **Klasifikasi PBR Shader Non-Principled (`import_blend_to_demo.py`):** `_classify_material_category()` kini turut mengenali `BSDF_GLASS`/`BSDF_TRANSPARENT`/`BSDF_REFRACTION` (`glass`), `BSDF_METALLIC`/`BSDF_GLOSSY` (`metal`), serta Shader `GROUP` bersarang meski nama material generik.
- **Kurva 2D Filled & Dekopling Datablock Kurva Bersama Lintas Langkah (`import_blend_to_demo.py`, `blender_demo_core.py`):** mengecualikan kurva 2D berisi (`dimensions == '2D'`, `fill_mode != 'NONE'`) dari `curve_pts` agar tetap beranimasi via Scale/Slide, serta memisahkan datablock `Curve` bersama (`users > 1`, menjaga slot material `OBJECT`) di `add_tube_phase()`, `add_tubes_phase()`, dan `add_mesh_build_phase()`.
- **Proteksi `Hero Mesh Build` (`mesh_build_safe`) (`import_blend_to_demo.py`):** mensyaratkan seluruh objek dalam grup aman (`all(...)`, non-GN, non-rigged, `<= 18k` poly, tanpa modifier `BUILD` eksisting) agar `DemoBuild` tidak pernah bocor ke objek rekan Geometry Nodes/rigged.
- **Polish `Modifier Ramp`, Timing `Staged Studio` Interior, & Deduplikasi Galeri (`import_blend_to_demo.py`, `sidecars/blender_studio/main.mjs`):** inisialisasi `modifier_ramps` ke `v0` sejak `_load_source_objects()` (anti lompatan mundur `v1 → v0 → v1`), menerapkan offset `Lantai_Studio` & sembunyi cutaway interior segera setelah tahap `floor`, serta mencegah duplikasi thumbnail `contact_sheet.png` akar di `scanProjects()` bila `renders/contact_sheet.png` sudah tersedia.

## [0.29.0] — 2027-01-02

### Added — Universal Cinematic Auto-Director (`import_blend_to_demo.py` `schema_version: 4`, `sidecars/blender_studio/main.mjs`)
Meng-upgrade fitur **`+ Import Model 3D`** (`.blend`, `.glb`, `.gltf`, `.fbx`, `.obj`, `.stl`) menjadi sutradara otomatis universal sehingga model 3D apa pun (mobil, furnitur, mecha, arsitektur, produk, karakter) otomatis mendapatkan koreografi sinematik setara demo custom Ultra-Detail sesuai preset aktif (`Low` / `Medium` / `High` / `Ultra`):
1. **Material PBR Bertahap Cerdas (1–6 Tahap Nyata):** menginspeksi properti *Principled BSDF* (`Metallic`, `Roughness`, `Transmission`, `Alpha`, `Coat Weight`, `Emission Strength`, `surface_render_method`) plus pencocokan token batas-kata `_has_token()` untuk memisahkan pewarnaan secara otomatis ke hingga 6 tahap sinematik (*Cat Bodi Utama → Logam & Krom → Karet & Matte Gelap → Kaca & Transparan → Aksen & Detail → Lampu & Emisi*).
2. **Multi-Bab Semantik Universal (3–6 Bab Otomatis):** model dengan ≥ 12 objek dalam 1 koleksi datar otomatis dikelompokkan berdasarkan anatomi & posisi spasial ke bab universal (*Dasar/Rangka → Roda/Kaki/Penggerak → Struktur/Bodi Utama → Interior/Kaca/Ergonomi → Detail/Trim/Aksesori → Pencahayaan/Lampu*), sementara koleksi pengguna yang sudah terstruktur rapi tetap dihormati.
3. **Multi Edit Mode Hero (1–5 Langkah) + Close-Up Camera Glide:** memilih hingga 5 objek hero berbeda antar-bab (bergantian `EDGE`/`FACE`, dengan polyline kontur 3D & ambang seleksi lokal pra-verifikasi bebas error `empty_edit_selections`) yang didahului zoom kamera mulus (`add_camera_glide`).
4. **Animasi `Modifier Ramp` Otomatis (Bevel / Solidify / Array / Screw):** mendeteksi modifier parametrik aktif pada objek non-rig/non-GN dan menganimasikannya secara bertahap (`add_modifier_ramp_phase`) hingga kembali persis ke nilai aslinya.
5. **Uji Mekanis Otomatis (`ping_pong=True`):** mendeteksi komponen berotasi berporos pusat (roda/velg/rotor/stir dengan syarat pivot & filter anti-liner/ban-serep), laci geser (`drawer`/`laci`), dan panel berengsel tepi (`pintu`/`kap`/`sandaran` dengan filter anti-karet-seal/handle/kaca), lalu memutar/menggeser bolak-balik dan memulihkan transformasi 100% akurat.
6. **Koreografi 3D Variatif (`Exploded-View` 3-Sumbu, `Mesh Build` Face-by-Face, & `Curve Tube`):** menggabungkan arah slide keluar sesuai zona X/Y/Z (dengan proteksi simetri kiri/kanan), animasi tumbuh `add_tubes_phase` pada kurva ber-bevel, serta `add_mesh_build_phase` face-by-face pada 1–2 komponen hero (`High`/`Ultra`).
7. **Studio 4-Lampu Bertahap + `Focus Detail` + Sudut Kamera Dinamis Per-Bab:** membangun lantai studio, lampu Key, Fill, Rim, dan switch Rendered secara bertahap (`add_studio_stage_phase` pada `High`/`Ultra`), menyisipkan 1–2 langkah zoom inspeksi `add_focus_phase`, dan menyelaraskan `total_steps` secara eksak di `Edit Bab` Studio (`PUT /api/projects/plan`) meski bab diurutkan ulang.

## [0.28.0] — 2027-01-02

### Fixed & Hardened (3 Perbaikan Geometry Nodes Unrealized Instances, Universal Parent-Space `BONE`/`VERTEX`, & Pose Armature GLB)
- **Dukungan Penuh `Geometry Nodes` Unrealized Instances (`Instance on Points` Tanpa `Realize Instances`) (`blender_demo_core.py` `v0.28.0`, `import_blend_to_demo.py`, `export_glb.py`, `render_hq.py`, `render_turntable.py`):**
  - Menambahkan `core.collect_gn_instance_stats()` yang mengekstrak jumlah vert/poly, bounding box dunia (union dengan mesh langsung bila memakai `Join Geometry`), dan material asli `bpy.data.materials` (`m.original`, bebas COW dangling pointer) dari `depsgraph.object_instances` dengan biaya 0 ms pada scene tanpa modifier `NODES`.
  - `compute_bounds()` (termasuk `include_hidden=True`), `audit_scene_geometry()`, `import_blend_to_demo.py`, `render_hq.py`, dan `render_turntable.py` kini otomatis menghitung & membingkai objek Geometry Nodes unrealized instances dengan tepat (tidak lagi terbaca `0×0×0` atau gagal palsu `Mesh kosong` / dibuang saat import).
  - `export_glb.py` kini merealisasikan & menggabungkan seluruh unrealized GN instances (termasuk `Join Geometry` multi-material dengan remapping slot `[None, Mat]` & pembalikan normal skala negatif) secara *in-memory* aman di luar loop iterator depsgraph sehingga seluruh instance terekspor utuh ke `.glb`.
- **Ruang Induk Universal untuk `parent_type == 'BONE'` / `'VERTEX'` (`blender_demo_core.py` `v0.28.0`):** menambahkan `_object_parent_space()` (`o.matrix_world @ o.matrix_basis.inverted()`) di `add_scale_reveal_phase()` dan `add_slide_assembly_phase()`, menghilangkan lompatan `2,50 m` & meleset arah `90°` pada aksesori/helm/senjata yang menempel ke tulang Armature berpose atau vertex mesh (`0,0000 m` drift/error).
- **Preservasi Pose Statis Armature & Modifier Prop Tulang di Ekspor GLB (`export_glb.py`):** menyetel `export_rest_position_armature=False` agar karakter berpose statis tetap mempertahankan posenya di `.glb` (tidak kembali ke T-Pose / Rest Pose), serta turut membake modifier rigid (`Mirror`/`Bevel`/dll.) pada objek prop non-skinning yang di-parent ke tulang Armature.

## [0.27.0] — 2027-01-02

### Fixed & Hardened (7 Perbaikan Ekspor GLB Campuran Rig/GN, Kamera Quaternion, Kurva Parsial/Instanced, Freeze Turntable, Shear SURFACE/FONT & ZIP Path Kurung Siku)
- **Bake In-Memory Modifier Objek Rigid & `Geometry Nodes` Saat Ekspor GLB (`export_glb.py`):** ketika scene memiliki objek ber-Armature atau ber-Shape Key (sehingga `export_apply=False` demi menjaga skinning/morph), seluruh objek `MESH` rigid non-rigged/non-shapekey yang memakai modifier aktif (`Mirror`, `Array`, `Solidify`, `Bevel`, `Boolean`, `Subsurf`, serta `NODES` / Geometry Nodes) kini dievaluasi *in-memory* per objek dengan menjaga slot material `OBJECT`, mencegah geometri rigid/GN hilang atau terpotong separuh di `.glb`.
- **Normalisasi Kamera `QUATERNION` / `AXIS_ANGLE` & Delta Quaternion (`blender_demo_core.py` `v0.27.0`, `render_hq.py`, `import_blend_to_demo.py`):** `sanitize_render_scene()` kini menormalkan `rotation_mode = "XYZ"` (sambil menjaga orientasi dunia) dan turut mendeteksi `delta_rotation_quaternion` (juga pada `support_mod_objs` & `interior_lights`), serta dipanggil sebelum snapshot pose kamera di `render_4angle_contact_sheet()` dan `render_detail_shot()`, mencegah kamera Quaternion merender langit kosong (`0.00%` model).
- **Preservasi Kurva Parsial (`bevel_factor_start..end`) & Dekopling Datablock Kurva Instanced (`blender_demo_core.py` `v0.27.0`, `run_headless_check.py`):** `add_tube_phase()`, `add_tubes_phase()`, dan `add_mesh_build_phase()` kini merekam rentang `bevel_factor_start..end` asli tiap kurva sebelum menciutkannya, memisahkan datablock `Curve` bersama saat `stagger > 0` di `add_tubes_phase()` (menjaga slot material `OBJECT`, anti menyusut mundur), dan `run_headless_check.py` memverifikasi kurva terhadap `_demo_curve_target_end` sehingga model impor berkurva parsial tidak lagi gagal QA palsu.
- **Freeze Shape Keys & Animasi Data pada Render Turntable 360° (`render_turntable.py`):** `_freeze_scene_animations()` kini membekukan seluruh `bpy.data.shape_keys` (mempertahankan nilai morph pada frame awal) serta membersihkan `animation_data` pada `meshes`, `curves`, `materials`, `lights`, `worlds`, dan `node_groups` agar model tidak berubah bentuk atau berkedip sepanjang orbit 360°.
- **Preservasi Matrix Shear pada `SURFACE` (NURBS) & `FONT` (Teks 3D) (`import_blend_to_demo.py`):** `_bake_residual_shear()` kini mendukung `SURFACE` (transformasi titik kontrol langsung `0.0000 m` error) serta `FONT` ter-shear (di-bake presisi menjadi `MESH` bertanda `_demo_baked_font` agar tidak dipecah auto-split dan tetap menjaga material `DATA`/`OBJECT`, sementara `FONT` non-shear tetap utuh sebagai `FONT`).
- **Kompresi & Ekstraksi ZIP `.NET ZipFile` Anti-Kurung-Siku `[...]` (`sidecars/blender_studio/main.mjs`):** mengganti `Compress-Archive` / `Expand-Archive` PowerShell 5.1 yang gagal pada path mengandung tanda kurung siku `[2026]` dengan `[System.IO.Compression.ZipFile]::CreateFromDirectory` / `ExtractToDirectory` yang 100% aman dari wildcard dan lebih cepat.
- **Pembersihan Artefak Silang-Jenis Saat Overwrite & NFKD Slug `create-sample` (`sidecars/blender_studio/main.mjs`):** `cleanupStaleProjectArtifacts()` kini menerima mode `'sample'` (menghapus `import_plan.json` & `source_model.blend` usang saat Demo Contoh menimpa bekas proyek Import) dan `'import'` (menghapus `model_geometry.py` usang saat Import menimpa bekas proyek manual), serta menyamakan slug `handleCreateSampleDemo()` memakai `sanitizeSlug()` NFKD.

## [0.26.0] — 2027-01-02

### Fixed & Hardened (6 Perbaikan Sheared Instances/Curves, Auto-Split Safety, Multi-Scene Tools & Root-Drive Path)
- **Preservasi Shear pada `Collection Instance` & Nested Instance (`import_blend_to_demo.py`):** `_realize_collection_instances()` kini memakai `use_base_parent=True` (hingga 4 pass untuk instance bersarang) serta menonaktifkan `instance_type = "NONE"` tanpa menghapus parent Empty terlebih dahulu, sehingga `Collection Instance` berskala non-seragam tetap menjaga matriks shear penuh saat di-bake di `_preserve_armatures_and_bake_parents()`.
- **Preservasi Material Ber-Link `OBJECT` Saat Auto-Split (`import_blend_to_demo.py`):** `_try_auto_split_single_meshes()` kini merekam dan memulihkan slot material `link == "OBJECT"` baik setelah `o.data.copy()` maupun pada seluruh objek pecahan baru hasil `bpy.ops.mesh.separate()`, mencegah bagian pecahan kehilangan material aslinya menjadi `Mat_Import_Default`.
- **Proteksi Sambungan Modifier Saat Auto-Split `MATERIAL` (`import_blend_to_demo.py`):** mencegah pemecahan `sep_type = "MATERIAL"` pada mesh 1-island terhubung yang memakai modifier sensitif sambungan (`SUBSURF`, `MULTIRES`, `SOLIDIFY`, `BEVEL`, `WELD`, `SKIN`, `REMESH`, `DECIMATE`) agar permukaan tidak sobek/membengkak di batas material (tetap memakai `DemoBuild` mulus).
- **Preservasi Matrix Shear pada Objek `CURVE` 3D (`import_blend_to_demo.py`):** `_bake_residual_shear()` kini turut mendukung `obj.type == "CURVE"` (kurva 3D & kurva 2D planar XY) memakai `obj.data.transform()` dengan proteksi copy datablock & slot material `OBJECT`.
- **Auto-Switch Multi-Scene Terpadu & Filter Lampu 0-Watt (`blender_demo_core.py` `v0.26.0`, `export_glb.py`, `render_hq.py`, `render_sheet.py`, `render_turntable.py`, `import_blend_to_demo.py`):** menambahkan `core.ensure_populated_scene()` agar seluruh skrip ekspor/render langsung otomatis beralih dari scene kosong ke scene berisi model 3D, serta mensyaratkan `energy > 0.01` saat mendeteksi `has_active_light`.
- **Fix Path Root Drive Windows (`D:\`, `E:\`) di Studio (`main.mjs`):** menambahkan helper `isPathInsidePrefix()` (menghindari double backslash `D:\\`) di `resolveSafeProjectDir()`, `resolveSafePreviewFile()`, `handleCreateSampleDemo()`, dan `handleImportBlend()` sehingga proyek yang disimpan langsung di root drive Windows tidak lagi ditolak `HTTP 400`.

## [0.25.2] — 2027-01-02

### Fixed & Hardened (Preservasi Matrix Shear pada Parent Berskala Non-Seragam & Delta Transform)
- **Preservasi Matrix Shear Saat Unparenting & Bake Delta (`import_blend_to_demo.py`):** menambahkan `_bake_residual_shear()` di `_preserve_armatures_and_bake_parents()` dan jalur `support_mod_objs`. Saat mesh berotasi (termasuk Boolean cutter) dilepas dari induk berskala non-seragam (mis. `scale=(2,1,1)` + `rot_z=45°`), komponen shear residual 3×3 (`T3⁻¹ @ M3`) yang terbuang oleh dekomposisi TRS murni kini di-bake presisi ke geometri lokal (dengan menyalin datablock bila multi-user sambil menjaga slot material `OBJECT`, mendukung `shape_keys=True`, dan tetap menjaga instancing 100% utuh pada objek non-shear).

## [0.25.1] — 2027-01-02

### Fixed & Hardened (2 Perbaikan Normalisasi Skala Kamera & Validasi Payload Array JSON)
- **Normalisasi `camera.scale = (1, 1, 1)` di `sanitize_render_scene()` (`blender_demo_core.py` `v0.25.1`):** mencegah kamera berskala `0` (singular) atau negatif `(-1, 1, 1)` pada `.blend` pihak ketiga menghasilkan gambar abu-abu kosong atau terbalik (mirror) di Cycles HQ, Contact Sheet, & Turntable MP4.
- **Tolak Payload JSON Array `[...]` dengan `HTTP 400` (`main.mjs`):** menambahkan guard `Array.isArray()` pada `PUT /api/settings`, `PUT /api/calibration`, dan `POST /api/config/import` agar payload array ditolak konsisten bersama `null` dan primitif.

## [0.25.0] — 2027-01-02

### Fixed & Hardened (4 Perbaikan Installer Sandbox, World Gelap Total, Diakritik Auto-Slug & Label Versi Dinamis)
- **Guard `GetFolderPath("Startup"/"Desktop")` Kosong (`install.ps1`, `setup-desktop-autostart.ps1`):** mencegah crash `ParameterArgumentValidationErrorEmptyStringNotAllowed` pada `Join-Path` di Windows Sandbox, profil OneDrive yang belum tersinkron, atau akun non-interaktif dengan fallback aman ke `$env:APPDATA\...\Startup` dan `$env:USERPROFILE\Desktop`.
- **Pemulihan Otomatis World Gelap Total (`blender_demo_core.py` `v0.25.0`):** `sanitize_render_scene()` kini mendeteksi node `Background` tanpa link yang memiliki `Strength <= 0.02` atau `Color` hitam pekat (`<= 0.01`) lalu memulihkannya ke studio netral `(0.19, 0.21, 0.24)`, `Strength=0.85` (tetap menghormati HDRI/Sky/Nishita maupun warna studio gelap sengaja seperti adegan emisi RGB).
- **Normalisasi Diakritik pada Auto-Slug (`main.mjs`):** `sanitizeSlug()` kini menerapkan `.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')` sehingga nama file beraksen Latin (`Café – Kursi — 模型.glb`) berubah rapi menjadi `cafe-kursi` alih-alih `caf-kursi`.
- **Bind Dinamis Label Versi Core di Panel Pengaturan (`ui.html`):** mengganti teks statis usang `v0.22.0` di kartu *Pemutaran & Lingkungan* menjadi `#pluginVersionCoreDesc` yang diperbarui otomatis bersama `#pluginVersion` & `#pluginVersionSub`.

## [0.24.0] — 2027-01-02

### Fixed & Hardened (5 Perbaikan Multi-Metaball Bake, Anti-Magenta Missing HDRI, ViewLayer Override Reset & Model-Only Missing-Tex)
- **Bake Keluarga Multi-Metaball Menjadi Mesh Utuh Saat Import (`import_blend_to_demo.py`):** menambahkan `_bake_metaballs_to_meshes()` yang mengevaluasi seluruh mother `META` selagi anggota keluarga (`Mball.001`, dst.) masih aktif lalu mengonversinya menjadi `MESH` nyata (lengkap dengan transformasi dunia, koleksi, & slot material `DATA`/`OBJECT`), mencegah sculpt multi-metaball terpotong setengah saat filter `empty_geom`.
- **Proteksi Latar Ungu/Magenta pada World HDRI Hilang (`blender_demo_core.py` `v0.24.0`):** `sanitize_render_scene()` kini memeriksa seluruh node `TEX_ENVIRONMENT` / `TEX_IMAGE` di `world.node_tree` (termasuk di dalam Shader Group) dan otomatis mengganti `World Output -> Surface` ke `Background` studio netral `(0.19, 0.21, 0.24)` bila file HDRI eksternal hilang.
- **Audit `missing_textures` Khusus Material Objek Model (`import_blend_to_demo.py`):** menambahkan `_collect_model_missing_textures()` agar peringatan `N tex hilang` di `import_plan.json` dan kartu Galeri hanya menghitung tekstur hilang pada material milik objek model yang dipertahankan (tidak lagi memicu peringatan palsu dari HDRI World lama atau objek buangan).
- **Reset `view_layer.material_override` / `world_override` & Enforcing `use_overwrite=True` (`blender_demo_core.py` `v0.24.0`):** `sanitize_render_scene()` kini membersihkan `material_override`/`world_override` pada semua `view_layers` serta menyetel `use_overwrite=True` & `use_placeholder=False`, mencegah render clay-override menimpa seluruh material asli maupun render animasi gagal menimpa file lama.
- **Perbaikan Otomatis `World Output -> Surface` Unlinked (`blender_demo_core.py` `v0.24.0`):** jika `.blend` pihak ketiga memiliki `World` dengan soket `Surface` terputus, `sanitize_render_scene()` otomatis menautkannya ke `ShaderNodeBackground` studio netral agar tidak merender latar hitam pekat.

## [0.23.0] — 2027-01-02

### Fixed & Hardened (8 Perbaikan SRT Overlap, Studio Floor Z, Lampu Interior, Cutaway Toggle, Multi-Scene, Metaball & Studio Regex)
- **Timestamp Subtitle `.SRT` Bebas Overlap pada Kecepatan Tinggi (`blender_demo_core.py` `v0.23.0`):** `export_subtitles()` kini menghitung batas milidetik eksak dan menjepit `end` tiap blok agar selalu `< next_start` (`-20 ms`), menghilangkan 100% tumpang-tindih subtitle saat berjalan di kecepatan `2.5×–3.0×`.
- **Elevasi `Lantai_Studio` Adaptif untuk Model Non-Grounded (`blender_demo_core.py`, `import_blend_to_demo.py`, `render_hq.py`, `render_sheet.py`, `render_turntable.py`):** `setup_studio_stage()` dan ketiga skrip renderer kini menempatkan lantai pada `0.0` (bila model grounded `|min_z| <= 2 cm`) atau tepat di `min_z` model (`min_z - 0.025` pada mode interior), mencegah lantai studio membelah model `auto_ground=False` di bawah `z=0` maupun melayang jauh di bawah ruangan bertingkat.
- **Bake Transformasi Dunia Lampu Interior Ber-Parent (`import_blend_to_demo.py`):** lampu ruangan (`interior_lights`) yang sebelumnya berinduk ke `Empty`/rig kini di-bake `matrix_world` dan dibebaskan dari parent/constraint/action/delta sebelum objek helper dibersihkan, sehingga lampu tidak lagi jatuh ke koordinat lokal.
- **Sinkronisasi Penuh Toggle `Mode Interior / Cutaway` dari `Edit Bab` (`import_blend_to_demo.py`, `render_sheet.py`, `render_hq.py`, `render_turntable.py`):** `model_demo.py` hanya menandai `_demo_cutaway` bila `interior_mode` aktif, dan seluruh skrip renderer membaca status `interior_mode` & `cutaway_objects` dari `import_plan.json` sehingga menonaktifkan mode interior langsung memulihkan plafon/atap pada Thumbnail, Cycles HQ, dan Turntable MP4.
- **Lampu Fallback `render_turntable.py` Mengikuti `front_axis` (`render_turntable.py`):** mengekstrak `_infer_front_axis()` terpadu agar lampu fallback studio (`Lampu_Key`/`Fill`/`Rim`) pada `.blend` tanpa lampu menghadap sisi depan sebenarnya (`+Y`/`+X`/`-X`/`-Y`), selaras dengan sudut awal kamera turntable.
- **Fallback Otomatis `.blend` Multi-Scene (`import_blend_to_demo.py`):** menambahkan `core.exit_edit_mode()` di awal impor & semua skrip renderer serta deteksi otomatis scene lain yang berisi objek 3D terbanyak bila scene aktif awal kosong.
- **Dukungan Penuh Objek `METABALL` (`META`) Lintas Pipeline (`import_blend_to_demo.py`, `blender_demo_core.py`, `export_glb.py`, `run_headless_check.py`, `render_*.py`):** objek `META` kini terimpor, terukur bounding-box, teraudit, terender, dan terekspor ke GLB bersama `MESH`/`CURVE`/`SURFACE`/`FONT`.
- **Perbaikan Regex Judul `main.mjs` & Sinkronisasi Label Versi (`main.mjs`, `ui.html`, `blender_demo_materials.py`, `SECURITY.md`):** menambahkan batas kata `\b` pada `extractPyStringLiteral()` agar variabel `subtitle = "..."` tidak lagi salah terbaca sebagai judul demo, mengikat subtitle versi engine `#pluginVersionSub` secara dinamis di `ui.html`, serta menyelaraskan docstring `blender_demo_materials.py` (`0.5.1`) & `SECURITY.md` (`v0.23.0`).

## [0.22.0] — 2026-12-31

### Fixed & Polished (4 Penyempurnaan Audit X-Brace, World=None Fallback & Notifikasi Studio)
- **Sidik Kovariansi Geometri Anti-False-Positive X-Brace (`blender_demo_core.py` `v0.22.0`):** `audit_scene_geometry()` kini menyertakan `(nv, np_, momen silang Ixy/Ixz/Iyz)` dalam signature pemeriksaan duplikat sehingga batang diagonal bersilangan (`+45°` vs `-45°` dengan bounding box identik) tidak lagi salah divonis duplikat, sementara objek duplikat tumpang-tindih persis tetap 100% tertangkap.
- **Fallback World Studio Netral Saat `scene.world = None` (`blender_demo_core.py` `v0.22.0`):** `sanitize_render_scene()` kini otomatis membuat `World` studio netral (`color=(0.19, 0.21, 0.24)`, `strength=0.85`) bila `.blend` pihak ketiga tidak memiliki World sama sekali — mencegah latar hitam pekat & sisi bawah gelap pada Turntable MP4, Cycles HQ, & Contact Sheet.
- **Peringatan Tekstur Hilang di Studio UI & Galeri (`import_blend_to_demo.py`, `main.mjs`, `ui.html`):** menyertakan `missing_tex=<N>` pada ringkasan `[IMPORT_BLEND] OK`, mengekspor `missing_textures_count` & daftar file hilang pada respons impor / `scanProjects()`, serta menampilkan peringatan kuning jelas pada banner hasil impor dan pill `N tex hilang` di kartu Galeri.
- **Informasi `skipped_busy` Saat `Update Engine Semua Demo` (`ui.html`):** toast kini melaporkan jumlah proyek yang dilewati sementara bila ada proyek yang sedang diproses saat sinkronisasi massal dijalankan.

## [0.21.0] — 2026-12-31

### Fixed & Hardened (5 Perbaikan Parent-Inverse Math, UTF-8 BOM Windows, GLB Morph Targets & Unified Locks)
- **Matematika Eksak `matrix_parent_inverse` pada Objek Anak (`blender_demo_core.py` `v0.21.0`):** `add_scale_reveal_phase(scale_from_center=True)` dan `add_slide_assembly_phase()` kini menginvers `o.parent.matrix_world @ o.matrix_parent_inverse` secara penuh — menghilangkan lompatan/drift (`1,67 m` → `0,0000 m`) dan arah geser meleset (`2,24 m` → `0,0000 m`) pada objek anak yang di-parent melalui `Ctrl+P → Keep Transform`.
- **Toleransi UTF-8 BOM Windows di Studio & Seluruh Skrip Python (`main.mjs`, `ui.html`, `blender_demo_core.py`, `import_blend_to_demo.py`, `render_hq.py`, `render_sheet.py`, `render_turntable.py`, `run_headless_check.py`):** membuang prefix `\uFEFF` di `readJsonSafe()` / `readRequestJson()` / impor JSON browser, serta memakai `encoding="utf-8-sig"` di semua pembaca JSON Python — mencegah reset pengaturan atau gagal baca `ui_calibration.json` / `import_plan.json` bila diedit lewat Notepad atau PowerShell `Set-Content -Encoding UTF8`.
- **Preservasi Morph Targets / Shape Keys Saat Ekspor GLB (`export_glb.py`):** mendeteksi `has_shape_keys` pada objek terpilih dan menyetel `export_apply=(not has_armature and not has_shape_keys)` + `export_morph=True` agar Shape Keys tetap terekspor utuh (`morph_targets > 0`) meski mesh juga memiliki modifier seperti `Subsurf`/`Bevel`.
- **Kunci Konkurensi `isProjectBusy(slug)` Seragam di Semua Endpoint Aksi Berat (`main.mjs`):** menegakkan `isProjectBusy(slug)` (`HTTP 409`) secara menyeluruh pada `handleCheckProject`, `handleExportGlb`, `handleExportSrt`, `handleRenderHq`, `handleRenderTurntable`, dan `handleRenderSheet` agar tidak ada dua pekerjaan Blender bertabrakan pada folder proyek yang sama.
- **Hardening Skrip Windows (`install.ps1`, `Jalankan Demo.bat`):** mengganti sisa wildcard `Copy-Item -Path ...*` & piped `Remove-Item` di `install.ps1` menjadi `-LiteralPath` penuh (aman untuk path mengandung `[kurung siku]`), serta menambah auto-resolve `BLENDER_EXE_OVERRIDE\blender.exe` + guard folder `\NUL` pada `Jalankan Demo.bat`.

## [0.20.0] — 2026-12-31

### Fixed & Hardened (7 Perbaikan Blender 5.x Video-Mode, Curve/Font, Smart Filter & Studio Path Validation)
- **Fix Crash Blender 5.x `TypeError: enum "PNG" not found in ('FFMPEG')` (`blender_demo_core.py` `v0.20.0`, `render_hq.py`):** menambahkan reset `ims.media_type = "IMAGE"` di `core.sanitize_render_scene()`, `render_4angle_contact_sheet()`, `render_detail_shot()`, & `render_hq.py` sehingga `.blend` yang sebelumnya disetel ke output video (`FFMPEG` / `media_type='VIDEO'`) tidak lagi crash saat dirender ke PNG atau diimpor.
- **Preservasi `CURVE bevel_object` / `taper_object` & `FONT follow_curve` + Auto-Pack Font `.ttf`/`.otf` (`import_blend_to_demo.py`):** `_collect_modifier_support_objects()` kini turut mempertahankan objek profil kurva (`bevel_object`, `taper_object`, `follow_curve`) sehingga pipa/profil kustom tidak lagi kolaps jadi 0 poligon, dan `_pack_and_localize_assets()` otomatis mem-pack `bpy.data.fonts` eksternal agar teks 3D tetap 100% portabel di PC lain.
- **Filter Koleksi & Prefix Cerdas Anti-Salah-Hapus (`import_blend_to_demo.py`):** menghapus prefix `"COL_"` yang sempat ikut menghapus pilar arsitektur (`Col_Left`/`Col_Right`; collider wire tetap tersaring oleh `WIRE`/`BOUNDS` & `UCX_`/`UBX_`/`COLLIDER_`/`COLLISION_`), memperketat koleksi `camera`/`stage` ke kecocokan tepat agar koleksi produk seperti `Camera_Body` / `Main_Stage` tetap terimpor, serta menambah fallback otomatis bila filter nama koleksi menyapu 100% objek tampak.
- **Validasi Ketat `detectBlender()` + Auto-Resolve Folder (`main.mjs`):** jika user menempelkan folder instalasi Blender (`...\Blender 5.3`), otomatis diselesaikan ke `...\blender.exe`; wajib memeriksa `isRegularFile()` dan hasil `probeBlenderVersion()` yang benar-benar mencetak `Blender X.Y` (menolak folder maupun file teks/non-Blender dengan `custom_missing: true` & fallback aman); `handleLaunchProject()` memakai hasil tervalidasi tersebut.
- **Validasi `isFile()` pada `POST /api/projects/import-blend` (`main.mjs`):** langsung menolak path direktori (mis. folder bernama `fake_dir.blend`) dengan **`HTTP 400`** sebelum menjalankan Blender.
- **Badge Peringatan Dimensi `DIM WARN` (`ui.html`):** kartu Galeri kini menampilkan pill peringatan kuning `DIM WARN` saat `validation_report.json` mencatat `all_dimensions_pass: false`.
- **`HTTP 409 Conflict` pada `POST /api/projects/sync-runtime` Proyek Tunggal Sibuk (`main.mjs`):** menolak sinkronisasi proyek tunggal yang sedang aktif diproses (`409`) serta melaporkan `skipped_busy` pada mode batch `all: true`.

## [0.19.0] — 2026-12-31

### Fixed & Hardened (8 Perbaikan Mendalam dari Torture-Test Kamera/World, Collection-Boolean, Turntable & Studio)
- **Preservasi Koleksi Modifier `BOOLEAN (COLLECTION)` & Geometry Nodes `Collection Info` (`import_blend_to_demo.py`):** `_load_source_objects()` pada `model_demo.py` hasil impor kini menautkan objek `support_modifiers` ke koleksi `Studio` *tanpa* melepaskannya (`unlink`) dari koleksi referensi modifier aslinya (seperti `Cutters`), sehingga lubang Boolean berbasis koleksi & node `Collection Info` tetap utuh 100% di demo maupun `*_hasil.blend`; juga membebaskan lock/constraint/delta pada support modifier sebelum auto-ground.
- **Sanitasi Penuh Kamera, Color Management & World Volume (`blender_demo_core.py` `v0.19.0`, `render_hq.py`, `render_sheet.py`, `render_turntable.py`):** `core.sanitize_render_scene()` kini turut menormalkan `color_mode='BW'` → `'RGB'`, `view_settings` (`exposure=0`, `gamma=1`, `look='None'`, `view_transform` aman), memutus link `World Output -> Volume` (kabut gelap), serta melepas parent rig, constraint (`TRACK_TO`), action, delta, `ORTHO`, dan lens shift (`shift_x/y`) pada kamera; `render_hq.py` otomatis mengarahkan ulang kamera yang melenceng atau terlalu jauh.
- **Framing Turntable 360° Eksak (`2 cm` – `180 m`) & Pembekuan Animasi Objek (`render_turntable.py`):** menghitung jarak orbit terburuk lintas 8 sudut 360° memakai `core.recommended_camera_distance()` (`radius >= 0.002 m`, `dist >= 0.03 m`, `Lantai_Studio` & `clip_end` dinamis) sehingga cincin mikro `2 cm` dan gedung `180 m` (16:9 maupun 9:16 Shorts) sama-sama pas di bingkai, serta membekukan pose/transform objek non-turntable pada frame awal agar objek ber-keyframe tidak terbang keluar layar saat orbit.
- **Dialog `Pilih File…` Windows UTF-8 Penuh (`main.mjs`):** menambahkan `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` di `handlePickBlendFile()` agar path file mengandung aksen, em-dash, maupun CJK (`Café – Kursi — 模型.blend`) terbaca utuh tanpa rusak.
- **Bake Delta Transform Saat Import 3D (`import_blend_to_demo.py`):** melipat `delta_location`, `delta_rotation_*`, dan `delta_scale` non-identitas ke `matrix_world` standar lalu mereset `delta_*`, menghilangkan pergeseran/lompatan objek saat `add_scale_reveal_phase(scale_from_center=True)`.
- **Dukungan Preview Render Cycles HQ 4K (`35 MB`) + Pembersihan Artefak Basi Saat Overwrite (`main.mjs`):** menaikkan batas ukuran file `resolveSafePreviewFile()` dari `10 MB` ke `35 MB` + streaming `createReadStream` di `GET /api/preview` agar PNG 4K tampil mulus di Lightbox, serta menambahkan `cleanupStaleProjectArtifacts()` agar re-import `overwrite: true` (dan `+ Demo Contoh`) membersihkan `hero_cycles_hq.png`, `.glb`, `.mp4`, `.zip`, & `*_hasil.blend` milik model lama.
- **Guard Target `None` & Sanitasi SRT / YouTube Chapters (`blender_demo_core.py` `v0.19.0`):** mencegah `AttributeError` saat `obj_fn()` mengembalikan `None` di `add_modifier_ramp_phase`, `add_tube_phase`, & `add_edit_mode_phase`, serta membersihkan karakter `\r`/`\n` dan `-->` pada `export_subtitles()` agar format `.srt` & YouTube Chapters selalu valid.
- **Hardening Konkurensi, Kalibrasi Atomic, & Port Self-Update (`main.mjs`):** menegakkan `isProjectBusy(slug)` (`HTTP 409`) pada `PUT /api/projects/plan` & `POST /api/projects/export-zip`, menambahkan `saveCalibrationAtomic()` untuk `agy-blender-demo.ui_calibration.json`, serta meneruskan `--port` kustom saat self-update me-restart server standalone.

## [0.18.0] — 2026-12-30

### Fixed & Upgraded (5 Perbaikan Framing Ekstrem, Ketahanan Import & Polish UI)
- **Framing Kamera Proyeksi AABB Eksak untuk Model Vertikal Tinggi & Mikro 2 cm (`blender_demo_core.py` `v0.18.0`, `render_hq.py`, `import_blend_to_demo.py`):** menambahkan `core.recommended_camera_distance()` yang memproyeksikan AABB penuh terhadap FOV horizontal & vertikal (`sensor_fit="AUTO"`), dipakai seragam di `render_4angle_contact_sheet()`, `render_detail_shot()`, `setup_studio_stage()`, & `render_hq.py` — menara `180 m`, karakter/mecha berdiri tinggi, maupun cincin mikro `2 cm` (`radius >= 0.002 m`, `dist >= 0.03 m`) kini pas sempurna di bingkai tanpa terpotong.
- **Auto-Cleanup Folder Saat Import / Sample Gagal (`import_blend_to_demo.py`, `main.mjs`):** menunda pembuatan folder output di importer sampai validasi objek lulus, dan menghapus otomatis folder baru setengah jadi bila `import-blend` atau `create-sample` gagal agar tidak meninggalkan folder kosong yang memblokir percobaan ulang (`409`).
- **Auto-Slug Aman untuk Nama File Non-Latin & Reserved Windows (`main.mjs`):** menambahkan `sanitizeSlug(raw, isAutoDerived)` — menolak `400` bila user secara eksplisit mengetik slug ilegal/reserved (`con`/`nul`), namun fallback aman ke `model-import` / `<stem>-model` saat diturunkan otomatis dari nama file (seperti `模型.blend` atau `con.blend`, termasuk saran `Pilih File…`).
- **Dialog `Pilih File…` Selalu Tampil di Depan Browser (`main.mjs`):** memakai dummy owner `Form` berproperti `TopMost = $true` & `ShowInTaskbar = $false` (dengan `finally { $top.Dispose() }`) agar `OpenFileDialog` tidak lagi tersembunyi di belakang jendela browser Windows 10/11.
- **Eliminasi Stale State & Async Race di Studio UI (`ui.html`, `main.mjs`):** endpoint `export-glb`, `export-srt`, `render-hq`, & `render-turntable` kini mengembalikan daftar `projects` segar; `ui.html` mengganti closure `bySlug` usang dengan `findProject(slug)` segar serta menambah guard `activeFile === rel` pada `openLightbox()` saat berpindah tab render dengan cepat.

## [0.17.0] — 2026-12-30

### Fixed & Hardened (7 Perbaikan Kritis & Keamanan dari Torture-Test Blender 5.3 & Symlink Audit)
- **Fix Crash Geometry Nodes di Blender 5.3 (`import_blend_to_demo.py`):** mengganti panggilan `mod.keys()` yang memicu `TypeError: bpy_struct.keys(): this type doesn't support IDProperties` di Blender 5.x dengan introspeksi resmi `node_group.interface.items_tree` + pemindaian node `OBJECT_INFO`/`COLLECTION_INFO` (dengan fallback `try/except` untuk Blender 4.x).
- **Anti-Perangkap Render Scene `core.sanitize_render_scene()` (`blender_demo_core.py` `v0.17.0`, `render_hq.py`, `render_sheet.py`, `render_turntable.py`):** otomatis menormalkan `use_border=False`, `use_crop_to_border=False`, `pixel_aspect=1.0`, `use_sequencer=False` (VSE), `use_compositing=False`, `use_multiview=False`, `film_transparent=False`, `use_simplify=False`, & `dof.use_dof=False` — mencegah crash `TypeError: expected sequence size` di Contact Sheet serta hasil buram/terpotong pada HQ & Turntable.
- **Proteksi Symlink / Windows Junction Escape (`main.mjs`):** menambahkan validasi `realpathSync()` (`isPathInsideReal`) di seluruh endpoint file (`preview`, `project-preview`, `video`, `project-video`, `chapters`, `plan-get`, `plan`, `resolveSafeProjectDir`) serta melewati symlink pada `copyDirClean()` (`Export ZIP`).
- **Blender Headless `--python-exit-code 1` + Validasi `output_dir` File + Unified Lock (`main.mjs`):** menambahkan `--python-exit-code 1` pada seluruh 8 panggilan headless `blender.exe` (mencegah exit code palsu `0` saat exception Python), menolak `output_dir` yang menunjuk file (`HTTP 400`), & menyatukan `isProjectBusy(slug)` untuk mencegah konflik `delete`/`import`/`create-sample`/`sync-runtime` (`HTTP 409`).
- **Preservasi Kunci Kalibrasi Kustom pada `PUT /api/calibration` (`main.mjs`):** `sanitizeCalibration()` kini me-merge di atas `loadGlobalCalibration()` sehingga kunci kustom seperti `props_tab_x` dan `OBJECT` tidak terhapus saat menyimpan 7 kolom kalibrasi di UI Studio.
- **Multi-Scene & Orphan Data Purge (`import_blend_to_demo.py`):** menghapus scene cadangan tak terpakai dan menjalankan `bpy.data.orphans_purge(do_recursive=True)` sebelum menyimpan `source_model.blend` agar paket demo portabel jauh lebih ramping.
- **Polish Skrip Windows (`install.ps1`, `Upload ke GitHub.bat`):** penggunaan `-LiteralPath` (aman bagi path mengandung `[kurung siku]`), ikut menyalin `SECURITY.md`, upgrade otomatis `.vbs` lama ke UTF-16 LE Unicode, & proteksi kutip `"%REPO_DIR%"` saat `echo`.

## [0.16.0] — 2026-12-30

### Fixed & Hardened (10 Perbaikan Mendalam dari Pengujian Stress-Test, Fuzzing & Visual Langsung)
- **Preservasi Target Modifier Aktif saat Import 3D (`import_blend_to_demo.py`):** introspeksi RNA dinamis `_collect_modifier_support_objects()` kini mempertahankan seluruh objek target modifier aktif (`BOOLEAN` cutter, `MIRROR` Empty, `ARRAY` offset Empty, `CURVE` guide, `LATTICE`, `SHRINKWRAP`, `Geometry Nodes`, dll.), menggesernya bersama `auto_ground`/`auto_center`, dan ikut memuatnya tersembunyi di `source_model.blend` + `model_demo.py` sehingga bentuk geometri hasil impor 100% utuh.
- **Filter Koleksi ViewLayer Non-Aktif & Kurva 0-Poligon (`import_blend_to_demo.py`, `blender_demo_core.py`):** menelusuri pohon `view_layer.layer_collection` secara rekursif agar koleksi yang di-`exclude` / `hide_viewport` di Outliner tidak lagi bocor dan mengacaukan grounding; menyaring kurva guide 0-poligon via `ev.to_mesh()` pada `CURVE`/`SURFACE`/`FONT`; mengamankan `add_mesh_build_phase` untuk objek non-MESH; & menduplikasi mesh multi-user (`o.data.users > 1`) sebelum auto-split.
- **Anti-Korup Karakter `$` di `Edit Bab` & Validasi Bab Kosong (`main.mjs`):** menggunakan fungsi replacer literal `() => ...` saat menyinkronkan `demo_title`/`total_steps` ke `model_demo.py` agar judul dengan `$&`/`$'`/`$100` tidak lagi merusak sintaks Python, serta menolak `chapters: []` dengan `HTTP 400`.
- **Launcher `Jalankan Demo.bat` Kebal Karakter `&`, `( )`, dan `!`:** mengutip variabel path saat `echo` dan mengganti `call set` pada `:collect_args` dengan label jump bebas blok `(...)` sehingga folder seperti `demo & (parens) ! test` berjalan 100% mulus.
- **Hardening Keamanan & HTTP Studio (`main.mjs`):** memblokir nama perangkat khusus Windows (`CON`/`PRN`/`AUX`/`NUL`/`COM1`–`9`/`LPT1`–`9`) dengan `HTTP 400` di `create-sample`/`import-blend`/`resolveSafeProjectDir`, menambah guard CSRF `Sec-Fetch-Site: cross-site` → `403`, dan mendukung `HEAD /api/video`.
- **Proteksi `.blend` Editan User & Bebas `.blend1` (`run_headless_check.py`, `blender_demo_core.py`, `main.mjs`):** menambahkan flag `--no-save` (dipakai oleh `Export SRT` & otomatis aktif pada `Cek Headless` bila `*_hasil.blend` sudah ada) dan `--save-blend` (dipakai saat import/sample baru), serta `save_version = 0` agar headless QA tidak menimpa editan pengguna maupun menyisakan file `.blend1`.
- **Auto-Lighting, Cyclorama Terpusat & Framing `9:16` Portrait (`render_turntable.py`, `render_sheet.py`, `render_hq.py`):** menambahkan auto-studio light fallback saat `.blend` mentah belum memiliki lampu (mencegah video/contact sheet hitam pekat), perluasan & pemusatan `Lantai_Studio` + `clip_end` konsisten di semua renderer, serta kompensasi jarak FOV horizontal `9:16` portrait di `render_hq.py` + opsi `9:16 Portrait (1080×1920)` di dropdown HQ Studio.
- **Ekspor GLB untuk `Armature` di Luar `Model_Utama` (`export_glb.py`):** memilih langsung seluruh rig yang dirujuk melalui `bpy.data.objects.get(arm_name)` agar karakter rigged yang armaturnya berada di scene root atau koleksi `Rig` tetap terekspor utuh (`skins > 0`).
- **4 Perbaikan Core Engine & Material (`blender_demo_core.py` `v0.16.0`, `blender_demo_materials.py` `v0.5.1`):** memisahkan `show_hud=False` agar tidak ikut mematikan `show_screencast`/ring/ripple/toast; mengganti `matrix_world.inverted()` → `inverted_safe()` (bebas crash `ValueError` pada parent berskala 0); menambah lookup node berbasis `node.type` (`find_node_by_type`) untuk `.blend` non-Inggris; mempertahankan urutan Euler non-`XYZ` + `AXIS_ANGLE` di `add_object_transform_phase`; & memperluas `Lantai_Studio` lama di `setup_studio_stage`.
- **UX Studio UI (`ui.html`) & Username Non-ASCII (`setup-desktop-autostart.ps1`):** `Pilih File…` ke-2 memperbarui Judul/Slug otomatis; drag-and-drop `Edit Bab` memakai handle khusus `⋮⋮` agar seleksi teks di input tidak terganggu; tombol `Update Sekarang` pulih rapi saat `updated: false`; hapus/overwrite membersihkan seluruh banner status lama (`clearSlugCaches`); & skrip `.vbs` ditulis dalam UTF-16 LE (`Encoding::Unicode`) agar aman bagi username Windows berhuruf non-ASCII.

## [0.15.0] — 2026-12-30

### Fixed & Hardened (10 Perbaikan dari Pengujian Langsung 6 Format 3D, Launcher & Studio Live)
- **Dukungan Penuh `FONT` (Teks 3D) & `SURFACE` (NURBS) pada Audit & Headless QA (`blender_demo_core.py`, `run_headless_check.py`):** `audit_scene_geometry()` dan validasi `hidden_real` kini memeriksa `("MESH", "CURVE", "SURFACE", "FONT")` sehingga model logo teks 3D & permukaan NURBS lulus `Cek Headless` penuh tanpa error palsu `"Tidak ada objek tampak untuk diaudit."`.
- **Launcher `Jalankan Demo` Kebal Karakter `&` dan `( )` (`main.mjs`):** `handleLaunchProject()` kini menjalankan `cmd.exe /d /c "Jalankan Demo.bat"` dari `cwd` proyek agar folder output yang mengandung `&`, `(`, `)`, atau spasi (seperti `OneDrive - PT A & B`) tidak lagi gagal dieksekusi oleh `cmd.exe`.
- **Bake Transform Parent-Child Antar-MESH saat Import 3D (`import_blend_to_demo.py`):** `_preserve_armatures_and_bake_parents()` kini membake `matrix_world` seluruh parent-child non-Armature (tetap mempertahankan penuh `ARMATURE` untuk karakter rigged), mencegah child mesh mendadak menyusut/terbang saat induknya muncul di Bab terpisah atau diurutkan ulang via `Edit Bab`.
- **Validasi Anti-Duplikat Objek di `PUT /api/projects/plan` (`main.mjs`):** menolak payload `Edit Bab` yang menduplikasi nama objek yang sama pada lebih dari satu bab/langkah dengan `HTTP 400`.
- **Badge `DIM X/X PASS` & Judul Berkutip di Galeri (`main.mjs`, `ui.html`):** `scanProjects()` kini membaca skema resmi `core.validate_dimensions()` (`all_dimensions_pass` + `dimensions` dict → menampilkan badge `DIM 8/8 PASS`), memprioritaskan `title`/`total_steps` langsung dari `import_plan.json`, dan menggunakan `extractPyStringLiteral()` agar judul mengandung kutip (`"Rainbow 'Titan' Pro"`) tidak terpotong.
- **Cyclorama Studio Seamless di Semua Render (`blender_demo_core.py`):** memperluas `Lantai_Studio` pada `setup_studio_stage()` ke `max(24 m, r × 42)` & `clip_end = max(1000 m, r × 140)` sehingga Contact Sheet 4 sudut, Cycles HQ, Turntable, & Live Demo bebas garis sudut lantai.
- **Auto-Studio & Auto-Fallback GPU→CPU di `render_hq.py`:** otomatis menyiapkan kamera & studio jika file `.blend` belum punya kamera, memperluas lantai cyclorama, serta fallback otomatis ke CPU bila Cycles GPU gagal saat render.
- **Proteksi Antrean GPU/VRAM Global + Validasi `create-sample` (`main.mjs`):** menambahkan `activeGpuRenderJob` lock (`HTTP 409`) agar 2 proses render EEVEE/Cycles berat tidak saling berebut VRAM pada GPU 2 GB (seperti GT 710), serta memverifikasi status exit & thumbnail `model_geometry.py` pada `+ Demo Contoh`.
- **Auto `front_axis` dari `model_demo.py` & Cutaway di `render_turntable.py`:** video Turntable MP4 pada model native berarah `+Y` (seperti Suzuki Jimny 5-Door) kini otomatis dimulai dari sisi depan, dan konsisten menyembunyikan objek `_demo_cutaway`.
- **Polish Kebersihan & Portabilitas:** mengecualikan file backup Blender (`*.blend1`, `*.blend2`) & `.tmp` saat `Export ZIP`, escape kutip tunggal pada `setup-desktop-autostart.ps1` (aman untuk nama akun seperti `O'Brien`), pembersihan cache preview `btnReset`/`btnSyncAllRuntime` + teks multi-format di `ui.html`, serta pembaruan `SECURITY.md`, `README.md`, & `SKILL.md`.

## [0.14.1] — 2026-12-30

### Fixed & Polished (Hardening dari Pengujian Fuzzing & Visual Langsung)
- **Fix Crash Server `GET /api/video` pada Header `Range` Tidak Valid (`main.mjs`):** mengganti parser Range sederhana dengan `parseByteRange()` penuh sesuai RFC 9110 — menolak range terbalik (`bytes=500-100`) & out-of-bounds (`bytes=999999999-`) dengan **`HTTP 416 Range Not Satisfiable`**, mendukung *suffix range* (`bytes=-100`), menambah `.on('error')` stream handler, dan global `uncaughtException` guard agar server Studio kebal crash.
- **HTTP Status Semantik `400` & `413` (`readRequestJson`):** JSON rusak kini membalas **`HTTP 400 Bad Request`** (bukan `500`) dan payload > 1 MB membalas **`HTTP 413 Payload Too Large`** tanpa memutus socket paksa — lengkap dengan uji regresi di CI (`ci.yml`).
- **Horizon Studio Cyclorama Mulus pada `render_turntable.py`:** memperluas skala `Lantai_Studio` secara otomatis (`max(36 m, radius × 42)`) dan `clip_end` (`radius × 140`) saat render Turntable MP4 agar garis tepi lantai tidak lagi tampak di cakrawala model berukuran besar (seperti truk 12,6 m).
- **Tata Letak Kartu Galeri 2-Baris Lebih Rapi (`ui.html`):** memisahkan tombol kartu menjadi **Baris Aksi Utama** (`Jalankan Demo`, `Putar MP4`, `Edit Bab`, `Cek Headless`, `Galeri`, `Buka Folder`) dan **Baris Alat Ekspor & Render** dengan pemisah halus agar mudah dipindai.

## [0.14.0] — 2026-12-30

### Added
- **Editor Visual Bab & Timeline (`Edit Bab` — `POST /api/projects/plan-get`, `PUT /api/projects/plan`):** ubah judul demo, gaya animasi (`mixed`/`scale`/`slide`), arah depan, wireframe, interior cutaway, serta **geser urutan Bab via drag-and-drop atau tombol `↑`/`↓` & rename nama Bab** langsung di Galeri Studio — otomatis menyinkronkan `import_plan.json` dan `total_steps`/`demo_title` di `model_demo.py` tanpa re-import!
- **1-Klik `Export ZIP Portabel` (`POST /api/projects/export-zip`):** kemas seluruh folder demo siap kirim antar-PC (`exports/<slug>_portable.zip`) memakai `Compress-Archive` bawaan Windows (0 dependensi, otomatis mengecualikan `__pycache__` & file temp), lengkap dengan badge ukuran `.zip`.
- **1-Klik Backup / Restore Pengaturan JSON (`GET /api/config/export`, `POST /api/config/import`):** tombol **`Ekspor JSON`** & **`Impor JSON`** di footer Studio untuk memindahkan `settings` + `ui_calibration` global antar-PC dengan aman (path lokal PC dibersihkan saat ekspor & disanitasi penuh saat impor).
- **CI Inline JS, DOM-ID & Sidecar Route Parity Audit (`ci.yml`):** GitHub Actions kini otomatis memeriksa sintaks seluruh inline `<script>` di `ui.html`, memverifikasi 100% keberadaan DOM ID, & memverifikasi paritas rute antara `startSidecarMode()` vs `startStandaloneHttp()`.

### Fixed
- **Sinkronisasi Otomatis `total_steps` & `.gitattributes`:** `model_demo.py` hasil import kini membaca `total_steps` & `demo_title` langsung dari `PLAN` saat runtime, dan `.gitattributes` menambahkan aturan `*.yml`/`*.yaml` (`eol=lf`) agar commit bebas peringatan CRLF.

## [0.13.0] — 2026-12-30

### Added
- **Universal 3D Model Importer (`+ Import Model 3D`):** `import_blend_to_demo.py` & Blender Demo Studio kini mendukung langsung **`.blend`, `.glb`, `.gltf`, `.fbx`, `.obj`, dan `.stl`** memakai importer bawaan Blender 4.x/5.x (0 dependensi eksternal!), lengkap dengan seluruh 10 proteksi edge-case (auto-pack tekstur, bake Empty FBX/GLB, preservasi Armature/pose, auto-split mesh tunggal, auto-center XY + ground Z, multi-material, interior cutaway, & auto front-axis) serta badge format sumber (`Import GLB`, `Import FBX`, `Import OBJ`, `Import STL`).
- **1-Klik Onboarding `+ Demo Contoh` (`POST /api/projects/create-sample`):** buat proyek contoh siap jalan (`meja-minimalis-contoh`, 13 langkah + Edit Mode + Boolean + PBR + Contact Sheet + SRT) dalam 1 klik langsung dari Galeri tanpa mengetik prompt — cocok untuk pengguna baru di PC lain.
- **1-Klik `Update Thumbnail` (`render_sheet.py` + `POST /api/projects/render-sheet`):** render ulang `renders/contact_sheet.png` 4 sudut langsung dari `<slug>_hasil.blend` setelah mengedit model manual di Blender, otomatis membersihkan cache pratinjau.
- **Pembaruan [SECURITY.md](./SECURITY.md) & Cakupan CI (`ci.yml`):** dokumentasi penuh seluruh lapisan keamanan `v0.13.0` + smoke test endpoint baru dan validasi multi-format.

### Fixed
- **Offset Tab Properties `SURFACE` & `FONT` (`blender_demo_core.py` `v0.13.0`):** kompensasi `-28px` (tanpa tab Particle) kini berlaku untuk `CURVE`, `SURFACE` (NURBS), dan `FONT` (Teks 3D) agar proyeksi kursor UI tetap presisi.
- **Responsif Panel Sidecar Sempit (`ui.html`):** perbaikan `minmax(min(100%, ...), 1fr)`, `min-width: 0`, dan `flex-wrap` pada tab agar tampilan bersih tanpa scrollbar horizontal di Aux Pane Antigravity yang sempit.

## [0.12.0] — 2026-12-30

### Added
- **Pemutar Video `Putar MP4` In-Browser + Mode Vertikal `9:16` Shorts/TikTok/Reels:**
  - `GET /api/video?project=<slug>` dengan dukungan HTTP `206 Partial Content` (`Range` scrubbing mulus) dan `POST /api/project-video` (fallback Sidecar) + `<video controls autoplay loop>` langsung di Lightbox Blender Demo Studio.
  - Perbaikan rumus FOV *portrait* `sensor_fit="AUTO"` di `render_turntable.py` agar format vertikal **`9:16` (`720×1280`)** pas presisi tanpa terpotong.
- **Bar Pencarian, Filter Cepat & Pemilih Preset Kualitas Render di Galeri Studio:**
  - Cari demo secara real-time + filter chip (`Semua`, `Import .blend`, `Ultra`, `Punya MP4`, `Punya GLB`).
  - Pilihan kualitas `Render HQ` (`720p Cepat 24s` / `1080p Standar 48s` / `4K Hero 96s`) & `Turntable MP4` (`16:9 HD` / `9:16 Shorts·TikTok` / `16:9 1080p 30fps`).
  - Auto-refresh kartu proyek setelah `Cek Headless` agar tombol `Export GLB`, `Render HQ`, & `Turntable MP4` langsung terbuka bila `*_hasil.blend` baru terbentuk.
- **Live Broadcast Timer di HUD Viewport (`blender_demo_core.py` `v0.12.0`):** menampilkan waktu berjalan & estimasi total durasi (`MM:SS / MM:SS`) secara dinamis (menyesuaikan kecepatan live `↑`/`↓`) di samping pill shortcut.
- **Proteksi Keamanan CSRF Cross-Origin & Host Guard (`main.mjs`):** menolak header `Host` non-loopback dan `Origin` lintas-situs (`HTTP 403`) pada seluruh endpoint mutasi, lengkap dengan uji otomatis di GitHub Actions CI (`ci.yml`).

### Fixed
- **Persistent Background Launch (`Win32_Process.Create`) di `install.ps1`, `setup-desktop-autostart.ps1`, & self-updater `main.mjs`:** mencegah server background Studio ikut mati oleh Windows Job Object saat installer dijalankan dari terminal/agent otomatis.
- **Pembersihan Ring & Ripple saat `ESC` (`DemoDirector.stop()`):** cincin sorot 3D & ripple klik langsung hilang bersih saat demo dihentikan mendadak.
- **Sinkronisasi Referensi & Template (`v0.12.0`):** pembaruan `model_geometry_template.py`, `model_demo_template.py`, dan `references/blender5-notes.md`.

## [0.11.0] — 2026-12-30

### Added
- **1-Klik Render Video Turntable 360° MP4 Headless (`render_turntable.py` + `POST /api/projects/render-turntable`):** memakai encoder **FFmpeg H.264 bawaan Blender 4.x/5.x** (nol dependensi eksternal) dengan rotasi pivot linear bebas gimbal-lock & loop 360° mulus (`exports/<slug>_turntable.mp4`), lengkap dengan badge ukuran `.mp4` & tombol **`Turntable MP4`** di Galeri Studio.
- **Auto-GPU Cycles di `render_hq.py` (`--device=auto`):** otomatis mendeteksi GPU compute (`OPTIX`/`CUDA`/`HIP`/`ONEAPI`/`METAL`) pada PC ber-GPU modern dan fallback aman ke CPU di GPU lama, serta menghormati objek `_demo_cutaway` & auto-clip kamera.
- **Manajemen Galeri Studio Lanjutan (`POST /api/projects/chapters` & `POST /api/projects/delete`):** tombol **`Salin Chapters`** 1-klik ke clipboard (siap tempel deskripsi YouTube) dan tombol **`Hapus`** dengan konfirmasi 2-langkah, proteksi path-guard, serta pencegahan hapus saat proses aktif berjalan.
- **Perluasan GitHub Actions CI (`ci.yml`):** smoke test & uji proteksi path-traversal untuk semua endpoint baru `v0.11.0`.

### Fixed
- **Self-Updater Zero-Drop & Windows Folder-Lock Safe (`install.ps1 -SkipStudioRestart` + `handleUpdateApply`):** `install.ps1` kini menghentikan server standalone *sebelum* menyalin file (dengan fallback timpa in-place bila folder terkunci oleh proses aktif), dan server standalone mengirim HTTP `200 OK` ke browser terlebih dahulu sebelum restart background terpisah.
- **Export GLB (`export_glb.py`) Utuh untuk Interior & Rig:** memulihkan sementara objek `_demo_cutaway` (plafon/atap interior) sebelum ekspor dan mendukung penuh `MESH`/`CURVE`/`SURFACE`/`FONT`/`ARMATURE` agar model `.glb` lengkap 100%.
- **Strict Monotonic YouTube Chapters (`blender_demo_core.py`):** mencegah timestamp bab kembar saat kecepatan pemutaran tinggi (`2.0×–3.0×`), memenuhi syarat ketat YouTube Chapters.
- **Cache Pratinjau & Sinkronisasi Bahasa SRT (`ui.html` + `import_blend_to_demo.py` + `main.mjs`):** `state.previewCache` otomatis dibersihkan saat **Segarkan** atau **Re-import overwrite**, proyek impor kini mengikuti perubahan bahasa Studio (`--lang`) saat **Export SRT**, dan seluruh versi fallback lama dibersihkan ke `v0.11.0`.

## [0.10.0] — 2026-12-30

### Added & Hardened (Universal `.blend` Importer — 10 Edge-Case Protections)
1. **Auto-Pack Tekstur Eksternal & Localize Linked Libraries:** setiap gambar eksternal yang ada di disk otomatis di-pack ke dalam salinan `source_model.blend` (plus `make_local` untuk library tertaut) agar model portabel **bebas pink magenta** saat dipindah folder/PC.
2. **Preservasi `EMPTY` Parent (Import GLB/FBX) & `ARMATURE` Rig Karakter:** mem-bake `matrix_world` objek ber-parent `Empty` agar rotasi/skala import FBX/GLB tetap utuh, serta ikut menyertakan `Armature` (tulang tersembunyi) dengan pose beku agar karakter rigged tidak kembali ke T-pose.
3. **Penanganan Single Joined Mesh (`--auto-split=1`):** bila model hanya terdiri dari 1–3 mesh utuh, otomatis dipecah per bagian terpisah (*loose parts*, 2–96 bagian) atau per slot material; untuk mesh organik tunggal (*sculpt*), otomatis beralih ke animasi **`add_mesh_build_phase` (face-by-face)**.
4. **Auto-Center XY + Auto-Ground Z + Scale-Invariant Floor Filter + Auto Viewport Clip (`configure_viewport_clip`):** memusatkan model yang jauh dari origin `(0, 0)`, menyaring lantai studio datar outlier secara relatif terhadap skala model (aman dari cincin mm hingga gedung ratusan meter), dan menyesuaikan `clip_start`/`clip_end` viewport & kamera otomatis.
5. **Preservasi Multi-Material (`poly.material_index`) & Slot Link `OBJECT`/`DATA` + Scale Negatif Aman:** penggantian clay sementara menggunakan override slot in-place (tanpa `data.materials.clear()`) sehingga pembagian multi-material dan slot `OBJECT` tetap 100% utuh; `add_scale_reveal_phase` kini sign-aware (`copysign`) agar objek ber-scale negatif (`-1.0`) tidak pernah gepeng terbalik melewati 0.
6. **Collection Instance Realization & Geometry Nodes Safety:** otomatis merealisasikan `Empty` bertipe `COLLECTION` instance agar aset kitbash tidak hilang, serta mengecualikan objek bermodifier `NODES` dari Edit Mode.
7. **Netralisasi Keyframe `Action`, Locked Transforms, & Constraint Pengunci:** membekukan pose saat ini lalu membersihkan F-Curve/constraint (`Copy Location`, `Limit Location`, `Follow Path`, `Child Of`) & kunci transform pada salinan `source_model.blend` agar animasi rakit `slide`/`scale` berjalan bebas.
8. **Safe Edit-Mode Polycount Cap (`≤ 25.000` poligon) & Auto Subsurf Preview:** mencegah lag/freeze saat masuk Edit Mode pada mesh sculpt ratusan ribu poligon dan menurunkan level viewport Subsurf selama fase rakit lalu memulihkannya sebelum Rendered.
9. **Mode Interior / Cutaway Plafon (`--interior=1`):** mendeteksi otomatis plafon/atap untuk cutaway saat showcase & contact sheet, mempertahankan lampu asli di dalam ruangan (`POINT`/`SPOT`/`AREA`), dan menurunkan `Lantai_Studio` sedikit agar bebas *z-fighting*.
10. **Auto-Deteksi Arah Depan (`--front=auto`, Default Baru di Studio):** menebak otomatis arah depan (`-Y`/`+Y`/`+X`/`-X`) dari posisi kamera asli `.blend` atau semantik nama objek depan/belakang.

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
