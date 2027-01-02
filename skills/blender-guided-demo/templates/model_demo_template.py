"""
Template sutradara demo live v0.31.0 memakai blender_demo_core.py.
Menampilkan: Sistem Bab (Chapter), Auto-Focus, Edit Mode nyata, Modifier Ramp,
Slide Assembly, Boolean Cut, Wireframe Inspect, Material Preview, Auto-Studio Rendered, & Showcase 360°.
"""
import os
import sys

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import model_geometry as geom


class ModelDemoDirector(core.DemoDirector):
    def __init__(self):
        super().__init__(
            title="Demo Model 3D",
            total_steps=13,
            script_dir=SCRIPT_DIR,
            default_speed=1.35,
            front_axis="-Y",
        )
        self.col = core.ensure_collection("Model_Utama")
        self.studio_col = core.ensure_collection("Studio")
        self.mats = {}
        self.objs = {}

    def build_timeline(self):
        core.set_viewport_shading("SOLID")
        self.add_countdown(seconds=3, target=(0.0, 0.0, 0.36), yaw=36.0, pitch=68.0, dist=2.85)
        self.mats = geom.build_materials()

        # ---------------- BAB 1: Persiapan & Papan Utama ----------------
        self.add_chapter(1, 3, "Bentuk Utama")
        self.add_intro_clear_scene(step1=1, step2=2, next_orbit=((0.0, 0.0, 0.38), 36.0, 66.0, 2.15))

        # 3. Buat papan atas (Scale reveal)
        def _mk_top():
            top = geom.create_top_panel(self.col, "Papan_Atas")
            top.modifiers["Solidify"].thickness = 0.002
            top.modifiers["Bevel"].width = 0.0005
            self.objs["top"] = top
            return top

        self.add_scale_reveal_phase(
            _mk_top,
            3,
            "Buat bidang papan atas (Plane → Scale)",
            shortcut="Shift+A → Plane, S",
            keys=("Shift", "A", "S"),
            start_scale=(0.08, 0.08, 0.20),
            scale_from_center=True,
            dur=2.0,
        )

        # 4. Edit Mode sungguhan: sorot tepi depan (edge oranye tajam!)
        self.add_edit_mode_phase(
            lambda: self.objs["top"],
            4,
            "Masuk Edit Mode & sorot tepi depan papan",
            select_mode="EDGE",
            selector_fn=lambda e, vs: all(v.co.y < -geom.TOP_D * 0.45 for v in e.verts),
            sweep_pts=[(-geom.TOP_W * 0.45, -geom.TOP_D * 0.5, geom.TOP_Z), (geom.TOP_W * 0.45, -geom.TOP_D * 0.5, geom.TOP_Z)],
            dur=2.2,
            shortcut="Tab → Edit Mode",
            keys=("Tab", "2"),
            clean_modifiers=True,
            exit_after=True,
        )

        # 5. Modifier Ramp: tebalkan papan (Solidify)
        self.add_modifier_ramp_phase(
            lambda: self.objs["top"],
            "Solidify",
            "thickness",
            0.002,
            geom.TOP_THICK,
            5,
            "Tebalkan papan 24 mm (Solidify) & Bevel halus",
            shortcut="Solidify + Ctrl+B",
            keys=("Ctrl", "B"),
            dur=2.1,
            sweep_pts=[(-0.32, -geom.TOP_D * 0.5, geom.TOP_Z), (0.32, -geom.TOP_D * 0.5, geom.TOP_Z)],
        )

        def _finish_bevel():
            self.objs["top"].modifiers["Bevel"].width = 0.004

        self.add_phase(0.08, _finish_bevel, scale_by_speed=False)

        # ---------------- BAB 2: Rangka, Lubang & Rakit Mekanis ----------------
        self.add_chapter(2, 3, "Rangka & Detail")

        # 6. Boolean Cut: buat lubang kabel + cincin
        def _mk_cutter():
            c = geom.create_grommet_cutter(self.studio_col)
            self.objs["cutter"] = c
            return c

        self.add_boolean_cut_phase(
            lambda: self.objs["top"],
            _mk_cutter,
            6,
            "Potong lubang kabel di sudut papan (Boolean Cut)",
            shortcut="Boolean Difference",
            keys=("Ctrl", "-"),
            dur=2.3,
        )

        # 7. Auto-Focus ke sudut lubang lalu pasang cincin krom (Slide Assembly!)
        def _mk_ring():
            r = geom.create_grommet_ring(self.col)
            self.objs["ring"] = r
            return r

        self.add_slide_assembly_phase(
            _mk_ring,
            7,
            "Pasang cincin lubang kabel presisi ke slotnya",
            shortcut="G+Z → Snap Pasang",
            slide_offset=(0.0, 0.0, 0.14),
            keys=("G", "Z"),
            dur=1.9,
        )

        # 8. Rakit 4 kaki besi instanced (Slide dari bawah)
        def _mk_legs():
            legs = geom.create_all_legs(self.col)
            self.objs["legs"] = legs
            return legs

        self.add_slide_assembly_phase(
            _mk_legs,
            8,
            "Pasang 4 kaki besi instanced presisi di bawah papan",
            shortcut="Alt+D Instancing",
            slide_offset=(0.0, 0.0, -0.22),
            keys=("Alt", "D"),
            stagger=0.14,
            dur=2.2,
        )

        # 9. Pasang 4 sepatu karet menempel tepat di lantai z=0 (stagger berurutan)
        def _mk_feet():
            feet = geom.create_all_feet(self.col)
            self.objs["feet"] = feet
            return feet

        self.add_scale_reveal_phase(
            _mk_feet,
            9,
            "Pasang 4 sepatu karet menempel tepat di lantai z=0",
            shortcut="Cylinder + Ground z=0",
            keys=("Shift", "A"),
            stagger=0.12,
            dur=1.9,
        )

        # ---------------- BAB 3: Inspeksi, Material & Studio Showcase ----------------
        self.add_chapter(3, 3, "Material & Render")

        # 10. Inspeksi topologi Wireframe
        self.add_wireframe_inspect_phase(
            10,
            "Periksa kerapian topologi mesh pada mode Wireframe",
            dur=2.0,
            return_shading="SOLID",
        )

        # 11. Material Preview + terapkan PBR material (1 panggilan bersih!)
        self.add_material_apply_phase(
            11,
            "Ganti ke Material Preview & terapkan material PBR",
            lambda: [
                (self.objs["top"], self.mats["wood"]),
                (self.objs["ring"], self.mats["chrome"]),
                (self.objs["legs"], self.mats["metal"]),
                (self.objs["feet"], self.mats["rubber"]),
            ],
            dur=2.4,
        )

        # 12. Auto-Studio + Rendered mode (1 panggilan bersih, mewarisi self.front_axis!)
        self.add_rendered_studio_phase(
            12,
            "Pasang studio otomatis, lampu 3 titik & mode Rendered",
            self.col,
            self.studio_col,
            lambda: self.mats["floor"],
            dur=2.5,
        )

        # 13. Orbit showcase 360° Hero Crane
        self.add_orbit_phase(
            13,
            "Putar 360° untuk memeriksa seluruh sudut model",
            target=(0.0, 0.0, 0.36),
            yaw0=36.0,
            yaw1=396.0,
            pitch0=66.0,
            pitch1=66.0,
            dist0=2.20,
            dist1=2.20,
            dur=5.2,
            shortcut="Showcase 360° Crane",
            crane_pitch_wave=(8.0 if self.living_camera else 0.0),
            dolly_zoom_ratio=(0.94 if self.living_camera else 1.0),
        )

        self.add_save_and_finish(
            blend_filename="model_hasil.blend",
            target=(0.0, 0.0, 0.36),
            yaw=None,   # None mempertahankan sudut hero kamera terakhir (aman untuk front_axis apapun)
            pitch=None,
            dist=2.15,
            hold_s=2.5,
            restore_subsurf_col=self.col,
        )


if __name__ == "__main__":
    core.schedule_demo(ModelDemoDirector)
