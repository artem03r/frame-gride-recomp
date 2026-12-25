# Frame Gride (`T34201M V4.000`) — Final Polish RE Audit (`#105`)

All addresses are SH-4 virtual addresses in `1ST_READ.BIN` (base `0x8C010000`, `1,768,580` B). Function names match `build/game/gen/framegride.functions.json` (`8,986` entries). Zero repo code/TOML files were modified in this pass.

---

## 1. MAJOR — Controls Still Stock (`Right Stick` dead, `Left Stick` still Quick-Look)

### Root Cause (100% Verified)
- **`0x8C0DB7F8` (currently hooked as `"pd_unpack"` in `game/framegride.toml`) is `pdInitPeripheral`, NOT a per-frame unpacker.**
  - It has **only 1 caller**: `ptr@0x8C01032C` (`fn_0c0102ca+0x62`, init sequence).
  - It calls `memset(0x8C5853F0, 0, 0x4E0)` (`0x8C0B9A34`), sets `0x8C5853E4 = 1`, `0x8C5853E8 = 0`, `0x8C5853EC = 0`, `0x8C585930 = mode`, and initializes Maple (`0x8C0FB70C`).
  - It **never runs per-frame**, so `DC_HOOK_EXIT(pd_unpack)` never swapped live controller state.
- **Actual per-frame Maple callback:** `fn_0c0dbbee` (`0x8C0DBBEE`, registered via `fn_0c01017c+0x68` and `fn_0c0dee18+0x90`).
  - Loops `r13 = 0..23` (`r9 = 24`), `r14 = 0x8C5853F0 + r13 * 52` (`PDS_PERIPHERAL*`).
  - Saves `old_on` (`r14 + 0x2C = r14 + 0x08`) at `0x8C0DBC64`.
  - For connected pads (`type & 0x21`, `func_data == 0`, `size == 8`), calls **`bsr 0x8C0DB9B4` (`pd_parse_pad(r4=PDS_PERIPHERAL*, r5=raw, r6=port)`)** at `0x8C0DBC9A`.
  - `fn_0c0db9b4` writes `on` (`+0x08`, `0x8C0DBA94`, XORed with `-1` when `0x8C585930 == 0` -> active-high `1 = pressed`), `r` (`+0x18`), `l` (`+0x1A`), `x1` (`+0x1C`, `0..255` shifted by `-128` -> `-128..+127`), `y1` (`+0x1E`), `x2` (`+0x20`), `y2` (`+0x22`).
  - **Immediately after return** (`0x8C0DBCCA..0x8C0DBCFA`), `fn_0c0dbbee` automatically computes `off` (`+0x0C`), `press` (`+0x10`), and `release` (`+0x14`) from `+0x08` and the saved `old_on` (`+0x2C`).
- **No guest bypasses:** `0x8C5853F0` has only 4 literal refs in the entire binary (`fn_0c0db7f8`, `fn_0c0db9b4`, `fn_0c0dbd1e`, `fn_0c0dbe4a`). Both `arena_pad_copy` (`0x8C0154EA` -> `0x8C24F1F8`) and `pad_get` (`0x8C08E268`) copy directly from `pdGetPeripheral(0)` (`0x8C5853F0`).
- **Host side verified clean:** `dreamcomp/engine/render/src/vk/window.cpp:707-722` unconditionally populates `aim_rstick_x_` / `aim_rstick_y_` from `SDL_GAMEPAD_AXIS_RIGHTX` / `RIGHTY` when `!game_input_blocked_ && !capturing_ && !pads_.empty() && pads_[0]`, and `consume_aim()` (`window.cpp:889-902`) returns them cleanly.

### Exact Fix Recipe (`game/framegride.toml` + `src/framegride.cpp`)
1. Replace `"0x8C0DB7F8" = "pd_unpack"` in `game/framegride.toml` with:
   ```toml
   "0x8C0DB9B4" = "pd_parse_pad"   # Per-frame Maple pad parser (leaf fn; in framegride.functions.json)
   ```
2. In `DC_HOOK_ENTRY(pd_parse_pad)`: save `g_state.pad_parse_target = c.r[4]; return false;` (`fn_0c0db9b4` is a leaf function — no recursion).
3. In `DC_HOOK_EXIT(pd_parse_pad)`:
   - Return immediately if `!g_state.twin_stick_camera` or `(g_state.pad_parse_target & 0x1FFFFFFFu) != 0x0C5853F0u` (P1 only; leaves P2 & Classic mode untouched).
   - Read `active_high = (m.read32(0x8C585930u) == 0u)`, `orig_on = m.read32(0x8C5853F0u + 0x08u)`, `lx = (int16_t)m.read16(+0x1Cu)`, `ly = (int16_t)m.read16(+0x1Eu)`.
   - Map `lx/ly` (deadzone `48`) to D-Pad bits (`Up=0x10`, `Down=0x20`, `Left=0x40`, `Right=0x80`): `new_on = active_high ? (orig_on | dpad_bits) : (orig_on & ~dpad_bits)`.
   - Read `consume_aim()` once per `vblank_counter` (`cached_look_x/y`, `-127..+127`, respecting `invert_y`).
   - Write **`+0x08 = new_on`**, **`+0x1C = cached_look_x`**, **`+0x1E = cached_look_y`**.
   - **Drop manual `+0x0C/+0x10/+0x14` & `prev_p1_on` tracking** — `fn_0c0dbbee` computes them natively on return (`0x8C0DBCCA..0x8C0DBCFA`).

---

## 2. MAJOR — Camera Zoom Does Nothing (`Close / Default / Far / Wide` identical)

### Root Cause (100% Verified)
- **`njSetCamera` (`0x8C0EA68C`) overwrites `_nj_screen_.dist` (`0x8C58625C`) on every single call.**
  - At `0x8C0EA8AE..0x8C0EA8B6`:
    ```sh4
    0x8C0EA8AE: mov.l @(0x8C0EA92C), r3   ; r3 = 0x8C58625C (_nj_screen_.dist)
    0x8C0EA8B2: fmul fr3, fr0
    0x8C0EA8B4: fdiv fr0, fr12            ; recomputes dist from g_cameras[0].ang
    0x8C0EA8B6: fmov.s fr12, @r3          ; clobbers _nj_screen_.dist every frame!
    ```
  - Therefore scaling `0x8C58625C` in `nj_set_screen` (`0x8C0EDCBC`, called only via `fn_0c0176e8`) and `on_port_vblank` (`reassert_zoom`) got **immediately overwritten back to `~300.0f`** (`NJS_SCREEN[0] @ 0x8C0D0D74`: `dist=300, h=640, d=480, cx=320, cy=240`) before Arena 3D draws ran.
  - `njSetCamera` also writes `0x8C586288` / `0x8C58628C`, and does **NOT** overwrite `ax` (`0x8C586290`) or `ay` (`0x8C586294`) — which is why Hor+ widescreen worked.
- **Scale mismatch:** `dreamcomp/src/frontend/menu_ui.cpp:692` advertises distance `0.80× / 1.00× / 1.25× / 1.50×`, while `framegride.cpp:113` used `1.18 / 1.00 / 0.84 / 0.72`.

### Exact Fix Recipe (Recommended: FOV/Projection Zoom — Zero Wall Clipping)
1. In `game/framegride.toml`, change `"0x8C0EA68C" = "nj_set_camera@entry"` to:
   ```toml
   "0x8C0EA68C" = "nj_set_camera"   # entry + exit (already in framegride.functions.json)
   ```
2. In **`DC_HOOK_EXIT(nj_set_camera)`**:
   - Read `raw_d = dreamcomp::read_f32(m, 0x8C58625Cu)`.
   - If `std::isfinite(raw_d) && raw_d > 1.0f`: save `g_state.orig_dist = raw_d; g_state.has_orig_dist = true;` and write `raw_d * g_state.dist_zoom_scale`.
   - Use reciprocal distance scales for unmistakable framing: `close = 1.25f`, `default = 1.00f`, `far = 0.80f`, `wide = 0.67f` (larger `dist` = zoomed in, smaller `dist` = zoomed out).
3. *(Why NOT translate `NJS_CAMERA.pos` along `-norm(vect)` inside `nj_set_camera@entry`? Guest arena wall collision already ran before `njSetCamera`, so pulling `pos` back can clip behind stage walls in tight arenas. Scaling `_nj_screen_.dist` in `nj_set_camera@exit` avoids wall clipping completely.)*

---

## 3. Widescreen HUD Mismatch: `[START] Confirm` Overlap + `(A) 決定` Gap + Enemy Sub-Gauge Shift

### Exact Root Cause (Mathematical Match to `media_1798213815752_cc3d564b.jpg`)
In `fn_0c07a5fc` (Net Name Entry bottom bar):
- Button sprites (`fn_0c077dec` -> `fn_0c077d06` -> `fn_0c0e7368`):
  - `(A)`: `x=32, w=32` (right edge `64`), `fr4 = -50.0f` (`0x8C07AA80`)
  - `(B)`: `x=160, w=32` (right edge `192`), `fr4 = -40.0f` (`0x8C07AA88`)
  - `(Y)`: `x=288, w=32` (right edge `320`), `fr4 = fr12`
  - **`[START]`**: `x=480, w=62` (right edge **`542`**), `fr4 = -90.0f` (`0x8C07AA8C`)
- Text labels (`r12 = 0x8C0957B0`, `draw_sjis_string`, **type-4 quads at `z = -1.1f`, `1/w = 0.909 >= polygon_min_z = 0.75f`**):
  - `0x8C0C1658` (`決定`): `fr4 = 64.0f` (`0x8C07AA94`)
  - `0x8C0C1660` (`Cancel`): `fr4 = 192.0f` (`0x8C07AA9C`)
  - `0x8C0C169C` (`Kana/Kanji`): `fr4 = 320.0f` (`0x8C07AAA4`)
  - `0x8C0C1674` (`Confirm`): `fr4 = 542.0f` (`0x8C07AAAC`)
- **Why `Confirm` sits dead on top of `[START]` at `16:9` (`k = 0.75`):**
  - `dreamcomp/src/hud.cpp` squeezes **text** (`1/w = 0.909 >= 0.75f`) around `cx = 320.0f`:
    - `決定`: `320 + (64 - 320) * 0.75 = 128.0` (**`20.0%`**)
    - `Cancel`: `320 + (192 - 320) * 0.75 = 224.0` (**`35.0%`**)
    - `Kana/Kanji`: `320 + (320 - 320) * 0.75 = 320.0` (**`50.0%`**)
    - **`Confirm`: `320 + (542 - 320) * 0.75 = 486.5` (`76.0%`)**
  - Meanwhile the button sprites emitted by `fn_0c077d06` -> `fn_0c0e7368` (depth below `rule.polygon_min_z = 0.75f`) **stayed stretched at `16:9`**, putting **`[START]` at `480..542` (`75.0%..84.7%`)** — directly behind `"Confirm"` (`76.0%`).
- **Bonus check (`f3bug_screenshot-005.png` — top-right Arena enemy sub-gauge shifted right):**
  - **Same mechanism:** visual inspection confirms the hollow grey/gold enemy sub-gauge sits shifted right past the enemy HP bar. Any 2D HUD quad below `p.hud.polygon_min_z = 0.75f` (or isolated `counts[z] == 1` below `p.hud.overlay_z = 0.79f`) stays stretched at `16:9` while sibling bars/frames squeeze toward `320`.
- **Fix recommendation:** Inspect both Net Name Entry & Arena live with `F1` HUD inspector to record the exact `1/w` (and `type = 4` vs `5`) of the button sprites and enemy sub-gauge, then either lower `p.hud.polygon_min_z` / `overlay_z` (if safe from 3D UI) or add targeted `hud.overrides` entries. Note: **do NOT blindly move `0x8C07AAAC` (`542.0f`)**, because at `4:3` `542.0f` is already exact (`480 + 62 = 542`).

---

## 4. Net Play Baked `.PVR` Atlases

- **FOUND in `tex_dump/` — Missing from `tools/build_en_ui.py`:**
  - **`256x256_vq1555_0464a6761c7d4b1f.png`** (exact `dreamcomp` v1 XXH64 hash: **`0464a6761c7d4b1f`**, same 2×8 stone-plate layout as `MENU_BTN00`/`MENU_BTN01`):
    | Row | Left Col | Right Col |
    |---|---|---|
    | 0 | `対戦を放棄` (`Forfeit`) | `ユーザー名` (`Username`) |
    | 1 | `Yes` (`Yes`) | `パスワード` (`Password`) |
    | 2 | `No` (`No`) | *(blank)* |
    | 3 | **`名 前`** (`Name`) | *(blank)* |
    | 4 | **`サーバー`** (`Server`) | *(blank)* |
    | 5 | `騎兵設定` (`Frame Setup`) | *(blank)* |
    | 6 | `対戦終了` (`End Match`) | *(blank)* |
    | 7 | `対戦名` (`Match Name`) | *(blank)* |
- **Still uncaptured:** **`ダイヤル開始`** and **`設定`** on the Net Dial-Up menu (`media_1798214300137_54e394e0.jpg`) are **not** in `MENU_BTN00`, `MENU_BTN01`, or `0464a6761c7d4b1f`, and `1ST_READ.BIN` has zero standalone SJIS string for `設定`. Capture/dump textures live on the Net Dial-Up screen to get that 2nd Net plate atlas XXH64 hash.
- *(Reminder: `tools/build_en_ui.py` already covers the 12 other EN UI sheets: `UI_STRING`, `TITLE_MENU`, `PARAM_NAME00/01`, `MENU_BTN00/01`, `MAPNAME00/01`, `BATTLE00/01`, `OPEN`, `END`.)*

---

## 5. Complete Remaining `1ST_READ.BIN` Shift-JIS Audit (`0x8C0C0000..0x8C0D0500`)

Scan found `1,068` NUL-terminated SJIS strings (`98` already patched in `src/framegride.cpp` `kPatches`). Excluding float/binary false positives and the `26` fixed-stride `254` B VMU error strings (`0x8C0CC394..0x8C0CDC7B`, previously cataloged in `docs/re-loc-polish.md`), below are the **remaining verified UI strings** — every `en_text` verified `len(en_text) < slot_len` (zero overflows).

### High-Priority Net Play UI + Dial-Up + Bottom Prompts (`kPatches` Additions)
| VA | Slot | Original SJIS | EN Replacement | Notes |
|---|---|---|---|---|
| `0x8C0C1658` | `8` | `決定` | `OK` | **15 callers** (every Net screen incl. Net Name Entry & Dial-Up) |
| `0x8C0C1D04` | `5` | `選択` | `Move` | **12 callers** (every Net screen bottom prompt) |
| `0x8C0C1610` | `12` | `サーバー` | `Server` | `fn_0c0791ec` |
| `0x8C0C161C` | `12` | `お知らせ` | `Notice` | |
| `0x8C0C1638` | `8` | `新規` | `New` | |
| `0x8C0C1C60` | `41` | `通信対戦サーバーに接続します` | `Connect to the online battle server.` | Verified `fn_0c07ce58` |
| `0x8C0C1C89` | `41` | `通信対戦での名前を変更します` | `Change your online battle name.` | Sibling help bubble |
| `0x8C0C1CB2` | `41` | `接続先のサーバーを変更します` | `Change the target server.` | Sibling help bubble |
| `0x8C0C1CDB` | `41` | `モデムの設定を変更します` | `Change modem settings.` | Sibling help bubble |
| `0x8C0C1EBC` | `20` | `東京サーバー` | `Tokyo Server` | (`0x8C0C1ED0` is already `"Tokyo"`) |
| `0x8C0C21A8` | `13` | `電話番号変更` | `Edit Phone` | |
| `0x8C0C21F0` | `13` | `ダイヤル中断` | `Cancel Dial` | |
| `0x8C0C2204` | `24` | `秒後にリダイヤルします` | `s until redial.` | |
| `0x8C0C221C` | `16` | `ダイヤル開始` | `Start Dial` | `fn_0c080830` |
| `0x8C0C225C` | `12` | `回線切断` | `Disconnect` | |

### Remaining Net Modem / Dial / Lobby / Error / Help Strings
| VA | Slot | Original SJIS | EN Replacement |
|---|---|---|---|
| `0x8C0C11EC` | `20` | `にダイヤル中です` | ` is dialing...` |
| `0x8C0C1200` | `16` | `に接続中です` | ` connecting...` |
| `0x8C0C1210` | `16` | `に接続しました` | ` connected.` |
| `0x8C0C1220` | `52` | `話し中です、サーバーが混んでいる可能性があります` | `Line busy. The server may be full.` |
| `0x8C0C1254` | `40` | `回線が抜けていないか、モデムの設定が` | `Check that the phone line is plugged in` |
| `0x8C0C127C` | `40` | `間違っていないか、確認してください。` | `and modem settings are correct.` |
| `0x8C0C12A4` | `32` | `ダイヤルトーンが聞こえません` | `No dial tone detected.` |
| `0x8C0C12C4` | `24` | `回線が抜けていないか` | `Check the phone line` |
| `0x8C0C12DC` | `20` | `確認してください` | `connection.` |
| `0x8C0C12F0` | `28` | `サーバーの反応がありません` | `No response from server.` |
| `0x8C0C130C` | `24` | `接続先をご確認ください` | `Check server settings.` |
| `0x8C0C1324` | `24` | `回線が切断されました` | `Line disconnected.` |
| `0x8C0C133C` | `24` | `に接続できませんでした` | ` could not connect.` |
| `0x8C0C1354` | `24` | `モデムが見つかりません` | `Modem not found.` |
| `0x8C0C136C` | `40` | `モデムが外れていないかご確認ください` | `Check modem connection.` |
| `0x8C0C1394` | `24` | `キャリヤーがありません` | `No carrier signal.` |
| `0x8C0C13AC` | `32` | `モデムの設定が間違っていないか` | `Check modem settings` |
| `0x8C0C13CC` | `20` | `確認してください。` | `and try again.` |
| `0x8C0C13E0` | `40` | `アリーナサーバーに接続できませんでした` | `Could not connect to Arena server.` |
| `0x8C0C1408` | `28` | `通信エラーが発生しました` | `Communication error.` |
| `0x8C0C1424` | `32` | `もう１度ダイヤルしてください` | `Please dial again.` |
| `0x8C0C1444` | `36` | `放置状態が続いたので切断しました` | `Disconnected due to inactivity.` |
| `0x8C0C1468` | `24` | `ダイヤルを中断しました` | `Dial canceled.` |
| `0x8C0C1480` | `20` | `回線を切断しました` | `Disconnected.` |
| `0x8C0C1494` | `32` | `ゲームを選択できませんでした` | `Could not select game.` |
| `0x8C0C14B4` | `32` | `アリーナを選択できませんでした` | `Could not select Arena.` |
| `0x8C0C14D4` | `32` | `アリーナサーバーに接続中です` | `Connecting to Arena server...` |
| `0x8C0C14F4` | `24` | `アリーナに参加中です` | `Joining Arena...` |
| `0x8C0C150C` | `28` | `フレームグライド選択中です` | `Selecting Frame Gride...` |
| `0x8C0C1528` | `24` | `再接続できませんでした` | `Reconnect failed.` |
| `0x8C0C1540` | `48` | `３分間で３回以上、ダイヤルすることはできません` | `Cannot dial 3+ times within 3 minutes.` |
| `0x8C0C1570` | `40` | `３分まってから、ダイヤルしてください` | `Wait 3 minutes and dial again.` |
| `0x8C0C1598` | `24` | `アリーナがいっぱいです` | `Arena is full.` |
| `0x8C0C15B0` | `32` | `違うアリーナを選択してください` | `Please pick another Arena.` |
| `0x8C0C1744` | `24` | `騎兵設定終了しました` | `Frame setup complete.` |
| `0x8C0C175C` | `28` | `マップ選択終了しました` | `Map select complete.` |
| `0x8C0C1D20` | `61` | `ＮＴＴ回線を使用してサーバーに接続します` | `Connect via NTT phone line.` |
| `0x8C0C1E2C` | `61` | `サーバーを選択してください` | `Select a server.` |
| `0x8C0C1E69` | `61` | `新規サーバーの電話番号を登録します` | `Register a new server phone number.` |
| `0x8C0C1F52` | `62` | `新規サーバーの電話番号を入力してください` | `Enter the new server phone number.` |
| `0x8C0C1FFD` | `61` | `「トーン」を選択してください` | `Select Tone if you use push-button.` |
| `0x8C0C203A` | `61` | `ダイヤル回線をご利用の方は、` | `For rotary/pulse lines,` |
| `0x8C0C2077` | `61` | `「パルス」を選択してください` | `select Pulse.` |
| `0x8C0C20B4` | `61` | `「あり」にすると、話し中のときにリダイヤルします` | `ON automatically redials when the line is busy.` |
| `0x8C0C20F1` | `61` | `通常のご家庭では、入力する必要がありません` | `Most home lines do not need an outside prefix.` |
| `0x8C0C212E` | `61` | `会社などで、外線発信番号が必要な方は、` | `If you need an outside dial prefix,` |
| `0x8C0C216B` | `61` | `ありを選択し入力してください` | `select ON and enter it.` |
| `0x8C0C2240` | `28` | `サーバーを選択してください` | `Select a server.` |
| `0x8C0C2280` | `28` | `アリーナを選択してください` | `Select an Arena.` |
| `0x8C0C2C74` | `12` | `設定中です` | `Setting up` |
| `0x8C0C2C80` | `12` | `装備不十分` | `Low Equip` |
| `0x8C0C2C8C` | `12` | `出撃中です` | `In Battle` |
| `0x8C0C2EE0` | `23` | `対戦を選択してください` | `Select a match.` |
| `0x8C0C2F18` | `12` | `ユーザー` | `User` |
| `0x8C0C2F24` | `28` | `は、見つかりませんでした` | ` was not found.` |
| `0x8C0C2F40` | `8` | `は、` | ` is` |
| `0x8C0C2F48` | `12` | `にいます` | ` in ` |
| `0x8C0C2F70` | `16` | `騎兵設定中です` | `Frame setup...` |
| `0x8C0C2F80` | `20` | `マップ選択中です` | `Selecting map...` |
| `0x8C0C2FD4` | `23` | `同期がとれませんでした` | `Sync lost.` |
| `0x8C0C3064` | `12` | `いきます` | `Ready!` |
| `0x8C0C3070` | `20` | `もどってきました` | `I am back.` |
| `0x8C0C3084` | `16` | `一度抜けます` | `Stepping out.` |
| `0x8C0C3094` | `20` | `おつかれさまでした` | `Good game!` |
| `0x8C0C30A8` | `24` | `よろしくお願いします` | `Nice to meet you.` |
| `0x8C0C30C0` | `5` | `勝負` | `Go!` |

### Duplicate Net Arena Name Table (`0x8C0C2CAC..0x8C0C2D9A`) & VMU Leftovers
| VA | Slot | Original SJIS | EN Replacement |
|---|---|---|---|
| `0x8C0C2CAC` | `17` | `山頂の遺跡` | `Summit Ruins` |
| `0x8C0C2CBD` | `17` | `忘れ去られた神殿` | `Forgotten Temple` |
| `0x8C0C2CCE` | `17` | `深き洞穴` | `Deep Cavern` |
| `0x8C0C2CDF` | `17` | `騎士闘技場` | `Knight Arena` |
| `0x8C0C2CF0` | `17` | `落ちた橋` | `Fallen Bridge` |
| `0x8C0C2D01` | `17` | `静寂の森` | `Silent Forest` |
| `0x8C0C2D12` | `17` | `隠された渓谷` | `Hidden Ravine` |
| `0x8C0C2D23` | `17` | `沈んだ王城` | `Sunken Castle` |
| `0x8C0C2D34` | `17` | `死の砂漠` | `Desert of Death` |
| `0x8C0C2D45` | `17` | `失われた塔` | `Lost Tower` |
| `0x8C0C2D56` | `17` | `大空洞` | `Big Hollow` |
| `0x8C0C2D67` | `17` | `空中宮殿` | `Sky Temple` |
| `0x8C0C2D78` | `17` | `見捨てられた街` | `Forsaken Town` |
| `0x8C0C2D89` | `17` | `邪気の神殿` | `Malice Shrine` |
| `0x8C0C2D9A` | `34` | `道標の塔` | `Beacon Tower` |
| `0x8C0CC2E0` | `20` | `ＮＥＷ  ＦＩＬＥ` | `NEW FILE` |
| `0x8C0CDF48` | `24` | `        ＮＥＴ      /` | `        NET     /` |

*(Note: `0x8C0C30D6..0x8C0C3128` are Dreamcast soft-keyboard IME labels `半角/全角/ひらがな/カタカナ/英数 大/小/Ｆ１/Ｆ２` used only when toggling into JP keyboard mode; leave untouched or translate carefully. `0x8C0C1D5D/1D9A/1DD7` are KDD manual boilerplate lines — optional.)*
