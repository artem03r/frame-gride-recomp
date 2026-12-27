# Frame Gride Recompiled

[![Get it on RecompLauncher](docs/screenshots/recomplauncher-badge.svg)](https://recomplauncher.com/)

A native Windows x64 PC port of FromSoftware's Dreamcast mech-duel classic: build and battle custom knights with a built-in clean-room English/Japanese toggle right out of the box, true Hor+ widescreen up to 21:9, high-resolution Vulkan rendering with per-pixel translucency and opt-in SMAA/SSAO/HD UI upscaling, modern twin-stick and mouse camera controls, and live camera zoom presets.

| | |
| --- | --- |
| ![Title screen](docs/screenshots/title.jpg) | ![English hangar menu in 16:9 widescreen](docs/screenshots/hangar-en-16x9.jpg) |
| ![Arena combat in 16:9 widescreen](docs/screenshots/arena-16x9.jpg) | ![True 21:9 ultrawide arena battle](docs/screenshots/arena-21x9.jpg) |
| ![English story dialogue with proportional kerning](docs/screenshots/story-en.jpg) | ![Graphics tab with 6-tab bar and opt-in SMAA, SSAO, and HD UI upscaling](docs/screenshots/graphics-enhancements.jpg) |

> [!IMPORTANT]
> **No copyrighted game data is included in this repository or its releases.**
> Bring your own legally owned copy of **Frame Gride** (Japan, `T34201M` V4.000) as a `.cue` + `.bin`, `.gdi`, or `.chd` disc image to play or build from source.

## Key features

- **Built-in clean-room English / Japanese toggle** — Switch between **English** (default) and **Japanese (Original)** directly in the launcher or RecompLauncher. Includes 14 clean-room English UI sheets and automatically synthesizes all 388 English dialogue entries (`MENU/TALK.TDT`) on first launch from your own disc image, bundling zero copyrighted Japanese text.
- **Custom mods & texture packs** — Drop overrides into `{data}/mods/` or `{data}/textures/`; custom packs always take priority over the built-in English translation.
- **True Hor+ widescreen (`16:9` & `21:9`)** — Expands the arena view horizontally with selectable **Edges** or **Center (4:3)** HUD layout.
- **High-resolution Vulkan rendering** — Scale internal resolution from `1x` (480p) up to `8x` (3840p) with hardware-accelerated PowerVR2 rendering and a clamped 128M OIT node pool for clean translucent effects.
- **Modern twin-stick & mouse camera** — Move and navigate menus with Left Stick / D-Pad while using Right Stick / Mouse for native look-around and quick-look (respecting Invert Y), or toggle back to **Classic (Dreamcast)** layout.
- **Camera zoom presets** — Pick **Close** (`0.72x`), **Default** (`1.00x`), **Far** (`1.32x`), or **Wide** (`1.65x`) in settings.
- **Opt-in Graphics enhancements (default Off)** — Enable **SMAA 1x** anti-aliasing, depth-based **SSAO**, and clean-room **HD UI texture upscaling** live from the compact **Graphics** tab without changing stock rendering by default.
- **Crisp native pacing** — Runs at the original Dreamcast cadence with no forced frame blending, plus selectable **Match display** or **Exact 59.94 Hz** frame timing.
- **RetroAchievements (Casual / Softcore mode, built in)** — The shared `dreamcomp` UI/runtime is included (off by default, zero network traffic when disabled, token-only sign-in, non-blocking unlock toasts) and ready once a matching `T34201M` V4.000 set/hash is linked on RetroAchievements.
- **Clean offline modem fail-out** — Selecting `NET GAME` fails out cleanly instead of hanging or crashing on missing DreamPassport / modem hardware.
- **Built-in launcher, overlay & VMU saves** — Configure graphics, language, controls, and sound from the desktop launcher or live inside the game (`F1` / `Esc` / `Select`), with automatic VMU persistence.

## Quick start

### Option 1: RecompLauncher (Recommended)

Install and manage updates automatically through [RecompLauncher](https://recomplauncher.com/). The repository includes a verified [recomplauncher.json](recomplauncher.json) manifest configured to launch straight into the game (`"opens": "game"`) — point it at your Japan `T34201M` disc image and press Play.

### Option 2: Standalone release

1. Download the latest Windows x64 ZIP from [GitHub Releases](https://github.com/artem03r/frame-gride-recomp/releases/latest).
2. Extract the ZIP to a folder of your choice.
3. Run `frame-gride-recomp.exe` to open the built-in launcher.
4. Select your **Frame Gride (Japan, `T34201M`)** `.cue`, `.gdi`, or `.chd` disc image and launch.

Standalone settings and VMU saves are stored in:

```text
%APPDATA%/dreamcomp/framegride/settings.ini
```

When launched through RecompLauncher, settings and saves stay inside the launcher-managed `{data}` folder.

## Controls & hotkeys

| Input | Action |
| --- | --- |
| `F1` / `Esc` / Gamepad `Select` | Open the in-game Options Menu (`General`, `Controls`, `Graphics`, `Sound`, `Mods`, `Achievements`) |
| `Alt+M` | Toggle mouse capture in game when **Mouse aim** is enabled |
| `Alt+Enter` | Toggle borderless fullscreen |
| `F2` / `F3` | Open the in-game HUD anchor editor (`F2` outlines, `F3` list) |

In **Controls -> Edit Profile**, you can bind custom keyboard, mouse, or controller inputs, or use the built-in **`WASD + Mouse`** preset:

- **Move:** `WASD` (or Left Stick / D-Pad)
- **Native Look:** Mouse (or Right Stick)
- **Triggers (`L` / `R`):** `Q` / `E`
- **Action (`A`):** `Space`
- **Action (`B`):** `Left Shift`
- **Actions (`X` / `Y`):** Left Mouse Button / Right Mouse Button

Switch between **Modern Twin-Stick** and **Classic (Dreamcast)** in the launcher (**Controls**) or RecompLauncher. Switch **Language** between **English** and **Japanese (Original)** under **General -> Language**.

## Project status

The game is playable on Windows x64 (Vulkan 1.3) with full out-of-the-box English translation overlays, widescreen `16:9` / `21:9` rendering, high-resolution scaling, modern camera controls, offline `NET GAME` handling, and VMU saves.

- See [docs/qa-soak-report.md](docs/qa-soak-report.md) for the QA soak report, [docs/re-phase00.md](docs/re-phase00.md) for the initial binary survey, [docs/re-phase02k-camera-final.md](docs/re-phase02k-camera-final.md) for camera notes, [docs/re-loc-polish.md](docs/re-loc-polish.md) for localization polish, and [docs/re-final-polish.md](docs/re-final-polish.md) for final release verification notes.

When reporting an issue, please include your release version, GPU and driver version, internal resolution scale, aspect ratio, selected language, and the mode or menu where the problem occurred.

## Build from source

Requirements on **Windows 10 / 11 (x64)**:
- Vulkan 1.3-capable GPU and driver
- Visual Studio 2022 (Desktop development with C++ + Clang/LLVM `clang-cl` component)
- Ninja (`winget install Ninja-build.Ninja`)
- CMake 3.24+
- Khronos Vulkan SDK 1.4+ (`winget install KhronosGroup.VulkanSDK`)
- Python 3.10+
- Your own **Frame Gride (Japan, `T34201M`)** disc image

Run from the repository root in PowerShell:

```powershell
# 1. Fetch SDL3 dependencies into dreamcomp/.deps/
python dreamcomp/tools/dc.py deps

# 2. Verify your Japan disc image (T34201M) and extract local binaries (git-ignored)
python dreamcomp/tools/dc.py setup . --disc "C:/path/to/Frame Gride (Japan).cue"

# 3. Configure and build frame-gride-recomp.exe (clang-cl + Ninja)
python dreamcomp/tools/dc.py build .

# 4. Launch the game
python dreamcomp/tools/dc.py run . --window
```

You can also configure directly with `cmake -B build -G Ninja; cmake --build build --parallel` inside a VS 2022 `vcvars64.bat` shell. Run `python tools/package_release.py` to build a clean-room release archive with automated zero-PII and forbidden-asset checks.

This repository enforces strict clean-room hygiene via `.gitignore` and a local pre-commit hook (`dreamcomp/tools/audit.py`) so no disc images, extracted binaries, VMU dumps, or large binary assets are ever committed.

## Credits and license

Built on [dreamcomp](https://github.com/artem03r/dreamcomp) and the Dreamcast static recompilation ecosystem. Thanks to upstream contributors and testers for bug reports and gameplay feedback. RetroAchievements support powered by RetroAchievements (`retroachievements.org`) via `elripalda/RecompAchievements` and `rcheevos`.

AI-assisted coding tools were used during development. The project uses automated soak sweeps, audio analysis, unit tests, and gameplay captures to verify behavior.

Source code is licensed under the **GNU General Public License v2.0** — see [LICENSE](LICENSE). Third-party components retain their own licenses. This is an unofficial fan project and is unaffiliated with FromSoftware or SEGA.

## My other Dreamcast PC Recompilation projects

- **Spawn: In the Demon's Hand Recompiled** — https://github.com/artem03r/spawn-demon-recomp
- **Jet Grind Radio Recompiled** — https://github.com/artem03r/jgr-recomp
- **Sword of the Berserk: Guts' Rage Recompiled** — https://github.com/artem03r/berserk-recomp
- **Seaman Recompiled** — https://github.com/artem03r/seaman-recomp
- **Alien Front Online Recompiled** — https://github.com/artem03r/alien-front-recomp
- **Frame Gride Recompiled** — https://github.com/artem03r/frame-gride-recomp
- **dreamcomp (shared Dreamcast recompilation framework)** — https://github.com/artem03r/dreamcomp
