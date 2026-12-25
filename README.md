# Xiaomi Pad 6 Pro 8 GB / 128 GB

Experimental source-only build of a UniXNU diagnostic boot container for **liuqin** (SM8475, 8 GB / 128 GB). No hardware qualification. Do not flash. A boot image alone cannot start a desktop without the matching system volumes.

The recipe uses a manually dispatched standard macOS runner. Only scripts and a device patch are tracked. Firmware, OS images, user data, credentials and build products are excluded. The recipient file contains a public encryption key. Diagnostic output and the untested boot container are sealed before short-lived transfer. This repository has no installation or flashing step.

## Separate-volume experiment

The storage path requires exactly one GPT entry named `unixnu` following Android `userdata`, with a separate GUID, the expected partition type and MiB alignment. The driver refuses the original Android-only layout. Its persistent Data and diagnostic log windows are disabled. The initial profile has touch off. Optional CSOT and Tianma variants use explicit panel settings. A candidate must never be chosen by trial and error.

This design assumes an unchanged Android boot chain and an externally initiated, temporary boot. It does not install an Android boot selector. There is no partition editor or device access here. These are experimental builds only. Booting hardware, resizing Android and recovery have not been qualified. Do not write the system volume to Android userdata.

The owner may separately request a matching system-volume build as a manual workflow input. Its content is verified against the selected volume receipts, compressed and encrypted to the same recipient before temporary transfer. No unencrypted system image or identity file is published. A fork must use its own encryption recipient and adjust the owner guard.

Based on [Dimerry/UniXNU-liuqin](https://github.com/Dimerry/UniXNU-liuqin), [UniXNU](https://github.com/UniXNU/UniXNU) and [uefi-sheng](https://github.com/UniXNU/uefi-sheng). Panel mapping and configuration references include [Wuhaoze233](https://github.com/Wuhaoze233/UniXNU-liuqin), [Fly116](https://github.com/Fly116/liuqin-macos27) and [verssionhack](https://github.com/verssionhack/UniXNU-liuqin). Upstream license terms apply to their respective code. See the device repository license for the patch.
