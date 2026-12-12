"""Run in Blender's background mode. No network, external assets or file saves.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python tests/blender_targets.py

Optional: pass a neutral ChestnutMC V3 .blend before --python-exit-code,
then append -- --chestnut and optionally the armature object's name.
"""

import argparse
from pathlib import Path
import random
import sys
import unittest

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from voxwink.protocol import CHANNELS
from voxwink.targets import bind


class ShapeKeys(unittest.TestCase):
    def setUp(self):
        self.mesh = bpy.data.meshes.new("VoxWink test")
        self.mesh.from_pydata([(0, 0, 0)], [], [])
        self.obj = bpy.data.objects.new("VoxWink test", self.mesh)
        bpy.context.scene.collection.objects.link(self.obj)
        self.add_key("Basis")

    def tearDown(self):
        bpy.data.objects.remove(self.obj, do_unlink=True)
        bpy.data.meshes.remove(self.mesh)

    def add_key(self, name, value=0.0):
        key = self.obj.shape_key_add(name=name, from_mix=False)
        key.value = value
        return key

    def test_round_trip(self):
        keys = {n: self.add_key(n, 0.25) for n in CHANNELS}
        corrective = self.add_key("corrective.jawOpen", 0.5)
        target = bind(self.obj)
        self.assertEqual(target.object, self.obj)
        self.assertEqual(target.label, "ARKit")
        self.assertEqual(target.count, 52)
        frame = {name: i / 52 for i, name in enumerate(CHANNELS)}
        target.apply(frame)
        for name, key in keys.items():
            self.assertAlmostEqual(key.value, frame[name])
        target.apply({"eyeBlinkLeft": 1})
        self.assertEqual(keys["eyeBlinkLeft"].value, 1)
        self.assertEqual(keys["eyeBlinkRight"].value, 0)
        self.assertEqual(corrective.value, 0.5)
        target.restore()
        target.restore()
        self.assertTrue(all(k.value == 0.25 for k in keys.values()))

    def test_aliases_and_evaluated_mesh(self):
        left = self.add_key("Face:ARKit_eye_blink.L")
        right = self.add_key("BlendShapes.EyeBlink_R")
        jaw = self.add_key("BS_JAW_OPEN")
        jaw.data[0].co.z = 2
        jaw.slider_max = 0.75
        target = bind(self.obj)
        self.assertEqual(target.count, 3)
        target.apply({"eyeBlinkLeft": 1, "jawOpen": 1})
        self.assertEqual(left.value, 1)
        self.assertEqual(right.value, 0)
        self.assertEqual(jaw.value, 0.75)
        bpy.context.view_layer.update()
        evaluated = self.obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        self.assertAlmostEqual(evaluated.data.vertices[0].co.z, 1.5)
        target.restore()
        self.assertEqual(jaw.value, 0)

    def test_unrecognized_and_duplicate(self):
        self.add_key("myCorrective.eyeBlinkLeft")
        with self.assertRaisesRegex(ValueError, "No ARKit"):
            bind(self.obj)
        self.add_key("eyeBlinkLeft")
        other = self.add_key("eyeBlink.L")
        with self.assertRaisesRegex(ValueError, "Multiple"):
            bind(self.obj)
        other.name = "eyeBlinkLeft.001"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            bind(self.obj)

    def test_unsupported_data(self):
        with self.assertRaises(ValueError):
            bind(None)
        key = self.add_key("jawOpen")
        keys = self.mesh.shape_keys
        keys.use_relative = False
        with self.assertRaisesRegex(ValueError, "relative"):
            bind(self.obj)
        keys.use_relative = True
        key.mute = True
        with self.assertRaisesRegex(ValueError, "Unmute"):
            bind(self.obj)
        key.mute = False
        key.slider_min = 0.25
        with self.assertRaisesRegex(ValueError, "zero"):
            bind(self.obj)

    def test_no_partial_writes(self):
        key = self.add_key("jawOpen", 0.25)
        second = self.add_key("eyeBlink.L", 0.5)
        target = bind(self.obj)
        for bad in (-1, 1.5, float("nan"), float("inf"), True, "0.4"):
            with self.assertRaises(ValueError):
                target.apply({"jawOpen": 1, "eyeBlinkLeft": bad})
            self.assertEqual(key.value, 0.25)
        target.apply({"eyeBlinkLeft": 1})
        second.name = "renamed"
        with self.assertRaisesRegex(ValueError, "changed"):
            target.apply({"jawOpen": 1})
        self.assertEqual(key.value, 0)
        target.restore()
        self.assertEqual(key.value, 0.25)
        # A renamed channel is no longer safe to write.
        self.assertEqual(second.value, 1.0)

    def test_deleted_key_does_not_redirect_restoration(self):
        original = self.add_key("jawOpen", 0.25)
        target = bind(self.obj)
        target.apply({"jawOpen": 1})
        self.obj.shape_key_remove(original)
        replacement = self.add_key("unrelated", 0.5)
        with self.assertRaisesRegex(ValueError, "changed"):
            target.apply({"jawOpen": 1})
        target.restore()
        self.assertEqual(replacement.value, 0.5)
        self.obj.shape_key_clear()
        target.restore()

    def test_shared_mesh(self):
        self.add_key("jawOpen")
        other = self.obj.copy()
        try:
            with self.assertRaisesRegex(ValueError, "single-user"):
                bind(self.obj)
        finally:
            bpy.data.objects.remove(other)

    def test_drivers(self):
        key = self.add_key("jawOpen")
        key.driver_add("value")
        with self.assertRaisesRegex(ValueError, "animated"):
            bind(self.obj)

    def test_action_and_nla(self):
        key = self.add_key("jawOpen")
        other = self.add_key("unrelated")
        other.keyframe_insert(data_path="value", frame=1)
        self.assertEqual(bind(self.obj).count, 1)
        key.keyframe_insert(data_path="value", frame=1)
        with self.assertRaisesRegex(ValueError, "animated"):
            bind(self.obj)
        animation = self.mesh.shape_keys.animation_data
        animation.nla_tracks.new().strips.new("test", 1, animation.action)
        animation.action = None
        with self.assertRaisesRegex(ValueError, "animated"):
            bind(self.obj)


class ChestnutRig(unittest.TestCase):
    def setUp(self):
        self.rig = bpy.data.objects[options.chestnut]
        bpy.context.view_layer.update()
        self.bones = self.rig.pose.bones
        self.before = {b.name: b.matrix_basis.copy() for b in self.bones}
        self.target = bind(self.rig)
        self.assertEqual(self.target.label, "ChestnutMC")
        self.assertEqual(self.target.count, 32)

    def tearDown(self):
        self.target.restore()
        bpy.context.view_layer.update()
        for b in self.bones:
            self.assertEqual(b.matrix_basis, self.before[b.name], b.name)

    def point(self, name):
        return self.bones["deformed.face." + name].head.copy()

    def apply(self, **values):
        self.target.apply(values)
        bpy.context.view_layer.update()
        for bone in self.bones:
            if ".face." not in bone.name:
                self.assertEqual(bone.matrix_basis, self.before[bone.name], bone.name)

    def test_eyes_and_brow_gather(self):
        self.apply()
        gap = self.point("eyebrown_inner.L").x - self.point("eyebrown_inner.R").x
        eye = self.point("eye_up_middle.R")
        self.apply(eyeBlinkLeft=1)
        self.assertAlmostEqual(
            self.point("eye_up_middle.L").z, self.point("eye_low_middle.L").z, places=5
        )
        self.assertEqual(self.point("eye_up_middle.R"), eye)
        self.apply(browDownLeft=1, browDownRight=1)
        narrowed = self.point("eyebrown_inner.L").x - self.point("eyebrown_inner.R").x
        self.assertAlmostEqual(narrowed, gap * 0.8, places=5)

    def test_teeth_and_lips(self):
        self.apply(jawOpen=0.12, mouthClose=0.3)
        top = self.point("teeth_up")
        self.assertAlmostEqual(top.z, self.point("teeth_low").z, places=5)
        self.assertAlmostEqual(
            self.point("mouth_up.middle").z, self.point("mouth_low.middle").z, places=5
        )
        self.apply(jawOpen=1, mouthLeft=0.8)
        self.assertAlmostEqual(top.x, self.point("teeth_up").x, places=5)
        self.assertAlmostEqual(top.z, self.point("teeth_up").z, places=5)
        self.assertLess(self.point("teeth_low").z, top.z)
        upper = self.point("mouth_up.middle").z
        self.apply(jawOpen=1, mouthSmileLeft=1, mouthSmileRight=1)
        self.assertGreater(self.point("mouth_up.middle").z, upper)

    def test_repeated_pose_has_no_drift(self):
        rng = random.Random(36)
        for _ in range(24):
            frame = {name: rng.random() for name in CHANNELS}
            self.apply(**frame)
            first = {b.name: b.matrix_basis.copy() for b in self.bones}
            self.apply(**frame)
            for b in self.bones:
                self.assertEqual(b.matrix_basis, first[b.name], b.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chestnut", nargs="?", const="ChestnutMC_Rig_V3")
    options = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    loader = unittest.defaultTestLoader
    suite = loader.loadTestsFromTestCase(ShapeKeys)
    if options.chestnut:
        suite.addTests(loader.loadTestsFromTestCase(ChestnutRig))
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("Target tests failed")
