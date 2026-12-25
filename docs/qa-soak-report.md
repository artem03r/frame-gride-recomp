# Frame Gride Automated Soak Summary

- Static `functions.json`: **8986** functions, missing hooks: `none`

| Scenario | Exit | RT | Traps | Unmapped | Refused ch2/G2 | OIT Ovf | Replaced | Key-ons | Audio (drop/clk/stuck/clip%) | Untranslated |
|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|
| `boot_fmv_audio` | 0 | 1.0x real time | 0 | 16 | 0/0 | False | 0 | 4 | 1/0/0/0.003% (-13.2dB) | none |
| `modem_offline` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 0 | 19 | skip | none |
| `arena_16x9_en` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | 3/0/467/0.000% (-20.1dB) | none |
| `arena_21x9_en` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | skip | none |
| `arena_scale_8` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | skip | none |
| `arena_orbit_90` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | skip | none |

## Aggregate Untranslated Call Targets: `{}`

## Verified Live Orbit & Zoom Pass (`0x0C0500A2` / `0x0C01E8DC` fix)

| Scenario | Exit | RT | Traps | Unmapped | Refused ch2/G2 | OIT Ovf | Replaced | Key-ons | Untranslated | Result |
|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|
| `arena_zoom_wide` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | none | `njSetScreen` fired at `vb=45214` (post-`f37000`); safe |
| `arena_orbit_90` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | none | `act=1 yaw=89.9 hits=287+` — clean side profile + enemy mech |
| `arena_orbit_180` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | none | `act=1 yaw=179.9 hits=287+` — clean front mech + ruins |
| `arena_orbit_270` | 0 | 1.1x real time | 0 | 16 | 0/0 | False | 6 | 4453 | none | `EXIT=0`, verified live |

- Final package: `dist/frame-gride-recomp-v0.1.0-win64.zip` (`16,587,050` B)
- SHA-256: `f1b30ee31a75438c2d90861973b50d91f75fe936db724600bf3d62a6eb1cfc96`
- `dreamcomp/tools/audit.py all`: `ok`
- Clean-room & zero-PII gate: `PASS (30 files verified)`
