"""Generate pixel spritesheets for Fishing & Hunting expansion: npc_finn.png, prey.png & icons.png (192x96)."""
from __future__ import annotations

import os
from scripts.extract_npc_sheets import downsample_cell_uniform, load_grid_cells, save_sheet
from scripts.generate_assets import Canvas, OL, WHT, hex_c
from scripts.generate_wilds_assets import blit_rgba_canvas

OUT_DIR = os.path.join("public", "assets", "sprites")
SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"


def draw_ellipse(c: Canvas, cx: int, cy: int, rx: int, ry: int, col) -> None:
    if rx <= 0 or ry <= 0:
        return
    for yy in range(cy - ry, cy + ry + 1):
        for xx in range(cx - rx, cx + rx + 1):
            if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                c.put(xx, yy, col)


def generate_finn_sheet() -> None:
    raw = load_grid_cells(os.path.join(SCRATCH_DIR, "finn_raw.bmp"))
    f = lambda r, c, flip=False: downsample_cell_uniform(raw[r][c], 32, 30, flip)
    # Row 3 uses crisp right-facing idle (3,0), step1 (2,1), step2 (2,2), wave/rod (0,3)
    # Row 2 uses exact symmetric left mirror of Row 3 so walking left/right is smooth
    r_idle, r_s1, r_s2 = f(3, 0), f(2, 1), f(2, 2)
    l_idle, l_s1, l_s2 = f(3, 0, True), f(2, 1, True), f(2, 2, True)
    frames = [
        [f(0, 0), f(0, 1), f(0, 2), f(0, 3)],
        [f(1, 0), f(1, 1), f(1, 2), f(1, 3)],
        [l_idle, l_s1, l_s2, f(3, 3, True)],
        [r_idle, r_s1, r_s2, f(3, 3)],
    ]
    save_sheet(frames, "npc_finn.png")


def generate_prey_sheet() -> None:
    """Create 128x128 prey.png (4 rows x 4 frames of 32x32 facing RIGHT cleanly)."""
    c = Canvas(128, 128)
    F = 32

    for col in range(4):
        ox = col * F
        is_hurt = col == 3
        bob = -2 if col == 1 else (1 if col == 2 else 0)
        stride = 2 if col == 1 else (-2 if col == 2 else 0)

        # Row 0: Kelinci Liar (Wild Rabbit)
        oy = 0 * F
        fur = WHT if is_hurt else hex_c("#b7794a")
        fur_hi = WHT if is_hurt else hex_c("#dd9c6a")
        belly = WHT if is_hurt else hex_c("#f7ead9")
        ear_in = WHT if is_hurt else hex_c("#f687b3")
        draw_ellipse(c, ox + 15, oy + 28, 6, 2, hex_c("#000000", 70))
        c.circle(ox + 8, oy + 23 + bob, 2, OL)
        c.circle(ox + 8, oy + 23 + bob, 1, belly)
        draw_ellipse(c, ox + 14, oy + 23 + bob, 5, 4, OL)
        draw_ellipse(c, ox + 14, oy + 23 + bob, 4, 3, fur)
        c.rect(ox + 14, oy + 23 + bob, 3, 2, belly)
        c.rect(ox + 10 - stride // 2, oy + 25 + bob // 2, 4, 3, OL)
        c.rect(ox + 11 - stride // 2, oy + 26 + bob // 2, 2, 1, belly)
        c.rect(ox + 16 + stride // 2, oy + 25 + bob // 2, 3, 3, OL)
        c.rect(ox + 17 + stride // 2, oy + 26 + bob // 2, 1, 1, belly)
        c.rect(ox + 15, oy + 10 + bob, 3, 6, OL)
        c.rect(ox + 16, oy + 11 + bob, 1, 4, ear_in)
        c.rect(ox + 18, oy + 11 + bob, 3, 6, OL)
        c.rect(ox + 19, oy + 12 + bob, 1, 4, fur_hi)
        draw_ellipse(c, ox + 19, oy + 18 + bob, 4, 4, OL)
        draw_ellipse(c, ox + 19, oy + 18 + bob, 3, 3, fur_hi)
        if not is_hurt:
            c.put(ox + 20, oy + 17 + bob, OL)
            c.put(ox + 22, oy + 18 + bob, hex_c("#feb2b2"))

        # Row 1: Rusa Rimba (Forest Deer)
        oy = 1 * F
        coat = WHT if is_hurt else hex_c("#b56a2c")
        coat_hi = WHT if is_hurt else hex_c("#d88e48")
        cream = WHT if is_hurt else hex_c("#f7ead2")
        antler = WHT if is_hurt else hex_c("#d9b46c")
        leg_s = 1 if col == 1 else (-1 if col == 2 else 0)
        draw_ellipse(c, ox + 16, oy + 29, 9, 2, hex_c("#000000", 75))
        for lx, col_l in [(8 + leg_s, coat), (11 - leg_s, coat_hi), (17 - leg_s, coat), (19 + leg_s, coat_hi)]:
            ly0 = oy + 19 + bob // 2
            lh = (oy + 29) - ly0
            c.rect(ox + lx, ly0, 3, lh, OL)
            c.rect(ox + lx + 1, ly0 + 1, 1, lh - 2, col_l)
        draw_ellipse(c, ox + 14, oy + 18 + bob // 2, 7, 4, OL)
        draw_ellipse(c, ox + 14, oy + 18 + bob // 2, 6, 3, coat)
        c.rect(ox + 11, oy + 19 + bob // 2, 6, 1, cream)
        c.put(ox + 7, oy + 16 + bob // 2, cream)
        if not is_hurt:
            c.put(ox + 12, oy + 17 + bob // 2, cream)
            c.put(ox + 15, oy + 16 + bob // 2, cream)
        c.rect(ox + 18, oy + 11 + bob // 2, 4, 7, OL)
        c.rect(ox + 19, oy + 12 + bob // 2, 2, 6, coat_hi)
        c.rect(ox + 19, oy + 14 + bob // 2, 2, 3, cream)
        draw_ellipse(c, ox + 22, oy + 11 + bob // 2, 4, 3, OL)
        draw_ellipse(c, ox + 22, oy + 11 + bob // 2, 3, 2, coat_hi)
        # Connected Branching Antlers
        c.rect(ox + 18, oy + 5 + bob // 2, 2, 6, OL)
        c.put(ox + 19, oy + 6 + bob // 2, antler)
        c.put(ox + 19, oy + 7 + bob // 2, antler)
        c.put(ox + 19, oy + 8 + bob // 2, antler)
        c.put(ox + 21, oy + 6 + bob // 2, antler)
        c.put(ox + 22, oy + 5 + bob // 2, antler)
        c.put(ox + 20, oy + 8 + bob // 2, antler)
        if not is_hurt:
            c.put(ox + 22, oy + 11 + bob // 2, OL)
            c.put(ox + 25, oy + 11 + bob // 2, hex_c("#1a202c"))

        # Row 2: Babi Hutan (Wild Boar)
        oy = 2 * F
        hide = WHT if is_hurt else hex_c("#5b3a29")
        hide_d = WHT if is_hurt else hex_c("#3b2316")
        snout = WHT if is_hurt else hex_c("#e89a9e")
        tusk = WHT if is_hurt else hex_c("#fefce8")
        draw_ellipse(c, ox + 16, oy + 28, 9, 2, hex_c("#000000", 80))
        for lx, col_l in [(9 + leg_s, hide_d), (13 - leg_s, hide), (16 + leg_s, hide), (19 - leg_s, hide_d)]:
            ly0 = oy + 20 + bob // 2
            lh = (oy + 28) - ly0
            c.rect(ox + lx, ly0, 3, lh, OL)
            c.rect(ox + lx + 1, ly0 + 1, 1, lh - 2, col_l)
        draw_ellipse(c, ox + 15, oy + 19 + bob // 2, 8, 5, OL)
        draw_ellipse(c, ox + 15, oy + 19 + bob // 2, 7, 4, hide)
        c.rect(ox + 10, oy + 15 + bob // 2, 9, 2, hide_d)
        c.rect(ox + 18, oy + 17 + bob // 2, 6, 5, hide)
        c.rect(ox + 23, oy + 19 + bob // 2, 4, 4, OL)
        c.rect(ox + 24, oy + 20 + bob // 2, 2, 2, snout)
        c.put(ox + 22, oy + 21 + bob // 2, tusk)
        c.put(ox + 23, oy + 20 + bob // 2, tusk)
        if not is_hurt:
            c.put(ox + 21, oy + 18 + bob // 2, OL)

        # Row 3: Kambing Salju / Alpine Ibex (Mountain Ibex)
        oy = 3 * F
        wool = WHT if is_hurt else hex_c("#e2e8f0")
        slate = WHT if is_hurt else hex_c("#718096")
        horn = WHT if is_hurt else hex_c("#6b4c35")
        horn_hi = WHT if is_hurt else hex_c("#b78b5c")
        draw_ellipse(c, ox + 16, oy + 29, 8, 2, hex_c("#000000", 75))
        for lx, col_l in [(10 + leg_s, slate), (12 - leg_s, wool), (17 + leg_s, wool), (18 - leg_s, slate)]:
            ly0 = oy + 20 + bob // 2
            lh = (oy + 29) - ly0
            c.rect(ox + lx, ly0, 3, lh, OL)
            c.rect(ox + lx + 1, ly0 + 1, 1, lh - 2, col_l)
        draw_ellipse(c, ox + 15, oy + 19 + bob // 2, 7, 4, OL)
        draw_ellipse(c, ox + 15, oy + 19 + bob // 2, 6, 3, wool)
        c.rect(ox + 10, oy + 19 + bob // 2, 4, 2, slate)
        draw_ellipse(c, ox + 20, oy + 16 + bob // 2, 3, 4, wool)
        draw_ellipse(c, ox + 21, oy + 12 + bob // 2, 4, 3, OL)
        draw_ellipse(c, ox + 21, oy + 12 + bob // 2, 3, 2, slate)
        # Connected Sweeping Curved Horns rooted directly on skull
        c.rect(ox + 19, oy + 8 + bob // 2, 2, 4, OL)
        c.rect(ox + 15, oy + 7 + bob // 2, 6, 3, OL)
        c.rect(ox + 16, oy + 8 + bob // 2, 4, 1, horn_hi)
        c.put(ox + 14, oy + 9 + bob // 2, horn)
        c.put(ox + 15, oy + 8 + bob // 2, horn)
        c.put(ox + 20, oy + 9 + bob // 2, horn)
        if not is_hurt:
            c.put(ox + 22, oy + 12 + bob // 2, hex_c("#fef08a"))
            c.put(ox + 23, oy + 14 + bob // 2, wool)

    c.save("prey.png")


def extend_icons_with_fishing_and_hunting() -> None:
    """Extend 192x64 icons.png -> 192x96 filling slots (10..11,3) & rows 4..5."""
    c = Canvas(192, 96)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "icons.png"), 192, 64)
    I = 16

    def box(col: int, row: int):
        return col * I, row * I

    # (10,3): Joran Bambu Verdant (Fishing Rod)
    ox, oy = box(10, 3)
    for k in range(10):
        c.put(ox + 2 + k, oy + 13 - k, hex_c("#975a16"))
        c.put(ox + 3 + k, oy + 13 - k, hex_c("#d69e2e"))
    c.rect(ox + 12, oy + 4, 1, 6, hex_c("#e2e8f0"))
    c.rect(ox + 11, oy + 10, 3, 3, hex_c("#e53e3e"))
    c.put(ox + 12, oy + 12, WHT)

    # (11,3): Busur Pemburu (Hunter Bow)
    ox, oy = box(11, 3)
    for dy in range(-5, 6):
        dx = -int((dy * dy) / 6)
        c.put(ox + 10 + dx, oy + 8 + dy, hex_c("#744210"))
        c.put(ox + 11 + dx, oy + 8 + dy, hex_c("#b7791f"))
    c.rect(ox + 6, oy + 3, 1, 11, hex_c("#edf2f7"))
    c.rect(ox + 4, oy + 8, 9, 1, hex_c("#a0aec0"))
    c.put(ox + 13, oy + 8, hex_c("#63b3ed"))

    # Row 4: 8 Fish + 2 Meats + 2 Antlers/Horns
    fish_specs = [
        (0, "#dd6b20", "#f6ad55", "#fef08a"),  # river_carp
        (1, "#718096", "#cbd5e0", "#ffffff"),  # silver_minnow
        (2, "#276749", "#48bb78", "#9ae6b4"),  # emerald_perch
        (3, "#d69e2e", "#fef08a", "#f56565"),  # golden_koi
        (4, "#285e61", "#38b2ac", "#81e6d9"),  # moss_catfish
        (5, "#322659", "#6b46c1", "#d6bcfa"),  # shadow_eel
        (6, "#2b6cb0", "#63b3ed", "#f687b3"),  # alpine_trout
        (7, "#c53030", "#fc8181", "#90cdf4"),  # glacier_salmon
    ]
    for col, c_dark, c_mid, c_hi in fish_specs:
        ox, oy = box(col, 4)
        if col == 5:
            c.rect(ox + 2, oy + 7, 4, 3, OL)
            c.rect(ox + 5, oy + 8, 4, 3, OL)
            c.rect(ox + 8, oy + 6, 5, 3, OL)
            c.rect(ox + 3, oy + 8, 3, 1, hex_c(c_mid))
            c.rect(ox + 6, oy + 9, 3, 1, hex_c(c_mid))
            c.rect(ox + 9, oy + 7, 3, 1, hex_c(c_hi))
            c.put(ox + 11, oy + 7, hex_c("#fef08a"))
        else:
            c.rect(ox + 2, oy + 5, 2, 6, OL)
            c.rect(ox + 3, oy + 6, 1, 4, hex_c(c_dark))
            draw_ellipse(c, ox + 9, oy + 8, 5, 4, OL)
            draw_ellipse(c, ox + 9, oy + 8, 4, 3, hex_c(c_mid))
            c.rect(ox + 7, oy + 9, 4, 1, hex_c(c_hi))
            c.rect(ox + 7, oy + 4, 3, 1, hex_c(c_dark))
            c.put(ox + 11, oy + 7, hex_c("#1a202c"))
            c.put(ox + 12, oy + 7, WHT)

    # (8,4): Wild Meat (Daging Buruan)
    ox, oy = box(8, 4)
    draw_ellipse(c, ox + 8, oy + 8, 6, 4, OL)
    draw_ellipse(c, ox + 8, oy + 8, 5, 3, hex_c("#c53030"))
    c.rect(ox + 5, oy + 7, 4, 2, hex_c("#feb2b2"))
    c.circle(ox + 12, oy + 8, 2, hex_c("#fefce8"))

    # (9,4): Prime Boar Cut (Daging Babi Hutan)
    ox, oy = box(9, 4)
    draw_ellipse(c, ox + 8, oy + 8, 6, 5, OL)
    draw_ellipse(c, ox + 8, oy + 8, 5, 4, hex_c("#9b2c2c"))
    c.rect(ox + 5, oy + 6, 5, 2, hex_c("#f6ad55"))
    c.rect(ox + 7, oy + 9, 3, 1, hex_c("#fed7d7"))

    # (10,4): Stag Antler (Tanduk Rusa)
    ox, oy = box(10, 4)
    for k in range(9):
        c.rect(ox + 3 + k, oy + 12 - k, 2, 2, hex_c("#975a16"))
    c.rect(ox + 5, oy + 6, 2, 4, hex_c("#d69e2e"))
    c.rect(ox + 8, oy + 4, 2, 4, hex_c("#fef08a"))

    # (11,4): Alpine Horn (Tanduk Salju)
    ox, oy = box(11, 4)
    draw_ellipse(c, ox + 8, oy + 8, 5, 4, OL)
    c.rect(ox + 4, oy + 8, 7, 3, hex_c("#4a5568"))
    c.rect(ox + 6, oy + 5, 6, 3, hex_c("#63b3ed"))
    c.put(ox + 11, oy + 5, WHT)

    # Row 5: Boar Tusk + 4 Signature Cooked Dishes
    ox, oy = box(0, 5)
    for k in range(7):
        c.rect(ox + 4 + k, oy + 12 - k, 3, 2, hex_c("#cbd5e0"))
        c.put(ox + 5 + k, oy + 11 - k, WHT)

    ox, oy = box(1, 5)
    draw_ellipse(c, ox + 8, oy + 9, 6, 4, hex_c("#38a169"))
    draw_ellipse(c, ox + 8, oy + 8, 5, 3, hex_c("#dd6b20"))
    c.rect(ox + 5, oy + 7, 5, 2, hex_c("#f6e05e"))
    c.put(ox + 7, oy + 8, hex_c("#744210"))
    c.put(ox + 10, oy + 8, hex_c("#744210"))

    ox, oy = box(2, 5)
    c.rect(ox + 2, oy + 6, 12, 7, hex_c("#2d3748"))
    c.rect(ox + 4, oy + 7, 4, 4, hex_c("#fc8181"))
    c.rect(ox + 8, oy + 7, 4, 4, hex_c("#f6e05e"))
    c.put(ox + 5, oy + 8, WHT)

    ox, oy = box(3, 5)
    for k in range(11):
        c.put(ox + 2 + k, oy + 13 - k, hex_c("#d69e2e"))
    c.circle(ox + 6, oy + 9, 2, hex_c("#9b2c2c"))
    c.circle(ox + 9, oy + 6, 2, hex_c("#c53030"))
    c.put(ox + 7, oy + 8, hex_c("#68d391"))

    ox, oy = box(4, 5)
    draw_ellipse(c, ox + 8, oy + 9, 6, 4, hex_c("#e2e8f0"))
    draw_ellipse(c, ox + 8, oy + 8, 5, 3, hex_c("#f56565"))
    c.rect(ox + 6, oy + 7, 4, 1, hex_c("#bee3f8"))
    c.put(ox + 10, oy + 6, hex_c("#48bb78"))

    c.save("icons.png")


if __name__ == "__main__":
    generate_finn_sheet()
    generate_prey_sheet()
    extend_icons_with_fishing_and_hunting()
    print("Generated npc_finn.png, prey.png, and extended icons.png (192x96)")
