# Contributing

Try to isolate the first broken step: sample loading, UDP reception, neutral calibration, target binding or Blender display. A failing test and a short explanation beat a large recording. English and Chinese reports are both welcome.

## Local checks

Use Python 3.11+ for the build scripts and Blender 4.5 LTS for the integration suite. Run from the repository root in PowerShell. Set `VOXWINK_BLENDER` to the full path of your Blender executable if it is not on PATH.

```powershell
python -m unittest discover -s tests
python tools/check.py
```

The second command creates a **temporary Blender profile**, runs the shape-key and session suites, builds both ZIPs, validates the extension, installs it, restarts Blender to exercise the installed copy, then smoke-tests the extracted launcher. The default suite is offline. Loopback uses ephemeral ports. No phone or third-party asset is needed.

To include the ChestnutMC integration test, first run the Windows demo's option 1 or explicitly run the following. The first command fetches and verifies the two [upstream sample files](NOTICE.md) if they are not already cached.

```powershell
python sample.py
python tools/check.py --sample
```

To build only:

```powershell
python tools/build.py
Get-FileHash .\dist\*.zip -Algorithm SHA256
```

The allowlist, normalized line endings, entry order and ZIP metadata live in [tools/build.py](tools/build.py). Digest comparisons assume the same compression library. Don't commit generated ZIPs or cached data.

To reproduce the documentation preview, use the checked sample, Blender and a recent FFmpeg with drawtext on Windows. This is optional and separate from face capture.

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python tools/showcase.py
python tools/banner.py
```

## Changes that are easy to review

- Keep Blender data writes on the main thread. No receiver thread, persistent address, hidden recording or background analytics.
- Keep protocol parsing independent of Blender. A valid frame has 52 normalized channels. A target may use a subset.
- Bind once, apply absolute poses from the captured base, then restore. Test stopping, re-binding and malformed input.
- Include synthetic test data only. Do not attach private scenes, faces, phone addresses, raw packets or third-party assets. Please describe which Blender and rig versions you tried.
