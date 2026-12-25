#!/usr/bin/env python3
"""Clean-room English UI texture-pack generator for Frame Gride (T34201M V4.000).

Generates all 10 dreamcomp v1 XXH64-hashed RGBA PNG replacements matching the exact
UV cell layout of the original Dreamcast UI sheets using original procedural button
plates and system TTF typography (zero copyrighted game assets in git).

Usage:
  python tools/build_en_ui.py --out <output_dir>
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

# Exact dreamcomp v1 XXH64 filenames verified against texture.cpp / texture_pack.cpp
HASH_NAMES = {
    "UI_STRING":    "256x256_vq4444_89ffaef6b7f59408.png",
    "TITLE_MENU":   "512x512_vq4444_cc23b82ea9e2fb45.png",
    "PARAM_NAME00": "256x256_vq1555_a3533bfeab0299aa.png",
    "PARAM_NAME01": "256x256_vq1555_a6e6cf411fa3362d.png",
    "MENU_BTN00":   "256x256_vq1555_a0d8c2d35479be83.png",
    "MENU_BTN01":   "256x256_vq1555_115be4b018742b76.png",
    "NET_BTN00":    "256x256_vq1555_0464a6761c7d4b1f.png",
    "NET_BTN01":    "256x256_vq1555_1e42ca62adca8ea7.png",
    "MAPNAME00":    "512x512_vq4444_34525b8096801320.png",
    "MAPNAME01":    "512x512_vq4444_4e6259ee90e33348.png",
    "BATTLE00":     "512x512_vq4444_26d48fdf4ce2e362.png",
    "BATTLE01":     "512x512_vq4444_fc4a12611145758e.png",
    "OPEN":         "512x512_vq565_7d15609fd9617ed3.png",
    "END":          "512x512_vq565_11aae8127fb1200e.png",
}

FONT_PATHS = {
    "serif_bold": [
        "C:/Windows/Fonts/georgiab.ttf",
        "C:/Windows/Fonts/palab.ttf",
        "C:/Windows/Fonts/timesbd.ttf",
    ],
    "sans_bold": [
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/tahomabd.ttf",
    ],
    "italic_bold": [
        "C:/Windows/Fonts/georgiaz.ttf",
        "C:/Windows/Fonts/palabi.ttf",
        "C:/Windows/Fonts/arialbi.ttf",
    ],
}

_FONT_CACHE: dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}


def load_font(style: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(7, int(size))
    key = (style, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for fp in FONT_PATHS.get(style, FONT_PATHS["sans_bold"]):
        if Path(fp).exists():
            f = ImageFont.truetype(fp, size=size)
            _FONT_CACHE[key] = f
            return f
    return ImageFont.load_default()


def fit_text_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    style: str,
    max_w: int,
    max_h: int,
    start_size: int,
    stroke_w: int = 1,
) -> ImageFont.FreeTypeFont:
    sz = start_size
    while sz >= 7:
        f = load_font(style, sz)
        bbox = draw.textbbox((0, 0), text, font=f, stroke_width=stroke_w)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if tw <= max_w and th <= max_h:
            return f
        sz -= 1
    return load_font(style, 7)


def draw_fitted_text(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    text: str,
    style: str = "sans_bold",
    fill: Tuple[int, int, int, int] = (246, 246, 244, 255),
    stroke_fill: Tuple[int, int, int, int] = (10, 10, 12, 255),
    stroke_w: int = 2,
    start_size: int = 20,
    align: str = "center",
    pad_x: int = 3,
    pad_y: int = 1,
) -> None:
    if not text:
        return
    x0, y0, x1, y1 = box
    mw = max(4, (x1 - x0) - pad_x * 2)
    mh = max(4, (y1 - y0) - pad_y * 2)
    f = fit_text_font(draw, text, style, mw, mh, start_size, stroke_w=stroke_w)
    bb = draw.textbbox((0, 0), text, font=f, stroke_width=stroke_w)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if align == "left":
        tx = x0 + pad_x - bb[0]
    elif align == "right":
        tx = x1 - pad_x - tw - bb[0]
    else:
        tx = x0 + ((x1 - x0) - tw) / 2.0 - bb[0]
    ty = y0 + ((y1 - y0) - th) / 2.0 - bb[1]
    draw.text((tx, ty), text, font=f, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)


def draw_gold_stat_plate(draw: ImageDraw.ImageDraw, box: Tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(8, 8, 10, 255))
    # Outer dark brass bezel + bright gold inner bevel
    draw.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(112, 86, 24, 255), width=2)
    draw.rectangle([x0 + 2, y0 + 2, x1 - 3, y1 - 3], outline=(206, 174, 62, 255), width=1)
    draw.rectangle([x0 + 3, y0 + 3, x1 - 4, y1 - 4], fill=(6, 7, 9, 255))


def draw_bronze_btn_plate(draw: ImageDraw.ImageDraw, box: Tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    # Textured-feel bronze/obsidian plate
    draw.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(38, 28, 20, 255))
    for y in range(y0 + 3, y1 - 3):
        t = (y - y0) / max(1, (y1 - y0))
        c_r = int(58 - 26 * abs(t - 0.45))
        c_g = int(42 - 20 * abs(t - 0.45))
        c_b = int(28 - 14 * abs(t - 0.45))
        draw.line([(x0 + 2, y), (x1 - 3, y)], fill=(c_r, c_g, c_b, 255))
    draw.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(168, 138, 102, 255), width=1)
    draw.line([(x0 + 1, y0 + 1), (x1 - 2, y0 + 1)], fill=(120, 92, 62, 255))
    draw.line([(x0 + 1, y1 - 2), (x1 - 2, y1 - 2)], fill=(18, 12, 8, 255))


def build_ui_string() -> Image.Image:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Exact 6 rows observed in MENU/UI_STRING.PVR bbox=[5,2,251,189] (~31px/row)
    rows: List[List[Tuple[int, int, str]]] = [
        [(4, 152, "Select Frame"), (154, 252, "Confirm")],
        [(4, 118, "Select Part"), (120, 252, "Change Gear")],
        [(4, 122, "Reactor"), (124, 252, "Material")],
        [(4, 100, "Color"), (102, 252, "Select Squire")],
        [(4, 68, "Back"), (70, 146, "List")],
        [(4, 128, "Total Stats")],
    ]
    for ri, items in enumerate(rows):
        y0 = 2 + ri * 31
        y1 = y0 + 30
        for x0, x1, txt in items:
            draw_fitted_text(
                d, (x0, y0, x1, y1), txt,
                style="serif_bold",
                fill=(248, 248, 246, 255),
                stroke_fill=(12, 12, 14, 255),
                stroke_w=2,
                start_size=22,
                align="left",
                pad_x=2,
            )
    return im


def build_title_menu() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Top 5 rows: 3 highlight states (soft light, crisp white/black, dark)
    labels = ["NEW GAME", "CONTINUE", "NET GAME", "VS", "PRESS START"]
    col_x = [(0, 170), (170, 341), (341, 512)]
    styles = [
        ((244, 244, 244, 255), (14, 14, 18, 220), 2),
        ((255, 255, 255, 255), (8, 8, 10, 255), 3),
        ((72, 74, 80, 255), (12, 12, 14, 255), 3),
    ]
    for ri, lbl in enumerate(labels):
        y0 = 6 + ri * 34
        y1 = y0 + 32
        for ci, (x0, x1) in enumerate(col_x):
            fill, sfill, sw = styles[ci]
            draw_fitted_text(
                d, (x0, y0, x1, y1), lbl,
                style="italic_bold",
                fill=fill,
                stroke_fill=sfill,
                stroke_w=sw,
                start_size=25,
                align="center",
                pad_x=4,
            )
    # Bottom 3 rows (Japanese garage footer labels translated cleanly to exact cells)
    bot_rows: List[List[Tuple[int, int, str]]] = [
        [(6, 180, "Select Reactor"), (190, 360, "Select Material")],
        [(6, 120, "Back"), (130, 240, "Confirm"), (260, 396, "Cancel")],
        [(6, 120, "Select Part"), (130, 255, "Change Gear"), (265, 390, "Color")],
    ]
    for ri, items in enumerate(bot_rows):
        y0 = 414 + ri * 32
        y1 = y0 + 30
        for x0, x1, txt in items:
            draw_fitted_text(
                d, (x0, y0, x1, y1), txt,
                style="serif_bold",
                fill=(248, 248, 246, 255),
                stroke_fill=(8, 8, 10, 255),
                stroke_w=2,
                start_size=21,
                align="left",
                pad_x=2,
            )
    return im


def build_param_name(labels_left: Sequence[str], labels_right: Sequence[str]) -> Image.Image:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col_w = 94
    row_h = 26
    for ri in range(9):
        y0 = 2 + ri * row_h
        y1 = y0 + row_h
        for ci, txt in enumerate((labels_left[ri], labels_right[ri])):
            x0 = 2 + ci * col_w
            x1 = x0 + col_w
            draw_gold_stat_plate(d, (x0, y0, x1, y1))
            if txt:
                draw_fitted_text(
                    d, (x0 + 2, y0 + 1, x1 - 2, y1 - 1), txt,
                    style="sans_bold",
                    fill=(242, 240, 232, 255),
                    stroke_fill=(0, 0, 0, 255),
                    stroke_w=1,
                    start_size=14,
                    align="center",
                    pad_x=3,
                )
    return im


def build_menu_btn(rows: Sequence[Tuple[str, str]]) -> Image.Image:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    btn_w, btn_h = 128, 32
    for ri, (left_txt, right_txt) in enumerate(rows):
        y0 = ri * btn_h
        y1 = y0 + btn_h
        for ci, txt in enumerate((left_txt, right_txt)):
            x0 = ci * btn_w
            x1 = x0 + btn_w
            draw_bronze_btn_plate(d, (x0, y0, x1, y1))
            if txt:
                draw_fitted_text(
                    d, (x0, y0, x1, y1), txt,
                    style="serif_bold",
                    fill=(246, 242, 234, 255),
                    stroke_fill=(10, 8, 6, 255),
                    stroke_w=1,
                    start_size=18,
                    align="center",
                    pad_x=6,
                )
    return im


def build_mapname00() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    left_names = [
        "Ruins of Ancient",
        "Forgotten Temple",
        "Deep Cave",
        "Grudge Arena",
        "Fallen Bridge",
        "Silent Forest",
        "Great Ravine",
        "Vanity Castle",
    ]
    for i, name in enumerate(left_names):
        y0 = 6 + i * 63
        draw_fitted_text(
            d, (8, y0, 300, y0 + 52), name,
            style="serif_bold",
            fill=(248, 248, 246, 255),
            stroke_fill=(10, 10, 12, 255),
            stroke_w=3,
            start_size=32,
            align="center",
            pad_x=4,
        )
    right_names = [
        "Summit Ruins",
        "Forgotten Temple",
        "Deep Cavern",
        "Knight Arena",
        "Fallen Bridge",
        "Silent Forest",
        "Hidden Ravine",
        "Sunken Castle",
        "Desert of Death",
        "Lost Tower",
        "Great Hollow",
        "Sky Palace",
        "Forsaken Ruins",
        "Shrine of Malice",
        "Beacon Tower",
        "Random Select",
    ]
    for i, name in enumerate(right_names):
        y0 = 2 + i * 32
        draw_fitted_text(
            d, (310, y0, 508, y0 + 30), name,
            style="serif_bold",
            fill=(248, 248, 246, 255),
            stroke_fill=(10, 10, 12, 255),
            stroke_w=2,
            start_size=20,
            align="center",
            pad_x=3,
        )
    return im


def build_mapname01() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    left_names = [
        "The Fossil Desert",
        "The Lost Tower",
        "Huge Hollow",
        "Vain Palace",
        "Forsaken Town",
        "Malicious Shrine",
        "Graceful Column",
        "Random Select",
    ]
    for i, name in enumerate(left_names):
        y0 = 6 + i * 63
        draw_fitted_text(
            d, (8, y0, 300, y0 + 52), name,
            style="serif_bold",
            fill=(248, 248, 246, 255),
            stroke_fill=(10, 10, 12, 255),
            stroke_w=3,
            start_size=32,
            align="center",
            pad_x=4,
        )
    # Right-side class/element tags (exact rows 0..3 matching JP sheet)
    tags = [
        ((312, 4, 412, 32), "Heavy Frame"),
        ((414, 4, 506, 32), "Attr"),
        ((312, 34, 412, 62), "Main Frame"),
        ((414, 34, 506, 62), "Class"),
        ((312, 64, 412, 92), "Light Frame"),
        ((312, 96, 352, 126), "Fire"),
        ((352, 96, 396, 126), "Wtr"),
        ((396, 96, 442, 126), "Wnd"),
        ((442, 96, 482, 126), "Ert"),
        ((482, 96, 508, 126), "-"),
    ]
    for box, txt in tags:
        draw_fitted_text(
            d, box, txt,
            style="sans_bold",
            fill=(248, 248, 246, 255),
            stroke_fill=(10, 10, 12, 255),
            stroke_w=2,
            start_size=16,
            align="left",
            pad_x=2,
        )
    return im


def build_battle00() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    left_blocks = [
        ["1st Heavy Order Cmdr", "Ex-bandit who stops at", "nothing to claim victory."],
        ["2nd Heavy Order Cmdr", "Gifted young knight who", "fights for true justice."],
        ["1st Armor Order Cmdr", "Bold, fearless warrior", "raised on the open plains."],
        ["2nd Armor Order Cmdr", "Elder Margrave loyalist", "of noble knightly blood."],
        ["3rd Armor Order Cmdr", "Calm, composed former", "noble of the Archdiocese."],
        ["2nd Mech Order Cmdr", "Fair-faced gentleman of", "cold and ruthless nature."],
    ]
    right_blocks = [
        ["1st Mech Order Cmdr", "Master swordsman troubled", "by the realm's grim fate."],
        ["3rd Mech Order Cmdr", "Gale-swift maiden sworn", "to serve the Margrave."],
        ["4th Mech Order Cmdr", "Showman who dictates the", "tempo of every duel."],
        ["Rebel Elector", "Sorrowful sovereign now", "consumed by dark chaos."],
        ["Veteran of Past Wars", "Former knight decorated", "with countless war honors."],
        ["Unbound Prodigy", "Gifted fighter seeking a", "worthy foe to test steel."],
    ]
    for ci, blocks in enumerate((left_blocks, right_blocks)):
        x0 = 4 + ci * 256
        x1 = x0 + 248
        y_cursor = 2
        for lines in blocks:
            for li, ln in enumerate(lines):
                draw_fitted_text(
                    d, (x0, y_cursor, x1, y_cursor + 26), ln,
                    style="serif_bold" if li == 0 else "sans_bold",
                    fill=(255, 240, 200, 255) if li == 0 else (244, 244, 242, 255),
                    stroke_fill=(8, 8, 10, 255),
                    stroke_w=2,
                    start_size=18 if li == 0 else 16,
                    align="left",
                    pad_x=2,
                )
                y_cursor += 28
            y_cursor += 0
    return im


def build_battle01() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    left_bios = [
        ["Seizing rebellion as a", "chance to rise, headed", "straight for the front."],
        ["Pilots ownerless frames", "salvaged in battle, and", "plunders the common folk."],
        ["Elevated from squire to", "bolster orders battered", "by endless warfare."],
    ]
    y = 4
    for lines in left_bios:
        for ln in lines:
            draw_fitted_text(
                d, (4, y, 248, y + 26), ln,
                style="sans_bold",
                fill=(244, 244, 242, 255),
                stroke_fill=(8, 8, 10, 255),
                stroke_w=2,
                start_size=17,
                align="left",
                pad_x=2,
            )
            y += 28
        y += 2

    left_titles = [
        "Hero of the Past",
        "Masterless Champion",
        "Ambitious Knight",
        "Battlefield Raider",
        "Newly Forged Knight",
    ]
    ty = 264
    for t in left_titles:
        draw_fitted_text(
            d, (8, ty, 246, ty + 36), t,
            style="serif_bold",
            fill=(248, 244, 232, 255),
            stroke_fill=(8, 8, 10, 255),
            stroke_w=2,
            start_size=21,
            align="center",
            pad_x=4,
        )
        ty += 48

    knights = [
        ("Knight of the Axe", "Otrant"),
        ("Knight of the Shield", "Udolpho"),
        ("Knight of Midnight", "Ludral"),
        ("Knight of Dawn", "Gordova"),
        ("Knight of Dusk", "Racine"),
        ("Knight of Roses", "Lucilius"),
        ("Knight of the Sword", "Valentine"),
        ("Knight of Orchids", "Chroneia"),
        ("Knight of Lotus", "Balaelk"),
        ("Weapon of Chaos", "Sidranel"),
    ]
    for i, (epi, name) in enumerate(knights):
        ky = 2 + i * 50
        draw_fitted_text(
            d, (268, ky, 480, ky + 19), epi,
            style="sans_bold",
            fill=(228, 212, 174, 255),
            stroke_fill=(8, 8, 10, 255),
            stroke_w=1,
            start_size=14,
            align="left",
            pad_x=2,
        )
        draw_fitted_text(
            d, (292, ky + 17, 500, ky + 48), name,
            style="serif_bold",
            fill=(252, 252, 250, 255),
            stroke_fill=(8, 8, 10, 255),
            stroke_w=2,
            start_size=24,
            align="left",
            pad_x=2,
        )
    return im


def build_trial_open() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (4, 5, 8, 255))
    d = ImageDraw.Draw(im)
    lines = [
        (140, "This software is a trial version."),
        (170, "Unexpected behavior or bugs may occur;"),
        (200, "please note that no support is provided."),
        (246, "Online network play is not supported"),
        (276, "in this version."),
    ]
    for y, txt in lines:
        draw_fitted_text(
            d, (16, y, 496, y + 28), txt,
            style="serif_bold",
            fill=(236, 236, 232, 255),
            stroke_fill=(0, 0, 0, 255),
            stroke_w=2,
            start_size=21,
            align="center",
            pad_x=4,
        )
    return im


def build_trial_end() -> Image.Image:
    im = Image.new("RGBA", (512, 512), (4, 5, 8, 255))
    d = ImageDraw.Draw(im)
    for y, txt in ((156, "Please enjoy the rest in"), (206, "the full retail version.")):
        draw_fitted_text(
            d, (24, y, 488, y + 42), txt,
            style="serif_bold",
            fill=(242, 240, 234, 255),
            stroke_fill=(0, 0, 0, 255),
            stroke_w=2,
            start_size=30,
            align="center",
            pad_x=4,
        )
    return im


def main() -> None:
    ap = argparse.ArgumentParser(description="Build clean-room English UI texture pack for Frame Gride")
    ap.add_argument("--out", required=True, help="Output directory for hashed PNG files")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    builders = {
        "UI_STRING": build_ui_string,
        "TITLE_MENU": build_title_menu,
        "PARAM_NAME00": lambda: build_param_name(
            ["Attack", "Melee Atk", "Phys Def", "Break Res", "Range", "Shot Spd", "EN Eff", "Equip FP", "Recov Spd"],
            ["Ranged Atk", "Melee Spd", "Magic Def", "Time Limit", "Long Rng", "Rapid Fire", "EN Recov", "Max LF", "Mobility"],
        ),
        "PARAM_NAME01": lambda: build_param_name(
            ["Stability", "Glide", "Sensor", "Tactics", "Total FP", "Offense", "Durability", "Speed", "EN Rating"],
            ["", "", "", "", "", "", "", "", ""],
        ),
        "MENU_BTN00": lambda: build_menu_btn([
            ("Select Frame", "Customize"),
            ("Color", "Squire"),
            ("Sortie", "Synthesize"),
            ("Records", "Quit Game"),
            ("Stats", "Save"),
            ("Load", "Yes"),
            ("No", "OK"),
            ("Exit", "Select 1P"),
        ]),
        "MENU_BTN01": lambda: build_menu_btn([
            ("Select 2P", "Frame Name"),
            ("SFX Vol", "Training"),
            ("Auto-Save", "Done"),
            ("BGM Vol", "Stereo"),
            ("Sound", "Mono"),
            ("Rumble", "ON"),
            ("Map Select", "OFF"),
            ("Knight Name", ""),
        ]),
        "NET_BTN00": lambda: build_menu_btn([
            ("Forfeit", "Username"),
            ("Yes", "Password"),
            ("No", ""),
            ("Name", ""),
            ("Server", ""),
            ("Frame Setup", ""),
            ("End Match", ""),
            ("Match Name", ""),
        ]),
        "NET_BTN01": lambda: build_menu_btn([
            ("Start Dial", "OFF"),
            ("Settings", "Host Match"),
            ("Line Type", "Join Match"),
            ("Redial", "Move Arena"),
            ("Dial Prefix", "Find User"),
            ("Tone", "Switch List"),
            ("Pulse", "Disconnect"),
            ("ON", "Start Match"),
        ]),
        "MAPNAME00": build_mapname00,
        "MAPNAME01": build_mapname01,
        "BATTLE00": build_battle00,
        "BATTLE01": build_battle01,
        "OPEN": build_trial_open,
        "END": build_trial_end,
    }

    for stem, fn in builders.items():
        im = fn()
        fname = HASH_NAMES[stem]
        dest = out_dir / fname
        im.save(dest, format="PNG", optimize=True)
        print(f"  {stem:14s} -> {fname} ({dest.stat().st_size:,} B, {im.size})")
    print(f"Generated {len(builders)} clean-room EN UI texture replacements -> {out_dir}")


if __name__ == "__main__":
    main()
