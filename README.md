# MHGU Mod Updater

A portable Windows updater for [Armor Fusion](https://github.com/Rikiar73574/mhgu-armor-fusion),
[HuntLog](https://github.com/Rikiar73574/mhgu-huntlog),
[MHGU Utility](https://github.com/Rikiar73574/mhgu-utility) and
[UI Revamp](https://github.com/Rikiar73574/mhgu-ui-revamp).

[Download MHGU-Mod-Updater.exe](https://github.com/Rikiar73574/mhgu-mod-updater/releases/latest/download/MHGU-Mod-Updater.exe)

## Run

1. Close MHGURecomp.
2. Put `MHGU-Mod-Updater.exe` beside `mhgurecomp.exe` and run it.
3. Read the result, then start the game normally.

If the updater is elsewhere, select `mhgurecomp.exe` when prompted. No Python
installation is needed. Releases come from GitHub and GameBanana.

It also checks for a newer updater release. A verified self-update keeps a
backup of the previous EXE, restarts the new version, then continues with the
mods. Users of v0.1.0 must download v0.1.1 or newer once to gain this feature.

Downloads are verified before installation. Existing mod folders are backed up
under the game's `backups` directory. Saves, journals, wishlist data and other
mods are preserved. Duplicate copies of a managed plugin must be resolved
before updating. The updater does not close the game or change its executable.

MHGU Utility was previously named Hunter’s Compendium. Existing installations
are recognized by `hunters_compendium.nro`, so you do not need to rename folders
or reinstall. Downloads now come from `mhgu-utility`; the legacy ZIP and plugin
filenames are intentionally retained for compatibility.

Starting with v0.1.8, the updater replaces `ui_native_rework.nro` with
`ui_revamp.nro` and renames the default `UI-Native-Rework` folder to `ui-revamp`.
It keeps custom folder names, load order and enabled or disabled status.

## Installed mods only

Starting with v0.1.6, install each mod yourself once. The updater checks only
managed plugins it finds in the game's `mods` folder. Removing a mod keeps it
removed. A disabled plugin can still receive updates without being enabled.

## Community updates

For other installed mods, the updater reads the public
[MHGURecomp-mods directory](https://github.com/Oddity-git/MHGURecomp-mods)
and checks matching GitHub and GameBanana pages. It matches folder and plugin
names locally. No local files or paths are uploaded.

Starting with v0.1.7, automatic updates also cover installed copies of Forge,
KatLib, Better Box, Better Inputs, Damage Numbers, FF14 Damage Text, Key Quest
Markers, MapAssist, MHGU Monster Health Bar, Multiplayer Roaming, Rise
Chargeblade for Alchemy Style, UIScale, World(like) Sharpness Gauge and MHGU
DPS Meter. Each integration requires a matching publisher page and core file.
The updater checks GitHub SHA-256 digests or GameBanana file size, scan
results and MD5 checksums before staging the files. GameBanana checksums
detect download errors and are not publisher signatures.

The updater compares compatible versions or matches an older published binary.
It skips unknown builds and ambiguous packages. Install dependencies manually. Other recognized listings show manual links.
Use `--check` to preview without changing files.

## Installation repair

Core plugin files are found recursively, regardless of folder names. Extra
wrapper folders and loose core files are repaired into the correct layout;
custom fonts and settings move with the mod. Bundles containing separate mod
folders are split into working installations. Conflicting custom files or
duplicate core files stop the update before anything is replaced.

Existing mod order and disabled choices are retained when repairing
misplaced plugins, including plugins inside disabled wrappers.

The whetstone icon uses the same MHGU pixel-sprite style as the game and its
updater. See the bundled icon notice for the artwork's provenance and rights.

## Source

The updater uses Python's standard library. Its Windows executable bundles
CPython and the PyInstaller bootloader. Authored code is MIT; bundled components
retain their own licenses. The executable's `--licenses` option displays them.

Validation used Wine. Physical Windows hardware was unavailable.

Run the regression suite with `python -m unittest discover -s tests -v`.
To build on Windows, use official x64 CPython 3.12.10, install
`pyinstaller==6.22.3`, then run `python build_windows.py`. The result is
`dist/MHGU-Mod-Updater.exe` with its licenses embedded.
