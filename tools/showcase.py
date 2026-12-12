"""Render the synthetic expression loop on the verified ChestnutMC sample."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sample  # noqa: E402
import stage  # noqa: E402
from voxwink import demo, targets  # noqa: E402


def render():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use background mode with factory startup and no file")
    rig = stage.build(*sample.prepare(sample.cache()))
    scene = bpy.context.scene
    target = targets.bind(rig)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 6
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.1, 0.155, 0.235)
    cam = bpy.data.cameras.new("Portrait")
    cam.type = "ORTHO"
    cam.ortho_scale = 0.805
    obj = bpy.data.objects.new("Camera", cam)
    scene.collection.objects.link(obj)
    center = Vector((0, -0.10, 1.663))
    obj.location = center + Vector((0.39, -3, 0.18))
    obj.rotation_euler = (center - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj
    for loc, power, tint in (
        ((-2, -2, 3), 320, (1, 0.87, 0.75)),
        ((2, -2, 1), 195, (0.61, 0.83, 1)),
        ((2, 1, 3), 500, (0.46, 0.94, 1)),
    ):
        light = bpy.data.lights.new("Softbox", "AREA")
        light.energy = power
        light.color = tint
        light.size = 3
        lamp = bpy.data.objects.new("Softbox", light)
        scene.collection.objects.link(lamp)
        lamp.location = center + Vector(loc)
        lamp.rotation_euler = (
            (center - lamp.location).to_track_quat("-Z", "Y").to_euler()
        )
    scene.render.resolution_x = scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    directory = Path("build/portrait").resolve()
    directory.mkdir(parents=True, exist_ok=True)
    for i in range(round(demo.PERIOD * 16)):
        target.apply(demo.sample(i / 16)[1])
        bpy.context.view_layer.update()
        scene.render.filepath = str(directory / f"{i:03}.png")
        bpy.ops.render.render(write_still=True)


render()
