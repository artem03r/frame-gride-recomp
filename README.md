# Frame Gride: Recompiled

Native Windows x64 static recompilation of **Frame Gride** (Sega Dreamcast, Japan — FromSoftware), built with [`dreamcomp`](https://github.com/artem03r/dreamcomp).

> **Clean-Room Notice:** This repository and release package contain **zero copyrighted game assets, binaries, or disc dumps**. You must supply your own legally owned Redump disc image.

## Supported Disc Image

- **Title:** Frame Gride (Japan)
- **Product Code:** `T34201M`
- **Version:** `V4.000`
- **Format:** `.cue` (with Track 1–3 `.bin`), `.gdi`, or `.chd`
- **Boot Binary (`1ST_READ.BIN`):** `1,768,580` bytes (SHA-1 `87b7caac2ce31959d173bc657c32c332a01ff93f`)

## Requirements

- Windows 10/11 (x64)
- Vulkan 1.3 capable GPU and driver
- Python 3.10+ (only if generating the English `TALK.TDT` mod locally from your disc)

## Features

- **Native Static Recompilation:** Pure Katana SH-4 code compiled to x86-64 via `dreamcomp` (zero emulation overhead).
- **Hor+ Widescreen:** True `16:9` and `21:9` (`3440:1440`) viewport expansion via `_nj_screen_.ax` (`0x8C586290`). Original `4:3` framing remains available.
- **High Internal Resolution:** `1x` (480p) up to `8x` (3840p) internal resolution scaling on Vulkan with a clamped 128M OIT node pool.
- **Camera Zoom Presets:** `Close`, `Default`, `Far`, and `Wide` via `_nj_screen_.dist` (`0x8C58625C`).
- **Controls:** Classic Dreamcast controller layout plus Twin-Stick / Mouse camera options (`vertical_camera`, `invert_y`, `camera_zoom`).
- **Offline Modem Fail-Out:** DreamPassport (`sg_dpldr.bin`) and G2 modem hardware registers (`0xA0600468..0xA0600480`) are cleanly bypassed so selecting `NET GAME` never hangs or crashes.
- **Built-in Language Toggle & Mod Support:** Supports `English` and `Japanese (Original)` modes, plus drop-in `{data}/mods/` file overrides and `{data}/textures/` PNG texture packs.

## English Translation (Clean-Room)

To preserve clean-room compliance, no ripped disc files or patched JP binaries are distributed. Two clean-room generators are included:

1. **Baked UI Textures (10 sheets):** Pre-generated in `translations/en_ui/` (or rebuild with `python tools/build_en_ui.py --out <dir>`). Pass `--texture-pack translations/en_ui` (or copy into `{data}/textures/`).
2. **Dynamic Text (`MENU/TALK.TDT`, 388 / 388 entries):** Run once against your own disc image to generate the English mod file:
   ```powershell
   python tools/build_en_talk.py --disc "path/to/Frame Gride (Japan).cue" --out "$env:APPDATA/dreamcomp/framegride/mods/en-translation"
   ```
   Then enable `mods = en-translation` in `settings.ini` or pass `--mod <dir>`. Custom user mods placed in `{data}/mods/` always take precedence over built-in translations.

## Running & RecompLauncher

Launch `frame-gride-recomp.exe` directly (uses the built-in launcher) or import `recomplauncher.json` in RecompLauncher. Key CLI flags:

```powershell
.\frame-gride-recomp.exe --disc "path/to/Frame Gride (Japan).cue" --window --scale 2 --aspect 16:9
```

- Use colon syntax for custom aspect ratios (e.g. `--aspect 3440:1440`).
- Save data (`vmu_a1.bin`) and configuration (`settings.ini`) are stored in `%APPDATA%/dreamcomp/framegride/` (or alongside `--settings <file>`).

## Building from Source

Requires Visual Studio 2022 BuildTools (`vcvars64.bat`), `clang-cl` (LLVM), CMake 3.24+, Ninja, and Vulkan SDK 1.4+.

```powershell
cmake -B build -G Ninja
cmake --build build --parallel
```

Do not commit `game/extracted/`, `build/`, `dist/`, or any disc image files. Run `python tools/package_release.py` to build a clean-room release archive with automated zero-PII and forbidden-asset checks.
