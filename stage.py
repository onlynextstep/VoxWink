"""Create a disposable ChestnutMC scene for the launcher, never edit a user's file."""

import bpy
from mathutils import Vector


def build(blend, skin):
    # Append only the model collection into a new scene, not its Text Editor scripts.
    with bpy.data.libraries.load(str(blend), link=False) as (_, target):
        target.collections = ["ChestnutMC_Rig_V3"]
    collection = target.collections[0]
    if not collection:
        raise ValueError("Missing ChestnutMC V3 collection")
    scene = bpy.data.scenes.new("VoxWink · ChestnutMC")
    scene.collection.children.link(collection)
    bpy.context.window.scene = scene
    rig = next(o for o in collection.all_objects if o.type == "ARMATURE")
    texture = bpy.data.images.load(str(skin), check_existing=False)
    texture.pack()
    nodes = bpy.data.materials["Skin"].node_tree.nodes
    old = nodes["Skin Texture"].image
    old.user_remap(texture)
    rig.pose.bones["meum.body.setting"]["男/女"] = False
    # Only for this new sample. Never called by the installed extension.
    colors = {
        "眉毛": (0.05286, 0.022174, 0.013702, 1),
        "睫毛": (0.017642, 0.008568, 0.004777, 1),
        "嘴唇": (0.010330, 0.006049, 0.005182, 1),
    }
    for node in bpy.data.materials["Face"].node_tree.nodes:
        if node.type == "GROUP" and node.node_tree.name == "SkinSorter":
            for key, rgba in colors.items():
                node.inputs[key].default_value = rgba
    for node in bpy.data.materials["Skin"].node_tree.nodes:
        if node.type == "GROUP" and node.node_tree.name == "Emotion":
            node.inputs["脸红"].default_value = 0.1
    bpy.context.view_layer.update()
    preview = collection.all_objects.get("preview")
    if preview:
        preview.hide_set(True)
    return rig


def frame(area, rig):
    view = area.spaces.active
    view.overlay.show_overlays = False
    view.show_gizmo = False
    view.shading.type = "MATERIAL"
    view.shading.use_scene_lights = False
    view.shading.use_scene_world = False
    rv = view.region_3d
    rv.view_perspective = "ORTHO"
    rv.view_rotation = Vector((-0.08, 1, -0.025)).to_track_quat("-Z", "Y")
    width = area.width
    height = max(1, area.height - 54)
    sidebar = next((r.width for r in area.regions if r.type == "UI"), 0)
    scale = max(width, height)
    rv.view_distance = max(
        0.63 * scale / max(1, width - sidebar), 0.51 * scale / height
    )
    offset = max(0, sidebar - 48) * 0.68 * rv.view_distance / scale
    rv.view_location = rig.matrix_world @ Vector(
        (0, 0, 1.675)
    ) + rv.view_rotation @ Vector((offset, 0, 0))
