# Frame Gride (`T34201M V4.000`) — Playtest Fixes RE Audit

All addresses are SH-4 virtual addresses in `1ST_READ.BIN` (base `0x8C010000`). All named functions are exact entries in `build/game/gen/framegride.functions.json`.

---

## 1. Controller Pipeline, `PDS_PERIPHERAL`, and Critical `x1/y1` Finding

### Verified `PDS_PERIPHERAL` Struct (`0x34` = `52` B, base `0x8C5853F0`)
Unpacked every tick by **`fn_0c0db7f8`** (`0x8C0DB7F8`, Maple unpacker; clear/init helper at `0x8C0DB976`).
- Port A (P1): **`0x8C5853F0`** (`pdGetPeripheral(0)`)
- Port B (P2): **`0x8C585528`** (`0x8C5853F0 + 6 * 0x34`, `pdGetPeripheral(6)`)

| Offset | Type | Field | Notes |
|---|---|---|---|
| `+0x00` | `u32` | `id` | Maple device ID |
| `+0x04` | `u32` | `support` | Supported capabilities |
| **`+0x08`** | **`u32`** | **`on`** | Active buttons (active-low or active-high per `0x8C585930`; check `pad_get`) |
| `+0x0C` | `u32` | `off` | Inactive buttons |
| **`+0x10`** | **`u32`** | **`press`** | Newly pressed edges |
| **`+0x14`** | **`u32`** | **`release`** | Newly released edges |
| `+0x18` | `u16` | `r` | Right analog trigger |
| `+0x1A` | `u16` | `l` | Left analog trigger |
| **`+0x1C`** | **`s16`** | **`x1`** | Analog stick X (`-128..+127`) |
| **`+0x1E`** | **`s16`** | **`y1`** | Analog stick Y (`-128..+127`) |
| `+0x20` | `s16` | `x2` | Unused on DC pad |
| `+0x22` | `s16` | `y2` | Unused on DC pad |
| `+0x28` | `ptr` | `name` | Device name |
| `+0x30` | `ptr` | `extend` | Extension ptr |

### Two Separate Consumers
1. **Menus / Hangar / Lobby / Quiz / VMU:** `pad_get` (`0x8C08E268`, `58` refs `0x8C077F34..0x8C0A52DC`, `3` `bsr` callers) calls `pdGetPeripheral` (`0x8C0DB5D4` -> `0x8C0DBD1E`) and returns `PDS_PERIPHERAL*` (`r4 == 2` ORs port `0` and port `6`).
2. **Arena Combat:** **`fn_0c0154ea`** (`0x8C0154EA`) copies `pdGetPeripheral(0)` and `pdGetPeripheral(6)` into **`0x8C24F1F8`** (P1) and **`0x8C24F22C`** (P2), referenced through the global binding table **`0x8C2050C0`** (`133` refs across `0x8C01017C..0x8C027534`).
   - Default binding table initialized at `0x8C0156C0..0x8C0156DE` (`fn_0c0156a0`):
     - `+0x08`: `0x00004` (`A`) | `+0x0C`: `0x00200` (`Y`) | `+0x10`: `0x00002` (`B`) | `+0x14`: `0x00400` (`X`)
     - `+0x18`: `0x00040` (`D-Pad Left`) | `+0x1C`: `0x00080` (`D-Pad Right`)
     - `+0x20`: `0x20000` (synthetic **L-trigger** bit) | `+0x24`: `0x10000` (synthetic **R-trigger** bit)

> [!WARNING]
> **Critical Finding — Frame Gride Arena Does NOT Read `x1`/`y1` (`+0x1C/+0x1E`) for Camera Look/Turning:**
> - Across the entire Arena loop (`0x8C010000..0x8C06FFFF`), player movement, facing, and camera updater (`fn_0c01ea74`, `fn_0c025b54..fn_0c026720`, `fn_0c026d1e`) read **`on` bits ONLY** (`D-Pad 0x10/0x20/0x40/0x80` + virtual `L/R` `0x20000/0x10000`).
> - `fn_0c090a2a` (`x1/y1 / 85.333f`, deadzone `0.3f`) has **zero** callers in `1ST_READ.BIN`.
> - **Do NOT blindly swap Right Stick / Mouse into guest `x1`/`y1` expecting native look** — it will produce **zero** movement/turning in Arena.
> - *Consequence for `Modern Twin-Stick`:*
>   - **Left Stick / `WASD` -> guest `D-Pad` (`0x10/0x20/0x40/0x80`)** works natively everywhere (menus + Arena).
>   - **Right Stick X / Mouse dx -> native digital turn bits** (`0x40/0x80` or `0x20000/0x10000` depending on which action is turn vs strafe in live playtest — verify `L/R` vs `Left/Right` on `0x8C2050C0`!). Note: Frame Gride has **no** native analog pitch/look (`Invert Y` cannot drive `y1` in Arena).

### Cleanest Hook / Interception Points
- **`"0x8C0DB7F8" = "pd_unpack"` (`fn_0c0db7f8`, exit hook):** single point populating **`0x8C5853F0`** (P1) and **`0x8C585528`** (P2) before **both** `pad_get` (menus) and `fn_0c0154ea` (Arena) read them.
- **Alternative (Arena-only):** **`"0x8C0154EA" = "arena_pad_copy"` (`fn_0c0154ea`, exit hook)** mutating `0x8C24F1F8` (P1) / `0x8C24F22C` (P2) without affecting menu navigation.
- *Note:* Recompute/track `press` (`+0x10`) and `release` (`+0x14`) edge bits cleanly against the previous frame's synthesized `on` (`+0x08`) whenever injecting `D-Pad` or `L/R` bits! Also verify active-low vs active-high polarity at runtime by checking `*(u32*)0x8C585930` (cleared to `on=0` or `on=~0` at `0x8C0DB97E..0x8C0DB996`).

---

## 2. Tarot Knight Card / Level Select Striped Backdrop (`Gordova`) — Root Cause Proven

- **Why `media_1798205843846_5f0c6410.jpg` shows green/magenta diagonal static (top ~58%) + dark blue horizontal stripes (bottom ~42%), while `p02j_arena_screenshot-007.png` (Arena Lose) is pure clean black:**
  1. **`fn_0c091a3c`** (`0x8C091A3C`) allocates **`0x00100000` (1 MiB)** via `syMalloc` (`0x8C0DBF9A`), registers it as a **`1024×512` (`0x0400×0x0200`) rectangular `RGB565` (`0x0901`)** texture via `fn_0c0e18b0` (`0x8C0E18B0`), and stores it at **`*(0x8C0D3A88) + 0x7E4`**.
  2. **`fn_0c091abe`** (`0x8C0C4718`, level/opponent select -> Tarot Card transition) and **`fn_0c091b6c`** (`0x8C0C4710`, Tarot Card draw loop) call:
     - **`fn_0c0e19b4`** (`0x8C0E19B4`, **only 2 callers in the entire binary**: `0x8C091B5C` & `0x8C091C08`) -> **`fn_0c1124c2`** (`0x8C1124C2`, Kamui framebuffer-to-texture copy into the `1024×512` `RGB565` texture).
     - **`fn_0c0a5d96`** (`0x8C0A5D96`, **only 2 callers**: `0x8C091B64` & `0x8C091C0C`) -> draws that `1024×512` captured-screen texture as a full-screen 3D ripple/wave backdrop right behind `Gordova` (`fn_0c091e0c`).
  3. **`fn_0c091bc4`** (`0x8C0C471C`, hit on Arena Lose in `p02j_arena_screenshot-007.png`) calls `fn_0c091e0c` **without** `fn_0c0e19b4` or `fn_0c0a5d96` -> pure clean black backdrop.
  4. Because `dreamcomp` leaves `--framebuffer-writeback` off (and always-on writeback is too slow on GTX 1060: `>900s` vs `678s` without), `fn_0c0e19b4` copies **uninitialized/stale guest VRAM** into the `1024×512` `RGB565` texture, producing the striped static seam.
- **Cleanest Zero-Perf-Hit Fix (no `dreamcomp/` changes):**
  - Add `"0x8C0A5D96" = "tarot_fb_backdrop@entry"` (and optionally `"0x8C0E19B4" = "nj_grab_screen@entry"`) in `game/framegride.toml`, returning `true;` in `src/framegride.cpp`.
  - Both are verified entries in `framegride.functions.json` with **only** those 2 callers. Skipping `fn_0c0a5d96` is completely side-effect-free (only sets texture/camera/matrix and draws the uninitialized backdrop mesh) and yields the exact clean black backdrop seen in `p02j_arena_screenshot-007.png` at **0 FPS cost**.

---

## 3. `12月25日` & Remaining Dynamic Shift-JIS Format Strings

### Exact `12月25日` Addresses (Drawn in `fn_0c09a188`)
`fn_0c09a188` (`0x8C09A1D0..0x8C09A204`) concatenates `<month> + [0x8C0C7520] + <day> + [0x8C0C7524]` into a stack buffer and renders it via `draw_sjis_string` (`0x8C0957B0`) at `(256, 280), size=24, z=-1.1f`.

| VA | Slot (incl. `\0`) | Original | Ref | EN In-Place Replacement |
|---|---|---|---|---|
| `0x8C0C7520` | `4` B (`3` max ASCII) | `月` | `0x8C09A250` (`fn_0c09a188+0xC8`) | `" / "` (or `"/"`) |
| `0x8C0C7524` | `4` B (`3` max ASCII) | `日` | `0x8C09A254` (`fn_0c09a188+0xCC`) | `""` (renders `12 / 25`!) |
| `0x8C0C7528` | `4` B | `▼` | `0x8C09A270` (`fn_0c09a188+0xE8`) | keep (or `"v"`) |

### Complete Remaining Referenced Short SJIS Units / Labels (`0x8C0C37F8..0x8C0CE410`)
*(Verified via pointer map; **no** other `%d月%d日`/`年`/`勝`/`敗`/`秒`/`分`/`階`/`位` strings exist outside offline Net/PPP code!)*

| VA | Slot | Original | Refs | Note |
|---|---|---|---|---|
| `0x8C0C37F8` | `4` B | `％` | `3` (`fn_0c0c2550`, `fn_0c0c2780`, `fn_0c0c2838`) | Replace with `"%"` |
| `0x8C0C72B4..0x8C0C72C0` | `4` B ea | `銃` / `剣` / `砲` / `盾` | `fn_0c0c6880+0x48C..498` | `"Gun"` / `"Swd"` / `"Can"` / `"Shd"` *(already in `port-worker`'s 97 patches)* |
| `0x8C0C7324..0x8C0C733C` | `4` B ea | `Ｓ` / `Ａ` / `Ｂ` / `Ｃ` / `Ｄ` / `Ｅ` / `Ｆ` | `fn_0c0c6880+0x6D4..6EC` | Optional ASCII `"S"`..`"F"` (tighter spacing) |
| `0x8C0CC104` | `16` B | `メモリーカード` | `2` (`fn_0c09d3c4+0x120`) | `"Memory Card"` |
| `0x8C0CC1C8..0x8C0CC200` | `8` B ea (`7` @ `0x8C0CC200`) | `Ａ−１` .. `Ｄ−２` | `fn_0c09df8a` / `fn_0c09e024` | `"A-1"` .. `"D-2"` |
| `0x8C0CC2AC` | `28` B | `ファイルを選択してください` | `fn_0c09e7a4+0x15C` | `"Select a save file."` |
| `0x8C0CC2F4` / `0x8C0CC2F8` | `4` / `3` B | `▲` / `▼` | `fn_0c09e7a4` | keep |
| `0x8C0CE404` | `12` B | `パーツ番号` | `fn_0c0a57fc+0x24` | `"Part No."` |

*(Offline-only Net/Modem strings with `回`/`分`/`秒`/`勝負` sit in `0x8C0C1254..0x8C0C311E`; debug PPP `printf`s sit in `0x8C0CFA0C..0x8C0D02B8` — never rendered offline.)*

---

## 4. `situmon*` Quiz Caller (`fn_0c099efe`)

- **`fn_0c099efe`** (`0x8C099F50..0x8C099F86`, refs `situmon` @ `0x8C0C74A8` / `0x8C0C74B9`) draws all quiz lines at fixed coordinates:
  - **`x = 80.0f`** (`0x8C099FB0`), **`y = 280.0f`** (`0x8C099FCC`), **`size = 24.0f`** (`0x8C099FA8`), **`z = -1.1f`** (`0x8C099FA4`).
  - **`situmon09`** (`fn_0c09a6a4` @ `0x8C09A842`): fixed **`(80.0f, 160.0f), size = 24.0f, z = -1.1f`**.
- **Zero caller-side centering math** — all stagger came strictly from the alternating JP `0xF0 0xF8 <px>` indent prefixes inside `TALK.TDT` (already stripped by `@port-worker` in `#81`).
