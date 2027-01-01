# Steam Input Controller Patch for InControl Games (macOS)

[![Downloads](https://img.shields.io/github/downloads/fr-eed/macos-incontrol-controller-patch/total?style=for-the-badge&logo=github&logoColor=66C0F4&label=DOWNLOADS&labelColor=171A21&color=66C0F4)](https://github.com/fr-eed/macos-incontrol-controller-patch/releases)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/zerofreed)

Fixes controller support on macOS by patching games to recognize Steam Input's virtual controllers.

> [!TIP]
> **[Download the latest release](https://github.com/fr-eed/macos-incontrol-controller-patch/releases/latest)** and run the patcher app. No Python required.

<p align="center"><img src="docs/screenshot.png" width="420" alt="Steam Input Patch window"></p>

## Supported Games

- Tricky Towers
- Overcooked! 2
- Human Fall Flat
- Any other Unity game that used InControl package

## Problem

These games use InControl for input handling. On macOS, Steam Input presents controllers as "Microsoft GamePad-1", "Microsoft GamePad-2", etc. These names don't match any built-in InControl profile, causing controllers to appear as "Unknown Device".

## Solution

Patches `Assembly-CSharp.dll` to replace Xbox360MacProfile's JoystickNames with Steam Input controller names:

| Original | Replacement |
|----------|-------------|
| Microsoft Wireless 360 Controller | Microsoft GamePad-1 |
| Mad Catz, Inc. Mad Catz FPS Pro GamePad | Microsoft GamePad-2 |
| Mad Catz, Inc. MadCatz Call of Duty GamePad | Microsoft GamePad-3 |
| ©Microsoft Corporation Controller | Microsoft GamePad-4 |

### Disable native controller profiles

It is recommended to use all controllers through steam input as some controllers can be registered twice by the game which causes double inputs. 

tick "Disable native controller profiles" in the GUI (or use `--disable-native-profiles`). This will null out all profile names except Steam input controllers and ignore controllers the game does not recognize, basically disabling any controller that doesn't go through Steam input

To undo, untick it and click Patch again.

## Usage

### GUI (recommended)

```bash
python3 patch_gui.py
```

Automatically detects supported games in the default Steam library folder; games installed in other Steam library locations must be selected or provided manually.

### Command Line

```bash
python3 patch.py                        # Patch all installed games
python3 patch.py /path/to/dll           # Patch specific DLL
python3 patch.py --restore              # Restore all installed games
python3 patch.py --restore /path/to/dll # Restore specific DLL
python3 patch.py --disable-native-profiles  # Also disable native pad profiles (experimental)
```

### After Patching

Enable Steam Input:
1. Steam -> Right-click the game -> Properties -> Controller
2. Set the override to "Enable Steam Input"
3. Check that every row under "Steam Input status" says "Enabled"

<p align="center"><img src="docs/steam_input_override.png" width="600" alt="Steam Controller properties with the override set to Enable Steam Input"></p>

### Troubleshooting

- **Controller does nothing after the game starts:** switch to another app or desktop and back to the game, then press a button on the controller.
- **Controller does nothing in the Overcooked! 2 menu:** don't press Space on the welcome screen. The first device that joins controls the menu, so press A on the controller instead.

## Tested With

- Tricky Towers (unity.WeirdBeard.Tricky Towers)
- Unity Player 5.5.1p3 (828893732fe0)
- Overcooked! 2

## Notes

- Supports up to 4 controllers
- Backup created automatically (`Assembly-CSharp.dll.bak`)
- Game updates will overwrite the patch, after updating the game just run the patcher again
- See `docs/` for technical details

## Star History

<a href="https://www.star-history.com/?repos=fr-eed%2Fmacos-incontrol-controller-patch&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=fr-eed/macos-incontrol-controller-patch&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=fr-eed/macos-incontrol-controller-patch&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=fr-eed/macos-incontrol-controller-patch&type=date&legend=top-left" />
 </picture>
</a>