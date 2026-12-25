# Xiaomi Pad 6 Pro 8 GB / 128 GB

Experimental source-only build of a UniXNU diagnostic boot container for **liuqin** (SM8475, 8 GB / 128 GB). No hardware qualification. Do not flash. A boot image alone cannot start a desktop without the matching system volumes.

The recipe uses a manually dispatched standard macOS runner. Only scripts and a device patch are tracked. Firmware, OS images, user data, credentials and build products are excluded. The recipient file contains a public encryption key. Diagnostic output and the untested boot container are sealed before short-lived transfer. This repository has no installation or flashing step.

Based on [Dimerry/UniXNU-liuqin](https://github.com/Dimerry/UniXNU-liuqin), [UniXNU](https://github.com/UniXNU/UniXNU) and [uefi-sheng](https://github.com/UniXNU/uefi-sheng). Panel mapping and configuration references include [Wuhaoze233](https://github.com/Wuhaoze233/UniXNU-liuqin), [Fly116](https://github.com/Fly116/liuqin-macos27) and [verssionhack](https://github.com/verssionhack/UniXNU-liuqin). Upstream license terms apply to their respective code. See the device repository license for the patch.
