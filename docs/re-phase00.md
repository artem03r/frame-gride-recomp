# Frame Gride — Phase 00 Reverse Engineering Report

## 1. Disc Identity (`IP.BIN`, Track 3 Sector 0)
| Field | Value |
|---|---|
| Hardware ID | `SEGA SEGAKATANA` |
| Maker ID | `SEGA ENTERPRISES` |
| Maker Name | `SEGA LC-T-342` (FromSoftware) |
| Title | `FRAME GRIDE` |
| Product Code | `T34201M` |
| Version | `V4.000` |
| Release Date | `19990705` |
| Region / Area | `J` (Japan) |
| Device Info | `4F91 GD-ROM1/1` |
| Peripherals | `2799A10` |
| Boot File | `1ST_READ.BIN` |
| Volume ID | `FRAME_GRIDE` (`504,150` sectors, LBS `2048`) |
| `1ST_READ.BIN` Size | `1,768,580` bytes (`0x1AFC84`) |
| `1ST_READ.BIN` SHA-1 | `87b7caac2ce31959d173bc657c32c332a01ff93f` |
| Tracks | Track 1 MODE1/2352 (`705,600` B), Track 2 AUDIO (`2,088,576` B), Track 3 MODE1/2352 (`1,185,760,800` B) |

## 2. Disc Filesystem Summary (`552` entries, `382,694,345` B / `364.97` MiB)
- **Boot & Network Loader Binaries:**
  - `/1ST_READ.BIN` (`1,768,580` B) — **SEGA Katana SH-4** (NOT WinCE). All game code lives here.
  - `/SG_DPLDR.BIN` (`14,856` B), `/MAIGO.BIN` (`14,856` B), `/2_DP.BIN` (`3,567,780` B) — DreamPassport 2 browser/online loader binaries. **No external gameplay code overlays.**
- **Game Data Archives (`MGFL` format):**
  - `/PVR.MGF` (`50,595,840` B, `2,359` entries; manifest `/PVR.TXT`)
  - `/ETC.MGF` (`14,745,600` B, `134` entries; manifest `/ETC.TXT` — squire & boss `.nj` models)
  - `/EFFECT.MGF` (`7,065,600` B, `294` entries)
  - `/MENU.MGF` (`2,842,624` B, `198` entries)
  - `/P_M_K.MGF` (`1,728,512` B, `175` entries)
- **Parameter Text Files (Shift-JIS, root):**
  - `/PARAM.TXT` (`9,951` B — `@BODY`, `@HEAD`, `@CORE`, `@ARM`, `@LEG`, `@GUN`, `@BULLET`, `@SWORD`, `@BACK WEAPON`, `@SHIELD`)
  - `/AT_PARAM.TXT` (`51,857` B — attack params)
  - `/SQUIER.TXT` (`5,812` B), `/MAT.TXT` (`3,226` B), `/ETC.TXT` (`4,754` B), `/SMOKE.TXT` (`299` B), `/PVR.TXT` (`54,907` B)
- **Audio (CRI ADX / AFS + Yamaha Manatee):**
  - `/BGM.AFS` (`59,598,848` B, `25` ADX tracks; header magics `80 00 07 FC` etc.)
  - `/DPETC/VOICE.AFS` (`19,427,328` B, `383` entries — DreamPassport 2 voice clips)
  - `/DPETC/MANATEE.DRV` (`36,064` B), `/DPETC/DP2SOUND.MLT` (`1,743,840` B); game also references `fg_menu.mlt` (likely inside `MENU.MGF` or `ETC.MGF`).
- **Sofdec FMVs (`.SFD`):**
  - `/MENU/CS1LOGO2.SFD` (`1,912,832` B)
  - `/MENU/FGOPCG06.SFD` (`51,738,624` B — opening CG)
  - `/MENU/FGROLL01.SFD` (`60,317,696` B — staff roll/credits)
  - `/MENU/DEMO.SFD` (`74,309,632` B — attract demo)
- **UI/Menu Assets (`/MENU/`):** `394` `.PVR` files (VQ-compressed `df=0x03`, `pf=0x00/0x01/0x02`), `/MENU/TALK.TDT` (`28,913` B), `/MENU/VM_ICON.DAT` (`544` B).

## 3. Binary Layout & SDK Versions (`1ST_READ.BIN`)
- Load: `0x8C010000` | Link: `0x0C010000` | Entry: `0x8C010000` | End: `0x8C1BFC84`
- Game code: `0x8C010000`–`0x8C0BEFFF` | `.rodata`: `0x8C0BF000`–`0x8C0D0FFF` | Middleware/SDK: `0x8C0D1000`–`0x8C196FFF` | SDK rodata & `.data`: `0x8C197000`–`0x8C1BFC84`
- Startup clears `0x8C00C000`–`0x8C00F400` and jumps to CRT `0x8C0100A0` -> `main()` at `0x8C01017C`.
- **SDK versions:**
  - `Shinobi Ver 1.42` (`Apr 02 1999`), `syStart Ver 1.07`, `syInt/syChain/syMalloc/syCache Ver 1.35`, `gdFs Ver 1.07`, `pd Ver 1.46`, `bu Ver 1.44`
  - `Ninja Ver 01100092` (`Jun 14 1999`)
  - `KAMUI Ver 1.09` (`Jun 08 1999`)
  - `ADXT Ver.5.55`, `ADXF Ver.5.52`, `mwSfd Ver.1.28`, `mwPly Ver.1.23`, `CRI SFD Ver.1.12`
  - `sd Ver 1.97.04` (`May 24 1999`)
  - `UDPDwl Ver 1.10`, `NETENGINE Ver 1.10`, `ntInf Ver 2.00`, `ntMdm Ver 2.00`, `modem Ver 1.013`

## 4. Verified `[[relocations]]` & Extra Functions
Copied by `0x8C0FB236..0x8C0FB320` (no `VBR+0x000` stub copied in Shinobi 1.42):
- `0x0C120F8C` (size `0x34`) -> `0x8C000100` (`VBR+0x100`, `no_fold = true`, reads `EXPEVT` -> `0x8C1212C8`, jumps to `0x8C120FF4`)
- `0x0C120F8C` (size `0x34`) -> `0x8C000400` (`VBR+0x400`, `no_fold = true`, identical copy)
- `0x0C120FC0` (size `0x34`) -> `0x8C000600` (`VBR+0x600`, `no_fold = true`, reads `INTEVT` -> `0x8C1212C8`, jumps to `0x8C120FF4`)

`[functions] extra`:
- `0x0C120FF4` — common exception/IRQ register-save handler (only jumped to from relocated stubs)
- `0x0C1212D4` — default IRQ vector handler written across `VBR` table by `0x8C0FB342` and `0x8C0FB158`

## 5. Key Verified Addresses (Phase 00) & Phase 02 Targets
- `main()`: `0x8C01017C` -> calls `init()` `0x8C01107A`, loop `tick()` `0x8C011376` (exits `< 0` -> `0x8C01179E`).
- Main state struct: `0x8C2050C0` (`+0x34 == 2 && +0x50 == 2` skips `0x8C0DBBEE`; `+0x38 == 10` checks task `0x8C05E79C` via task finder `0x8C011A40` over table `0x8C205714`, size `0x16480`; `+0x3C` selects frame-wait path `0x8C0DEE18` vs `0x8C0DED44`).
- Frame pacing / present:
  - `0x8C0DED44` — frame-wait loop spinning until elapsed delta (`0x8C0DC3D2` / `0x8C0DC3DC` / `0x8C0DC416`) reaches `0x00028870`, then calls `0x8C113560` (Kamui flip/display). **Exact native rate (30 vs 60 FPS) must be confirmed in Phase 01 headless pacing.**
  - `0x8C0DEE18` — alternate path calling `0x8C113020` and incrementing `0x8C5862F4`.
  - `0x8C0DE20E` — `syChain` VSYNC callback (increments `0x8C1AAAB8`, calls `0x8C0FB05C`).
  - `0x8C0DE22C` — direct `0xA05F810C` VBlank polling loop.
- Online / DreamPassport fail-out:
  - **`0x8C0D4C0C`** — loads `"sg_dpldr.bin"` (`0x8C196EA4`) to `0x8C008300` and jumps to it. Called from `0x8C08FBA2` (immediately after `DP2_REGIST` check at `0x8C08FB98` returning `!= -3`). Safe single-point offline fail-out hook target.
- Audio / FMV entry points (est. prologues, verify in Phase 01 `functions.json`):
  - `ADXT_StartFname`: `0x8C0D5588` (error literal `0x8C0D5758`)
  - `mwPlyCreateSofdec`: `0x8C0D6544` (error literal `0x8C0D65C4`)
  - `mwPlyStartFname`: `0x8C0D67FE` (error literal `0x8C0D6854`)
- Still to pin in Phase 02 (using generated `framegride.functions.json`):
  - Exact `njSetCamera`, `njSetPerspective`, `njSetAspect`, `njSetScreen`, `njControl3D`, camera updaters (Garage, Arena, Hard Lock-On, Intro/Cutscene), frustum/arena cullers, and OIT/ModVol usage.
  - Note: `0x8C105E82..0x8C105ED8` is PVR texture loader (`'PVRT'` magic check at `0x8C105EC6`). `fsca+fdiv` hits found at `0x8C0E50A6` and `0x8C106588`.

## 6. Localization Audit (CRITICAL — GOOD NEWS, NO BLOCKER)
### Dynamic Text: `/MENU/TALK.TDT` (`28,913` bytes, `388` entries)
- Format: **`TXTCONV `** header (8 B), followed by `388` pairs of `(u32 id, u32 offset)`, then `25,801` B of payload.
- Encoding: **NOT Shift-JIS — custom 3-byte font-atlas coordinates!**
  - Each entry begins with an ASCII key name + `\0` (e.g., `STORY_OP_00`, `FRAME_N_NAME_00`, `LEG_N_NAME_00`, `DLG_WARN_EQUIP`, `DP2_REGIST`).
  - Each glyph is **3 bytes**: `(page 0x00..0x0D, col_nib<<4, row_nib<<4)` indexing the `16×16` grid of `/MENU/M_FONT_B_00.PVR`..`M_FONT_B_13.PVR` (`512×512` VQ ARGB4444).
  - Control codes observed: `0xF0 0xFE` (newline, `342`x), `0xF0 0xFA` (`21`x), `0xF0 0xFC` (`52`x), `0xFF` (end-of-string, `388`x).
- **Total volume is SMALL (~`6,326` glyphs across `388` entries, max entry body `421` B):**
  - `SQU`: 64, `MANI`: 32, `HEAD/CORE/ARM/LEG`: 30 each (120), `MAT`: 26, `KNIGHT`: 22, `GUN/KEN/CAN/TATE`: 16 each (64), `DLG`: 15, `STORY`: 9 (`OP_00..04`, `ED_00..03`), `FRAME`: 6, `situmon00..09`: 27, `ETC`: 1, `DP2`: 1.
- **Native Latin/ASCII font support: YES!**
  - `M_FONT_B_12.PVR` (`page = 0x0C`) contains **full-width `0-9`, `A-Z`, `a-z`** right in rows 0–3 — usable **with zero renderer changes** via 3-byte `(0x0C, col, row)` indices!
  - `M_FONT_B_13.PVR` (`page = 0x0D`) additionally contains **half-width ASCII** (`!"#$%&'()*+,-./0-9:;<=>?@ A-Z a-z`) in rows 11–13 (check renderer UV/advance before using half-width).
- Loader xrefs: `talk.tdt` at `0x8C0BFC90` (`0x8C032178`) and `0x8C0C6274` (`0x8C095630`); `m_font_b_00..13.pvr` table at `0x8C0C6234` (ref `0x8C095624`).

### Baked UI `.PVR` Textures (FINITE & SMALL — ~10 sheets, NOT hundreds)
- **Already English:** `TITLEMENU0.PVR`, `TITLEMENU1.PVR`, `VM_MENU.PVR`, `NOWLOAD.PVR`, plus top half of `TITLE_MENU.PVR` (`NEW GAME`, `CONTINUE`, `NET GAME`, `VS`, `PRESS START`) and left half of `MAPNAME00.PVR` (`Ruins of Ancient`, `Forgotten Temple`, etc.).
- **Baked Japanese UI needing EN replacement textures (for EN toggle via `textures/` or built-in mod):**
  1. `UI_STRING.PVR` (256x256, ~13 Garage labels)
  2. `TITLE_MENU.PVR` (bottom 3 rows: 8 Garage sub-labels)
  3. `PARAM_NAME00.PVR` (256x256, 18 stat labels)
  4. `PARAM_NAME01.PVR` (256x256, 9 stat labels)
  5. `MENU_BTN00.PVR` (256x256, 13 button labels)
  6. `MENU_BTN01.PVR` (256x256, 12 option/sound labels)
  7. `MAPNAME00.PVR` (512x512, JP map name column alongside existing EN names)
  8. `MAPNAME01.PVR` (512x512, class/element labels)
  9. `BATTLE00.PVR` & `BATTLE01.PVR` (512x512, 10 knight bios/titles/names)
- **Verify in Phase 02:** Spot-check `OP00..04.PVR`, `ED00..04.PVR`, `TI00..03.PVR` (story/title plates) to confirm no hidden baked text.
- **Note on length limits:** English translations inside `TALK.TDT` are ~2–3× longer in character count than Japanese kanji (3 B/glyph). With `M_FONT_B_12` full-width glyphs, check fixed display/buffer sizes in `0x8C032124` / `0x8C095630` and keep EN strings concise; switching to `M_FONT_B_13` half-width ASCII requires verifying glyph-advance width.

## 7. Risks & Notes
- **Modem / Online:** `2_DP.BIN` / `SG_DPLDR.BIN` / `UDPDwl` / `ntMdm` are linked; hook `0x8C0D4C0C` to fail out cleanly offline.
- **Frame rate:** Must measure native pacing (`sub_8C0DED44` `0x28870` threshold) in Phase 01 before choosing 30 vs 60 Hz logic assumptions.
- **No external code overlays:** Big win — single `1ST_READ.BIN` translation unit (+3 tiny VBR relocations).
- **TOML discipline:** Keep `[hooks]` empty until Phase 02 `framegride.functions.json` is generated and `src/framegride.cpp` implements matching handlers.
