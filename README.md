# VoxWink

**Drive a ChestnutMC face in Blender with your iPhone.** Preview the expressions first, then switch to iFacialMocap over your LAN. No desktop bridge, external Python install or body tracker.

[简体中文](README.zh-CN.md) · [Windows demo](https://github.com/onlynextstep/VoxWink/releases/latest/download/VoxWink.zip) · [Blender extension](https://github.com/onlynextstep/VoxWink/releases/latest) · [Troubleshooting](docs/guide.md)

![Steve winks, frowns and speaks, with the same synthetic inputs shown as meters](docs/expressions.gif)

*Offline expression loop, rendered in Blender using [ChestnutMC Rig V3](https://github.com/chestnuti/ChestnutMC_Rig). Not a recording of a live phone session.*

## Try it

Use **Blender 4.5 LTS**. Pick **one** download from the [release](https://github.com/onlynextstep/VoxWink/releases/latest). The source archive is not the installable extension.

| I want to… | Download | What to do |
| --- | --- | --- |
| See Steve move on Windows | [VoxWink.zip](https://github.com/onlynextstep/VoxWink/releases/latest/download/VoxWink.zip) | **Extract** → double-click **Try VoxWink.cmd** → **1**. First run fetches about 7 MB from the rig author's GitHub. |
| Use my existing Blender setup | [voxwink-0.1.0.zip](https://github.com/onlynextstep/VoxWink/releases/download/v0.1.0/voxwink-0.1.0.zip) | **Do not extract**. Blender → Preferences → Get Extensions → drop-down → **Install from Disk**. Enable VoxWink. |

In the 3D Viewport press **N → VoxWink**. The Windows sample starts in **Offline demo**. Give the materials time to compile. See the blink meters move? Click **Stop & restore** to switch to your own expressions.

Already have a rig? Select the **ChestnutMC V3 armature** or **an ARKit face mesh** in a neutral pose, then click **Preview expressions**. The Windows launcher also accepts a trusted copy of a .blend file (option 2). No model or network? Option 3 opens Pip, a small procedural fox, in a separate scene.

## Go live

1. Open [iFacialMocap](https://www.ifacialmocap.com/) on a compatible iPhone. Keep it in the foreground on the same trusted LAN as Blender. The app is separate and may require purchase.
2. Stop any preview. Enable Blender's **Allow Online Access** if needed. Enter the phone's IPv4 address in **Phone IP** and click **Connect iPhone**.
3. When **Tracking** appears, relax your face with your eyes open and lips together. Click **Calibrate neutral** and hold for about a second.
4. Wink, draw your brows together and say a few words. **Stop & restore** returns the original pose. Stop before editing or saving.

## What moves?

- **ChestnutMC V3:** 32 facial controls. Eyelids and lashes, pupil direction, asymmetric brows, lateral mouth motion and jaw-driven teeth. The upper teeth stay anchored; smiling lifts the lip.
- **ARKit shape keys:** maps recognized channels on one selected mesh. Both `eyeBlinkLeft` and `eyeBlink.L` work. No rig generation.
- **Expressions only:** the head and body stay under your control. No phoneme guessing, camera capture, keyframe recording or cloud processing by VoxWink.

[Connection help, supported targets and how it works](docs/guide.md) · [Build and test](https://github.com/onlynextstep/VoxWink/blob/main/CONTRIBUTING.md)

## Trust and compatibility

Tested with Blender 4.5.12 on Windows. The demo and extension use Blender's Python. The extension only opens UDP 49983 after **Connect**. Use a trusted LAN: the protocol is unencrypted. No phone address is baked in. The launcher retrieves the [pinned sample](https://github.com/chestnuti/ChestnutMC_Rig/tree/5c517294fe404733e1c6f25dba0ca3bd0a7e1f2a) only when requested, verifies both files and reuses its local cache. Other platforms and end-to-end phone latency are not certified.

Use a copy of your scene. Pip adds a scene; the temporary launcher uses a factory workspace. Don't save over your production file. The extension does not write capture logs. Blender's own recovery and saving behavior still applies.

## Credits

Code and Pip: [GPL-3.0-or-later](LICENSE). Thanks to **Chestnut_i** for ChestnutMC and to the iFacialMocap developer for publishing the [protocol](https://www.ifacialmocap.com/for-developer/). No third-party rigs, skins or apps are bundled. [Notices](NOTICE.md).

**NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.**
