# Frame Gride (`T34201M V4.000`) — Localization Polish RE Audit

All addresses are SH-4 virtual addresses in `1ST_READ.BIN` (base `0x8C010000`, `1,768,580` B). Function names match `build/game/gen/framegride.functions.json` (`8,986` entries).

---

## 1. Hangar Name Entry (`騎士名` / `騎兵名`) — Keyboard Page State & Init

Two separate Name Entry screens exist in `1ST_READ.BIN`:
1. **Hangar Name Entry** (main game, 1P/Garage): `fn_0c0a41cc`, `fn_0c0a4658`, `fn_0c0a4876`, `fn_0c0a4dc6`, `fn_0c0a4fa4`.
2. **Net Game Name Entry** (modem/online lobby): `fn_0c07a5fc` (callers `0x8C07EDD4`, `0x8C0870A8`, `0x8C087C40`, `0x8C088024`).

### Hangar Name Entry State Struct (`r4` / `r13` / `r14`)
- **Field `struct + 0x28` (`uint32_t`, keyboard mode):**
  - `0` = **Hiragana / Kana** (`fn_0c096064`, default written at `0x8C0A42D4..0x8C0A42D6` in `fn_0c0a41cc+0x10A`: `mov #0, r2; mov.l r2, @(0x28, r14)`).
  - `1` = **Kanji** (`fn_0c095c30`, selected at `0x8C0A49B8` in `fn_0c0a4876`).
  - `2` = **English A-Z / 0-9 / Symbols** (`fn_0c095ef0`, triggered on **`Y` button `0x0200`** at `0x8C0A49E8..0x8C0A49EE`: `tst #0x0200, r2; mov.l r5, @(0x28, r14)` with `r5 = 2`).
- **Verified dispatchers (all first-class entries in `framegride.functions.json`):**
  - `fn_0c0a4dc6` (`0x8C0A4DC6`) — Name Entry **draw** (`r4` = struct*, switches on `*(r4 + 0x28)` at `0x8C0A4E3A`, calls `fn_0c0a4fa4` at `0x8C0A4E94`).
  - `fn_0c0a4876` (`0x8C0A4876`) — Name Entry **input** (`r4` = struct*, switches on `*(r4 + 0x28)` at `0x8C0A4876`).
  - `fn_0c0a4fa4` (`0x8C0A4FA4`) — Bottom button prompt drawer (`r4` = struct*, reads `*(r4 + 0x28)` at `0x8C0A4FFC`).
  - `fn_0c0a41cc` (`0x8C0A41CC`) — Init helper (called by `bsr 0x8C0A41CC` at `0x8C0A43A4`), writes `*(r14 + 0x28) = 0`.
  - Note: `fn_0c0a43ec` (`0x8C0A43EC`) is a separate menu/dialog helper, not the Name Entry struct init.
- **Recommended implementation (`game/framegride.toml` + `src/framegride.cpp`):**
  - The struct pointer `r4` is not stored in a static global we found, so add **one** TOML hook: `"0x8C0A4DC6" = "name_entry_draw@entry"` (or `"0x8C0A4876"`).
  - Track `last_ne_vb` in `PortState`; when `vblank_counter - last_ne_vb > 10u` (fresh Name Entry open) and `!g_state.japanese && m.read32(c.r[4] + 0x28u) == 0u`, write `m.write32(c.r[4] + 0x28u, 2u)`.
  - Preserves `Y`-button toggling back to Hiragana/Kanji within the same session and leaves `language=jp` untouched.

---

## 2. Bottom Button Prompts (`決定`, `削除`, `英数・記号`, `確定`, `戻る`, `次ページ`, `前ページ`, `かな・漢字`)

- **Source:** Hardcoded **Shift-JIS strings in `1ST_READ.BIN`** — **not** `.PVR` and **not** `MENU/TALK.TDT`.
- **Renderer:** `fn_0c0a4fa4` copies the 3×4 pointer table at `0x8C0CE37C..0x8C0CE3AB`, spacing table `0x8C0CE34C..0x8C0CE37B` (`[44.0, 44.0, 44.0, 76.0]` × 3 rows), and calls `draw_sjis_string` (`0x8C0957B0`) + width helper (`0x8C08F9A8`, advances `(len + 2) * fr14 / 2.0f`) at `z = -1.1f` (`0x8C0A5060`).
- **Textures loaded alongside prompts (`0x8C0CE244`):** `menu/menu_btn01.pvr`, `menu/me41.pvr` (ABXY icons), `menu/me60.pvr`.

### Exact Hangar Name Entry String Slots (`0x8C0CE484..0x8C0CE4D3`)

| VA | Slot (incl. `\0` + pad) | Table Ref(s) | Original SJIS | Mode Row(s) |
|---|---|---|---|---|
| `0x8C0CE484` | `8` B (`7` max chars) | `0x8C0CE37C`, `0x8C0CE38C`, `0x8C0CE39C` | `決定` | `0`, `1`, `2` |
| `0x8C0CE48C` | `8` B (`7` max chars) | `0x8C0CE380`, `0x8C0CE3A0` | `削除` | `0`, `2` |
| `0x8C0CE494` | `12` B (`11` max chars) | `0x8C0CE384` | `英数・記号` | `0` |
| `0x8C0CE4A0` | `8` B (`7` max chars) | `0x8C0CE388`, `0x8C0CE3A8` | `確定` | `0`, `2` |
| `0x8C0CE4A8` | `8` B (`7` max chars) | `0x8C0CE390` | `戻る` | `1` |
| `0x8C0CE4B0` | `12` B (`11` max chars) | `0x8C0CE394` | `次ページ` | `1` |
| `0x8C0CE4BC` | `12` B (`11` max chars) | `0x8C0CE398` | `前ページ` | `1` |
| `0x8C0CE4C8` | `12` B (`11` max chars) | `0x8C0CE3A4` | `かな・漢字` | `2` |

Because these are data strings in guest RAM, `src/framegride.cpp` can patch them in-place on `on_port_start` / `on_port_vblank` (restoring originals when `language=jp`) with **zero `gen/*.cpp` rebuild**. Verify whether `0x8C0957B0` renders half-width ASCII directly or requires full-width Shift-JIS (`0x82xx`/`0x8140`); all suggested labels (`OK`/`Del`/`ABC`/`Done`/`Back`/`Next`/`Prev`/`Kana`) fit inside the `7`/`11`-byte ASCII caps (or `3`/`5` full-width SJIS chars).

*(Separate Net Game Name Entry duplicate strings in `fn_0c07a5fc`: `0x8C0C1660` `取消` [slot 7], `0x8C0C1668` `英数・記号` [11], `0x8C0C1674` `確定` [7], `0x8C0C167C` `次ページ` [11], `0x8C0C1688` `前ページ` [11], `0x8C0C1694` `戻る` [7], `0x8C0C169C` `かな・漢字` [15], `0x8C0C1F90` `１文字確定` [11], `0x8C0C1F9C` `１文字削除` [10].)*

---

## 3. Full Disc & `1ST_READ.BIN` Remaining JP-UI Audit

### Disc File Scan (`546` total files, `0` gameplay overlays)
- `MENU.MGF` contains `0` `TXTCONV`, `0` `PVRT`, and `0` `GBIX` hits. No other `.MGF` contains `TXTCONV`.
- **10 baked-JP UI sheets already covered by `tools/build_en_ui.py`:** `UI_STRING`, `TITLE_MENU`, `PARAM_NAME00`, `PARAM_NAME01`, `MENU_BTN00`, `MENU_BTN01`, `MAPNAME00`, `MAPNAME01`, `BATTLE00`, `BATTLE01`.
- **3 NEW baked-JP `.PVR`s found (Trial Version `T34201M V4.000` splash screens):**
  - `MENU/TITLE.PVR` (`67,616` B, `pf=1, df=3, 512x512`): `© 1999 From Software, Inc. 体験版` (small JP "Trial Version" line).
  - `MENU/OPEN.PVR` (`67,616` B, `pf=1, df=3, 512x512`): full JP trial disclaimer splash.
  - `MENU/END.PVR` (`67,616` B, `pf=1, df=3, 512x512`): JP trial ending splash (`この続きは製品版でお楽しみください。`).
- **All other `/MENU/*.PVR` visually verified text-free or already EN:**
  - EN / text-free: `ME37.PVR` (EN map names), `ME41.PVR` (ABXY icons), `VMCURSOR.PVR`, `MENU03.PVR`, `MENU_WAKU.PVR`, `VIEW_WAKU.PVR`, `FS_LOGO.PVR`, `CRI.PVR`, `MPG.PVR`, `BOOK00/01.PVR`, `M00_14..28`, `M00_39..54`, `ME00..02/06/07/17/30..34/36/38/39/42..54`.
  - **39 `df=0x04` VQ-mipmap PVRs decoded & visually checked** (`M00_00..13`, `M00_29..38`, `BOX/BOX2/BOX3/COVER/DAI1/DAI2/FUTA/KARAKUSA/MANNAKA/SASAE/SETUGOUBU/SYARIN/TATUTOKO/WA`, `ME35`): **100% 3D stone/wall/metal/corridor textures, zero JP text.**
  - **31 `df=0x10` SmallVQ PVRs unchecked** (`ME03..05`, `ME08..16`, `ME18..29`, `ME40`, `ME55..60`): all `32x32` (`544` B) or `64x64` (`2,080` B) SmallVQ corridor/material icons (e.g. `ME60.PVR` loaded next to `menu_btn01.pvr` & `me41.pvr`).

### Hardcoded Shift-JIS Tables in `1ST_READ.BIN` (Outside `TALK.TDT`)
All in-binary UI text is in RAM (`0x8C0C11EC..0x8C0D0300`), patchable in-place without rebuilding `gen/*.cpp`:

| Range | Count / Content | Key Refs / Notes |
|---|---|---|
| `0x8C0C11EC..0x8C0C3168` | Net/Modem/Tournament/Chat/Server/Dial/Quick-chat + Net Name Entry | `fn_0c077fd8`, `fn_0c07a5fc` (mostly unreachable offline) |
| `0x8C0C4AAC..0x8C0C4B8C` | 15 Arena/Stage names (slots `11`–`19` B, leading-space centered) | Ptr table `0x8C0C491C..0x8C0C4954` |
| `0x8C0C5B94..0x8C0C60B8` | Hiragana/Katakana soft-keyboard grid table (stride `0x1C`) | Refs `0x8C095A3C`, `0x8C095C20`, `0x8C095D68` |
| `0x8C0C6289` (`98` B) | Hiragana keyboard row string | `fn_0c096064` (`0x8C09617C`) |
| `0x8C0C7144..0x8C0C7360` | Garage/Parts/Stats: `消費LF` (`7`), `ＬＦ不足` (`15`), `主装/軽装/重装騎兵用` (`11`), `頭部/胴体/腕部/脚部` (`7`), `騎士名/騎兵名` (`7`), `１Ｐ/ＶＳ/ＮＥＴ` (`7`), `総合/装備` (`7`), `スクワイア` (`11`), `指揮ポイント` (`15`), `総合評価` (`11`), `火/水/土/風 ` (`3`), `浮遊/滑走/歩行 ` (`7`) | `fn_0c098e6c`, tables `0x8C0C6CEC..0x8C0C6D08`, `0x8C0C6F2C..0x8C0C6F50`, `0x8C0C70A8..0x8C0C70C0` |
| `0x8C0CC120..0x8C0CC2E0` | VMU Save/Load prompts (`このファイルに上書き...`, `新規作成...`, `ファイルをセーブ/ロードしました`, `メモリーカードを選択...`, `ファイルが壊れてます`, `ＷＩＮ：`, `ＮＥＷ  ＦＩＬＥ`) | `fn_0c09d3c4`, `fn_0c09d9d4`, `fn_0c09df8a`, `fn_0c09e024`, `fn_0c09e348`, `fn_0c09e7a4` |
| `0x8C0CC394..0x8C0CDC7B` | 26 VMU error messages (fixed stride `0xFF`, `254` B slot each) | `fn_0c09f056` (`0x8C09F1BC`) |
| `0x8C0CDE24..0x8C0CDF48` | VMU banner/status/record labels (`ＦＲＡＭＥ ＧＲＩＤＥ`, `検索/ロード/セーブしています`, `騎士名：`/`騎兵名：`, `戦  績：１  Ｐ`, `Ｖ  Ｓ`, `ＮＥＴ`) | `fn_0c0a094a`, `fn_0c0a0e76` |
| `0x8C0CE410` (`15` B) | `スクワイア番号` | `0x8C0A5824` |
| `0x8C0CE484..0x8C0CE4C8` | Hangar Name Entry bottom prompts (8 strings, table above) | `fn_0c0a4fa4` (`0x8C0CE37C..0x8C0CE3A8`) |
| `0x8C0CF96C..0x8C0D02B8` | Debug PPP/IP/TCP `printf` strings (`\n`-terminated) | Network stack only — never shown to players |

---

## 4. `TALK.TDT` Proportional Kerning (`0xF0 0xF9`) & Story Text 16:9 Stretch

### `0xF0 0xF9 <pullback_px>` Buffer / Cap Safety
- **`talk.tdt` loader (`fn_0c0954dc` -> `0x8C095594` -> `0x8C02D348`):**
  - Calls `0x8C0DAB8C` (`gdFsGetFileSize`), rounds up to `2048`-byte sector (`+0x7FF`, `>> 11`, `<< 11`), and **dynamically allocates** via `0x8C0DBF9A` (`syMalloc`).
  - **Zero hardcoded total-file size cap** — expanding `MENU/TALK.TDT` with `0xF0 0xF9 <px>` (3 bytes per kerned glyph) cannot overflow the loader.
- **`draw_talk_string` (`fn_0c0955cc`, `0x8C0955CC..0x8C09573C`):**
  - Streams directly from the `TALK.TDT` entry pointer returned by `0x8C031EBE` (no stack/RAM copy buffer).
  - Control code parser (`0x8C095664..0x8C0956E0`): `0xF0 0xF9 <u8>` subtracts `(float)u8` from cursor `fr15` (`0x8C0956D2: fsub fr3, fr15`). Only constraint: operand is unsigned `0..255`.
  - Default step `fr14 = 24.0f` (`0x8C095644`); glyph advance `fr15 += fr14` (`0x8C09571E`); newline `fr13 += fr14` (`0x8C095696`).
- **Font page note:** `M_FONT_B_12.PVR` (`page=0x0C`) full-width glyphs + `0xF0 0xF9 <pullback_px>` is safe with zero buffer limits, and `M_FONT_B_13.PVR` (`page=0x0D`) rows 11–13 provides half-width ASCII without needing `0xF0 0xF9` if tighter glyphs are desired.

### Why Opening Story Text (`STORY_OP_00`) Stretched Horizontally at `16:9`
- **Glyph quad emitter:** `draw_talk_string` (`0x8C0955CC`) calls `fn_0c0a5f88` (`0x8C0A5F88`) at `0x8C09571A` (note: `0x8C0AC688` is a separate float/color helper).
- `fn_0c0a5f88` builds a **4-vertex quad** (`r5 = 4`, `r6 = 0x80000060` when textured) and calls **`0x8C0E6F7C`**, which dispatches through `0x8C1AABB8[1]` (`0x8C0E6658`) and `0x8C1AABC0[3]` (`0x8C0E6CB0`).
- `0x8C0E6658` computes **`1/w = -1.0f / z`** (for `z < -1.0f`, else `1.0f`) and stores it in `0x8C586F1C`; `0x8C0E6CB0` emits the TA strip via `0x8C102294` (Store Queue `0xE0000000`) — **type-4 polygon**, **not** type-5 sprite.
- **Exact `z` (`1/w`) across all 12 `draw_talk_string` callers:**
  - `0x8C0A53B4` (**`STORY_OP_00` opening story**), `0x8C08FC40`, `0x8C09205C`, `0x8C097D08`, `0x8C099FB4`, `0x8C09A894`, and `fn_0c0a4fa4` (Name Entry prompts `0x8C0A5060`): **`z = -1.1f` (`1/w = 0.909`)**.
  - `0x8C0A232C`, `0x8C0A2518`: `z = -1.01f` / `-1.03f` (`1/w = 0.990` / `0.971`).
  - `0x8C097D08`, `0x8C09800C`, `0x8C098D5C`, `0x8C098E54`: `z = -1.20f` / `-1.25f` (`1/w = 0.833` / `0.800`).
- **Root cause in `src/framegride.cpp`:** `p.hud.polygons` is currently **`false`** (default) and `p.hud.overlay_z = 1.0f`. Therefore **every** type-4 glyph quad at `1/w = 0.800..0.990` bypassed `dreamcomp/src/hud.cpp` completely and stretched horizontally at `16:9`.
- **Fix for `src/framegride.cpp`:**
  ```cpp
  p.hud.polygons = true;
  p.hud.polygon_min_z = 0.75f;  // covers all 12 draw_talk_string callers (0.800..0.990) & prompts (0.909)
  ```
  - `counts[z] >= p.hud.min_shared` (`2`) is already satisfied for every multi-glyph string at the same `z`.
  - Verify live at `16:9` (and with `F1` HUD inspector) that no 3D-projected UI panel sits at `1/w >= 0.75` and gets double-squeezed; if one does, test `polygon_min_z = 0.85f` or `packed_polygons_only = true`.
