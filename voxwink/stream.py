"""A poll-driven local receiver. No threads, files, or network on import."""

from collections import deque
from ipaddress import IPv4Address, IPv4Network
import math
import socket
from statistics import median

from .protocol import CHANNELS, PORT, START_REQUEST, decode_v2

_LAN = tuple(
    IPv4Network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)
_FRESH = 0.05  # A timer tick between phone frames is not a tracking dropout.
_SILENCE = 0.15  # Brief Wi-Fi gaps should not look like blinks.
_RETRY = 2.0
_POLL_BUDGET = 32  # Never let a busy socket take over Blender's main thread.


def _route(phone: str) -> tuple[str, str]:
    """Select one interface without transmitting a probe or resolving DNS."""
    try:
        ip = IPv4Address(phone.strip())
    except (AttributeError, ValueError):
        raise ValueError(
            "Enter the phone's local IPv4 address, not a hostname or URL"
        ) from None
    if not any(ip in net for net in _LAN) or ip.packed[-1] in (0, 255):
        raise ValueError("Use a private IPv4 address not ending in .0 or .255")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect((str(ip), PORT))
        local = probe.getsockname()[0]
    if local == str(ip) or IPv4Address(local).is_loopback:
        raise ValueError("Enter the phone's IP address, not this computer's")
    return str(ip), local


class LiveStream:
    """Receive only from the selected phone's IP. Use on trusted LANs.

    Supply monotonic seconds to poll(). The returned mapping is a snapshot.
    hz counts valid datagrams in the last second, not Blender redraws.
    """

    def __init__(self, phone: str):
        remote, local = _route(phone)
        self._open(local, PORT, (remote, PORT))

    @classmethod
    def _for_loopback(cls, sender_port: int):
        """Exercise real UDP on ephemeral test ports without contacting a LAN."""
        stream = cls.__new__(cls)
        stream._open("127.0.0.1", 0, ("127.0.0.1", sender_port))
        return stream

    def _open(self, local: str, port: int, peer: tuple[str, int]):
        self.local_ip = local
        self._peer = peer
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                self._socket.setsockopt(
                    socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1
                )
            if hasattr(socket, "SIO_UDP_CONNRESET"):
                # An ICMP reply while the phone app is closed is not a fatal error.
                self._socket.ioctl(socket.SIO_UDP_CONNRESET, False)
            self._socket.bind((local, port))
            self._socket.setblocking(False)
        except OSError:
            self._socket.close()
            raise
        self.status = "WAITING"
        self.invalid = 0
        self.hz = 0.0
        self._arrivals = deque(maxlen=512)
        self._retry_at = -math.inf
        self._last_poll = None
        self._last_tracked = -math.inf
        self._values = dict.fromkeys(CHANNELS, 0.0)
        self._baseline = self._values.copy()
        self._samples = deque(maxlen=120)
        self.calibrating = self.calibrated = False

    def close(self):
        """Release UDP immediately; safe to call more than once."""
        self._socket.close()
        self._samples.clear()

    def calibrate(self):
        """Request a new baseline. Keep using the last good one until ready."""
        self.calibrating = True
        self._samples.clear()

    def _sample(self, now, values):
        if (
            max(values["eyeBlinkLeft"], values["eyeBlinkRight"], values["jawOpen"])
            >= 0.35
        ):
            self._samples.clear()
            return
        self._samples.append((now, values))
        while now - self._samples[0][0] > 1.5:
            self._samples.popleft()
        if len(self._samples) < 10 or now - self._samples[0][0] < 0.5:
            return
        self._baseline = {
            key: median(v[key] for _, v in self._samples) for key in CHANNELS
        }
        self._samples.clear()
        self.calibrated = True
        self.calibrating = False

    def _receive(self, now):
        """Skip malformed datagrams; a bad tail cannot erase a valid frame."""
        latest = None
        for _ in range(_POLL_BUDGET):
            try:
                # Read a whole datagram, even on Windows where truncation raises.
                packet, source = self._socket.recvfrom(65535)
            except (BlockingIOError, ConnectionResetError, ConnectionRefusedError):
                break
            if source[0] != self._peer[0]:
                continue
            try:
                latest = decode_v2(packet)
            except ValueError:
                self.invalid += 1
                continue
            self._arrivals.append(now)
        while self._arrivals and now - self._arrivals[0] >= 1:
            self._arrivals.popleft()
        self.hz = float(len(self._arrivals))
        if latest is not None:
            self._retry_at = now + _RETRY
        elif now >= self._retry_at:
            self._retry_at = now + _RETRY
            try:
                self._socket.sendto(START_REQUEST, self._peer)
            except (BlockingIOError, ConnectionResetError, ConnectionRefusedError):
                pass  # A temporarily unavailable phone is retried on the next interval.
        return latest

    def poll(self, now: float) -> dict[str, float]:
        """Consume a bounded batch without blocking; use only its latest valid frame."""
        if not math.isfinite(now) or (
            self._last_poll is not None and now < self._last_poll
        ):
            raise ValueError("Expected monotonic seconds")
        frame = self._receive(now)
        dt = 1 / 60 if self._last_poll is None else now - self._last_poll
        self._last_poll = now
        age = now - self._last_tracked
        if age > _SILENCE:
            self._samples.clear()
        if frame is not None and frame[1]:
            # A fast timer may poll several times between actual phone frames.
            if self.status in ("TRACKING", "HOLD"):
                dt = age
            else:
                dt = max(dt, 1 / 60)
            self.status = "TRACKING"
            self._last_tracked = now
            values = frame[0]
            if self.calibrating:
                self._sample(now, values)
            for key, raw in values.items():
                base = self._baseline[key]
                target = max(0.0, (raw - base) / max(0.1, 1 - base))
                tau = 0.012 if key.startswith("eyeBlink") else 0.035
                self._values[key] += (target - self._values[key]) * (
                    1 - math.exp(-dt / tau)
                )
        elif frame is None and self.status in ("TRACKING", "HOLD") and age <= _SILENCE:
            self.status = "TRACKING" if age <= _FRESH else "HOLD"
        elif frame is not None or self.status != "WAITING":
            self.status = "LOST"
            self._samples.clear()
            fade = math.exp(-dt / 0.12)
            for key in CHANNELS:
                value = self._values[key] * fade
                self._values[key] = 0.0 if value < 1e-5 else value
        return self._values.copy()
