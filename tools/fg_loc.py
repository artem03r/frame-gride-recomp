#!/usr/bin/env python3
"""Clean-room localization inspection & encoder helper for Frame Gride (T34201M V4.000).

Reads directly from the user's local disc image (never commits or stores extracted
game data in the repository). Uses dreamcomp's `dcdisc` reader.

Usage:
  python tools/fg_loc.py --disc "D:/path/to/Frame Gride (Japan).cue" --out <scratch.json>
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Dict, List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DCDISC_DIR = REPO_ROOT / "dreamcomp" / "engine" / "tools" / "dcdisc"
if str(DCDISC_DIR) not in sys.path:
    sys.path.insert(0, str(DCDISC_DIR))

import dcdisc  # noqa: E402

BAKED_JP_STEMS = (
    "UI_STRING",
    "TITLE_MENU",
    "PARAM_NAME00",
    "PARAM_NAME01",
    "MENU_BTN00",
    "MENU_BTN01",
    "MAPNAME00",
    "MAPNAME01",
    "BATTLE00",
    "BATTLE01",
    "M_FONT_B_12",
    "M_FONT_B_13",
)

# Built-in Latin glyphs in M_FONT_B_12.PVR (page 0x0C, 16x16 grid):
#   row 0: '0'-'9', 'A'-'F' (cols 0..15)
#   row 1: 'G'-'V'           (cols 0..15)
#   row 2: 'W'-'Z', 'a'-'l'  (cols 0..15)
#   row 3: 'm'-'z'           (cols 0..13)
# Space glyph confirmed by Phase 02 RE (#9): (0x0D, 0x00, 0x40).
FONT12_CHARS = (
    "0123456789ABCDEF"
    "GHIJKLMNOPQRSTUV"
    "WXYZabcdefghijkl"
    "mnopqrstuvwxyz"
)
FONT12_ENCODE: Dict[str, Tuple[int, int, int]] = {
    ch: (0x0C, (idx % 16) << 4, (idx // 16) << 4)
    for idx, ch in enumerate(FONT12_CHARS)
}
FONT12_ENCODE[" "] = (0x0D, 0x00, 0x40)

# Half-width ASCII in M_FONT_B_13.PVR (page 0x0D, rows 11..13, 16 cols/row):
#   row 11: 0x21..0x30 ('!'..'0') or standard printable ASCII starting col 0.
#   Verify visual cell alignment in-game before switching default encoder from page 0x0C.


def list_disc_files(img) -> Dict[str, Tuple[int, int]]:
    """Return {UPPER_REL_PATH: (lba, size)} from the HD ISO9660 primary volume descriptor."""
    data_tracks = [t for t in img.tracks if getattr(t, "is_data", False)]
    if not data_tracks:
        raise RuntimeError("No data track found in disc image")
    track = data_tracks[-1]
    base_lba = int(track.lba)

    pvd = None
    for cand in (base_lba + 16, 45016, 45166, 16):
        try:
            sec = img.read_sector(cand)
            if len(sec) >= 2048 and sec[1:6] == b"CD001" and sec[0] == 1:
                pvd = sec
                break
        except Exception:
            continue
    if pvd is None:
        raise RuntimeError("ISO9660 PVD (CD001) not found")

    root_rec = pvd[156:190]
    root_lba = struct.unpack_from("<I", root_rec, 2)[0]
    root_size = struct.unpack_from("<I", root_rec, 10)[0]
    lba_offset = 0 if root_lba >= 45000 else base_lba
    # Dreamcast GD-ROM Redump ISO9660 extents are often FAD (LBA + 150)
    if root_lba >= 45150:
        lba_offset = -150

    files: Dict[str, Tuple[int, int]] = {}

    def walk(dir_lba: int, dir_size: int, prefix: str) -> None:
        n_secs = (dir_size + 2047) // 2048
        raw = bytes(img.read_sectors(dir_lba + lba_offset, n_secs))
        pos = 0
        while pos < dir_size:
            rec_len = raw[pos]
            if rec_len == 0:
                next_sec = ((pos // 2048) + 1) * 2048
                if next_sec <= pos:
                    break
                pos = next_sec
                continue
            ext_lba = struct.unpack_from("<I", raw, pos + 2)[0]
            data_len = struct.unpack_from("<I", raw, pos + 10)[0]
            flags = raw[pos + 25]
            name_len = raw[pos + 32]
            name_bytes = raw[pos + 33 : pos + 33 + name_len]
            pos += rec_len
            if name_bytes in (b"\x00", b"\x01"):
                continue
            name = name_bytes.decode("ascii", errors="replace").split(";")[0]
            rel = f"{prefix}/{name}" if prefix else name
            if flags & 0x02:
                walk(ext_lba, data_len, rel)
            else:
                files[rel.upper()] = (ext_lba + lba_offset, data_len)

    walk(root_lba, root_size, "")
    return files


def read_disc_file(img, lba: int, size: int) -> bytes:
    n_secs = (size + 2047) // 2048
    return bytes(img.read_sectors(lba, n_secs)[:size])


def decode_talk_tdt(data: bytes) -> Dict:
    if data[:8] != b"TXTCONV ":
        raise ValueError(f"Unexpected TALK.TDT magic: {data[:8]!r}")
    first_off = struct.unpack_from("<I", data, 12)[0]
    count = (first_off - 8) // 8
    entries: List[Dict] = []
    errors = 0
    total_glyphs = 0
    ctrl_counts: Dict[str, int] = {}

    for i in range(count):
        eid, off = struct.unpack_from("<II", data, 8 + i * 8)
        key_end = data.find(b"\x00", off)
        if key_end < 0:
            errors += 1
            continue
        key = data[off:key_end].decode("ascii", errors="replace")
        p = key_end + 1
        tokens = []
        glyphs = 0
        body_start = p
        while p < len(data):
            b0 = data[p]
            if b0 == 0xFF:
                p += 1
                break
            if b0 == 0xF0:
                if p + 1 >= len(data):
                    errors += 1
                    break
                op = data[p + 1]
                if op == 0xFE:
                    tokens.append(["NL"])
                    ctrl_counts["0xF0FE"] = ctrl_counts.get("0xF0FE", 0) + 1
                    p += 2
                elif op in (0xFA, 0xFC, 0xF8):
                    if p + 2 >= len(data):
                        errors += 1
                        break
                    arg = data[p + 2]
                    tag = f"0xF0{op:02X}"
                    tokens.append([tag, arg])
                    ctrl_counts[tag] = ctrl_counts.get(tag, 0) + 1
                    p += 3
                else:
                    tokens.append([f"UNK_F0{op:02X}"])
                    errors += 1
                    p += 2
            else:
                if p + 2 >= len(data):
                    errors += 1
                    break
                page, c_byte, r_byte = b0, data[p + 1], data[p + 2]
                tokens.append([page, c_byte >> 4, r_byte >> 4])
                glyphs += 1
                p += 3
        total_glyphs += glyphs
        entries.append({
            "index": i,
            "id": eid,
            "offset": off,
            "key": key,
            "raw_body_len": p - body_start,
            "glyph_count": glyphs,
            "tokens": tokens,
        })

    return {
        "magic": data[:8].decode("ascii"),
        "size_bytes": len(data),
        "first_offset": first_off,
        "entry_count": count,
        "total_glyphs": total_glyphs,
        "parse_errors": errors,
        "control_counts": ctrl_counts,
        "entries": entries,
    }


def encode_ascii_page12(text: str) -> bytes:
    """Encode basic ASCII string into TALK.TDT 3-byte tuples using M_FONT_B_12.PVR (page 0x0C)."""
    out = bytearray()
    for ch in text:
        if ch == "\n":
            out.extend((0xF0, 0xFE))
        elif ch in FONT12_ENCODE:
            out.extend(FONT12_ENCODE[ch])
        else:
            out.extend(FONT12_ENCODE[" "])
    out.append(0xFF)
    return bytes(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="Frame Gride TALK.TDT & baked-JP PVR inspector")
    ap.add_argument("--disc", required=True, help="Path to local .cue/.gdi/.chd image")
    ap.add_argument("--out", help="Optional output path for decoded TALK.TDT JSON (use scratch dir, NOT repo!)")
    args = ap.parse_args()

    img = dcdisc.open_image(args.disc)
    files = list_disc_files(img)
    print(f"Disc files indexed: {len(files)}")

    tdt_key = "MENU/TALK.TDT"
    if tdt_key not in files:
        raise RuntimeError(f"{tdt_key} not found on disc")
    tdt_lba, tdt_size = files[tdt_key]
    tdt_raw = read_disc_file(img, tdt_lba, tdt_size)
    decoded = decode_talk_tdt(tdt_raw)
    print(
        f"TALK.TDT: {decoded['size_bytes']} B, {decoded['entry_count']} entries, "
        f"{decoded['total_glyphs']} glyphs, errors={decoded['parse_errors']}, "
        f"ctrls={decoded['control_counts']}"
    )

    print("Baked-JP & font PVR check:")
    pvr_report = {}
    for stem in BAKED_JP_STEMS:
        matches = [(k, v[0], v[1]) for k, v in sorted(files.items()) if Path(k).stem == stem]
        pvr_report[stem] = [{"path": k, "lba": l, "size": s} for k, l, s in matches]
        if matches:
            for k, l, s in matches:
                print(f"  {stem:14s} -> {k} ({s:,} B, LBA {l})")
        else:
            print(f"  {stem:14s} -> MISSING")

    sample_enc = encode_ascii_page12("FRAME GRIDE\nNEW GAME")
    print(f"Encoder smoke test (page 0x0C): {len(sample_enc)} B, end=0x{sample_enc[-1]:02X}")

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        decoded["pvr_sheets"] = pvr_report
        out_path.write_text(json.dumps(decoded, indent=2), encoding="utf-8")
        print(f"Wrote scratch JSON -> {out_path} ({out_path.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
