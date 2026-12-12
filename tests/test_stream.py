"""Pure Python and loopback integration tests. No phone or Blender needed."""

import math
import random
import socket
import unittest
from unittest.mock import patch

from voxwink.protocol import CHANNELS, PORT, START_REQUEST, WIRE_NAMES, decode_v2
from voxwink.stream import LiveStream


def packet(tracking=1, metadata="=head#0,0,0,0,0,0|", **changes):
    values = dict.fromkeys(WIRE_NAMES, 0)
    values.update(changes)
    if tracking is not None:
        values["trackingStatus"] = tracking
    return (
        "".join(f"{key}&{value}|" for key, value in values.items()) + metadata
    ).encode()


class ProtocolTests(unittest.TestCase):
    def test_complete_frame_with_unknown_numeric_metadata(self):
        values, tracking = decode_v2(packet(jawOpen=52.5, eyeBlink_L=100, extra=42))
        self.assertEqual(len(CHANNELS), 52)
        self.assertEqual(len(set(CHANNELS)), 52)
        self.assertEqual(set(values), set(CHANNELS))
        self.assertEqual(values["jawOpen"], 0.525)
        self.assertEqual(values["eyeBlinkLeft"], 1.0)
        self.assertEqual(values["eyeBlinkRight"], 0.0)
        self.assertTrue(tracking)

    def test_optional_metadata_and_tracking(self):
        for metadata in ("", "head#1,2,3,4,5,6|", "=leftEye#1,2,3|rightEye#0,0,0|"):
            for tracking in (None, 1, 0):
                _, tracked = decode_v2(packet(tracking=tracking, metadata=metadata))
                self.assertEqual(tracked, tracking != 0)

    def test_bad_frames_are_rejected_as_a_unit(self):
        for data in (
            b"",
            b"x" * 8193,
            b"\xff",
            packet() + b"|" * 129,
            packet() + b"jawOpen&1",
            packet() + b"=head#0,0,0,0,0,0",
            packet() + b"rightEye#nan,1,0",
            packet() + b"leftEye#1,2",
            packet(jawOpen=-1),
            packet(eyeLookIn_L=100.1),
            packet(tracking=-1),
            packet(jawOpen="NaN"),
            packet(jawOpen="inf"),
            packet(jawOpen="1e400"),
            packet(jawOpen="3_0"),
            packet(metadata="unexpected|"),
            packet(metadata="=head#999,0,0,0,0,0|"),
            packet(tracking=None).replace(b"jawOpen&0|", b""),
        ):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                decode_v2(data)


class RoutingTests(unittest.TestCase):
    @patch("voxwink.stream.socket.socket")
    def test_reject_non_lan_and_common_broadcast_addresses_without_io(self, create):
        for ip in (
            "",
            "localhost",
            "::1",
            "127.0.0.1",
            "0.0.0.0",
            "255.255.255.255",
            "169.254.2.3",
            "224.0.0.1",
            "192.0.2.1",
            "172.32.0.1",
            "100.64.0.1",
            "10.2.3.0",
            "172.31.0.255",
            "10.2.3.4:1234",
        ):
            with self.subTest(ip=ip), self.assertRaises(ValueError):
                LiveStream(ip)
        create.assert_not_called()

    @patch("voxwink.stream.socket.socket")
    def test_route_selects_one_interface_and_rejects_self(self, create):
        probe = create.return_value.__enter__.return_value
        probe.getsockname.return_value = ("10.2.3.4", 42)
        with self.assertRaises(ValueError):
            LiveStream("10.2.3.4")
        stream = LiveStream(" 10.2.3.5 ")
        self.addCleanup(stream.close)
        probe.connect.assert_called_with(("10.2.3.5", PORT))
        self.assertEqual(stream.local_ip, "10.2.3.4")
        receiver = create.return_value
        receiver.bind.assert_called_once_with((stream.local_ip, PORT))
        receiver.setblocking.assert_called_once_with(False)
        receiver.recvfrom.side_effect = [
            (packet(jawOpen=100), ("10.2.3.6", 42)),
            BlockingIOError(),
        ]
        self.assertEqual(stream.poll(0)["jawOpen"], 0.0)
        self.assertEqual(stream.hz, 0.0)

    @patch("voxwink.stream.socket.socket")
    def test_bind_failure_does_not_leak_socket(self, create):
        create.return_value.__enter__.return_value.getsockname.return_value = (
            "10.2.3.4",
            42,
        )
        create.return_value.bind.side_effect = OSError("Port in use")
        with self.assertRaises(OSError):
            LiveStream("10.2.3.5")
        create.return_value.close.assert_called_once()

    @patch("voxwink.stream.socket.socket")
    def test_busy_socket_cannot_starve_the_timer(self, create):
        create.return_value.__enter__.return_value.getsockname.return_value = (
            "10.2.3.4",
            42,
        )
        create.return_value.recvfrom.return_value = (
            packet(jawOpen=70),
            ("10.2.3.5", 42),
        )
        stream = LiveStream("10.2.3.5")
        self.addCleanup(stream.close)
        with patch("voxwink.stream._POLL_BUDGET", 4):
            self.assertGreater(stream.poll(0.1)["jawOpen"], 0)
        self.assertEqual(create.return_value.recvfrom.call_count, 4)


class StreamTests(unittest.TestCase):
    """Exercise actual IPv4 datagrams with a deterministic application clock."""

    def setUp(self):
        self.phone = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(self.phone.close)
        self.phone.bind(("127.0.0.1", 0))
        self.phone.settimeout(1)
        self.stream = LiveStream._for_loopback(self.phone.getsockname()[1])
        self.addCleanup(self.stream.close)
        self.assertEqual(self.stream.poll(0), dict.fromkeys(CHANNELS, 0.0))
        request, self.addr = self.phone.recvfrom(1024)
        self.assertEqual(request, START_REQUEST)
        self.assertEqual(self.stream.status, "WAITING")

    def send(self, now, *datagrams):
        for data in datagrams:
            self.phone.sendto(data, self.addr)
        return self.stream.poll(now)

    def test_request_rate_silence_and_recovery(self):
        self.stream.poll(1.9)
        self.phone.setblocking(False)
        with self.assertRaises(BlockingIOError):
            self.phone.recvfrom(1024)
        self.phone.settimeout(1)
        self.stream.poll(2.1)
        self.assertEqual(self.phone.recvfrom(1024)[0], START_REQUEST)
        first = self.send(2.2, packet(jawOpen=100))
        self.assertGreater(first["jawOpen"], 0.9)
        self.assertEqual(self.stream.status, "TRACKING")
        self.assertEqual(self.stream.poll(2.3), first)
        self.assertEqual(self.stream.status, "HOLD")
        self.assertLess(self.stream.poll(2.4)["jawOpen"], first["jawOpen"])
        self.assertEqual(self.stream.status, "LOST")
        self.assertEqual(self.stream.poll(5)["jawOpen"], 0.0)
        self.assertEqual(self.stream.hz, 0.0)
        self.assertGreater(self.send(5.1, packet(mouthLeft=50))["mouthLeft"], 0.45)
        self.assertEqual(self.stream.status, "TRACKING")
        self.assertEqual(self.stream.hz, 1.0)

    def test_latest_valid_frame_wins_and_malformed_packets_do_not_extend_tracking(self):
        values = self.send(
            0.1, packet(jawOpen=100), packet(jawOpen=0), b"bad", b"x" * 9000
        )
        self.assertEqual(values["jawOpen"], 0)
        self.assertEqual(self.stream.invalid, 2)
        self.assertEqual(self.stream.hz, 2.0)
        self.send(0.3, packet(eyeBlink_L="nan"))
        self.assertEqual(self.stream.status, "LOST")

    def test_explicit_loss_overrides_recent_good_frame(self):
        values = self.send(0.1, packet(eyeBlink_L=100))
        lost = self.send(0.12, packet(tracking=0, eyeBlink_L=100))
        self.assertEqual(self.stream.status, "LOST")
        self.assertLess(lost["eyeBlinkLeft"], values["eyeBlinkLeft"])
        self.stream.poll(0.13)
        self.assertEqual(self.stream.status, "LOST")

    def test_calibration_rejects_blinks_and_requires_continuous_input(self):
        for n in range(1, 41):
            values = self.send(n / 60, packet(jawOpen=20))
        self.assertFalse(self.stream.calibrated)
        self.assertAlmostEqual(values["jawOpen"], 0.2)
        self.stream.calibrate()
        for n in range(41, 81):
            self.send(n / 60, packet(eyeBlink_R=100))
        self.assertTrue(self.stream.calibrating)
        for n in range(81, 100):
            self.send(n / 60, packet(jawOpen=20))
        self.send(2, packet(jawOpen=20))
        self.assertTrue(self.stream.calibrating)
        for n in range(1, 61):
            values = self.send(2 + n / 60, packet(jawOpen=20))
        self.assertTrue(self.stream.calibrated)
        self.assertFalse(self.stream.calibrating)
        self.assertLess(values["jawOpen"], 0.0001)
        for n in range(1, 61):
            values = self.send(3 + n / 60, packet(jawOpen=60))
        self.assertAlmostEqual(values["jawOpen"], 0.5)

    def test_blinks_are_fast_and_snapshots_are_independent(self):
        self.stream.poll(0.014)
        values = self.send(1 / 60, packet(eyeBlink_R=100, jawOpen=100))
        self.assertGreater(values["eyeBlinkRight"], values["jawOpen"])
        values.clear()
        self.assertEqual(len(self.stream.poll(0.02)), 52)

    def test_fast_polling_neither_dampens_expressions_nor_flickers_status(self):
        for n in range(1, 6):
            self.stream.poll(n / 30 - 0.001)
            if n > 1:
                self.assertEqual(self.stream.status, "TRACKING")
            values = self.send(n / 30, packet(jawOpen=100))
        self.assertGreater(values["jawOpen"], 0.98)
        self.stream.poll(5 / 30 + 0.07)
        self.assertEqual(self.stream.status, "HOLD")

    def test_normalized_output_stays_bounded(self):
        rng = random.Random(7)
        for n in range(1, 201):
            data = packet(**{name: rng.randrange(101) for name in WIRE_NAMES})
            values = self.send(n / 30, data)
            self.assertTrue(all(0 <= v <= 1 for v in values.values()))

    def test_invalid_time_and_idempotent_close(self):
        for now in (math.inf, math.nan, -1):
            with self.assertRaises(ValueError):
                self.stream.poll(now)
        self.stream.close()
        self.stream.close()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as reuse:
            reuse.bind(self.addr)


if __name__ == "__main__":
    unittest.main()
