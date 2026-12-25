# Frame Gride — Phase 02f Modem Spin, `VS` Unlock & Arena Camera Map

## 1. G2 Modem Register Spin (`0xA0600468..0xA0600480`, `495,948` unmapped hits)
All verified as standalone exact entries in `build/game/gen/framegride.functions.json`:
| Address | Name | Role |
|---|---|---|
| **`0x8C17055E`** | `fn_0c17055e` (`modem_init_wrap`) | Stores `0xA0600400` -> `0x8C6000D8`, calls `0x8C16A6BC`. Returns `1` on success, **`0` on failure**. |
| **`0x8C16A6BC`** | `fn_0c16a6bc` (`modem_hw_reset`) | Resets modem via `0x8C17061C(1)` (`0xA0600480`), spins waiting on `0x8C17DEA8` -> **root cause of the `495k` unmapped spin.** |
| `0x8C17061C` | `fn_0c17061c` (`modem_reg480_rw`) | Reads/modifies/writes `*(u8*)0xA0600480` bit 0. |
| `0x8C1707B4` | `fn_0c1707b4` (`modem_base400`) | Returns `0xA0600400` (`modem` register base). |
| `0x8C17081A` | `fn_0c17081a` (`modem_read000`) | Returns `*(u8*)0xA0600000`. |
| `0x8C1707AE` | `fn_0c1707ae` (`modem_init_jmp`) | Tail-jumps to `0x8C17055E`. |
| `0x8C0D4C0C` | `dp2_launch` | Loads `sg_dpldr.bin` (already hooked to return `r0 = 0`). |

### Recommended Offline Fail-Out (Zero-Spin, Batched into Next TOML Edit)
- Hook **`0x8C17055E`** (`modem_init@entry`) -> `c.r[0] = 0u; return true;` (cleanly skips both `0xA0600400` store and `0x8C16A6BC` reset spin, returning modem-absent `0` to caller).
- Also hook **`0x8C16A6BC`** (`modem_hw_reset@entry`) -> `c.r[0] = 0u; return true;` and **`0x8C17061C`** (`modem_reg480@entry`) -> `return true;` (belt-and-suspenders guard against any secondary path touching `0xA0600480`).
- Keep **`0x8C0D4C0C`** (`dp2_launch@entry`) -> `c.r[0] = 0u; return true;`.
- Note: also verify **`0x8C17081A`** (`0xA0600000`) isn't polled independently once `0x8C17055E` fails out cleanly.

## 2. Main Menu Flow & Fast **`VS` -> Arena** Shortcut (`100%` Verified)
- **`0x8C08E2D8`** (`fn_0c08e2d8`, called by Main Menu `fn_0c096812` @ `0x8C096890`) is **`is_two_players_connected()`**:
  - Calls `pad_get(0)` (`0x8C08E268`) and `pad_get(1)` (`0x8C08E268`), checks `*(u32*)(*(ptr + 0x30)) & 1` on both.
  - Returns `1` **only when both controllers 1P & 2P are connected** — that is why `VS` was greyed out with 1 pad in Phase 02e!
- **`0x8C08E268`** (`fn_0c08e268`, `pad_get(port)`) wraps `pdGetPeripheral` (`0x8C0DB5D4`) — useful clean hook if we ever want direct pad/analog reading later.
- **Fast Arena access for QA:** Ensure 2 pads are reported connected (e.g. `--players 2` or a 2nd virtual controller in headless mode; `p.players = 2` is already set in `src/framegride.cpp`), then navigate Main Menu -> **`VS`** straight into **Arena Combat** (skipping New Game quiz/prologue!).

## 3. Arena / Garage 3D Camera & Matrix Map
- **Already proven live (Phase 02d/02e):**
  - `0x8C0EDCA4` = `njSetAspect(ax, ay)` -> Hor+ working cleanly at `16:9` (`ax=0.7500`) and `3440:1440` (`ax=0.5581`)!
  - `0x8C0EDCBC` = `njSetScreen` (`dist -> 0x8C58625C`, `cx/cy -> 0x8C586268/6C`).
  - `0x8C0EDC20` = `njCalcScreen` (3D->2D HUD/reticle; callers in `fn_0c030104` and `fn_0c03a2f8`).
- **Why the 4 probes didn't fire in the New Game 3D corridor:**
  - The 3D corridor / crest select scenes live in **`0x8C090000..0x8C09FFFF`** (`fn_0c0909b0`, `fn_0c0941ee`, `fn_0c09439c`, `fn_0c09ac50`, `fn_0c09acc4`, `fn_0c09b902`).
  - Arena / Garage rendering lives in **`0x8C034000..0x8C04FFFF`** and **`0x8C05C000..0x8C077FFF`** (peak `85` matrix/draw refs in `0x8C064000..0x8C067FFF`!).
  - **`0x8C06AE40`** (`fn_0c06ae40`, called by `fn_0c06a6a0`, refs `0x8C2050C0` + `0x8C223418`) is the **ONLY** game function in the entire binary with `fneg >= 3` + `njTranslate` + `njRotate*` — primary **Arena view-matrix builder** candidate!
- Once QA reaches **Arena Combat** (via `VS` or past New Game prologue), `FG_CAM_TRACE=1` on `0x8C06AE40`, `0x8C03E84C`, `0x8C05DCD0`, `0x8C06A080`, and `0x8C0EDCBC` will confirm the exact Arena camera struct, lock-on flag, and zoom baseline in one run.
