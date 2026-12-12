"""Bind a single editable Blender object. No selection or scene mutations."""

import math
import re

from .chestnut import Chestnut
from .protocol import CHANNELS


def _frame(values):
    """Validate a whole sparse frame before touching any Blender property."""
    if not isinstance(values, dict):
        raise ValueError("Expected a dictionary of facial coefficients")
    frame = {}
    for name in CHANNELS:
        v = values.get(name, 0.0)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1:
            raise ValueError(f"Expected {name} in [0, 1]")
        frame[name] = v
    return frame


# Only remove known namespaces, never match arbitrary substrings. For example,
# "corrective.jawOpen" must not steal the jawOpen channel.
_ALIASES = {name.lower(): name for name in CHANNELS}
for _name in CHANNELS:
    for _side in ("Left", "Right"):
        if _name.endswith(_side):
            _ALIASES[(_name.removesuffix(_side) + _side[0]).lower()] = _name

_PREFIX = re.compile("arkit52|arkit|blendshapes?|bs|face|head")


def _channel(name):
    token = re.sub(r"[.\s_:-]+", "", name.casefold())
    while prefix := _PREFIX.match(token):
        token = token[prefix.end() :]
    return _ALIASES.get(token)


def _shared(mesh):
    return mesh.users - int(mesh.use_fake_user) > 1


def _strips(strips):
    for strip in strips:
        if strip.type == "CLIP":
            yield strip
        elif strip.type == "META":
            yield from _strips(strip.strips)


def _animated_paths(animation):
    """Only inspect the action slot assigned to this datablock (Blender 4.5+)."""
    if not animation:
        return set()
    paths = {driver.data_path for driver in animation.drivers}
    owners = [animation]
    for track in animation.nla_tracks:
        owners.extend(_strips(track.strips))
    for owner in owners:
        if not owner.action or not owner.action_slot:
            continue
        for layer in owner.action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(owner.action_slot)
                if bag:
                    paths.update(curve.data_path for curve in bag.fcurves)
    return paths


class _ShapeKeys:
    label = "ARKit"

    def __init__(self, obj):
        self.mesh = obj.data
        self.keys = keys = self.mesh.shape_keys
        if keys is None or not keys.use_relative:
            raise ValueError("Select a mesh with relative ARKit shape keys")
        if not self.mesh.is_editable or not keys.is_editable or _shared(self.mesh):
            raise ValueError("Make the face mesh local and single-user first")
        if obj.show_only_shape_key:
            raise ValueError("Disable Show Only Shape Key on the face mesh")
        animated = _animated_paths(keys.animation_data)
        self.matches = {}
        numbered = set()
        for key in keys.key_blocks:
            if key == keys.reference_key:
                continue
            channel = _channel(key.name)
            if not channel:
                if re.search(r"\.\d{3,}$", key.name):
                    numbered.add(_channel(key.name.rsplit(".", 1)[0]))
                continue
            if channel in self.matches:
                raise ValueError(f"Multiple shape keys match {channel}; rename one")
            if key.path_from_id("value") in animated or key.is_property_readonly(
                "value"
            ):
                raise ValueError(f"Shape key {key.name} is animated or read-only")
            if key.mute:
                raise ValueError(f"Unmute shape key {key.name} before starting")
            if not math.isfinite(key.value) or not key.slider_min <= 0 < key.slider_max:
                raise ValueError(f"Shape key {key.name} needs zero and positive values")
            self.matches[channel] = (key.name, key.as_pointer(), key.value)
        for channel in self.matches:
            if channel in numbered:
                raise ValueError(f"Rename the numbered duplicate of {channel}")
        if not self.matches:
            raise ValueError(
                "No ARKit keys found; try names like jawOpen or eyeBlink.L"
            )
        self.count = len(self.matches)

    def apply(self, obj, frame):
        if (
            obj.data != self.mesh
            or self.mesh.shape_keys != self.keys
            or _shared(self.mesh)
        ):
            raise ValueError("Face mesh changed; stop editing and rebind")
        # Look up sub-elements again: editing a mesh can invalidate RNA pointers.
        blocks = self.keys.key_blocks
        writes = []
        for channel, (name, pointer, _) in self.matches.items():
            key = blocks.get(name)
            if key is None or key.as_pointer() != pointer:
                raise ValueError("Shape keys changed; rebind the face mesh")
            writes.append((key, min(frame[channel], key.slider_max)))
        for key, value in writes:
            key.value = value

    def restore(self):
        # Blender can reuse a freed RNA pointer immediately after deletion.
        # Skip edited channels instead of restoring into an unrelated key.
        if self.mesh.shape_keys != self.keys:
            return
        blocks = self.keys.key_blocks
        for name, pointer, original in self.matches.values():
            key = blocks.get(name)
            if key is not None and key.as_pointer() == pointer:
                key.value = original


class _Target:
    def __init__(self, obj, adapter):
        self.object = obj
        self.label = adapter.label
        self.count = adapter.count
        self._adapter = adapter

    def apply(self, coefficients):
        if self.object.mode not in {"OBJECT", "POSE"}:
            raise ValueError("Return to Object or Pose Mode and reconnect")
        self._adapter.apply(self.object, _frame(coefficients))

    def restore(self):
        try:
            self._adapter.restore()
        except ReferenceError:
            # The original datablock was removed, e.g. while loading a new file.
            pass


def bind(obj):
    """Snapshot authored values. Call restore() before rebinding or saving."""
    if obj is None or obj.type not in {"MESH", "ARMATURE"}:
        raise ValueError("Select a face mesh or a ChestnutMC armature")
    if not obj.is_editable or obj.mode not in {"OBJECT", "POSE"}:
        raise ValueError("Select an editable target in Object or Pose Mode")
    if obj.type == "ARMATURE":
        adapter = Chestnut(obj, _animated_paths(obj.animation_data))
    else:
        adapter = _ShapeKeys(obj)
    return _Target(obj, adapter)
