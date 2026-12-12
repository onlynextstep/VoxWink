"""Synthetic gestures. Both demo and live feed the same target interface."""

import math

from .protocol import CHANNELS

# Peaks are intentionally held long enough to read in a tiny preview.
_STOPS = (
    (0, "Ready", {}),
    (
        0.4,
        "Glance",
        {"eyeLookOutLeft": 0.8, "eyeLookInRight": 0.8, "browOuterUpLeft": 0.9},
    ),
    (
        0.9,
        "Glance",
        {"eyeLookOutLeft": 0.8, "eyeLookInRight": 0.8, "browOuterUpLeft": 0.9},
    ),
    (
        1.14,
        "Wink",
        {
            "eyeBlinkLeft": 1,
            "mouthSmileLeft": 1,
            "browOuterUpRight": 0.8,
            "jawOpen": 0.22,
        },
    ),
    (
        1.65,
        "Wink",
        {
            "eyeBlinkLeft": 1,
            "mouthSmileLeft": 1,
            "browOuterUpRight": 0.8,
            "jawOpen": 0.22,
        },
    ),
    (1.95, "Ready", {}),
    (
        2.3,
        "Frown",
        {
            "browDownLeft": 1,
            "browDownRight": 1,
            "mouthRight": 0.8,
            "mouthFrownRight": 1,
            "eyeSquintLeft": 0.75,
            "eyeSquintRight": 0.75,
        },
    ),
    (
        2.85,
        "Frown",
        {
            "browDownLeft": 1,
            "browDownRight": 1,
            "mouthRight": 0.8,
            "mouthFrownRight": 1,
            "eyeSquintLeft": 0.75,
            "eyeSquintRight": 0.75,
        },
    ),
    (3.04, "Blink", {"eyeBlinkLeft": 1, "eyeBlinkRight": 1}),
    (
        3.26,
        "Surprise",
        {
            "eyeWideLeft": 0.95,
            "eyeWideRight": 0.95,
            "browInnerUp": 1,
            "jawOpen": 0.92,
            "mouthFunnel": 0.92,
        },
    ),
    (
        3.85,
        "Surprise",
        {
            "eyeWideLeft": 0.95,
            "eyeWideRight": 0.95,
            "browInnerUp": 1,
            "jawOpen": 0.92,
            "mouthFunnel": 0.92,
        },
    ),
    (4.09, "Talk", {"mouthClose": 1}),
    (4.34, "Talk", {"jawOpen": 0.69, "mouthSmileLeft": 0.55, "mouthSmileRight": 0.55}),
    (4.57, "Talk", {"jawOpen": 0.21, "mouthPucker": 0.93}),
    (4.79, "Talk", {"jawOpen": 0.49, "mouthLeft": 0.61, "browOuterUpRight": 0.75}),
    (4.99, "Talk", {"mouthClose": 1}),
    (
        5.27,
        "Smile",
        {
            "jawOpen": 0.47,
            "mouthSmileLeft": 1,
            "mouthSmileRight": 1,
            "cheekSquintLeft": 0.75,
            "cheekSquintRight": 0.75,
            "eyeSquintLeft": 0.45,
            "eyeSquintRight": 0.45,
        },
    ),
    (
        5.89,
        "Smile",
        {
            "jawOpen": 0.47,
            "mouthSmileLeft": 1,
            "mouthSmileRight": 1,
            "cheekSquintLeft": 0.75,
            "cheekSquintRight": 0.75,
            "eyeSquintLeft": 0.45,
            "eyeSquintRight": 0.45,
        },
    ),
    (6.17, "Ready", {}),
    (6.5, "Ready", {}),
)
PERIOD = _STOPS[-1][0]


def sample(seconds):
    """Get a caption and 52 normalized weights at a point along the loop."""
    t = seconds % PERIOD
    for (a, first, start), (b, last, end) in zip(_STOPS, _STOPS[1:]):
        if t <= b:
            f = (1 - math.cos(math.pi * (t - a) / (b - a))) * 0.5
            return (first if f < 0.5 else last), {
                k: start.get(k, 0) * (1 - f) + end.get(k, 0) * f for k in CHANNELS
            }
    raise ValueError("Invalid demo time")
