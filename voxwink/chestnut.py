"""ChestnutMC V3 expression retargeting. The rig itself is not distributed.

Compute an entire pose in armature-local units before assigning each facial
control once. No transforms on the head, root, or body; no scene updates here.
"""

from math import isfinite

_SIDES = (("L", "Left", 1), ("R", "Right", -1))
_MOUTH = "meum.control.face.mouth"
_PUPIL = "meum.contorl.face.pupils."  # Spelled this way on the armature.
_CONTROLS = (
    _MOUTH,
    _MOUTH + "_location",
    _MOUTH + ".low",
    _MOUTH + ".up",
    "deformed.face.teeth_up",
    "deformed.face.teeth_low",
) + tuple(
    stem + side
    for side, _, _ in _SIDES
    for stem in (
        _PUPIL,
        "meum.control.face.upper_lid.",
        "meum.control.face.lower_lid.",
        "deformed.face.eye_up_inner.",
        "deformed.face.eye_up_outer.",
        "deformed.face.eye_low_middle.",
        "located.face.eyebrown.",
        "deformed.face.eyebrown_inner.",
        "deformed.face.eyebrown_middle.",
        "deformed.face.eyebrown_outer.",
        _MOUTH + ".",
        "deformed.face.mouth_up.",
        "deformed.face.mouth_low.",
    )
)
_LANDMARKS = (
    "located.face.mouth",
    "deformed.face.eye_up_middle.L",
    "deformed.face.eye_up_middle.R",
    "deformed.face.mouth_up_outer.L",
    "deformed.face.mouth_up_outer.R",
)


def _boost(x, strength):
    """Amplify small movements without changing either endpoint."""
    return x + strength * x * (1 - x)


def _brow(x):
    return _boost(max(0.0, (x - 0.03) / 0.97), 0.4)


def _eyes(pose, raw, v, gaps, brow_gap):
    for side, suffix, sign in _SIDES:
        pupil = pose[_PUPIL + side]
        pupil.x -= (
            sign * 0.025 * (raw["eyeLookOut" + suffix] - raw["eyeLookIn" + suffix])
        )
        pupil.z += 0.018 * (raw["eyeLookUp" + suffix] - raw["eyeLookDown" + suffix])

        blink = raw["eyeBlink" + suffix]
        wide = raw["eyeWide" + suffix]
        squint = v["eyeSquint" + suffix]
        cheek = v["cheekSquint" + suffix]
        gap = gaps[side]
        upper = pose["meum.control.face.upper_lid." + side]
        upper.z += gap * blink - 0.0125 * wide * (1 - blink)
        upper.z += gap * 0.25 * squint * (1 - blink)
        # Native constraint transfers 33% of the lower-lid movement.
        pose["meum.control.face.lower_lid." + side].z -= (
            gap * 0.20 * max(squint, cheek) * (1 - blink) / 0.33
        )
        # Lashes follow the lid endpoints. Leave the center (brow floor) alone.
        weight = gap * (1 - blink) ** 2 * (1 - wide)
        for end in ("inner", "outer"):
            pose[f"deformed.face.eye_up_{end}.{side}"].z += weight * (
                0.025 * squint + 0.035 * cheek
            )
        pose["deformed.face.eye_low_middle." + side].z -= weight * (
            0.035 * squint + 0.060 * cheek
        )

        inner = _brow(raw["browInnerUp"])
        outer = _brow(raw["browOuterUp" + suffix])
        down = _brow(raw["browDown" + suffix])
        parent = pose["located.face.eyebrown." + side]
        parent.x += sign * brow_gap * 0.10 * down
        parent.z += 0.004 * (inner + outer) - 0.012 * down
        start, end = 0.035 * inner, 0.035 * outer + 0.026 * down
        pose["deformed.face.eyebrown_inner." + side].z += start
        pose["deformed.face.eyebrown_outer." + side].z += end
        pose["deformed.face.eyebrown_middle." + side].z += (start + end) / 2


def _closed(raw, v):
    """Close the teeth even when a closed face reports some residual jawOpen."""
    close = raw["mouthClose"]
    if close >= 0.65 or (close >= 0.22 and close >= raw["jawOpen"] + 0.08):
        return True
    if min(v["mouthPressLeft"], v["mouthPressRight"]) >= 0.55:
        return True
    activity = max(
        v[name + suffix]
        for name in ("mouthUpperUp", "mouthLowerDown", "mouthSmile")
        for _, suffix, _ in _SIDES
    )
    return raw["jawOpen"] <= 0.055 and activity <= 0.08


def _occluded(raw, v, jaw):
    # The rig's lip-shrug approximation can also leave no visible aperture.
    # Test it separately: it limits the jaw, not smile-driven lip exposure.
    aperture = 0.0
    lift = 0.75 * jaw * (1 - 0.30 * v["mouthPucker"])
    shrug = (
        0.12 * (v["mouthShrugUpper"] - v["mouthShrugLower"]) * (1 - raw["mouthClose"])
    )
    for _, suffix, _ in _SIDES:
        scale = (1 - v["mouthPress" + suffix]) * (1 - v["mouthClose"])
        top = min(0.42, (lift * 0.35 + 0.18 * v["mouthUpperUp" + suffix]) * scale)
        bottom = min(0.65, (lift * 0.65 + 0.18 * v["mouthLowerDown" + suffix]) * scale)
        aperture += max(0.0, top + bottom + shrug)
    return aperture / 2 <= 0.002


def _mouth(pose, raw, v, width, contacts):
    jaw = _boost(v["jawOpen"], 0.65)
    unsealed = 1 - v["mouthClose"]
    opening = jaw * unsealed * (1 - min(v["mouthPressLeft"], v["mouthPressRight"]))
    ratio = max(
        0.6, 1 + 0.8 * opening - 0.35 * v["mouthFunnel"] - 0.45 * v["mouthPucker"]
    )
    stretch = [
        0.4 * (v["mouthSmile" + suffix] + v["mouthStretch" + suffix])
        for _, suffix, _ in _SIDES
    ]
    total = sum(stretch)
    if total > 2.6 - ratio:
        stretch = [s * (2.6 - ratio) / total for s in stretch]
    pose[_MOUTH].x += (width * ratio - width) / 2
    lateral = v["mouthLeft"] - v["mouthRight"]
    shift = width * 0.4 * (lateral + 0.4 * lateral * (1 - abs(lateral)))
    pose[_MOUTH + "_location"].x += shift

    closed = _closed(raw, v)
    jaw = 0.0 if closed or _occluded(raw, v, jaw) else jaw * unsealed
    uppers, lowers = [], []
    for i, (side, suffix, sign) in enumerate(_SIDES):
        corner = pose[_MOUTH + "." + side]
        smile = v["mouthSmile" + suffix]
        corner.z += width * (0.14 * v["mouthFrown" + suffix] - 0.20 * smile)
        corner.x += width * stretch[i] * sign

        # Opening chiefly lowers the lower lip. Smiling or lifting the upper
        # lip (not merely talking) should reveal the upper teeth.
        free = 1 - v["mouthPress" + suffix]
        scale = 0.0 if closed else free * unsealed
        upper = (
            0.75 * jaw * 0.08 * free
            + (0.18 * v["mouthUpperUp" + suffix] + 0.08 * smile) * scale
        )
        lower = 0.75 * jaw * 0.92 * free + 0.18 * v["mouthLowerDown" + suffix] * scale
        uppers.append(width * upper)
        lowers.append(width * min(0.85, lower))
    up, low = sum(uppers) / 2, sum(lowers) / 2
    pose[_MOUTH + ".up"].z -= up
    pose[_MOUTH + ".low"].z += low
    for i, (side, _, _) in enumerate(_SIDES):
        pose["deformed.face.mouth_up." + side].z += up - uppers[i]
        pose["deformed.face.mouth_low." + side].z += lowers[i] - low

    # These bones are shader coordinates, with local +Z pointing down.
    # Cancel inherited lateral lip movement and move only the lower row.
    for row, distance in (("up", 0.0), ("low", width * 0.75 * 0.82 * jaw)):
        tooth = pose["deformed.face.teeth_" + row]
        tooth.x -= shift
        tooth.z += contacts[row] + distance


class Chestnut:
    label = "ChestnutMC"
    count = len(_CONTROLS)

    def __init__(self, rig, animated):
        if rig.pose is None or rig.data.pose_position != "POSE":
            raise ValueError("Switch the ChestnutMC armature to Pose Position")
        bones = rig.pose.bones
        for name in _CONTROLS + _LANDMARKS:
            if name not in bones:
                raise ValueError(f"Not a compatible ChestnutMC V3 rig: missing {name}")
        for name in _CONTROLS:
            bone = bones[name]
            if bone.path_from_id("location") in animated or bone.is_property_readonly(
                "location"
            ):
                raise ValueError(f"Facial location animated or read-only: {name}")

        self.rig = rig
        self.base = {name: bones[name].location.copy() for name in _CONTROLS}
        self.pointers = {name: bones[name].as_pointer() for name in _CONTROLS}
        self.gaps = {}
        for side, _, _ in _SIDES:
            top = bones["deformed.face.eye_up_middle." + side].head
            bottom = bones["deformed.face.eye_low_middle." + side].head
            self.gaps[side] = (top - bottom).length
        self.width = abs(
            bones["deformed.face.mouth_up_outer.L"].head.x
            - bones["deformed.face.mouth_up_outer.R"].head.x
        )
        self.brow_gap = (
            bones["deformed.face.eyebrown_inner.L"].head.x
            - bones["deformed.face.eyebrown_inner.R"].head.x
        )
        plane = bones["located.face.mouth"].head.z
        self.contacts = {
            row: bones["deformed.face.teeth_" + row].head.z - plane
            for row in ("up", "low")
        }
        if (
            not 0.005 <= self.width <= 0.5
            or not 0.01 < self.brow_gap < 0.5
            or any(not 0.005 <= gap <= 0.12 for gap in self.gaps.values())
            or not all(isfinite(x) for x in self.contacts.values())
        ):
            raise ValueError("Check rig scale and start from an eyes-open neutral pose")

    def apply(self, obj, frame):
        if obj.pose is None or obj.data.pose_position != "POSE":
            raise ValueError("Return the armature to Pose Position")
        bones = obj.pose.bones
        controls = {name: bones.get(name) for name in _CONTROLS}
        if any(
            b is None or b.as_pointer() != self.pointers[n] for n, b in controls.items()
        ):
            raise ValueError("Face controls changed; rebind the armature")
        pose = {name: value.copy() for name, value in self.base.items()}
        filtered = {name: max(0.0, (v - 0.04) / 0.96) for name, v in frame.items()}
        _eyes(pose, frame, filtered, self.gaps, self.brow_gap)
        _mouth(pose, frame, filtered, self.width, self.contacts)
        for name, bone in controls.items():
            bone.location = pose[name]

    def restore(self):
        if self.rig.pose is None:
            return
        bones = self.rig.pose.bones
        for name, original in self.base.items():
            bone = bones.get(name)
            if bone is not None and bone.as_pointer() == self.pointers[name]:
                bone.location = original
