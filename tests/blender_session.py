"""Integration checks in an isolated Blender process, not a phone recording."""

from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import voxwink
from voxwink import session, ui
from voxwink.protocol import WIRE_NAMES, START_REQUEST
from voxwink.stream import LiveStream


def select(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.context.view_layer.update()


def send(sender, addr, **overrides):
    data = dict.fromkeys(WIRE_NAMES, 0)
    data.update(overrides)
    packet = (
        "|".join(f"{k}&{v}" for k, v in data.items()) + "|trackingStatus&1|"
    ).encode()
    sender.sendto(packet, addr)


class SessionChecks(unittest.TestCase):
    def setUp(self):
        self.obj = bpy.data.objects["Cube"]
        select(self.obj)
        self.obj.shape_key_add(name="Basis")
        self.key = self.obj.shape_key_add(name="jawOpen")
        self.key.value = 0.24
        self.key.data[0].co[2] += 1
        self.before = self.key.value
        self.scene = bpy.context.scene

    def tearDown(self):
        bpy.ops.voxwink.back()
        self.obj.shape_key_clear()
        self.assertIsNone(session.current)
        self.assertFalse(bpy.app.timers.is_registered(session._tick))

    def test_stop_and_duplicate(self):
        self.assertEqual(bpy.ops.voxwink.start(mode="DEMO"), {"FINISHED"})
        self.assertFalse(bpy.ops.voxwink.start.poll())
        state = session.current
        state.update(state.start + 3.5)
        self.assertGreater(self.key.value, 0.8)
        self.assertIsNone(self.obj.data.shape_keys.animation_data)
        bpy.ops.voxwink.stop()
        self.assertEqual(self.key.value, self.before)

    def test_save_restores_before_serialization(self):
        bpy.ops.voxwink.start(mode="DEMO")
        state = session.current
        state.update(state.start + 3.5)
        self.assertGreater(self.key.value, 0.8)
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "pose.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
            self.assertIsNone(session.current)
            self.assertEqual(self.key.value, self.before)
            with bpy.data.libraries.load(path, link=False) as (_, dest):
                dest.objects = ["Cube"]
            copy = dest.objects[0]
            self.assertEqual(
                copy.data.shape_keys.key_blocks["jawOpen"].value, self.before
            )
            bpy.data.objects.remove(copy, do_unlink=True)

    def test_pip_round_trip(self):
        area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
        distance = area.spaces.active.region_3d.view_distance
        for _ in range(2):
            with bpy.context.temp_override(area=area):
                self.assertEqual(bpy.ops.voxwink.start(mode="PIP"), {"FINISHED"})
                active = session.current
                self.assertNotEqual(bpy.context.scene, self.scene)
                self.assertEqual(active.target.label, "Pip")
                active.update(active.start + 1.4)
                self.assertNotEqual(
                    [v.co for v in active.target.mesh.vertices], active.target.base
                )
                bpy.ops.voxwink.back()
                self.assertEqual(
                    [v.co for v in active.target.mesh.vertices], active.target.base
                )
                self.assertEqual(bpy.context.scene, self.scene)
                self.assertAlmostEqual(
                    area.spaces.active.region_3d.view_distance, distance
                )
        self.assertEqual(len([s for s in bpy.data.scenes if ui.pip.find(s)]), 1)

    def test_selection_beats_example(self):
        other, fox = ui.pip.create()
        self.scene.collection.objects.link(fox)
        try:
            bpy.ops.voxwink.start(mode="DEMO")
            self.assertEqual(session.current.target.label, "ARKit")
        finally:
            self.scene.collection.objects.unlink(fox)
            bpy.data.scenes.remove(other)

    def test_guard_offline(self):
        prefs = bpy.context.preferences.system
        old = prefs.use_online_access
        try:
            prefs.use_online_access = False
            with patch.object(session, "LiveStream") as create:
                self.assertEqual(bpy.ops.voxwink.start(mode="LIVE"), {"CANCELLED"})
                create.assert_not_called()
        finally:
            prefs.use_online_access = old

    def test_live_round_trip(self):
        prefs = bpy.context.preferences.system
        old = prefs.use_online_access
        try:
            prefs.use_online_access = True
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                sender.bind(("127.0.0.1", 0))
                sender.settimeout(1)
                source = LiveStream._for_loopback(sender.getsockname()[1])
                with patch.object(session, "LiveStream", return_value=source):
                    self.assertEqual(bpy.ops.voxwink.start(mode="LIVE"), {"FINISHED"})
                live = session.current
                start = live.start
                live.update(start)
                self.assertEqual(self.key.value, self.before)
                request, addr = sender.recvfrom(1024)
                self.assertEqual(request, START_REQUEST)
                bpy.ops.voxwink.calibrate()
                for i in range(1, 46):
                    send(sender, addr, jawOpen=10)
                    live.update(start + i / 60)
                self.assertTrue(source.calibrated)
                self.assertLess(self.key.value, 0.01)
                for i in range(46, 70):
                    send(sender, addr, jawOpen=95)
                    live.update(start + i / 60)
                self.assertGreater(self.key.value, 0.9)
                bpy.context.view_layer.update()
                evaluated = self.obj.evaluated_get(
                    bpy.context.evaluated_depsgraph_get()
                )
                self.assertGreater(
                    evaluated.data.vertices[0].co[2] - self.obj.data.vertices[0].co[2],
                    0.9,
                )
                for i in range(70, 160):
                    live.update(start + i / 60)
                self.assertEqual(source.status, "LOST")
                self.assertLess(self.key.value, 0.001)
                send(sender, addr, jawOpen=95)
                live.update(start + 3)
                self.assertEqual(source.status, "TRACKING")
                self.assertGreater(self.key.value, 0.9)
                bpy.ops.voxwink.stop()
                self.assertEqual(self.key.value, self.before)
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as check:
                    check.bind(addr)
        finally:
            prefs.use_online_access = old


def run():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run in a factory background session without a file")
    voxwink.register()
    voxwink.unregister()
    voxwink.register()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(SessionChecks)
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise RuntimeError("Integration checks failed")
    finally:
        voxwink.unregister()
    assert all(session.stop_before_change not in group for group in session.handlers())


run()
