"""Compose an animated README header from the Workbench-independent EEVEE frames.

Run after tools/showcase.py. Requires FFmpeg with drawtext, and Windows fonts
available locally. Only the generated GIF belongs in the repository.
"""

from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from voxwink.demo import sample, PERIOD  # noqa: E402

W, H = 1000, 426
FPS = 16
frames = round(PERIOD * FPS)
filters = []


def box(x, y, w, h, color, extra=""):
    filters.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x{color}:t=fill{extra}")


def text(x, y, size, s, color="EAF3FF", font="segoeuib"):
    filters.append(
        f"drawtext=fontfile='C\\:/Windows/Fonts/{font}.ttf':text='{s}':fontsize={size}:fontcolor=0x{color}:x={x}:y={y}"
    )


box(565, 0, 435, H, "18313C")
for x in range(564, 1000, 42):
    box(x, 0, 1, H, "22424D")
for y in range(0, H, 42):
    box(565, y, 435, 1, "22424D")
for x, y, dx, dy in [(587, 23, 1, 1), (978, 23, -1, 1)]:
    box(x if dx == 1 else x - 20, y, 21, 3, "4DA6A5")
    box(x, y, 3, 20, "4DA6A5")
box(51, 46, 11, 11, "47E7CB")
text(76, 42, 16, "BLENDER   /   FACIAL MOTION", "6EEED1", "CascadiaMono")
text(44, 83, 96, "VoxWink", "F4F8F9")
text(52, 193, 26, "iPhone expressions in Blender", "CBD9E7", "segoeui")
for i, (caption, key, color) in enumerate(
    (
        ("BLINK L", "eyeBlinkLeft", "48E5CD"),
        ("BLINK R", "eyeBlinkRight", "48E5CD"),
        ("JAW", "jawOpen", "FFA557"),
    )
):
    y = 264 + i * 30
    text(54, y - 3, 15, caption, "D6E2F1", "CascadiaMono")
    for k in range(20):
        x = 153 + k * 16
        box(x, y, 12, 10, "2B3C51")
        intervals = []
        start = None
        for n in range(frames + 1):
            on = n < frames and sample(n / FPS)[1][key] >= (k + 0.5) / 20
            if on and start is None:
                start = n
            if not on and start is not None:
                intervals.append(f"between(n,{start},{n - 1})")
                start = None
        if intervals:
            box(x, y, 12, 10, color, ":enable='" + "+".join(intervals) + "'")
text(53, 377, 15, "OFFLINE DEMO   /   CHESTNUTMC V3", "94A7BD", "CascadiaMono")
filters = (
    "[0:v]format=rgba,"
    + ",".join(filters)
    + "[bg];[1:v]scale=436:436:flags=lanczos[face];"
    "[bg][face]overlay=x=564:y=13:format=rgb:shortest=1,split[p][v];"
    "[p]palettegen=stats_mode=full[palette];[v][palette]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
)
Path("docs").mkdir(exist_ok=True)
path = Path("build/banner.filter")
path.write_text(filters, encoding="utf8")
subprocess.run(
    [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c=0x101C2C:s={W}x{H}:r={FPS}:d={PERIOD}",
        "-framerate",
        str(FPS),
        "-i",
        "build/portrait/%03d.png",
        "-/filter_complex",
        str(path),
        "-loop",
        "0",
        "docs/expressions.gif",
    ],
    check=True,
)
