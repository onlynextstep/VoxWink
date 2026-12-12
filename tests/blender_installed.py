"""Run against the installed extension, not the source checkout."""

import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Run with tools/check.py in a disposable profile")
assert "bl_ext.user_default.voxwink" in bpy.context.preferences.addons
assert bpy.ops.voxwink.start.poll()
original = bpy.context.scene
area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(area=area):
    assert bpy.ops.voxwink.start(mode="PIP") == {"FINISHED"}
    assert bpy.context.scene != original
    assert bpy.ops.voxwink.back() == {"FINISHED"}
    assert bpy.context.scene == original
print("PASS: installed extension enabled, exercised and stopped")
