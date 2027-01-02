"""
run_headless_check.py — Validator headless otomatis untuk folder demo blender-guided-demo.
Berjalan 100% di background (--background), nol jendela GUI & nol gerak mouse!

Pemakaian:
  blender --background --factory-startup --gpu-backend opengl --python run_headless_check.py -- <folder_demo> [--render-sheet]
"""
import importlib.util
import inspect
import json
import os
import sys

import bpy


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender --background --factory-startup --python run_headless_check.py -- <demo_dir> [--render-sheet] [--export-srt] [--no-save | --save-blend]")
    args = sys.argv[sys.argv.index("--") + 1:]
    demo_dir = os.path.abspath(args[0])
    render_sheet = "--render-sheet" in args
    export_srt = "--export-srt" in args
    no_save = "--no-save" in args
    save_blend = "--save-blend" in args
    return demo_dir, render_sheet, export_srt, no_save, save_blend


def _has_existing_result_blend(demo_dir):
    try:
        for fn in os.listdir(demo_dir):
            low = fn.lower()
            if low.endswith(".blend") and low != "source_model.blend":
                return True
    except OSError:
        pass
    return False


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    demo_dir, render_sheet, export_srt, no_save, save_blend = _parse_args()
    if demo_dir not in sys.path:
        sys.path.insert(0, demo_dir)

    demo_path = os.path.join(demo_dir, "model_demo.py")
    if not os.path.isfile(demo_path):
        candidates = [f for f in os.listdir(demo_dir) if f.endswith("_demo.py")]
        if not candidates:
            raise SystemExit(f"[FAIL] Tidak ditemukan model_demo.py atau *_demo.py di {demo_dir}")
        demo_path = os.path.join(demo_dir, candidates[0])

    core = _load_module("blender_demo_core", os.path.join(demo_dir, "blender_demo_core.py"))
    demo_mod = _load_module("_checked_demo", demo_path)

    # Temukan subclass DemoDirector secara otomatis
    director_cls = None
    for _, obj in inspect.getmembers(demo_mod, inspect.isclass):
        if issubclass(obj, core.DemoDirector) and obj is not core.DemoDirector:
            director_cls = obj
            break
    if director_cls is None:
        raise SystemExit(f"[FAIL] Tidak ditemukan subclass core.DemoDirector di {demo_path}")

    bpy.ops.wm.read_factory_settings(use_empty=False)
    # Jangan ciptakan file sampah *.blend1 saat penyimpanan headless
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:
        pass
    director = director_cls()
    director.move_mouse = False
    director.save_shot = None
    director.opts["export_srt"] = False  # diekspor sekali di akhir runner bila --export-srt aktif
    # Hormati .blend hasil editan user: hanya timpa bila --save-blend aktif atau file hasil belum ada
    if no_save:
        director.opts["no_save"] = True
    elif save_blend:
        director.opts["no_save"] = False
    else:
        director.opts["no_save"] = _has_existing_result_blend(demo_dir)
    director.build_timeline()
    if not director.queue:
        print("[CHECK] FAILED — timeline kosong (0 phases)!", flush=True)
        sys.exit(1)

    print(f"[CHECK] Running {director_cls.__name__} ({len(director.queue)} phases, core v{core.CORE_VERSION})...", flush=True)
    for i, entry in enumerate(director.queue):
        dur, on_start, on_tick = entry[0], entry[1], entry[2]
        director._active_phase_dur = float(dur)
        if on_start:
            on_start()
        if on_tick:
            for sample_t in (0.0, 0.25, 0.5, 0.75, 1.0):
                on_tick(sample_t)
        director._timeline_elapsed += float(dur)

    # Pastikan tidak ada sisa Edit Mode, modifier sementara DemoBuild, atau mismatch jumlah langkah
    if bpy.context.mode != "OBJECT":
        print(f"[CHECK] FAILED — masih tertinggal di mode {bpy.context.mode} setelah demo selesai!", flush=True)
        sys.exit(1)
    leftovers = [o.name for o in bpy.data.objects if o.modifiers.get("DemoBuild") is not None]
    if leftovers:
        print(f"[CHECK] FAILED — modifier sementara DemoBuild tertinggal di: {leftovers}", flush=True)
        sys.exit(1)
    max_step = getattr(director, "max_step_seen", director.total_steps)
    steps_seen = getattr(director, "steps_seen", None)
    if steps_seen is not None:
        expected = list(range(1, director.total_steps + 1))
        if steps_seen != expected:
            print(f"[CHECK] FAILED — urutan langkah tidak tepat! expected=1..{director.total_steps}, got={steps_seen}", flush=True)
            sys.exit(1)
    elif max_step != director.total_steps:
        print(f"[CHECK] FAILED — total_steps={director.total_steps} tidak cocok dengan langkah tertinggi={max_step}!", flush=True)
        sys.exit(1)

    empty_edits = getattr(director, "empty_edit_selections", [])
    if empty_edits:
        print(f"[CHECK] FAILED — selector Edit Mode memilih 0 elemen pada: {empty_edits}", flush=True)
        sys.exit(1)

    col = getattr(director, "col", None) or bpy.data.collections.get("Model_Utama")
    is_imported = os.path.isfile(os.path.join(demo_dir, "import_plan.json"))
    if col is not None:
        hidden_real = [
            o.name for o in col.all_objects
            if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
            and (o.hide_viewport or o.hide_render)
            and not o.name.startswith("Cutter_")
            and not bool(o.get("_demo_cutaway"))
            and not bool(o.get("_demo_mod_support"))
        ]
        if hidden_real:
            print(f"[CHECK] FAILED — objek model masih tersembunyi di akhir demo: {hidden_real}", flush=True)
            sys.exit(1)
        half_curves = []
        for o in col.all_objects:
            if o.type == "CURVE" and not o.hide_viewport:
                cur_end = float(getattr(o.data, "bevel_factor_end", 1.0))
                if "_demo_curve_target_end" in o:
                    if cur_end < float(o["_demo_curve_target_end"]) - 0.01:
                        half_curves.append(o.name)
                elif not is_imported and cur_end < 0.99:
                    half_curves.append(o.name)
        if half_curves:
            print(f"[CHECK] FAILED — kurva CURVE tertinggal setengah tumbuh (bevel_factor_end < target): {half_curves}", flush=True)
            sys.exit(1)

    report = core.audit_scene_geometry(col)
    if render_sheet:
        out_sheet = os.path.join(demo_dir, "contact_sheet.png")
        front_axis = getattr(director, "front_axis", "-Y")
        core.render_4angle_contact_sheet(col, out_sheet, front_axis=front_axis)

    if export_srt and hasattr(director, "export_subtitles"):
        director.export_subtitles()

    if not report["passed"]:
        if is_imported:
            # Untuk aset .blend pihak ketiga, hanya gagalkan pada kesalahan fatal (NaN, kosong, tanpa material, atau grounding bila auto_ground aktif)
            plan_auto_ground = True
            try:
                with open(os.path.join(demo_dir, "import_plan.json"), "r", encoding="utf-8-sig") as _pf:
                    plan_auto_ground = bool(json.load(_pf).get("auto_ground", True))
            except Exception:
                pass
            fatal_prefixes = ["Tidak ada objek", "Koordinat NaN", "Mesh kosong", "Tanpa material"]
            if plan_auto_ground:
                fatal_prefixes.append("Grounding meleset")
            fatal_warns = [w for w in report.get("warnings", []) if w.startswith(tuple(fatal_prefixes))]
            if fatal_warns:
                print(f"[CHECK] FAILED — kesalahan fatal pada model impor: {fatal_warns}", flush=True)
                sys.exit(1)
            print("[CHECK] NOTE — peringatan minor aset impor (poly/scale/normal bawaan) diabaikan karena timeline & render aman.", flush=True)
        else:
            print("[CHECK] FAILED — lihat peringatan [AUDIT] di atas.", flush=True)
            sys.exit(1)

    print("[CHECK] ALL_PASSED!", flush=True)


if __name__ == "__main__":
    main()
