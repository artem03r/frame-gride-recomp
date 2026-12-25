# Frame Gride — Phase 02 RE Map (Batched TOML + Hook Targets)

## 1. Phase 01 Log Triage
### Candidate relocations below `0x8C010000` — **ALL REJECTED (data/float tables, NOT SH-4 code)**
| Source | Size | Dest | First 16B | Classification |
|---|---|---|---|---|
| `0x0C1B7130` | `0x34` | `0x8C00007C` | `00000000 ffffffff...` | Data/sentinel table |
| `0x0C0D0B2C` | `0x5C` | `0x8C00C848` | `ffffffff 00000000...` | Data/sentinel table |
| `0x0C0D0780` | `0x74` | `0x8C00D008` | `ffffffff ffff0000...` | Data/sentinel table |
| `0x0C0D0784` | `0x70` | `0x8C00DABC` | `ffff0000 00000000...` | Data/sentinel table |
| `0x0C0C6B24` | `0x30` | `0x8C00DE58` | `06000000 00000000...` | Data table |
| `0x0C0C75E8` | `0x34` | `0x8C00EF00` | `0000803f 0000403f...` | Float table (`1.0, 0.75, 0.75, 8.0`) |
| `0x0C1B7C1C` | `0x60` | `0x8C00E5A0` | `00000000 0000803f...` | Float table (`0.0, 1.0, 1.0, 1.0`) |

**Do NOT add any of these to `[[relocations]]`.** The 3 Phase 00 Shinobi VBR relocations remain the complete valid set.

### Unmapped `write4` (`16` hits, `0xBC5F1B8C..0xBC5F4D3C`, stride `0x350`, frame `49`)
- Faulting insn: `pc=0x0C0B957C` inside **`fn_0c0b9448`** (`0x8C0B9448`, `8` callers: `0x8C0AC11C`, `0x8C0DE418`, `0x8C0F7E5C`, `0x8C0F7ED0`, `0x8C0F86A0`, `0x8C12048C`, `0x8C159E78`, `0x8C17318C`).
- `fn_0c0b9448` is a strided 2D/4-byte copy helper (`mov.l @r3,r2; mov.l r2,@r1` at `0x8C0B9592..94`). Register `r2=0xA0800284` (AICA sound RAM), `0xBC5F1B8C & 0x1FFFFFFF = 0x1C5F1B8C` (outside 16MB RAM — bit 28 set, likely uninitialized/strided pointer arithmetic in caller during boot).
- **TOML action:** None needed right now (0 traps, clean audio/video in Phase 01). Watch item for Phase 03 soak (check if caller is AICA/adx upload or unused buffer).

## 2. Static Function-Table Sweep (`functions.json` = `8,981` funcs)
- Found `408` contiguous pointer tables (`>=4` slots, `1,362` unique SH-4 prologue targets).
- **Only `9` verified SH-4 prologues missing** from `framegride.functions.json` (all Kamui render dispatch):
```toml
# Batch into [functions] extra in Phase 02:
0x0C146D0C, 0x0C147590, 0x0C14D924, 0x0C14DFA0,
0x0C14E2A0, 0x0C14E580, 0x0C14E820, 0x0C14F0A0, 0x0C14F320,
```

## 3. Verified Phase 02 Hook Targets (Core + Offline Fail-Out)
All verified as exact entries in `framegride.functions.json`:
| Addr | Function / Role | Notes |
|---|---|---|
| `0x8C0D4C0C` | `dp2_launch` (`sg_dpldr.bin` loader) | Called from **`fn_0c08fb7e`** @ `0x8C08FBA2` after `DP2_REGIST` check (`!= -3`). Single-point offline fail-out hook! |
| `0x8C0DE20E` | `vsync_idle_cb` (`syChain` VSYNC cb) | Increments `0x8C1AAAB8`, calls `0x8C0FB05C` |
| `0x8C0DED44` | `frame_wait` (main loop vsync/pacing) | Spins until elapsed >= `0x28870` (~30 Hz measured in Phase 01), calls `0x8C113560` |
| `0x8C0DEE18` | `frame_alt` (alt loop path) | Selected when `[0x8C2050C0 + 0x3C] != 0`; calls `0x8C113020`, inc `0x8C5862F4` |
| `0x8C113560` | `kmFlipFrameBuffer` (Kamui present) | Reads `0x8C1991B8`, `0x8C5E9D08` |
| `0x8C0D5588` | `ADXT_StartFname` | CRI ADX audio hook |
| `0x8C0D6544` | `mwPlyCreateSofdec` | CRI Sofdec FMV handle create |
| `0x8C0D67FE` | `mwPlyStartFname` | CRI Sofdec FMV playback start |

## 4. Ninja / Projection / Matrix Layer (`0x8C0E1858`..`0x8C0E4F44`)
- **Globals:** `0x8C5862A4` (control/mode flag), `0x8C5862C4`/`0x8C5862C8` (screen/clip pair written by `0x8C0E3D34`), `0x8C5862D8`/`0x8C5862DC` (written by `0x8C0E3D34` & `0x8C0E3D6A`), `0x8C5862E0` (4-float struct written by `0x8C0E3D74`), `0x8C5862F8`/`0x8C5862FC`/`0x8C586300` (`-near, -far, 1/(far-near)` written by `0x8C0E3D8E`), `0x8C586310`/`0x8C586314` (matrix stack ptr/limit).
- **Verified Ninja functions:**
  - `0x8C0E3D34` — screen/view init (1 game ref: `init()` @ `0x8C011250`)
  - `0x8C0E3D64` — sets `0x8C5862A4` (6 game refs: `0x8C01125C`, `0x8C01148C`, `0x8C02A054`, `0x8C050154`, `0x8C0540D8`, `0x8C05EADC`)
  - `0x8C0E3D74` — copies 4 floats to `0x8C5862E0` (3 game refs: `0x8C02F9B0`, `0x8C03737C`, `0x8C077E58`)
  - `0x8C0E3D8E` — `njSetClip(near, far)` (`0` literal game refs; reached via direct/Ninja internal call)
  - `0x8C0E3EE4` — `njInitMatrix` (`init()` @ `0x8C011248`)
  - `0x8C0E3DD8` (`130` refs) = `njCalcPoint`, `0x8C0E3DF0` (`19` refs) = `njCalcVector`
  - `0x8C0E4798` (`261` refs) = `njPushMatrix`, `0x8C0E47DC` (`263` refs) = `njPopMatrix`
  - `0x8C0E4860` (`103`), `0x8C0E4AC8` (`81`), `0x8C0E4B64` (`20`), `0x8C0E4A34` (`8`) = `njRotate*`
  - `0x8C0E4C00` (`98` refs) = `njTranslate`
  - `0x8C0E4F28` (`26`) / `0x8C0E4F38` (`32`) = `njCos` / `njSin`
  - `0x8C0E18D0` (`7`) = `njSetTextureNum`, `0x8C0ECC5E` (`81`) = `njDrawModel`
- **Important finding on `njSetCamera` / `njSetPerspective` / camera updaters / Lock-On:**
  - Standard Katana `njSetCamera` was **not** matched by literal pool refs in `0x8C0E3xxx`. FromSoftware drives projection/view matrices directly via `0x8C0E3D34/64/74` + `0x8C0E3EE4`/`njPushMatrix`/`njRotate*`/`njTranslate` (and `0x8C0EA538`, `7` game refs: `0x8C01E994`, `0x8C01EC90`, `0x8C090800`, `0x8C090954`, `0x8C092780`, `0x8C09A3FC`, `0x8C0A3F0C`, looks like a look-at/direction helper using `fsca+fsrra`).
  - **Next step (Phase 02 runtime probe):** Trace `0x8C0E3D34`, `0x8C0E3D64`, `0x8C0E3D74`, `0x8C0E3D8E`, `0x8C0EA538`, and `0x8C0DF2BC` (top Shinobi helper, `61` game refs — likely `pdGetPeripheral` or `njWaitVSync`/`syMalloc`) while stepping Garage -> Arena -> Lock-On to pin exact `ax/ay`/camera structs, lock-on flag, yaw sign, and cullers with 100% certainty before writing orbit/widescreen math.

## 5. Localization Reference (Ready for Phase 02)
- Dynamic text: `/MENU/TALK.TDT` (`28,913` B, `TXTCONV `, `388` entries, `6,394` glyphs, **0 parse errors**). Grammar: `0xFF` end, `0xF0 0xFE` newline (2 B), `0xF0 0xFA/FC/F8 <b1>` (3 B), else `(page 0x00..0x0D, col<<4, row<<4)` (3 B).
- Built-in Latin glyphs: `M_FONT_B_12.PVR` (`page=0x0C`, rows 0–3: `0-9A-Za-z`, space `(0x0D,0x00,0x40)`); `M_FONT_B_13.PVR` (`page=0x0D`, rows 11–13: half-width ASCII + punctuation).
- Finite baked-JP UI `.PVR` set (`10` sheets): `UI_STRING`, `TITLE_MENU` (bottom 3 rows), `PARAM_NAME00/01`, `MENU_BTN00/01`, `MAPNAME00` (right col), `MAPNAME01`, `BATTLE00/01`. (`TITLEMENU0/1`, `VM_MENU`, `NOWLOAD`, `OP/ED/TI` plates are EN or text-free.)
- `talk.tdt` loader refs: `0x8C032178`, `0x8C095630`; `m_font_b` table: `0x8C0C6234` (ref `0x8C095624`).

## 6. Batched Phase 02 `game/framegride.toml` Delta (do NOT apply until `src/framegride.cpp` hooks match)
1. Add the `9` verified `0x0C14xxxx` Kamui functions above to `[functions] extra`.
2. Add `[hooks]` in the same edit as `src/framegride.cpp` (`0x8C0D4C0C` = `dp2_launch@entry`, `0x8C0DE20E` = `vsync_idle_cb@entry`, plus the runtime-verified camera/aspect/input hooks after Phase 02 probe).
