#!/usr/bin/env python3
"""Automated headless soak sweep for Frame Gride (Japan, T34201M V4.000).

Runs frame-gride-recomp.exe unthrottled across boot/FMV audio, offline G2 modem
fail-out, 16:9 & 21:9 (3440:1440) Hor+ live EN Arena combat, 4x/6x/8x internal
scale OIT stress checks, Japanese original mode, Zoom presets, and 4 orbit
angles, checks static hook entries in framegride.functions.json, analyzes
--wav PCM audio (dropouts >25ms, clicks/pops, stuck loop blocks, clipping),
and writes summary.md + PNG screenshots.

Clean-room: contains zero hardcoded local user paths or disc data.
"""
from __future__ import annotations

import argparse
import array
import glob
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_HOOK_ENTRIES = {
    "0x0c01ea74",
    "0x0c0d4c0c",
    "0x0c0de20e",
    "0x0c0ea68c",
    "0x0c0edca4",
    "0x0c0edcbc",
    "0x0c16a6bc",
    "0x0c17055e",
    "0x0c17061c",
}

KNOWN_CAM_PRS = {
    "0x0C01E8DC",
    "0x0C0500A2",
    "0x0C01EC98",
    "0x0C017790",
    "0x0C09ACF8",
    "0x0C09A500",
    "0x0C09241C",
    "0x0C0905FE",
    "0x0C0A5DEA",
}


def _arena_press(end_frame: int = 37200) -> str:
    parts = ["start@1500", "start@1900", "a@2300"]
    for f in range(2800, 13241, 360):
        parts.append(f"a@{f}")
    parts += [
        "a@14000", "a@14600", "a@15200", "a@15800", "a@16400", "a@17000",
        "a@18600", "b@19000", "start@19400",
        "a@20200", "b@20600", "start@21000",
        "a@22000", "a@22700", "a@23400", "a@24100", "a@24800", "start@25400",
        "a@26100", "a@26800", "a@27500", "a@28200", "a@28900", "start@29400",
    ]
    for f in range(30000, end_frame + 1, 400):
        btn = "start" if ((f - 30000) // 400) % 5 == 4 else "a"
        parts.append(f"{btn}@{f}")
    return ",".join(parts)


ARENA_PRESS_38K = _arena_press(37200)

DEFAULT_SCENARIOS = [
    {
        "name": "boot_fmv_audio",
        "desc": "Boot -> Logos -> CRI Sofdec/ADX -> Opening FMV with PCM audio audit",
        "aspect": "16:9",
        "max_frames": 3600,
        "press": "",
        "shots": "300,900,2400",
        "env": {},
        "sets": ["aspect=expanded"],
        "use_en": False,
        "wav": True,
    },
    {
        "name": "modem_offline",
        "desc": "Main Menu -> NET GAME offline G2 modem fail-out (expect 0 A06004xx hits)",
        "aspect": "16:9",
        "max_frames": 6800,
        "press": "start@1500,start@1900,down@2350,down@2500,a@2650,a@3000,a@3400,a@3800,a@4200,a@4600,a@5000,start@5400,a@5800,a@6200",
        "shots": "2600,4800,6600",
        "env": {},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_16x9_en",
        "desc": "Live 3D Arena combat (16:9 Hor+, EN UI + EN TALK.TDT, audio check)",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "32000,37000",
        "env": {"FG_CAM_TRACE": "1"},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": True,
    },
    {
        "name": "arena_21x9_en",
        "desc": "Live 3D Arena combat (3440:1440 Hor+ ultrawide, EN pack)",
        "aspect": "3440:1440",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "32000,37000",
        "env": {"FG_CAM_TRACE": "1"},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_scale_4",
        "desc": "Arena OIT stress check at scale=4 (2560x1920 equiv)",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {},
        "sets": ["aspect=expanded", "scale=4"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_scale_6",
        "desc": "Arena OIT stress check at scale=6",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {},
        "sets": ["aspect=expanded", "scale=6"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_scale_8",
        "desc": "Arena OIT stress check at scale=8 (128M clamped pool gate)",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {},
        "sets": ["aspect=expanded", "scale=8"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_jp_original",
        "desc": "Japanese original baseline (no EN mod/texture-pack)",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "32000,37000",
        "env": {},
        "sets": ["aspect=original"],
        "use_en": False,
        "wav": False,
    },
    {
        "name": "arena_zoom_close",
        "desc": "Arena zoom=close (dist x1.17)",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {"FG_CAM_TRACE": "1"},
        "sets": ["aspect=expanded", "camera_zoom=close"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_zoom_wide",
        "desc": "Arena zoom=wide (dist x0.72)",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {"FG_CAM_TRACE": "1"},
        "sets": ["aspect=expanded", "camera_zoom=wide"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_orbit_0",
        "desc": "Arena orbit yaw=0 deg",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {"FG_ORBIT_YAW_DEG": "0"},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_orbit_90",
        "desc": "Arena orbit yaw=90 deg",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {"FG_ORBIT_YAW_DEG": "90"},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_orbit_180",
        "desc": "Arena orbit yaw=180 deg",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {"FG_ORBIT_YAW_DEG": "180"},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": False,
    },
    {
        "name": "arena_orbit_270",
        "desc": "Arena orbit yaw=270 deg",
        "aspect": "16:9",
        "max_frames": 38000,
        "press": ARENA_PRESS_38K,
        "shots": "37000",
        "env": {"FG_ORBIT_YAW_DEG": "270"},
        "sets": ["aspect=expanded"],
        "use_en": True,
        "wav": False,
    },
]


def check_functions_json(funcs_path: Path) -> tuple[int, list[str]]:
    if not funcs_path.is_file():
        return 0, sorted(REQUIRED_HOOK_ENTRIES)
    data = json.loads(funcs_path.read_text(encoding="utf-8"))
    entries: set[str] = set()
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                addr = item.get("entry") or item.get("address") or item.get("addr")
                if addr is not None:
                    entries.add(f"0x{int(str(addr), 0):08x}")
        count = len(data)
    elif isinstance(data, dict):
        funcs = data.get("functions", data)
        if isinstance(funcs, list):
            for item in funcs:
                if isinstance(item, dict):
                    addr = item.get("entry") or item.get("address") or item.get("addr")
                    if addr is not None:
                        entries.add(f"0x{int(str(addr), 0):08x}")
            count = len(funcs)
        else:
            count = len(funcs)
            for k in funcs.keys():
                try:
                    entries.add(f"0x{int(str(k), 0):08x}")
                except ValueError:
                    pass
    else:
        count = 0
    missing = sorted(REQUIRED_HOOK_ENTRIES - entries)
    return count, missing


def analyze_wav(wav_path: Path) -> dict:
    if not wav_path.is_file() or wav_path.stat().st_size < 44:
        return {"ok": False, "dur_s": 0.0, "peak_db": -99.0, "rms_db": -99.0,
                "dropouts": 0, "clicks": 0, "stuck_blocks": 0, "clip_pct": 0.0}
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        sw = wf.getsampwidth()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    if sw != 2 or nframes == 0:
        return {"ok": False, "dur_s": 0.0, "peak_db": -99.0, "rms_db": -99.0,
                "dropouts": 0, "clicks": 0, "stuck_blocks": 0, "clip_pct": 0.0}
    samples = array.array("h")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    total = len(samples)
    peak = 0
    sum_sq = 0.0
    clips = 0
    first_active = -1
    last_active = -1
    for i, s in enumerate(samples):
        a = -s if s < 0 else s
        if a > peak:
            peak = a
        if a >= 32767:
            clips += 1
        sum_sq += float(s) * float(s)
        if a > 0:
            if first_active < 0:
                first_active = i // ch
            last_active = i // ch
    rms = math.sqrt(sum_sq / total) if total else 0.0
    peak_db = 20.0 * math.log10(peak / 32768.0) if peak > 0 else -99.0
    rms_db = 20.0 * math.log10(rms / 32768.0) if rms > 0 else -99.0
    clip_pct = 100.0 * clips / total if total else 0.0

    dropouts = 0
    dropout_thresh = max(1, int(sr * 0.025))
    if first_active >= 0 and last_active > first_active:
        zero_run = 0
        for fi in range(first_active, last_active + 1):
            base = fi * ch
            if samples[base] == 0 and (ch == 1 or samples[base + 1] == 0):
                zero_run += 1
            else:
                if zero_run > dropout_thresh:
                    dropouts += 1
                zero_run = 0

    clicks = 0
    win = 32
    n_c = total // ch
    for c_idx in range(ch):
        for i in range(win, n_c - win):
            idx = i * ch + c_idx
            if abs(samples[idx] - samples[idx - ch]) > 16000:
                sq = 0.0
                for j in range(i - win, i):
                    v = samples[j * ch + c_idx]
                    sq += float(v) * float(v)
                if math.sqrt(sq / win) < 4000.0:
                    clicks += 1

    stuck_blocks = 0
    blk_bytes = 2048 * ch * sw
    prev_blk = None
    zero_blk = b"\x00" * blk_bytes
    for off in range(0, len(raw) - blk_bytes + 1, blk_bytes):
        blk = raw[off:off + blk_bytes]
        if blk != zero_blk and blk == prev_blk:
            stuck_blocks += 1
        prev_blk = blk

    return {
        "ok": True,
        "dur_s": nframes / float(sr),
        "peak_db": peak_db,
        "rms_db": rms_db,
        "dropouts": dropouts,
        "clicks": clicks,
        "stuck_blocks": stuck_blocks,
        "clip_pct": clip_pct,
    }


def parse_log(text: str) -> dict:
    def find_int(pat: str, default: str = "?") -> str:
        m = re.search(pat, text)
        return m.group(1) if m else default

    traps = find_int(r"traps:\s*(\d+)")
    unmapped = find_int(r"unmapped memory accesses:\s*(\d+)")
    refused_ch2 = find_int(r"ch2 DMA:.*?(\d+)\s*refused")
    refused_g2 = find_int(r"G2 DMA:.*?(\d+)\s*refused")
    key_ons = find_int(r"mixer:\s*(\d+)\s*key-ons")
    replaced = find_int(r"(\d+)\s+replaced from the pack", "0")
    tex_fail = find_int(r"(\d+)\s+failed,\s+\d+\s+overwritten", "0")
    rt_m = re.search(r"\(([0-9.]+x real time)\)", text)
    rt = rt_m.group(1) if rt_m else "?"
    untrans = re.findall(r"(0x[0-9a-fA-F]+)\s+r\d+\s+x(\d+)", text)
    oit_overflow = bool(re.search(r"oit.*overflow|node pool.*full|kMaxNodes", text, re.I))
    modem_hook = "G2 modem is disabled in this native port." in text
    modem_reg_hits = len(re.findall(r"0xa06004[678][0-9a-f]", text, re.I))
    return {
        "traps": traps,
        "unmapped": unmapped,
        "refused_ch2": refused_ch2,
        "refused_g2": refused_g2,
        "key_ons": key_ons,
        "replaced": replaced,
        "tex_fail": tex_fail,
        "rt": rt,
        "untrans": untrans,
        "oit_overflow": oit_overflow,
        "modem_hook": modem_hook,
        "modem_reg_hits": modem_reg_hits,
    }


def convert_ppms(run_dir: Path) -> list[str]:
    outs: list[str] = []
    try:
        from PIL import Image
    except ImportError:
        return outs
    for ppm in sorted(glob.glob(str(run_dir / "screenshot-*.ppm"))):
        png = ppm[:-4] + ".png"
        Image.open(ppm).save(png)
        Path(ppm).unlink(missing_ok=True)
        outs.append(png)
    return outs


def main() -> int:
    ap = argparse.ArgumentParser(description="Automated headless soak sweep for Frame Gride.")
    ap.add_argument("--exe", default=str(ROOT / "build" / "game" / "frame-gride-recomp.exe"))
    ap.add_argument("--config", default=str(ROOT / "game" / "framegride.toml"))
    ap.add_argument("--funcs", default=str(ROOT / "build" / "game" / "gen" / "framegride.functions.json"))
    ap.add_argument("--disc", required=True, help="Path to Japan Frame Gride (.cue/.gdi/.chd)")
    ap.add_argument("--out-dir", required=True, help="Directory for logs, temp VMU, and screenshots")
    ap.add_argument("--en-ui", default="", help="Optional clean-room EN UI texture-pack dir")
    ap.add_argument("--en-mod", default="", help="Optional clean-room EN TALK.TDT mod dir")
    ap.add_argument("--only", default="", help="Comma-separated scenario names to run")
    ap.add_argument("--extra-path", default="", help="Extra PATH entries (e.g. SDL3/Vulkan bin dirs)")
    ap.add_argument("--timeout", type=int, default=900, help="Per-scenario timeout in seconds")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fn_count, missing_hooks = check_functions_json(Path(args.funcs))
    print(f"[static] functions.json: {fn_count} funcs, missing_hooks={missing_hooks}", flush=True)

    only_set = {s.strip() for s in args.only.split(",") if s.strip()}
    scenarios = [s for s in DEFAULT_SCENARIOS if not only_set or s["name"] in only_set]
    if not scenarios:
        print("No matching scenarios.", file=sys.stderr)
        return 2

    rows = []
    all_untrans: dict[str, int] = {}

    for sc in scenarios:
        name = sc["name"]
        run_dir = out_dir / name
        run_dir.mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        if args.extra_path:
            env["PATH"] = args.extra_path + os.pathsep + env.get("PATH", "")
        for k, v in sc["env"].items():
            env[k] = v

        wav_path = run_dir / "audio.wav"
        cmd = [
            args.exe,
            "--config", args.config,
            "--disc", args.disc,
            "--vmu", str(run_dir / "vmu.bin"),
            "--no-launcher",
            "--window",
            "--no-audio",
            "--unthrottled",
            "--aspect", sc["aspect"],
            "--max-frames", str(sc["max_frames"]),
            "--screenshot-at", sc["shots"],
        ]
        if sc.get("wav"):
            cmd += ["--wav", str(wav_path)]
        if sc.get("use_en") and args.en_ui:
            cmd += ["--texture-pack", args.en_ui]
        if sc.get("use_en") and args.en_mod:
            cmd += ["--mod", args.en_mod]
        if sc["press"]:
            cmd += ["--press", sc["press"]]
        for kv in sc["sets"]:
            cmd += ["--set", kv]

        print(f"[soak] Running {name}: {sc['desc']} ...", flush=True)
        proc = subprocess.run(
            cmd,
            cwd=str(run_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            timeout=args.timeout,
        )
        (run_dir / "log.txt").write_text(proc.stdout, encoding="utf-8")
        info = parse_log(proc.stdout)
        audio = analyze_wav(wav_path) if sc.get("wav") else {"ok": False}
        wav_path.unlink(missing_ok=True)
        info["audio"] = audio
        pngs = convert_ppms(run_dir)
        for addr, cnt in info["untrans"]:
            all_untrans[addr.lower()] = all_untrans.get(addr.lower(), 0) + int(cnt)
        rows.append((name, proc.returncode, info, pngs))
        au_msg = (
            f"audio(dur={audio['dur_s']:.1f}s peak={audio['peak_db']:.1f}dB "
            f"rms={audio['rms_db']:.1f}dB drops={audio['dropouts']} clicks={audio['clicks']} "
            f"stuck={audio['stuck_blocks']} clip={audio['clip_pct']:.3f}%)"
            if audio.get("ok") else "audio=skip"
        )
        print(
            f"  -> exit={proc.returncode} rt={info['rt']} traps={info['traps']} "
            f"unmapped={info['unmapped']} oit_ovf={info['oit_overflow']} "
            f"replaced={info['replaced']} modem_hook={info['modem_hook']} "
            f"modem_hits={info['modem_reg_hits']} {au_msg} shots={len(pngs)}",
            flush=True,
        )

    lines = [
        "# Frame Gride Automated Soak Summary",
        "",
        f"- Static `functions.json`: **{fn_count}** functions, missing hooks: `{missing_hooks or 'none'}`",
        "",
        "| Scenario | Exit | RT | Traps | Unmapped | Refused ch2/G2 | OIT Ovf | Replaced | Key-ons | Audio (drop/clk/stuck/clip%) | Untranslated |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|",
    ]
    for name, rc, info, _ in rows:
        ut = ", ".join(f"{a}x{c}" for a, c in info["untrans"]) or "none"
        au = info["audio"]
        au_s = f"{au['dropouts']}/{au['clicks']}/{au['stuck_blocks']}/{au['clip_pct']:.3f}% ({au['rms_db']:.1f}dB)" if au.get("ok") else "skip"
        lines.append(
            f"| `{name}` | {rc} | {info['rt']} | {info['traps']} | {info['unmapped']} | "
            f"{info['refused_ch2']}/{info['refused_g2']} | {info['oit_overflow']} | {info['replaced']} | "
            f"{info['key_ons']} | {au_s} | {ut} |"
        )
    lines += [
        "",
        f"## Aggregate Untranslated Call Targets: `{all_untrans}`",
    ]
    report = "\n".join(lines) + "\n"
    (out_dir / "summary.md").write_text(report, encoding="utf-8")
    print("\n" + report)
    ok = not missing_hooks and all(
        rc == 0 and info["traps"] == "0" and not info["oit_overflow"] and info["modem_reg_hits"] == 0
        for _, rc, info, _ in rows
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
