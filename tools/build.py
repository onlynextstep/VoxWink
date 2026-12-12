"""Build two reproducible archives from explicit, audited allowlists."""

from hashlib import sha256
from pathlib import Path
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "voxwink"
DIST = ROOT / "dist"
ADDON = (
    "__init__.py",
    "blender_manifest.toml",
    "chestnut.py",
    "demo.py",
    "pip.py",
    "protocol.py",
    "session.py",
    "stream.py",
    "targets.py",
    "ui.py",
)
GUIDES = ("LICENSE", "NOTICE.md", "README.md", "README.zh-CN.md", "requirements.txt")
START = ("Try VoxWink.cmd", "preview.py", "sample.py", "stage.py")
VERSION = tomllib.loads((PACKAGE / "blender_manifest.toml").read_text("utf-8"))[
    "version"
]


def archive(name, files):
    path = DIST / name
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for entry, src in sorted(files.items()):
            p = src.resolve(strict=True)
            if not p.is_relative_to(ROOT) or src.is_symlink() or not p.is_file():
                raise ValueError("Invalid source: " + entry)
            info = zipfile.ZipInfo(entry, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            data = p.read_bytes()
            if p.suffix != ".gif":
                data = data.replace(b"\r\n", b"\n")
                if p.suffix == ".cmd":
                    data = data.replace(b"\n", b"\r\n")
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None or set(z.namelist()) != set(files):
            raise RuntimeError("Invalid ZIP: " + name)
    print(name, path.stat().st_size, "bytes")
    return f"{sha256(path.read_bytes()).hexdigest()}  {name}\n"


def main():
    DIST.mkdir(exist_ok=True)
    extension = {f: PACKAGE / f for f in ADDON}
    extension.update({f: ROOT / f for f in ("LICENSE", "NOTICE.md")})
    extension["README.md"] = ROOT / "docs" / "extension.md"
    runner = {
        "VoxWink/" + f: ROOT / f
        for f in START
        + GUIDES
        + ("docs/expressions.gif", "docs/extension.md", "docs/guide.md")
    }
    runner.update({"VoxWink/voxwink/" + f: PACKAGE / f for f in ADDON})
    sums = archive(f"voxwink-{VERSION}.zip", extension) + archive("VoxWink.zip", runner)
    (DIST / "SHA256SUMS.txt").write_text(sums, encoding="ascii", newline="\n")
    print(sums, end="")


if __name__ == "__main__":
    main()
