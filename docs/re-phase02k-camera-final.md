# Frame Gride — Phase 02k Final `njSetCamera` & Orbit Map

## 1. **100% Confirmed `njSetCamera` (`0x8C0EA68C`) & `g_cameras[2]` (`0x8C223418`)**
- **`0x8C0EA68C`** (`fn_0c0ea68c`, `sz=0x276`, standalone entry in `framegride.functions.json`) = **`njSetCamera(NJS_CAMERA *cam)`**.
  - Reads `cam->vx/vy/vz` at `+0x0C/+0x10/+0x14`, updates Ninja camera/view work area `0x8C60F7E0`.
- **`0x8C223418`** = **`NJS_CAMERA g_cameras[2]`** (stride **`0x40`** = 64 bytes):
  - `g_cameras[0]` (`0x8C223418`): Full-screen 1P / 2P Left camera
  - `g_cameras[1]` (`0x8C223458`): 2P Right split-screen camera
- **Confirmed by `fn_0c0176e8` (`0x8C0176E8`, view-mode switch):**
  - `case 'N'` (`78`, 1P full): `njSetCamera(0x8C223418)` + `njSetScreen(0x8C0D0D74[0])` (`dist=300, 640x480, c=320,240`)
  - `case 'L'` (`76`, 2P left): `njSetCamera(0x8C223418)` + `njSetScreen(0x8C0D0D74[1])` (`dist=300, 320x480, c=160,240`)
  - `case 'R'` (`82`, 2P right): `njSetCamera(0x8C223458)` + `njSetScreen(0x8C0D0D74[2])` (`dist=300, 320x480, c=480,240`)

### ALL `11` Callers of `njSetCamera` (`0x8C0EA68C`)
| Caller | Addr | Scope | Orbit? |
|---|---|---|---|
| `fn_0c010dcc` | `0x8C0117D4` | Boot init | No |
| `fn_0c0176e8` | `0x8C017790` | Full/split viewport setup | Yes (when `r4 == 0x8C223418` in Arena) |
| **`fn_0c01e500`** | `0x8C01E998` | **Arena camera init/setup** | **Yes** |
| **`fn_0c01ea74`** | `0x8C01EC98` | **Arena camera updater** (`[0x8C2050C0+0x34] in {0,1,2}`) | **Yes** |
| **`fn_0c050120`** | `0x8C050168` | **Arena render pass** | **Yes (guard via `orbited_vb`)** |
| `fn_0c090958`..`fn_0c0a5e3c` (`6` refs) | `0x8C090958`, `0x8C092790`, `0x8C09A5D8`, `0x8C09AD78`, `0x8C0A3C14`, `0x8C0A5E3C` | Menus / 3D Corridor / Hangar / Cutscenes | **Auto-yield (No)** |

## 2. Reclassified Probes (Replace in Next Single TOML Batch)
- **`0x8C03E84C`** (`fn_0c03e84c`): **NOT** camera — it is an **Arena projectile/effect spawner** (switch on `part_type - 53`, called by `fn_0c054b7c` with actor `0x8C2078FC` = `P1` struct).
- Drop: `0x8C03E84C`, `0x8C06AE40`, `0x8C05DCD0`, `0x8C06A080`.
- Add: **`"0x8C0EA68C" = "nj_set_camera"`** (and optionally `"0x8C01EA74" = "cam_update@entry"` for Arena-state tagging).

## 3. Twin-Stick + Mouse Orbit Contract (for `src/framegride.cpp`)
- Standard JGR pattern:
  - Hook **`0x8C0EA68C` (`nj_set_camera`)** (entry/exit or entry modifying `g_cameras[0]` in-place, saved cleanly and **unconditionally restored in `on_port_vblank()`** so game physics/AI never sees our offset!).
  - Guard secondary `njSetCamera` calls per-vblank via `orbited_vb` so the orbited `NJS_CAMERA` persists through the entire render/cull pass.
  - Dedupe `consume_aim_for_tick()` per vblank.
  - Auto-yield when `r4 != 0x8C223418` (2P P2 cam) or `pr >= 0x0C080000` (Menus/Corridor/Hangar/Cutscenes) or `cam_update` (`0x8C01EA74`) not active.
  - Support `FG_ORBIT_YAW_DEG` / `FG_ORBIT_PITCH_DEG` env overrides for `qa-worker`'s `arena_orbit_0/90/180/270` verification.

## 4. VMU Save (`F_GRIDE.0`) Path
- Save/load lives in **`fn_0c09d3c4`** (`0x8C09D3C4`), **`fn_0c09d9d4`** (`0x8C09D9D4`), and **`fn_0c09e7a4`** (`0x8C09E7A4`) (using `DLG_WARN_SAVE_EQ` / `DLG_WARN_SAVE_LF`), triggered from the **Garage/Menu save prompt** rather than the first Arena loss.
- Also confirmed `0x8C2078FC` (`19` refs) = Arena `P1` actor struct.
