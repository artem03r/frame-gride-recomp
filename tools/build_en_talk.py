#!/usr/bin/env python3
"""Clean-room TALK.TDT English patch builder for Frame Gride (T34201M V4.000).

Reads the owner's local disc MENU/TALK.TDT skeleton, substitutes any entries present
in `tools/en_talk_data.EN_ENTRIES` using built-in Latin glyphs from M_FONT_B_12.PVR
(page 0x0C) and M_FONT_B_13.PVR (page 0x0D), and writes `<out>/MENU/TALK.TDT` ready
for dreamcomp's `--mod <out>` VFS overlay.

Usage:
  python tools/build_en_talk.py --disc "D:/path/to/Frame Gride (Japan).cue" --out <mod_dir>
"""
from __future__ import annotations

import argparse
import struct
import sys
import textwrap
from pathlib import Path
from typing import Dict, List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DCDISC_DIR = REPO_ROOT / "dreamcomp" / "engine" / "tools" / "dcdisc"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(DCDISC_DIR) not in sys.path:
    sys.path.insert(0, str(DCDISC_DIR))

import dcdisc  # noqa: E402
from en_talk_data import EN_ENTRIES  # noqa: E402

# Built-in Latin glyphs in M_FONT_B_12.PVR (page 0x0C, 16x16 grid):
#   row 0: '0'-'9', 'A'-'F'
#   row 1: 'G'-'V'
#   row 2: 'W'-'Z', 'a'-'l'
#   row 3: 'm'-'z'
FONT12_CHARS = (
    "0123456789ABCDEF"
    "GHIJKLMNOPQRSTUV"
    "WXYZabcdefghijkl"
    "mnopqrstuvwxyz"
)
CHAR_TO_TUPLE: Dict[str, Tuple[int, int, int]] = {
    ch: (0x0C, (idx % 16) << 4, (idx // 16) << 4)
    for idx, ch in enumerate(FONT12_CHARS)
}
# Verified space & punctuation glyphs from M_FONT_B_13.PVR (page 0x0D, rows 4..5, 16x16 grid):
CHAR_TO_TUPLE[" "] = (0x0D, 0x00, 0x40)
CHAR_TO_TUPLE[","] = (0x0D, 0x30, 0x40)
CHAR_TO_TUPLE["."] = (0x0D, 0x40, 0x40)
CHAR_TO_TUPLE[":"] = (0x0D, 0x60, 0x40)
CHAR_TO_TUPLE["?"] = (0x0D, 0x80, 0x40)
CHAR_TO_TUPLE["-"] = (0x0D, 0xD0, 0x50)


# Measured inked (x0, w) in 32x32 cell from M_FONT_B_12.PVR (page 0x0C) & M_FONT_B_13.PVR (0x0D)
# Used with 0xF0 0xF9 <pullback_px> for true proportional left-bearing + advance kerning.
LATIN_METRICS: Dict[str, Tuple[int, int]] = {
    "0": (7, 18), "1": (8, 14), "2": (7, 18), "3": (7, 17), "4": (6, 19),
    "5": (7, 17), "6": (7, 17), "7": (8, 17), "8": (7, 17), "9": (7, 17),
    "A": (3, 26), "B": (5, 21), "C": (5, 22), "D": (3, 25), "E": (4, 22),
    "F": (5, 21), "G": (3, 25), "H": (3, 26), "I": (10, 11), "J": (8, 15),
    "K": (3, 26), "L": (6, 20), "M": (0, 31), "N": (3, 26), "O": (3, 25),
    "P": (6, 20), "Q": (3, 25), "R": (4, 24), "S": (6, 20), "T": (4, 23),
    "U": (2, 26), "V": (3, 26), "W": (0, 32), "X": (3, 25), "Y": (3, 25),
    "Z": (6, 20),
    "a": (7, 16), "b": (6, 18), "c": (8, 15), "d": (7, 18), "e": (7, 16),
    "f": (10, 12), "g": (7, 18), "h": (6, 19), "i": (11, 10), "j": (9, 10),
    "k": (6, 19), "l": (11, 10), "m": (2, 27), "n": (6, 19), "o": (7, 17),
    "p": (6, 18), "q": (7, 18), "r": (9, 14), "s": (9, 14), "t": (9, 14),
    "u": (6, 19), "v": (6, 19), "w": (3, 26), "x": (6, 19), "y": (6, 19),
    "z": (8, 15),
    ",": (2, 7), ".": (2, 7), ":": (12, 7), "?": (7, 18), "!": (12, 7),
    "-": (10, 11),
}


def proportional_kerns(ch: str, font_px: int, track_px: int = 1) -> Tuple[int, int]:
    """Return (pre_pull, post_pull) in px using 0xF0 0xF9 for natural proportional advance."""
    x0, w = LATIN_METRICS.get(ch, (4, 24))
    pre = int(round(x0 * font_px / 32.0))
    ink = max(2, int(round(w * font_px / 32.0)))
    desired_adv = ink + track_px
    # Total advance = -pre + font_px - post == desired_adv
    post = font_px - pre - desired_adv
    if post < 0:
        pre = max(0, pre + post)
        post = 0
    return pre, post


def wrap_english_text(text: str, max_chars: int = 38) -> str:
    """Word-wrap each explicit line for proportional EN typesetting."""
    wrapped_lines: List[str] = []
    for raw_line in text.split("\n"):
        if len(raw_line) <= max_chars:
            wrapped_lines.append(raw_line)
        else:
            wrapped_lines.extend(
                textwrap.wrap(
                    raw_line,
                    width=max_chars,
                    break_long_words=False,
                    break_on_hyphens=True,
                )
            )
    return "\n".join(wrapped_lines)


def encode_english_body(
    text: str,
    prefix_ctrls: bytes = b"",
    max_chars: int = 38,
    font_px: int = 20,
    space_px: int = 6,
) -> bytes:
    # Verified in fn_0c0955cc (0x8C09566A..0x8C09571E):
    #   0xF0 0xFC <px> sets fr14 = <px>.
    #   0xF0 0xF9 <px> pulls cursor X left by <px> (zero loader size cap).
    #   0xF0 0xF8 <px> advances X by <px> for spaces.
    out = bytearray(prefix_ctrls)
    has_fc = len(prefix_ctrls) >= 2 and prefix_ctrls[0] == 0xF0 and prefix_ctrls[1] == 0xFC
    if not has_fc:
        out.extend((0xF0, 0xFC, font_px & 0xFF))
    for ch in wrap_english_text(text, max_chars=max_chars):
        if ch == "\n":
            out.extend((0xF0, 0xFE))
        elif ch == " ":
            out.extend((0xF0, 0xF8, space_px & 0xFF))
        elif ch in CHAR_TO_TUPLE:
            if not has_fc:
                pre, post = proportional_kerns(ch, font_px, track_px=1)
                if pre > 0:
                    out.extend((0xF0, 0xF9, pre & 0xFF))
                out.extend(CHAR_TO_TUPLE[ch])
                if post > 0:
                    out.extend((0xF0, 0xF9, post & 0xFF))
            else:
                out.extend(CHAR_TO_TUPLE[ch])
        else:
            out.extend((0xF0, 0xF8, space_px & 0xFF))
    out.append(0xFF)
    return bytes(out)


def read_talk_tdt_from_disc(disc_path: str) -> bytes:
    img = dcdisc.open_image(disc_path)
    track = [t for t in img.tracks if getattr(t, "is_data", False)][-1]
    base_lba = int(track.lba)
    pvd = None
    for cand in (base_lba + 16, 45016, 45166, 16):
        sec = img.read_sector(cand)
        if len(sec) >= 2048 and sec[1:6] == b"CD001" and sec[0] == 1:
            pvd = sec
            break
    if pvd is None:
        raise RuntimeError("ISO9660 PVD not found")
    root_rec = pvd[156:190]
    root_lba = struct.unpack_from("<I", root_rec, 2)[0]
    root_size = struct.unpack_from("<I", root_rec, 10)[0]
    lba_offset = -150 if root_lba >= 45150 else (0 if root_lba >= 45000 else base_lba)

    found: List[Tuple[int, int]] = []

    def walk(dir_lba: int, dir_size: int, prefix: str) -> None:
        raw = bytes(img.read_sectors(dir_lba + lba_offset, (dir_size + 2047) // 2048))
        pos = 0
        while pos < dir_size:
            rl = raw[pos]
            if rl == 0:
                pos = ((pos // 2048) + 1) * 2048
                continue
            ext = struct.unpack_from("<I", raw, pos + 2)[0]
            sz = struct.unpack_from("<I", raw, pos + 10)[0]
            fl = raw[pos + 25]
            nl = raw[pos + 32]
            nb = raw[pos + 33 : pos + 33 + nl]
            pos += rl
            if nb in (b"\x00", b"\x01"):
                continue
            name = nb.decode("ascii", errors="replace").split(";")[0]
            rel = f"{prefix}/{name}" if prefix else name
            if fl & 0x02:
                walk(ext, sz, rel)
            elif rel.upper() == "MENU/TALK.TDT":
                found.append((ext + lba_offset, sz))

    walk(root_lba, root_size, "")
    if not found:
        raise RuntimeError("MENU/TALK.TDT not found on disc")
    lba, size = found[0]
    return bytes(img.read_sectors(lba, (size + 2047) // 2048)[:size])


def rebuild_talk_tdt(orig: bytes, translations: Dict[str, str]) -> Tuple[bytes, int]:
    if orig[:8] != b"TXTCONV ":
        raise ValueError(f"Unexpected TALK.TDT magic: {orig[:8]!r}")
    first_off = struct.unpack_from("<I", orig, 12)[0]
    count = (first_off - 8) // 8

    ids: List[int] = []
    keys: List[bytes] = []
    bodies: List[bytes] = []
    replaced = 0

    for i in range(count):
        eid, off = struct.unpack_from("<II", orig, 8 + i * 8)
        key_end = orig.find(b"\x00", off)
        key_bytes = orig[off:key_end]
        key_str = key_bytes.decode("ascii", errors="replace")
        # Determine end of original body
        p = key_end + 1
        body_start = p
        while p < len(orig):
            b0 = orig[p]
            if b0 == 0xFF:
                p += 1
                break
            if b0 == 0xF0:
                op = orig[p + 1]
                p += 2 if op == 0xFE else 3
            else:
                p += 3
        orig_body = orig[body_start:p]

        # Preserve any leading spacing/layout control triplet (0xF0 FA/FC/F8 <arg>)
        prefix = b""
        if len(orig_body) >= 3 and orig_body[0] == 0xF0 and orig_body[1] in (0xFA, 0xFC, 0xF8):
            prefix = orig_body[:3]

        ids.append(eid)
        keys.append(key_bytes)
        if key_str in translations:
            if key_str.startswith("KNIGHT_CARD_"):
                bodies.append(encode_english_body(translations[key_str], prefix_ctrls=prefix, max_chars=28, font_px=15, space_px=5))
            else:
                bodies.append(encode_english_body(translations[key_str], prefix_ctrls=prefix, max_chars=38, font_px=20, space_px=6))
            replaced += 1
        else:
            bodies.append(orig_body)

    header = bytearray(b"TXTCONV ") + bytearray(count * 8)
    data = bytearray()
    for i in range(count):
        off = len(header) + len(data)
        struct.pack_into("<II", header, 8 + i * 8, ids[i], off)
        data.extend(keys[i])
        data.append(0x00)
        data.extend(bodies[i])
    return bytes(header + data), replaced


def main() -> None:
    ap = argparse.ArgumentParser(description="Build English MENU/TALK.TDT mod file")
    ap.add_argument("--disc", required=True, help="Path to local Frame Gride .cue/.gdi/.chd")
    ap.add_argument("--out", required=True, help="Output mod directory (writes <out>/MENU/TALK.TDT)")
    args = ap.parse_args()

    orig = read_talk_tdt_from_disc(args.disc)
    rebuilt, replaced = rebuild_talk_tdt(orig, EN_ENTRIES)
    dest = Path(args.out) / "MENU" / "TALK.TDT"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(rebuilt)
    print(f"TALK.TDT rebuilt: {len(orig):,} B -> {len(rebuilt):,} B ({replaced}/{len(EN_ENTRIES)} EN entries applied) -> {dest}")


if __name__ == "__main__":
    main()
