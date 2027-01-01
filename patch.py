#!/usr/bin/env python3
"""
Steam Input Controller Patch for InControl Games

Patches Assembly-CSharp.dll to recognize Steam Input's virtual controllers
("Microsoft GamePad-1", "Microsoft GamePad-2", etc.) as Xbox 360 controllers.

Supported games: Tricky Towers, Overcooked! 2, Human Fall Flat

Usage:
    python3 patch.py [--restore] [path/to/Assembly-CSharp.dll]
"""

import argparse
import logging
import re
import shutil
import struct
import sys
from pathlib import Path
from typing import List, Optional, Tuple

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger(__name__)

STEAM_LIBRARY_PATH = Path.home() / "Library/Application Support/Steam/steamapps/common"
DLL_RELATIVE_PATH = Path("Contents/Resources/Data/Managed/Assembly-CSharp.dll")

GAMES: List[Tuple[str, Path]] = [
    ("Tricky Towers", STEAM_LIBRARY_PATH / "Tricky Towers" / "TrickyTowers.app" / DLL_RELATIVE_PATH),
    ("Overcooked! 2", STEAM_LIBRARY_PATH / "Overcooked! 2" / "Overcooked2.app" / DLL_RELATIVE_PATH),
    ("Human Fall Flat", STEAM_LIBRARY_PATH / "Human Fall Flat" / "Human.app" / DLL_RELATIVE_PATH),
]

PATCHES: List[Tuple[str, str]] = [
    ("Microsoft Wireless 360 Controller", "Microsoft GamePad-1"),
    ("Mad Catz, Inc. Mad Catz FPS Pro GamePad", "Microsoft GamePad-2"),
    ("Mad Catz, Inc. MadCatz Call of Duty GamePad", "Microsoft GamePad-3"),
    ("\xa9Microsoft Corporation Controller", "Microsoft GamePad-4"),
]

# JoystickNames of every InControl OS X profile. Steam Input cannot hide
# physical HID devices on macOS, so a pad recognized by one of these profiles
# attaches twice: as its Steam virtual controller and as the physical device.
# Neutering the names forces all input through Steam Input.
NATIVE_PROFILE_PATCHES: List[Tuple[str, str]] = [
    ("BDA PS3 Airflo wired controller", "UnusedPad-01"),
    (" USB,2-axis 8-button gamepad", "UnusedPad-02"),
    ("Zeroplus PS Vibration Feedback Converter", "UnusedPad-03"),
    ("Zeroplus PS Vibration Feedback Converter ", "UnusedPad-04"),
    ("Logitech Logitech Dual Action", "UnusedPad-05"),
    ("Logitech Gamepad F310", "UnusedPad-06"),
    ("Logitech Logitech RumblePad 2 USB", "UnusedPad-07"),
    ("Logitech Rumble Gamepad F510", "UnusedPad-08"),
    ("Logitech Logitech Cordless RumblePad 2", "UnusedPad-09"),
    ("Unknown Moga Pro HID", "UnusedPad-10"),
    ("Unknown Gamepad", "UnusedPad-11"),
    ("Sony PLAYSTATION(R)3 Controller", "UnusedPad-12"),
    ("SHENGHIC 2009/0708ZXW-V1Inc. PLAYSTATION(R)3Conteroller", "UnusedPad-13"),
    ("SZMY-POWER CO.,LTD. GAMEPAD 3 TURBO", "UnusedPad-14"),
    ("Gasia Co.,Ltd PS(R) Gamepad", "UnusedPad-15"),
    ("Unknown Wireless Controller", "UnusedPad-16"),
    ("Sony Computer Entertainment Wireless Controller", "UnusedPad-17"),
    ("Sony Interactive Entertainment Wireless Controller", "UnusedPad-18"),
    ("Razer Razer Serval", "UnusedPad-19"),
    ("Unknown Razer Serval", "UnusedPad-20"),
    ("DragonRise Inc.   Generic   USB  Joystick  ", "UnusedPad-21"),
    ("Unknown Zeemote: SteelSeries FREE", "UnusedPad-22"),
    ("Microsoft Xbox One Wired Controller", "UnusedPad-23"),
    ("\xa9Microsoft Corporation Xbox Original Wired Controller", "UnusedPad-24"),
    ("Sony Interactive Entertainment DUALSHOCK\xae4 USB Wireless Adaptor", "UnusedPad-25"),
]


def patch_string(data: bytearray, old_str: str, new_str: str) -> bool:
    """Replace a .NET User String in the DLL."""
    old_utf16 = old_str.encode("utf-16-le")
    new_utf16 = new_str.encode("utf-16-le")

    if len(new_utf16) > len(old_utf16):
        log.error("'%s' is longer than '%s'", new_str, old_str)
        return False

    old_length_byte = len(old_utf16) + 1
    new_length_byte = len(new_utf16) + 1

    pattern = bytes([old_length_byte]) + old_utf16
    pos = data.find(pattern)

    if pos == -1:
        new_pattern = bytes([new_length_byte]) + new_utf16
        if new_pattern in data:
            log.info("  Already patched: '%s'", new_str)
            return True
        return False

    data[pos] = new_length_byte
    data[pos + 1:pos + 1 + len(new_utf16)] = new_utf16
    for i in range(len(new_utf16), len(old_utf16) + 1):
        data[pos + 1 + i] = 0x00

    log.info("  Patched: '%s' -> '%s'", old_str, new_str)
    return True


def user_string_pattern(text: str) -> bytes:
    """Encode text as a .NET User String: length byte, then UTF-16 LE."""
    utf16 = text.encode("utf-16-le")
    length_byte = bytes([len(utf16) + 1])

    return length_byte + utf16


def user_string_token(data: bytes, text: str) -> Optional[bytes]:
    """Return the little-endian ldstr token of a string in the #US heap."""
    root = data.find(b"BSJB")
    pos = data.find(user_string_pattern(text))
    if root == -1 or pos == -1:
        return None

    version_length = struct.unpack_from("<I", data, root + 12)[0]
    header = root + 16 + version_length
    stream_count = struct.unpack_from("<H", data, header + 2)[0]
    header += 4
    for _ in range(stream_count):
        offset, size = struct.unpack_from("<II", data, header)
        name_end = data.index(b"\0", header + 8)
        name = bytes(data[header + 8:name_end])
        heap = root + offset
        if name == b"#US" and heap <= pos < heap + size:
            return struct.pack("<I", 0x70000000 | (pos - heap))
        # Names are null-terminated and padded to 4 bytes
        header += 8 + (len(name) // 4 + 1) * 4

    return None


def ignore_unknown_controllers(data: bytearray) -> bool:
    """Stop InControl from attaching controllers that match no profile.

    A physical pad with an unlisted name (e.g. " 8BitDo Pro 2 Grey") attaches
    as an unusable "Unknown Device" next to its Steam Input controller. Games
    that assign players by last active device can then pick the wrong one.

    Replaces this.AttachDevice(device) with nops in the unknown device branch
    of UnityInputDeviceManager.DetectJoystickDevice. That branch is identified
    by the log message it prints right after the call.
    """
    token = user_string_token(data, "[InControl] Joystick ")
    matches = []
    if token:
        pattern = (
            rb"\x73..\x00\x06\x0c"             # newobj UnityInputDevice; stloc.2
            rb"(\x02\x08\x28..\x00\x06)"       # ldarg.0; ldloc.2; call AttachDevice
            rb"\x1b\x8d..\x00\x01\x25\x16\x72"  # new object[5]; dup; ldc.i4.0; ldstr
            + re.escape(token)
        )
        matches = list(re.finditer(pattern, data, re.DOTALL))

    if len(matches) != 1:
        log.info("  Skipped: code attaching unknown controllers not found")
        return False

    start, end = matches[0].span(1)
    data[start:end] = bytes(end - start)
    log.info("  Patched: unknown controllers are ignored")
    return True


def is_patched(data: bytes) -> bool:
    """Check if the DLL already holds any Steam Input name from PATCHES."""
    for _, new_str in PATCHES:
        pattern = user_string_pattern(new_str)
        if pattern in data:
            return True

    return False


def patch_dll(
    dll_path: Path,
    patches: List[Tuple[str, str]] = PATCHES,
    ignore_unknown: bool = False,
) -> bool:
    """Patch the DLL, starting from a clean backup.

    If the DLL is patched and a backup exists, keep the backup.
    Otherwise create a new backup from the DLL.
    Then copy the backup to the DLL and patch it.
    """
    backup = dll_path.with_suffix(".dll.bak")

    if not dll_path.exists():
        log.error("DLL not found: %s", dll_path)
        return False

    try:
        current = dll_path.read_bytes()
        already_patched = is_patched(current)

        if not (already_patched and backup.exists()):
            shutil.copy2(dll_path, backup)
            log.info("Backup created: %s", backup.name)

        shutil.copy2(backup, dll_path)

        original = dll_path.read_bytes()
        data = bytearray(original)

        patched = sum(1 for old, new in patches if patch_string(data, old, new))

        if patched == 0:
            log.error("No strings found to patch")
            return False

        if ignore_unknown:
            ignore_unknown_controllers(data)

        dll_path.write_bytes(data)
        log.info("Patched %d/%d controller names", patched, len(patches))
        return True

    except PermissionError:
        log.error("Permission denied: Unable to read/write to %s. Try checking folder permissions.", dll_path.name)
        return False
    except Exception as e:
        log.error("An unexpected error occurred while patching: %s", str(e))
        return False


def restore_dll(dll_path: Path) -> bool:
    backup = dll_path.with_suffix(".dll.bak")
    if not backup.exists():
        log.error("No backup found for %s", dll_path.name)
        return False

    try:
        shutil.copy2(backup, dll_path)
        log.info("Restored from backup successfully")
        return True
    except PermissionError:
        log.error("Permission denied: Unable to restore file %s", dll_path.name)
        return False


def find_installed_games() -> List[Tuple[str, Path]]:
    """Return list of (name, dll_path) for games that are installed."""
    return [(name, dll_path) for name, dll_path in GAMES if dll_path.exists()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Steam Input Controller Patch for InControl Games")
    parser.add_argument("custom_path", nargs="?", type=Path, help="Optional specific path to Assembly-CSharp.dll")
    parser.add_argument("--restore", action="store_true", help="Restore the DLL from backup")
    parser.add_argument(
        "--disable-native-profiles",
        action="store_true",
        help="Experimental: also neuter every built-in macOS controller profile and ignore "
             "controllers InControl does not recognize, so physical "
             "pads cannot attach alongside their Steam Input virtual controllers",
    )

    args = parser.parse_args()

    patches = PATCHES + (NATIVE_PROFILE_PATCHES if args.disable_native_profiles else [])

    if args.restore:
        process_game = restore_dll
    else:
        def process_game(dll_path: Path) -> bool:
            return patch_dll(dll_path, patches, ignore_unknown=args.disable_native_profiles)

    if args.custom_path:
        games_to_process = [("", args.custom_path)]
    else:
        games_to_process = find_installed_games()

    if not games_to_process:
        log.error("No supported games found automatically. Provide a direct path to Assembly-CSharp.dll.")
        return 1

    all_succeeded = True
    for game_name, dll_path in games_to_process:
        if game_name:
            log.info("\n%s", game_name)
        log.info("DLL: %s", dll_path)

        if not process_game(dll_path):
            all_succeeded = False

    if all_succeeded and not args.restore:
        log.info("\nSuccess! Now enable Steam Input in each game's Steam properties.")

    return 0 if all_succeeded else 1


if __name__ == "__main__":
    sys.exit(main())
