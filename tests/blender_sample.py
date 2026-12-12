"""Optional end-to-end: cached sample, real loopback socket, actual V3 bones."""

from pathlib import Path
import socket
import sys
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sample
import stage
import voxwink
from voxwink import session
from voxwink.protocol import START_REQUEST, WIRE_NAMES
from voxwink.stream import LiveStream


def run():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh factory scene")
    rig = stage.build(*sample.prepare(sample.cache()))
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.context.view_layer.update()
    bones = rig.pose.bones
    initial = {b.name: b.matrix_basis.copy() for b in bones}
    bpy.context.preferences.system.use_online_access = True
    voxwink.register()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            sender.bind(("127.0.0.1", 0))
            sender.settimeout(2)
            source = LiveStream._for_loopback(sender.getsockname()[1])
            with patch.object(session, "LiveStream", return_value=source):
                assert bpy.ops.voxwink.start(mode="LIVE") == {"FINISHED"}
            state = session.current
            state.update(state.start)
            request, addr = sender.recvfrom(256)
            assert request == START_REQUEST and source.status == "WAITING"
            reference = bones["deformed.face.teeth_low"].head.z
            n = 0

            def drive(count, **expression):
                nonlocal n
                fields = dict.fromkeys(WIRE_NAMES, 0)
                fields.update(expression)
                packet = (
                    "|".join(f"{key}&{value}" for key, value in fields.items())
                    + "|trackingStatus&1|=head#15,20,10,0,0,0|"
                ).encode()
                for _ in range(count):
                    n += 1
                    sender.sendto(packet, addr)
                    state.update(state.start + n / 60)
                    bpy.context.view_layer.update()
                    assert bones["control.head"].matrix_basis == initial["control.head"]

            bpy.ops.voxwink.calibrate()
            drive(40)
            assert source.calibrated
            drive(30, eyeBlink_L=100, jawOpen=90, browDown_R=75, mouthLeft=70)
            assert bones["deformed.face.teeth_low"].head.z < reference - 0.01

            def gap(side):
                return (
                    bones["deformed.face.eye_up_middle." + side].head.z
                    - bones["deformed.face.eye_low_middle." + side].head.z
                )

            assert gap("L") < 0.001 and gap("R") > 0.01
            assert source.invalid == 0 and source.status == "TRACKING"
            state.update(state.start + 3)
            bpy.context.view_layer.update()
            assert source.status == "LOST" and gap("L") > 0.01
            bpy.ops.voxwink.stop()
            assert all(b.matrix_basis == initial[b.name] for b in bones)
            print("PASS: loopback v2 > calibration > wink + jaw > loss > V3 restored")
    finally:
        voxwink.unregister()


run()
