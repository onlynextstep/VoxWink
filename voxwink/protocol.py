"""iFacialMocap v2 datagrams, independent of Blender and the network."""

import math

# Protocol constant published at https://www.ifacialmocap.com/for-developer/
PORT = 49983
START_REQUEST = (
    b"iFacialMocap_sahuasouryya9218sauhuiayeta91555dy3719|sendDataVersion=v2"
)
MAX_PACKET = 8192

_PAIRED = (
    "eyeBlink eyeLookDown eyeLookIn eyeLookOut eyeLookUp eyeSquint "
    "eyeWide browDown browOuterUp cheekSquint noseSneer mouthSmile "
    "mouthFrown mouthDimple mouthStretch mouthPress mouthLowerDown mouthUpperUp"
).split()
_SINGLE = (
    "jawForward jawLeft jawRight jawOpen mouthClose mouthFunnel "
    "mouthPucker mouthLeft mouthRight mouthRollLower mouthRollUpper "
    "mouthShrugLower mouthShrugUpper browInnerUp cheekPuff tongueOut"
).split()
WIRE_NAMES = {
    f"{name}_{short}": name + full
    for name in _PAIRED
    for short, full in (("L", "Left"), ("R", "Right"))
}
WIRE_NAMES.update({name: name for name in _SINGLE})
CHANNELS = tuple(sorted(WIRE_NAMES.values()))


def _number(text: str) -> float:
    if not text or len(text) > 32 or "_" in text:
        raise ValueError("Invalid number")
    try:
        value = float(text)
    except ValueError:
        raise ValueError("Invalid number") from None
    if not math.isfinite(value):
        raise ValueError("Non-finite number")
    return value


def decode_v2(packet: bytes) -> tuple[dict[str, float], bool]:
    """Return all 52 normalized coefficients and whether tracking is active.

    Some senders omit trackingStatus. Infer tracking only for a complete,
    valid frame in that case. Head and eye metadata never drive the rig.
    """
    if not packet or len(packet) > MAX_PACKET or packet.count(b"|") > 128:
        raise ValueError("Invalid packet size")
    fields = {}
    metadata = set()
    for token in packet.decode("utf-8").strip().split("|"):
        if not token:
            continue
        name, separator, raw = token.partition("&")
        if separator:
            if not name or name in fields or "#" in name:
                raise ValueError("Invalid or duplicate field")
            fields[name] = _number(raw)
            continue
        name, _, raw = token.removeprefix("=").partition("#")
        size = {"head": 6, "leftEye": 3, "rightEye": 3}.get(name)
        if not size or name in metadata or raw.count(",") != size - 1:
            raise ValueError("Invalid metadata")
        values = [_number(item) for item in raw.split(",")]
        if name == "head" and any(abs(angle) > 360 for angle in values[:3]):
            raise ValueError("Invalid head rotation")
        metadata.add(name)

    tracking = fields.get("trackingStatus", 1)
    if tracking not in (0, 1):
        raise ValueError("Invalid tracking status")
    if not WIRE_NAMES.keys() <= fields.keys():
        raise ValueError("Missing expression channels")
    if any(not 0 <= fields[name] <= 100 for name in WIRE_NAMES):
        raise ValueError("Expression outside 0..100")
    return {key: fields[name] / 100 for name, key in WIRE_NAMES.items()}, bool(tracking)
