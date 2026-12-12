"""Fetch only the two pinned data files requested by the Windows launcher.

This module runs in a separate, explicitly invoked process, never on extension
import. It neither downloads the upstream add-on nor runs Python from the rig.
"""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from tempfile import NamedTemporaryFile

BASE = (
    "https://raw.githubusercontent.com/chestnuti/ChestnutMC_Rig/"
    "5c517294fe404733e1c6f25dba0ca3bd0a7e1f2a/addons/ChestnutMC_Rig_Addon/assets/"
)
ASSETS = {
    "Rigs/ChestnutMC_Rig.blend": (
        7098773,
        "ec2f66bd2202f561814a3191e027f66e493305cf671a7c29f24cdf5277720a29",
    ),
    "Skins/steve.png": (
        3723,
        "7173e5aed862433b3c5a7298f4c1a85b792aed150b2accd4e2dfc5ce4b7311c1",
    ),
}


def cache():
    return Path.home() / ".voxwink" / "chestnut-1.2.2"


def verified(path, size, expected):
    return (
        path.is_file()
        and path.stat().st_size == size
        and sha256(path.read_bytes()).hexdigest() == expected
    )


def prepare(root, *, download=False):
    result = []
    for name, (size, digest) in ASSETS.items():
        path = root / Path(name).name
        if not verified(path, size, digest):
            if not download:
                raise ValueError(
                    "Missing or changed sample. Choose option 1 in the launcher."
                )
            print("Fetching", name, flush=True)
            root.mkdir(parents=True, exist_ok=True)
            with urlopen(BASE + name, timeout=30) as response:
                data = response.read(size + 1)
            if len(data) != size or sha256(data).hexdigest() != digest:
                raise ValueError(f"Unexpected content from upstream for {name}")
            with NamedTemporaryFile(dir=root, delete=False) as f:
                f.write(data)
            Path(f.name).replace(path)
        result.append(path)
    return result


if __name__ == "__main__":
    prepare(cache(), download=True)
    print("Both upstream files verified.")
