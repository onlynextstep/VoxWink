"""Render the actual demo mesh with Workbench. Use a fresh background process."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from voxwink import demo, pip  # noqa: E402


def render():
    if not bpy.app.background:
        raise RuntimeError("Run the renderer from background mode")
    scene, obj = pip.create()
    bpy.context.window.scene = scene
    target = pip.Pip(obj)
    scene.render.engine = "BLENDER_WORKBENCH"
    pip.style(scene.display.shading)
    scene.world = bpy.data.worlds.new("Night sky")
    scene.world.color = pip._linear("182137")[:3]
    scene.render.film_transparent = True
    camera = bpy.data.cameras.new("Pip camera")
    camera.type = "ORTHO"
    camera.ortho_scale = 14.5
    eye = bpy.data.objects.new("Camera", camera)
    scene.collection.objects.link(eye)
    eye.location = (6, -30, 5.6)
    eye.rotation_euler = (
        (Vector((0, 0, 1.0)) - eye.location).to_track_quat("-Z", "Y").to_euler()
    )
    scene.camera = eye
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.display.render_aa = "8"
    dest = Path("build/frames").resolve()
    dest.mkdir(parents=True, exist_ok=True)
    for i in range(int(demo.PERIOD * 16)):
        target.apply(demo.sample(i / 16)[1])
        scene.render.filepath = str(dest / f"{i:03}.png")
        bpy.ops.render.render(write_still=True)


render()
