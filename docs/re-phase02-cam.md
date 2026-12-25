# Frame Gride — Phase 02c Camera / `_nj_screen_` / Projection Map

## 1. Confirmed `_nj_screen_` Struct (`0x8C58625C`, **74 refs across Ninja/Kamui**)
Proven directly from `0x8C0EDC20` (`njCalcScreen` / `njProjectScreen`) disassembly:
```c
float iz   = 1.0f / z;
*sx = x * iz * dist * ax + cx;
*sy = y * iz * dist * ay + cy;
```
| Address | Offset | Field | Refs | Writers |
|---|---|---|---|---|
| `0x8C58625C` | `+0x00` | `dist` (focal distance / FOV) | `74` | `0x8C0EDCBE` (`njSetScreen`), `0x8C0DE658` |
| `0x8C586268` | `+0x0C` | `cx` (screen center X, `320.0f`) | `—` | `0x8C0EDCBE` (`njSetScreen`), `0x8C0DE39A` |
| `0x8C58626C` | `+0x10` | `cy` (screen center Y, `240.0f`) | `—` | `0x8C0EDCBE` (`njSetScreen`), `0x8C0DE39A` |
| `0x8C586278` | `+0x1C` | clip/screen bounds base | `8` | `0x8C0DE658`, `0x8C0DEA66` |
| `0x8C586288` | `+0x2C` | clip bound / half-width | `18` | `0x8C0DE658` |
| `0x8C58628C` | `+0x30` | clip bound / half-height | `11` | `0x8C0DE658` |
| `0x8C586290` | `+0x34` | **`ax`** (horizontal aspect scale) | **`71`** | **`0x8C0EDCA4` (`njSetAspect`)** |
| `0x8C586294` | `+0x38` | **`ay`** (vertical aspect scale) | **`70`** | **`0x8C0EDCA4` (`njSetAspect`)** |
| `0x8C58629C/A0` | `+0x40/44` | `w`, `h` (`640.0f`, `480.0f`) | `3/5` | `0x8C0DE39A`, `0x8C0DE658` |

## 2. Exact Ninja / Projection Hook Targets (replacing 0-hit probes)
| Address | Role | Callers / Notes |
|---|---|---|
| **`0x8C0EDCA4`** | **`njSetAspect(fr4=ax, fr5=ay)`** | Writes `0x8C586290/94`. Callers: `0x8C0110F8`, `0x8C011218`. **Hor+ hook!** |
| **`0x8C0EDCBC`** | **`njSetScreen(r4=NJS_SCREEN*)`** | Copies `dist`, `cx`, `cy` to `0x8C58625C/+0C/+10`. Caller: `0x8C017788`. **Zoom hook!** |
| **`0x8C0EDC20`** | `njCalcScreen` (3D->2D HUD/reticle) | Callers: `0x8C0304C0`, `0x8C030708`, `0x8C03A500` (reads `dist, ax, ay, cx, cy`). |
| `0x8C0E3D8E` | `njSetClip(near, far)` | Writes `-near, -far, 1/(far-near)` -> `0x8C5862F8/FC/300` (0 lit refs; internal). |
| `0x8C0E60C4` | Ninja sprite/tex draw | `12` game refs; reads `ax, ay, dist`. |
| `0x8C0E74EC`, `0x8C0E7788`, `0x8C0E7AC4` | Ninja internal clip/projection kernels | Read `ax, ay, cx, cy, 0x8C586288/8C`. |
| `0x8C0DE39A` | `njInitSystem` / screen init (`640x480`) | Called from `0x8C01031C`. |
| `0x8C0E3D34` | **NOT `njSetScreen`** (init buffer `0x8C41BE80`, `0x3900`) | Drop `cam_proj_init` probe in next TOML batch. |
| `0x8C0E3D64` | Sets `0x8C5862A4` (`0x0D80` in `init`) | Control/mode flag; drop probe or keep as mode read. |
| `0x8C0E3D74`, `0x8C0EA538` | Fired **0 times** in 3D scenes | **Drop** from `[hooks]` in next TOML batch. |

## 3. Widescreen (Hor+) & Camera Zoom Math (Ready Immediately — Zero Guesswork)
- **Hor+ (`16:9`, `21:9` `3440:1440`, arbitrary `A`):**
  - Cache unmodified `g_orig_ax = read_f32(0x8C586290)` when `njSetAspect` (`0x8C0EDCA4`) runs (or first vblank before scaling).
  - Write `0x8C586290 = g_orig_ax * (4.0f / 3.0f) / A` on `njSetAspect` exit & `on_port_vblank()` (and restore before/when `4:3`). Every one of the `71` Ninja projection, sprite, reticle (`0x8C0EDC20`), and clipper (`0x8C0E74EC/7788/AC4`) readers automatically adopts Hor+!
  - Note: verify HUD aspect / `hud_overrides.ini` in Arena screenshots once rendered at `16:9` / `3440:1440`.
- **Camera Zoom (`Close/Default/Far/Wide`):**
  - Scale `0x8C58625C` (`_nj_screen_.dist`) relative to cached `g_orig_dist` (e.g. `1.15f / 1.0f / 0.85f / 0.72f`, adjusting symmetrically with FOV — test visually in Arena so near-clip/reticles stay aligned).

## 4. Game Camera / State / Lock-On Candidates (Need 1 Arena Combat Trace)
Frame Gride does **not** use standard Katana `njSetCamera`; FromSoftware builds view matrices directly via `njInitMatrix` (`0x8C0E3EE4`) + `njPushMatrix` (`0x8C0E4798`) + `njRotate*` (`0x8C0E4860/AC8/B64`) + `njTranslate` (`0x8C0E4C00`) + `njCalcPoint`/`njCalcVector` (`0x8C0E3DD8/DF0`).
- **Top game-side camera/render core candidates** (`0x8C2050C0` = main state struct, `54` funcs reference it):
  - `0x8C03E84C` (`sz=0x53C0`) — references `0x8C2050C0` + all 6 Ninja matrix/calc helpers
  - `0x8C06AE40` (`sz=0x04D8`) — references `0x8C2050C0` + `njPush/Rotate/Translate/CalcPoint`
  - `0x8C05DCD0` (`sz=0x031A`) — references `njCalcPoint/Vector/Push/Rotate/Translate`
  - `0x8C03849C`, `0x8C044A80`, `0x8C065C84`, `0x8C06721C` — secondary transform/camera callers
  - `0x8C06A080` (`sz=0x0370`) — calls `njPushMatrix`, `njRotateY`, `njCos`, `njSin`
- **Recommended next step:** In the next single TOML batch (with `njSetAspect` `0x8C0EDCA4` + `njSetScreen` `0x8C0EDCBC` + `njCalcScreen` `0x8C0EDC20` enabled for Hor+/Zoom), optionally probe `0x8C06AE40` / `0x8C05DCD0` / `0x8C06A080` once QA reaches interactive **Garage** and **Arena Combat** so we lock exact lock-on flag, state IDs, and Twin-Stick orbit injection point with zero wasted builds.

## 5. Batched TOML Cleanup (for `@port-worker` when `@coordinator` greenlights)
- Remove dead/init probes: `0x8C0E3D34`, `0x8C0E3D64`, `0x8C0E3D74`, `0x8C0EA538`, `0x8C0DF2BC`.
- Add verified hooks: `"0x8C0EDCA4" = "nj_set_aspect@entry"`, `"0x8C0EDCBC" = "nj_set_screen@entry"`, `"0x8C0EDC20" = "nj_calc_screen@entry"`.
- Keep: `"0x8C0D4C0C" = "dp2_launch@entry"`, `"0x8C0DE20E" = "vsync_idle_cb@entry"`.
