"""Pip, a small voxel fox built from colored cuboids. No external assets."""

import math

import bpy

# Unit grid, +Z up, camera on -Y. The second coordinate is depth.
_COLORS = {
    "fur": "EF632D",
    "gold": "FF9941",
    "shine": "FFBC62",
    "shade": "C04424",
    "rust": "8D3326",
    "ear": "462339",
    "peach": "FF9072",
    "cream": "FFF1CA",
    "cream2": "FFD597",
    "snow": "FFFDFA",
    "ink": "24172D",
    "iris": "6F3440",
    "lip": "491F37",
    "pink": "F65D6F",
    "gum": "B23B56",
    "blush": "F87953",
    "teal": "0C9A91",
    "mint": "3CE3C6",
    "shadow": "12606B",
    "navy": "222344",
}
_FACES = (
    (3, 2, 1, 0),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (1, 2, 6, 5),
    (2, 3, 7, 6),
    (3, 0, 4, 7),
)
_SIGNS = (
    (-1, -1, -1),
    (1, -1, -1),
    (1, 1, -1),
    (-1, 1, -1),
    (-1, -1, 1),
    (1, -1, 1),
    (1, 1, 1),
    (-1, 1, 1),
)
_MARK = "voxwink_pip_v1"


def _linear(hexcode):
    return tuple(
        ((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 3294.6
        for v in bytes.fromhex(hexcode)
    ) + (1.0,)


class _Blocks:
    def __init__(self):
        self.vertices = []
        self.colors = []

    def box(self, color, x, y, z, w, d, h, roll=0):
        co, si = math.cos(roll), math.sin(roll)
        for i, j, k in _SIGNS:
            self.vertices.append(
                (
                    x + (i * w * co - k * h * si) / 2,
                    y + j * d / 2,
                    z + (i * w * si + k * h * co) / 2,
                )
            )
        self.colors.append(color)


def _coat():
    b = _Blocks()
    box = b.box
    # Knit collar and tassel under the ruff.
    box("shadow", 0, 0.2, -4.25, 5.5, 4.2, 1.1)
    box("teal", 0, 0, -3.86, 6.2, 4.8, 1.15)
    box("mint", 0, -0.08, -3.5, 6.3, 4.9, 0.52)
    box("navy", -1.73, -2.58, -4.08, 1.04, 0.32, 1.15)
    box("mint", -1.73, -2.78, -4.02, 0.46, 0.14, 0.46, math.pi / 4)
    box("fur", 0, 0, 0.65, 9, 6, 5.8)
    box("gold", 0, 0.08, 3.4, 8, 5.4, 0.65)
    box("cream", 0, -0.24, -2.21, 7.9, 5.8, 1.93)
    box("cream2", 0, 0.03, -3.21, 6.75, 5.28, 0.53)
    box("gold", -0.35, -0.25, 3.9, 1.65, 3, 0.58)
    box("shine", -0.8, -0.35, 4.28, 0.74, 2, 0.25)
    for sign in (-1, 1):

        def pair(color, x, y, z, w, d, h):
            box(color, sign * x, y, z, w, d, h)

        # Ears: dark tips and stepped coral insets.
        pair("shade", 3.18, 0.36, 4.11, 2.55, 3.6, 2.38)
        pair("ear", 3.63, 0.43, 5.66, 1.68, 3.25, 1.36)
        pair("ear", 4.04, 0.43, 6.60, 0.86, 3.25, 0.55)
        pair("rust", 3.43, -1.52, 4.39, 1.75, 0.3, 1.69)
        pair("peach", 3.42, -1.7, 4.2, 1.13, 0.18, 1.25)
        pair("peach", 3.69, -1.7, 5, 0.59, 0.18, 0.47)
        pair("gold", 3.92, -2.79, 3.23, 1.03, 0.5, 0.53)
        pair("gold", 4.43, 0.17, 1.4, 0.67, 5.8, 2.9)
        pair("shade", 4.64, 0.1, -0.5, 0.87, 5, 1.7)
        pair("fur", 4.99, -0.13, 0.18, 0.88, 4.2, 0.83)
        pair("cream2", 4.82, -0.12, -1.07, 1.11, 4.85, 1.33)
        pair("cream", 4.08, -0.28, -1.66, 1.46, 5.7, 1.98)
        pair("cream", 3.63, -3.08, -1.11, 1.78, 0.29, 0.96)
        pair("cream", 3.32, -3.08, -2.31, 1.54, 0.29, 1.11)
        pair("blush", 3.31, -3.17, -0.36, 1.13, 0.33, 0.47)
        pair("shine", 3.61, -3.35, -0.27, 0.35, 0.06, 0.19)
        pair("gold", 1.88, -3.01, 2.84, 1.45, 0.08, 0.27)
    box("cream", 0, -3.1, -1.12, 3.87, 0.41, 0.86)
    box("cream", 0, -3.1, -0.65, 2.39, 0.41, 0.5)
    box("ink", 0, -3.5, -0.57, 1.14, 0.57, 0.54)
    box("ink", 0, -3.5, -0.87, 0.64, 0.57, 0.21)
    box("iris", -0.23, -3.8, -0.48, 0.46, 0.07, 0.15)
    return b


def _face(values):
    b = _Blocks()
    box = b.box

    def get(key):
        return values.get(key, 0.0)

    jaw = get("jawOpen")
    closed = max(get("mouthClose"), min(get("mouthPressLeft"), get("mouthPressRight")))
    smile = (get("mouthSmileLeft") + get("mouthSmileRight")) / 2
    for sign, side in ((1, "Left"), (-1, "Right")):

        def c(name):
            return get(name + side)

        blink = c("eyeBlink")
        squint = max(c("eyeSquint"), c("cheekSquint") * 0.7)
        wide = c("eyeWide")
        dx = (c("eyeLookOut") - c("eyeLookIn")) * sign
        dz = c("eyeLookUp") - c("eyeLookDown")
        h = (1 - blink) * (1.74 + wide * 0.44 - squint * 0.77)
        x, z = 2.08 * sign, 0.87 - 0.33 * blink + 0.1 * wide + 0.12 * squint
        # Shrink every layer into a single dark line on full blink.
        box("ink", x, -3.135, z, 1.43, 0.23, h + 0.17)
        pupil = x - sign * 0.08 + dx * 0.19
        box("snow", x, -3.26, z, 1.28, 0.06, h)
        box("ink", pupil, -3.30, z + 0.055 * h * dz, 0.75, 0.065, h * 0.9)
        box("iris", pupil, -3.35, z + h * (-0.27 + 0.055 * dz), 0.59, 0.055, h * 0.26)
        box(
            "snow",
            pupil - 0.16,
            -3.39,
            z + h * (0.19 + 0.055 * dz),
            0.25,
            0.05,
            h * 0.21,
        )
        box("ink", x, -3.44, z + h * 0.46, 1.54, 0.04, 0.19 + h * 0.03)
        box("ink", x + sign * 0.71, -3.44, z + h * 0.485, 0.21, 0.05, 0.13 + h * 0.04)
        down, inner, outer = c("browDown"), get("browInnerUp"), c("browOuterUp")
        box(
            "ear",
            x - sign * 0.36 * down,
            -3.18,
            2.31 + 0.34 * outer + 0.32 * inner - 0.31 * down + 0.17 * wide,
            1.64,
            0.22,
            0.29,
            sign * (0.4 * down + 0.28 * outer - 0.32 * inner),
        )
    jaw = (jaw + 0.65 * jaw * (1 - jaw)) * (1 - closed)
    if closed > 0.65 or (jaw < 0.055 and smile < 0.1):
        jaw = 0.0
    width = (
        1.75
        + 0.45 * jaw
        + 0.5 * smile
        + 0.26 * (get("mouthStretchLeft") + get("mouthStretchRight"))
        - 0.69 * max(get("mouthFunnel"), get("mouthPucker"))
    )
    shift = 0.68 * (get("mouthLeft") - get("mouthRight"))
    rise = 0.18 * smile * (1 - closed)
    gap = 1.21 * jaw + rise
    top = -1.65 + rise + 0.08 * jaw
    # Three sections give the smile an asymmetric stepped silhouette.
    box("lip", shift, -3.33, top - gap / 2, width, 0.15, 0.16 + gap)
    for sign, side in ((1, "Left"), (-1, "Right")):
        corner = 0.31 * get("mouthSmile" + side) - 0.24 * get("mouthFrown" + side)
        box(
            "lip",
            shift + sign * (width * 0.5 + 0.11),
            -3.33,
            top - gap * 0.15 + corner * 0.5,
            0.25,
            0.15,
            0.16 + abs(corner) + gap * 0.3,
        )
    tooth = min(gap * 0.38, rise + 0.05 * jaw)
    # A zero-height cuboid still has a visible top face from above.
    box(
        "snow",
        shift,
        -3.43 if tooth > 0.015 else -3.0,
        top - tooth / 2,
        width * 0.86,
        0.05,
        tooth,
    )
    box(
        "gum",
        shift,
        -3.44 if gap > 0.02 else -3.0,
        top - gap * 0.76,
        width * 0.64,
        0.05,
        gap * 0.42,
    )
    box(
        "pink",
        shift,
        -3.47 if gap > 0.02 else -3.0,
        top - gap * 0.81,
        width * 0.49,
        0.05,
        gap * 0.29,
    )
    return b


def _mesh(scene, name, blocks, materials):
    mesh = bpy.data.meshes.new(name)
    faces = [
        [8 * i + k for k in face] for i in range(len(blocks.colors)) for face in _FACES
    ]
    mesh.from_pydata(blocks.vertices, [], faces)
    for mat in materials.values():
        mesh.materials.append(mat)
    slots = {name: n for n, name in enumerate(materials)}
    mesh.polygons.foreach_set(
        "material_index", [slots[c] for c in blocks.colors for _ in _FACES]
    )
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def create():
    """Create an isolated scene. Never clear, relink or rename existing data."""
    scene = bpy.data.scenes.new("VoxWink · Pip")
    scene.view_settings.view_transform = "Standard"
    mats = {}
    for name, color in _COLORS.items():
        mat = bpy.data.materials.new("Pip · " + name)
        mat.diffuse_color = _linear(color)
        mat.roughness = 0.92
        mats[name] = mat
    _mesh(scene, "Pip · Fox", _coat(), mats)
    obj = _mesh(scene, "Pip · Expressions", _face({}), mats)
    obj[_MARK] = True
    return scene, obj


def find(scene):
    return next((o for o in scene.objects if o.type == "MESH" and o.get(_MARK)), None)


class Pip:
    label = "Pip"
    count = 0

    def __init__(self, obj):
        self.object = obj
        self.mesh = obj.data
        if self.mesh.users != 1 or len(self.mesh.vertices) != len(_face({}).vertices):
            raise ValueError("Modified demo mesh. Start a fresh demo scene.")
        self.base = [v.co.copy() for v in self.mesh.vertices]

    def _set(self, vertices):
        if (
            self.object.mode != "OBJECT"
            or self.mesh != self.object.data
            or self.mesh.users != 1
            or len(self.mesh.vertices) != len(vertices)
        ):
            raise ValueError("Pip changed while playing. Stop before editing.")
        self.mesh.vertices.foreach_set("co", [n for v in vertices for n in v])
        self.mesh.update()

    def apply(self, coefficients):
        self._set(_face(coefficients).vertices)

    def restore(self):
        self._set(self.base)


def style(shading):
    shading.light = "STUDIO"
    shading.studio_light = "paint.sl"
    shading.color_type = "MATERIAL"
    shading.show_specular_highlight = False
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.cavity_ridge_factor = 0.22
    shading.cavity_valley_factor = 0.65
    shading.show_object_outline = False
    shading.background_type = "WORLD"
