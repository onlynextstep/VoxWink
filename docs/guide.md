# Getting from the preview to a live face

[English](../README.md) · [简体中文](../README.zh-CN.md)

## Before connecting

The demo deliberately works without a phone. A moving face labeled **Offline demo** is not evidence of tracking. Press **Stop & restore** first. New to Blender? Put the cursor over the 3D view and press **N**, then click the vertical **VoxWink** tab. The **Item** tab is not the same thing.

For live use, open iFacialMocap on a compatible iPhone, grant the app local network access and keep it visible. The PC can use Ethernet if both devices can reach each other. Use a trusted LAN; no pairing, authentication or encryption is added to UDP. Avoid guest Wi-Fi. Do not open router ports. In Blender enable **Preferences → System → Network → Allow Online Access**; this is Blender-wide, not a permission exclusive to VoxWink. The launcher uses a separate factory session with preference auto-save off and offers the switch in the panel.

Enter the **phone** address from the app, not the PC's. Press **Connect iPhone**. Wait for **Tracking**, then choose **Calibrate neutral** and hold a relaxed, centered face with open eyes and lips together for about a second. Wait for **Neutral set**. You can repeat this, even after reconnecting. The baseline belongs to that running session.

## What the panel tells you

| Symptom | What to do |
| --- | --- |
| No panel | Use a 3D Viewport, press N and check the extension is enabled. The launcher does not install it permanently. |
| Waiting for phone | Verify the local address and local-network permission, leave the app foregrounded, check VPN routing, guest isolation and incoming Blender UDP 49983 on your trusted network. |
| Port busy | Stop the other receiver or second instance. Only one program can own this port on the selected interface. |
| Lost / brief hold | Check the phone's view of your face. Brief gaps hold the pose. Longer gaps fade to neutral and the receiver retries. |
| Non-zero invalid packets only | Use iFacialMocap UDP v2. Partial packets and v1/v3, OSC, VMC and Live Link Face streams are not supported. |
| White/gray or blank on launch | Wait for Material Preview to finish compiling the shaders. Check the model's materials and skin if it persists. |
| Calibration stays pending | Hold still with eyes open and lips closed. A strong blink, open jaw or extended gap interrupts sampling. |
| Wrong target or neutral | Stop, select the intended armature or face mesh in a relaxed pose and reconnect. Never run two writers on the same face. |
| Sample download rejected | Check access to raw.githubusercontent.com. A size or digest mismatch is a hard failure. Do not bypass it. Use a local model or Pip. |

**pkt/s** counts valid packets received in the past second. It is not viewport FPS, camera FPS or end-to-end latency. The four meters show normalized expression inputs, not measured bone angles. Left/right refers to the performer's anatomy.

## Target details

**ChestnutMC V3** uses 32 existing control bones including the upper and lower lids, pupil offsets, inner and outer brow controls, lip corners and two tooth coordinates. Lower teeth follow the jaw. Smiling and lifting the upper lip reveal the upper teeth. The rig, not new geometry, supplies the eyelashes. A press on both brows narrows the inner gap by up to 20%. Not every input has a corresponding control. Tongue, cheek puff, nose sneer and jaw translation are not independently reproduced here.

**ARKit mesh** uses the intersection of the 52 names and the selected mesh's relative shape keys. Common separators, case, Left/Right or .L/.R and prefixes such as Face or ARKit are supported. Values are absolute normalized weights limited by each slider maximum, not additive corrections. Nonmatching keys stay untouched. Make the mesh single-user and editable. Resolve duplicates, muted keys and existing animation or driver conflicts before binding. This isn't an automatic rig generator.

**Pip** is an optional procedural example with stylized eyes and mouth. It does not use ChestnutMC bones. Use a blank file: returning to your original scene keeps the additional scene and materials. Save only if you intend to keep them.

Stop before renaming, deleting, editing or keyframing targets. Saving, loading a new file, undo/redo or starting a render ends the preview. Stop restores captured values on an intact rig. Do not rely on restoration after destructive edits or a crash. Blender's undo history, recovery and autosave are separate from VoxWink. The extension itself does not record video, audio or raw tracking files.

## How data moves

[UDP v2](https://www.ifacialmocap.com/for-developer/) → complete 52-weight frame → explicit neutral calibration → time-based smoothing → selected target. Each main-thread poll reads at most 32 datagrams and uses the most recent valid one in that batch. Only the configured phone IP is accepted. A missing tracking flag is accepted only with all 52 valid weights. Explicit loss starts decay immediately; silence longer than 150 ms also starts decay. The offline loop enters at the same target interface and opens no socket.

[Sample assets and credits](../NOTICE.md) · [Report a reproducible issue](https://github.com/onlynextstep/VoxWink/issues/new/choose)
