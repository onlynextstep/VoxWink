"""Transient demo for the source checkout or unpacked release. No installation."""

import importlib.util
from pathlib import Path
import sys

import bpy


def launch():
    # Set before Blender enters its event loop, in this factory session only.
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.view.show_splash = False
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root))
    import stage

    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "sample"
    if mode == "own":
        path = Path(sys.argv[sys.argv.index("--") + 2]).resolve(strict=True)
        if path.suffix.lower() != ".blend":
            raise ValueError("Expected a .blend file")
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    module = root / "voxwink" / "__init__.py"
    spec = importlib.util.spec_from_file_location("voxwink_preview", module)
    addon = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = addon
    spec.loader.exec_module(addon)
    addon.register()
    rig = None
    if mode == "sample":
        import sample

        rig = stage.build(*sample.prepare(sample.cache()))
    elif mode == "own":
        candidates = [
            o
            for o in bpy.context.view_layer.objects
            if o.type == "ARMATURE"
            and o.is_editable
            and o.visible_get()
            and "meum.control.face.mouth" in o.pose.bones
        ]
        active = bpy.context.view_layer.objects.active
        if active in candidates:
            rig = active
        elif len(candidates) == 1 and not (
            active and active.type == "MESH" and active.data.shape_keys
        ):
            rig = candidates[0]
    if rig:
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
    area = max(
        (a for a in bpy.context.screen.areas if a.type == "VIEW_3D"),
        key=lambda a: a.width * a.height,
    )
    area.spaces.active.show_region_ui = True

    def open_sidebar():
        for region in area.regions:
            if region.type == "UI" and hasattr(region, "active_panel_category"):
                region.active_panel_category = "VoxWink"
        area.tag_redraw()

    def play():
        with bpy.context.temp_override(area=area):
            if rig:
                stage.frame(area, rig)
            if mode != "own":
                bpy.ops.voxwink.start(mode="DEMO" if rig else "PIP")
        bpy.app.timers.register(open_sidebar, first_interval=0.35)

    bpy.app.timers.register(play, first_interval=0.25)


if __name__ == "__main__":
    launch()
