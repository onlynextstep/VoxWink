"""Run from a clean checkout. Tests use disposable Blender settings."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from build import ROOT, VERSION, DIST, main as build


def run(args, env):
    print(">", *args, flush=True)
    subprocess.run(args, check=True, cwd=ROOT, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--blender",
        default=os.environ.get("VOXWINK_BLENDER") or shutil.which("blender"),
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Also test the already verified, locally cached ChestnutMC sample",
    )
    opts = parser.parse_args()
    if not opts.blender:
        parser.error("Specify --blender or set VOXWINK_BLENDER")
    with tempfile.TemporaryDirectory(prefix="VoxWink checks ") as folder:
        home = Path(folder)
        env = {
            **os.environ,
            "BLENDER_USER_RESOURCES": str(home / "user"),
            "BLENDER_USER_CONFIG": str(home / "config"),
            "BLENDER_USER_EXTENSIONS": str(home / "extensions"),
            "BLENDER_USER_SCRIPTS": str(home / "scripts"),
        }
        for var in (
            "BLENDER_USER_CONFIG",
            "BLENDER_USER_EXTENSIONS",
            "BLENDER_USER_SCRIPTS",
        ):
            Path(env[var]).mkdir(parents=True)
        run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], env)
        base = [
            opts.blender,
            "-b",
            "-t",
            "4",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
        ]
        for script in ("blender_targets.py", "blender_session.py"):
            run(base + ["--python", "tests/" + script], env)
        if opts.sample:
            run(base + ["--python", "tests/blender_sample.py"], env)
            run(
                base
                + [
                    "--python-expr",
                    "import sys,os;sys.path.insert(0,os.getcwd());import sample,stage;stage.build(*sample.prepare(sample.cache()))",
                    "--python",
                    "tests/blender_targets.py",
                    "--",
                    "--chestnut",
                ],
                env,
            )
        build()
        add_on = str(DIST / f"voxwink-{VERSION}.zip")
        run(base + ["--command", "extension", "validate", add_on], env)
        run(
            base
            + [
                "--command",
                "extension",
                "install-file",
                "--repo",
                "user_default",
                "--enable",
                add_on,
            ],
            env,
        )
        # No factory startup here: load only the temporary profile created above.
        run(
            [
                opts.blender,
                "-b",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python",
                "tests/blender_installed.py",
            ],
            env,
        )
        with zipfile.ZipFile(DIST / "VoxWink.zip") as z:
            z.extractall(home)
        preview = str(home / "VoxWink" / "preview.py")
        run(base + ["--python", preview, "--", "pip"], env)
        if opts.sample:
            run(base + ["--python", preview, "--", "sample"], env)


if __name__ == "__main__":
    main()
