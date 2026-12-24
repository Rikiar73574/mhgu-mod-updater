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
installation is needed. Only stable GitHub releases are used.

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

**UI Revamp is optional.** Starting with v0.1.5, the updater skips it unless
`ui_native_rework.nro` is already installed. To opt in, install
[UI-Revamp.zip](https://github.com/Rikiar73574/mhgu-ui-revamp/releases/latest/download/UI-Revamp.zip)
once. To opt out, move its folder outside `mods` while the game is closed.
If v0.1.4 installed it automatically, the default folder is `mods/UI-Native-Rework`.

Core plugin files are found recursively, regardless of folder names. Extra
wrapper folders and loose core files are repaired into the correct layout;
custom fonts and settings move with the mod. Bundles containing separate mod
folders are split into working installations. Conflicting custom files or
duplicate core files stop the update before anything is replaced.

Armor Fusion, HuntLog and MHGU Utility still install automatically when missing.
Existing mod order and disabled
choices are retained, including disabled wrappers that must be split during
repair. Older handwritten load-order lists are updated only as needed for new
installations. Keep the EXE and run it again whenever you want updates.

The whetstone icon uses the same MHGU pixel-sprite style as the game and its
updater. See the bundled icon notice for the artwork's provenance and rights.

## Source

The updater uses Python's standard library. Its Windows executable bundles
CPython and the PyInstaller bootloader. Authored code is MIT; bundled components
retain their own licenses. The executable's `--licenses` option displays them.

Under Wine, v0.1.5 skipped UI Revamp on a clean install, updated a renamed
installation in place and skipped it again after removal. Physical Windows
hardware was not available for validation.

Run the regression suite with `python -m unittest discover -s tests -v`.
To build on Windows, use official x64 CPython 3.12.10, install
`pyinstaller==6.22.3`, then run `python build_windows.py`. The result is
`dist/MHGU-Mod-Updater.exe` with its licenses embedded.
