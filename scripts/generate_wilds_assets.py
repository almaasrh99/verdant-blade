"""Generate Forest & Mountain biome tiles, pine tree, NPC sprites (Kael & Torin),
Forest Dungeon monsters + Shadowfang Alpha boss, camp buildings, objects, and icons."""
from __future__ import annotations

import colorsys
import math
import os
from typing import List, Tuple

from scripts.extract_npc_sheets import Frame, is_skin_tone, read_sheet_frames, save_sheet
from scripts.extract_sprites import extract_cell, find_split_x, read_bmp
from scripts.generate_expanded_town import Canvas, Color, OL, WHT, hex_c, read_png_rgba

SCRATCH_SHADOWFANG = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch\shadowfang.bmp"

OUT_DIR = os.path.join("public", "assets", "sprites")


def blit_rgba_canvas(dst: Canvas, src_path: str, expect_w: int, expect_h: int) -> None:
    w, h, buf = read_png_rgba(src_path)
    assert w >= expect_w and h >= expect_h, f"{src_path} size {(w, h)} < {(expect_w, expect_h)}"
    copy_w = min(w, dst.w)
    copy_h = min(h, dst.h)
    for y in range(copy_h):
        src_row = y * w * 4
        dst_row = y * dst.w * 4
        dst.buf[dst_row : dst_row + copy_w * 4] = buf[src_row : src_row + copy_w * 4]


def extend_tileset_wilds() -> None:
    """Populate slots 24..31 and 43..47 in existing 256x64 tileset.png."""
    c = Canvas(256, 64)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "tileset.png"), 256, 64)
    T = 16

    def tile_box(idx: int, base: Color) -> Tuple[int, int]:
        col = idx % 16
        row = idx // 16
        ox, oy = col * T, row * T
        c.rect(ox, oy, T, T, base)
        return ox, oy

    # 24: FOREST_GRASS — rich deep mossy emerald floor
    ox, oy = tile_box(24, hex_c("#2d5a36"))
    for px, py, col in [
        (2, 3, "#3b7544"), (3, 2, "#498f51"), (10, 4, "#3b7544"), (11, 3, "#54a65a"),
        (6, 11, "#3b7544"), (7, 10, "#498f51"), (13, 12, "#224629"), (4, 13, "#224629"),
    ]:
        c.put(ox + px, oy + py, hex_c(col))

    # 25: FOREST_LEAVES — mossy turf dotted with autumn amber leaves & tiny ferns
    ox, oy = tile_box(25, hex_c("#2d5a36"))
    for px, py in [(2, 4), (9, 3), (12, 11), (5, 12)]:
        c.put(ox + px, oy + py, hex_c("#3b7544"))
    for lx, ly, lc in [(4, 5, "#d69e2e"), (11, 6, "#dd6b20"), (7, 12, "#ecc94b"), (13, 13, "#c05621")]:
        c.put(ox + lx, oy + ly, hex_c(lc))
        c.put(ox + lx + 1, oy + ly, hex_c("#b7791f"))

    # 26: FOREST_PATH — compact shaded woodland trail with stepping pebbles
    ox, oy = tile_box(26, hex_c("#6e533b"))
    for px, py, col in [
        (2, 3, "#87694d"), (10, 4, "#59412c"), (5, 11, "#87694d"), (12, 12, "#59412c"),
    ]:
        c.circle(ox + px, oy + py, 1, hex_c(col))
    c.rect(ox + 6, oy + 6, 3, 2, hex_c("#967a63"))
    c.put(ox + 7, oy + 6, hex_c("#b59c84"))

    # 27: MOUNTAIN_GRASS — highland slate-sage alpine grass
    ox, oy = tile_box(27, hex_c("#47695c"))
    for px, py, col in [
        (3, 4, "#5b8272"), (4, 3, "#74a38f"), (11, 9, "#5b8272"), (12, 8, "#74a38f"),
        (7, 13, "#365247"), (2, 11, "#365247"),
    ]:
        c.put(ox + px, oy + py, hex_c(col))

    # 28: MOUNTAIN_ROCK — highland pale granite trail
    ox, oy = tile_box(28, hex_c("#757e8c"))
    c.rect(ox + 2, oy + 2, 5, 4, hex_c("#8c96a6"))
    c.rect(ox + 9, oy + 9, 5, 4, hex_c("#8c96a6"))
    c.rect(ox + 2, oy + 6, 5, 1, hex_c("#58606e"))
    c.rect(ox + 9, oy + 13, 5, 1, hex_c("#58606e"))
    c.put(ox + 4, oy + 3, hex_c("#b2bdcf"))
    c.put(ox + 11, oy + 10, hex_c("#b2bdcf"))

    # 29: SNOW_GROUND — sparkling crisp alpine snow drift
    ox, oy = tile_box(29, hex_c("#dce8f5"))
    c.rect(ox + 1, oy + 2, 14, 10, hex_c("#edf4fc"))
    for sx, sy in [(3, 4), (11, 3), (6, 9), (12, 12)]:
        c.put(ox + sx, oy + sy, WHT)
        c.put(ox + sx + 1, oy + sy + 1, hex_c("#b7cbe0"))

    # 30: MOUNTAIN_CLIFF — craggy slate rock cliff face topped with alpine snow cap (solid!)
    ox, oy = tile_box(30, hex_c("#3a4252"))
    c.rect(ox, oy, 16, 4, hex_c("#e2edf7"))
    c.rect(ox, oy + 4, 16, 2, hex_c("#a3b8cf"))
    c.rect(ox + 1, oy + 7, 6, 7, hex_c("#505a6e"))
    c.rect(ox + 8, oy + 6, 7, 8, hex_c("#475063"))
    c.rect(ox, oy + 14, 16, 2, hex_c("#262b36"))
    c.put(ox + 11, oy + 9, hex_c("#63b3ed"))

    # 31: HOT_SPRING — steaming turquoise crystal mineral pool (solid)
    ox, oy = tile_box(31, hex_c("#1d6e78"))
    c.rect(ox, oy, 16, 2, hex_c("#58606e"))
    c.rect(ox, oy + 2, 16, 1, hex_c("#4fd1c5"))
    c.rect(ox + 3, oy + 6, 5, 1, hex_c("#81e6d9"))
    c.rect(ox + 9, oy + 11, 5, 1, hex_c("#b2f5ea"))
    c.rect(ox + 5, oy + 9, 4, 1, hex_c("#16555e"))

    # 43: FOREST_DUNG_FLOOR — dark ancient root cavern floor
    ox, oy = tile_box(43, hex_c("#243028"))
    c.rect(ox, oy, 16, 1, hex_c("#18211b"))
    c.rect(ox, oy, 1, 16, hex_c("#18211b"))
    c.rect(ox + 2, oy + 3, 5, 2, hex_c("#304036"))
    c.rect(ox + 9, oy + 10, 4, 2, hex_c("#304036"))

    # 44: FOREST_DUNG_MOSS — glowing emerald root moss cavern floor
    ox, oy = tile_box(44, hex_c("#243028"))
    c.rect(ox, oy, 16, 1, hex_c("#18211b"))
    for px, py in [(3, 3), (4, 3), (3, 4), (10, 11), (11, 11), (11, 12)]:
        c.put(ox + px, oy + py, hex_c("#2f855a"))
    c.put(ox + 4, oy + 4, hex_c("#68d391"))
    c.put(ox + 10, oy + 12, hex_c("#68d391"))

    # 45: FOREST_DUNG_WALL — twisted dark ironbark & glowing emerald cavern wall
    ox, oy = tile_box(45, hex_c("#1a241e"))
    c.rect(ox, oy, 16, 5, hex_c("#2d3d33"))
    c.rect(ox + 1, oy + 1, 14, 2, hex_c("#3f5446"))
    c.rect(ox, oy + 5, 16, 1, hex_c("#111713"))
    c.rect(ox + 4, oy + 7, 3, 7, hex_c("#4a3321"))
    c.rect(ox + 10, oy + 8, 3, 6, hex_c("#3b281a"))
    c.put(ox + 11, oy + 10, hex_c("#68d391"))

    # 46: FOREST_PORTAL — glowing emerald-gold woodland portal pad
    ox, oy = tile_box(46, hex_c("#243028"))
    c.circle(ox + 8, oy + 8, 6, hex_c("#22543d"))
    c.circle(ox + 8, oy + 8, 4, hex_c("#48bb78"))
    c.circle(ox + 8, oy + 8, 2, hex_c("#fef08a"))

    # 47: PEAK_STAIRS — alpine carved granite staircase tiles
    ox, oy = tile_box(47, hex_c("#6a7382"))
    for sy in [2, 6, 10, 14]:
        c.rect(ox + 1, oy + sy, 14, 2, hex_c("#8c96a6"))
        c.rect(ox + 1, oy + sy + 2, 14, 1, hex_c("#434954"))

    c.save(OUT_DIR, "tileset.png")


def extend_trees_sheet() -> None:
    """Expand 144x56 trees_sheet.png -> 192x56 adding Frame 3: Tall Alpine Pine Tree."""
    c = Canvas(192, 56)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "trees_sheet.png"), 144, 56)

    ox = 144
    # Ground shadow & trunk
    c.ellipse(ox + 24, 50, 15, 4, hex_c("#000000", 85))
    c.rect(ox + 20, 38, 8, 13, OL)
    c.rect(ox + 21, 38, 6, 12, hex_c("#59371c"))
    c.rect(ox + 22, 38, 2, 12, hex_c("#7a4d29"))

    # Three layered pine bough cones
    tiers = [
        (39, 17, 13),  # bottom bough (y_bottom, half_w, height)
        (29, 14, 12),  # mid bough
        (19, 10, 13),  # crown tip
    ]
    for yb, hw, h in tiers:
        for dy in range(h):
            w = max(1, int(hw * (dy / h)) + 1)
            y = yb - h + dy
            c.rect(ox + 24 - w - 1, y, w * 2 + 2, 1, OL)
        for dy in range(h):
            w = max(1, int(hw * (dy / h)))
            y = yb - h + dy
            col = hex_c("#1c4a38") if dy > h - 3 else (hex_c("#2f7356") if dy < h // 2 else hex_c("#245c45"))
            c.rect(ox + 24 - w, y, w * 2, 1, col)
            if w >= 3:
                c.rect(ox + 24 - w + 1, y, max(1, w // 2), 1, hex_c("#40916c"))

    c.save(OUT_DIR, "trees_sheet.png")


def extend_objects_sheet() -> None:
    """Populate Frame 14 (6,1) Cobalt Vein & Frame 15 (7,1) Forest Cavern Archway."""
    c = Canvas(256, 64)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "objects.png"), 256, 64)
    S = 32

    # Frame 14 (6,1): Cobalt Crystal Ore Vein
    ox, oy = 6 * S, S
    c.circle(ox + 16, oy + 20, 9, OL)
    c.circle(ox + 16, oy + 20, 8, hex_c("#4a5568"))
    c.rect(ox + 13, oy + 8, 6, 14, hex_c("#2b6cb0"))
    c.rect(ox + 14, oy + 6, 4, 12, hex_c("#4299e1"))
    c.rect(ox + 15, oy + 7, 2, 8, hex_c("#90cdf4"))
    c.rect(ox + 9, oy + 14, 4, 8, hex_c("#3182ce"))
    c.put(ox + 10, oy + 15, hex_c("#bee3f8"))

    # Frame 15 (7,1): Forest Hollow Cavern Archway
    ox, oy = 7 * S, S
    c.rect(ox + 4, oy + 6, 24, 22, OL)
    c.rect(ox + 5, oy + 7, 22, 20, hex_c("#3b5241"))
    c.rect(ox + 9, oy + 12, 14, 15, hex_c("#121a14"))
    c.circle(ox + 16, oy + 14, 6, hex_c("#121a14"))
    c.circle(ox + 16, oy + 19, 4, hex_c("#2f855a"))
    c.circle(ox + 16, oy + 19, 2, hex_c("#68d391"))
    c.put(ox + 16, oy + 19, hex_c("#fef08a"))
    for vx, vy in [(6, 8), (8, 12), (24, 9), (22, 14)]:
        c.circle(ox + vx, oy + vy, 2, hex_c("#38a169"))

    c.save(OUT_DIR, "objects.png")


def extend_icons_sheet() -> None:
    """Expand 192x48 icons.png -> 192x64 and populate Row 3 for new Forest & Mountain items."""
    c = Canvas(192, 64)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "icons.png"), 192, 48)
    I = 16

    def box(col: int, row: int) -> Tuple[int, int]:
        return col * I, row * I

    # (0,3): Cobalt Ore
    ox, oy = box(0, 3)
    c.rect(ox + 5, oy + 3, 6, 10, hex_c("#2b6cb0"))
    c.rect(ox + 6, oy + 4, 4, 8, hex_c("#63b3ed"))
    c.rect(ox + 7, oy + 5, 2, 4, hex_c("#ebf8ff"))

    # (1,3): Ancient Amber
    ox, oy = box(1, 3)
    c.circle(ox + 8, oy + 8, 5, hex_c("#b7791f"))
    c.circle(ox + 8, oy + 8, 4, hex_c("#f6ad55"))
    c.put(ox + 6, oy + 6, hex_c("#fefcbf"))

    # (2,3): Wolf Pelt
    ox, oy = box(2, 3)
    c.ellipse(ox + 8, oy + 8, 5, 4, OL)
    c.ellipse(ox + 8, oy + 8, 4, 3, hex_c("#718096"))
    c.rect(ox + 5, oy + 9, 6, 2, hex_c("#cbd5e0"))

    # (3,3): Spore Cap
    ox, oy = box(3, 3)
    c.rect(ox + 6, oy + 8, 4, 5, hex_c("#e2e8f0"))
    c.ellipse(ox + 8, oy + 6, 5, 3, hex_c("#805ad5"))
    c.put(ox + 6, oy + 5, hex_c("#81e6d9"))
    c.put(ox + 10, oy + 6, hex_c("#81e6d9"))

    # (4,3): Alpha Fang Relic
    ox, oy = box(4, 3)
    for k in range(8):
        c.rect(ox + 4 + k, oy + 4 + k, 3, 2, hex_c("#63b3ed"))
    c.rect(ox + 4, oy + 4, 4, 3, hex_c("#f6e05e"))
    c.put(ox + 9, oy + 9, WHT)

    # (5,3): Pine Resin
    ox, oy = box(5, 3)
    c.circle(ox + 8, oy + 9, 4, hex_c("#dd6b20"))
    c.rect(ox + 7, oy + 4, 2, 4, hex_c("#f6ad55"))
    c.put(ox + 7, oy + 7, hex_c("#fef08a"))

    # (6,3): Cobalt Blade
    ox, oy = box(6, 3)
    for k in range(11):
        c.rect(ox + 3 + k, oy + 12 - k, 2, 2, hex_c("#4299e1"))
        c.put(ox + 3 + k, oy + 12 - k, hex_c("#bee3f8"))
    c.rect(ox + 2, oy + 11, 4, 2, hex_c("#f6e05e"))

    # (7,3): Wolf Fang Charm
    ox, oy = box(7, 3)
    c.circle(ox + 8, oy + 6, 3, hex_c("#38a169"))
    c.rect(ox + 7, oy + 7, 2, 6, hex_c("#e2e8f0"))
    c.put(ox + 7, oy + 5, hex_c("#fef08a"))

    # (8,3): Mountain Stew
    ox, oy = box(8, 3)
    c.rect(ox + 3, oy + 7, 10, 6, hex_c("#4a5568"))
    c.rect(ox + 4, oy + 6, 8, 3, hex_c("#dd6b20"))
    c.put(ox + 6, oy + 7, hex_c("#fef08a"))
    c.put(ox + 9, oy + 7, hex_c("#68d391"))

    # (9,3): Forest Tonic
    ox, oy = box(9, 3)
    c.circle(ox + 8, oy + 10, 4, hex_c("#38a169"))
    c.circle(ox + 8, oy + 9, 2, hex_c("#9ae6b4"))
    c.rect(ox + 7, oy + 4, 2, 3, hex_c("#b7791f"))

    c.save(OUT_DIR, "icons.png")


def extend_monsters_sheet() -> None:
    """Expand 128x128 monsters.png -> 128x256 adding rows 4..7 (Forest Dungeon monsters)."""
    c = Canvas(128, 256)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "monsters.png"), 128, 128)
    F = 32

    for col in range(4):
        ox = col * F
        is_tele = col == 2
        is_hurt = col == 3
        bob = 1 if col == 1 else (-1 if is_tele else 0)

        # Row 4: Giant Thorn Wolf
        oy = 4 * F
        fur = WHT if is_hurt else (hex_c("#63b3ed") if is_tele else hex_c("#3f4e63"))
        fur_hi = WHT if is_hurt else hex_c("#647894")
        ruff = WHT if is_hurt else (hex_c("#68d391") if is_tele else hex_c("#2f6e44"))
        c.ellipse(ox + 16, oy + 27, 10, 3, hex_c("#000000", 85))
        # Legs
        step = 2 if col == 1 else 0
        c.rect(ox + 7, oy + 21 - step, 3, 6, OL)
        c.rect(ox + 21, oy + 21 + step // 2, 3, 6, OL)
        c.rect(ox + 8, oy + 21 - step, 2, 5, fur)
        c.rect(ox + 21, oy + 21 + step // 2, 2, 5, fur)
        # Body + tail
        c.ellipse(ox + 14, oy + 19 + bob, 9, 5, OL)
        c.ellipse(ox + 14, oy + 19 + bob, 8, 4, fur)
        c.ellipse(ox + 6, oy + 15 + bob, 3, 2, fur_hi)
        # Leafy thorn collar
        c.ellipse(ox + 19, oy + 15 + bob, 5, 5, ruff)
        # Wolf head, ears & snout
        c.rect(ox + 17, oy + 5 + bob, 2, 4, OL)
        c.rect(ox + 22, oy + 5 + bob, 2, 4, OL)
        c.ellipse(ox + 21, oy + 12 + bob, 6, 4, OL)
        c.ellipse(ox + 21, oy + 12 + bob, 5, 3, fur_hi)
        c.rect(ox + 24, oy + 12 + bob, 4, 2, fur)
        c.put(ox + 22, oy + 11 + bob, hex_c("#f6e05e"))
        c.put(ox + 25, oy + 14 + bob, WHT)

        # Row 5: Toxic Sporecap
        oy = 5 * F
        sq = 2 if col == 1 else (3 if is_tele else 0)
        cap = WHT if is_hurt else (hex_c("#d53f8c") if is_tele else hex_c("#6b46c1"))
        spot = WHT if is_hurt else hex_c("#81e6d9")
        stem = WHT if is_hurt else hex_c("#e2e8f0")
        c.ellipse(ox + 16, oy + 27, 8, 2, hex_c("#000000", 80))
        c.rect(ox + 11, oy + 18 + sq, 10, 9 - sq // 2, OL)
        c.rect(ox + 12, oy + 19 + sq, 8, 7 - sq // 2, stem)
        c.put(ox + 14, oy + 21 + sq, OL)
        c.put(ox + 18, oy + 21 + sq, OL)
        c.ellipse(ox + 16, oy + 13 + sq, 10, 6, OL)
        c.ellipse(ox + 16, oy + 13 + sq, 9, 5, cap)
        c.circle(ox + 12, oy + 11 + sq, 2, spot)
        c.circle(ox + 19, oy + 12 + sq, 2, spot)
        c.put(ox + 16, oy + 10 + sq, spot)

        # Row 6: Moss Treant Sapling
        oy = 6 * F
        bark = WHT if is_hurt else (hex_c("#8c4a27") if is_tele else hex_c("#5c3a21"))
        bark_hi = WHT if is_hurt else hex_c("#7d5233")
        leaf = WHT if is_hurt else (hex_c("#9ae6b4") if is_tele else hex_c("#2f855a"))
        c.ellipse(ox + 16, oy + 27, 9, 3, hex_c("#000000", 85))
        # Gnarled trunk legs & body
        c.rect(ox + 10, oy + 11 + bob, 12, 16, OL)
        c.rect(ox + 11, oy + 12 + bob, 10, 14, bark)
        c.rect(ox + 13, oy + 13 + bob, 4, 12, bark_hi)
        # Branch arms (raised on telegraph)
        arm_y = oy + (9 if is_tele else 15)
        c.rect(ox + 5, arm_y, 5, 6, OL)
        c.rect(ox + 6, arm_y + 1, 3, 4, bark)
        c.rect(ox + 22, arm_y, 5, 6, OL)
        c.rect(ox + 23, arm_y + 1, 3, 4, bark)
        # Leafy crown & glowing eyes
        c.ellipse(ox + 16, oy + 8 + bob, 10, 5, OL)
        c.ellipse(ox + 16, oy + 8 + bob, 9, 4, leaf)
        c.ellipse(ox + 14, oy + 6 + bob, 5, 3, hex_c("#68d391") if not is_hurt else WHT)
        c.put(ox + 13, oy + 16 + bob, hex_c("#fef08a"))
        c.put(ox + 18, oy + 16 + bob, hex_c("#fef08a"))

        # Row 7: Luna Moth Spirit
        oy = 7 * F
        wy = 12 if col % 2 == 0 else 16
        moth_c = WHT if is_hurt else (hex_c("#f687b3") if is_tele else hex_c("#4fd1c5"))
        wing_c = WHT if is_hurt else (hex_c("#d6bcfa") if is_tele else hex_c("#805ad5"))
        c.ellipse(ox + 16, oy + 27, 6, 2, hex_c("#000000", 70))
        for wx_off in range(8):
            arch = int(math.sin(wx_off / 7.0 * math.pi) * (3 if col % 2 == 0 else -2))
            c.rect(ox + 11 - wx_off, oy + wy - 1 - arch, 2, 6, OL)
            c.rect(ox + 19 + wx_off, oy + wy - 1 - arch, 2, 6, OL)
        for wx_off in range(8):
            arch = int(math.sin(wx_off / 7.0 * math.pi) * (3 if col % 2 == 0 else -2))
            c.rect(ox + 11 - wx_off, oy + wy - arch, 1, 4, wing_c)
            c.rect(ox + 19 + wx_off, oy + wy - arch, 1, 4, wing_c)
        c.put(ox + 8, oy + wy + 1, hex_c("#fef08a"))
        c.put(ox + 23, oy + wy + 1, hex_c("#fef08a"))
        c.ellipse(ox + 16, oy + 16, 4, 6, OL)
        c.ellipse(ox + 16, oy + 16, 3, 5, moth_c)
        c.put(ox + 14, oy + 11, hex_c("#fef08a"))
        c.put(ox + 18, oy + 11, hex_c("#fef08a"))

    c.save(OUT_DIR, "monsters.png")


def extend_boss_sheet() -> None:
    """Expand 256x64 boss.png -> 256x128 adding Row 1 (frames 4..7): Shadowfang Alpha (64x64) from generated sheet."""
    c = Canvas(256, 128)
    blit_rgba_canvas(c, os.path.join(OUT_DIR, "boss.png"), 256, 64)
    c.buf[256 * 64 * 4 :] = bytearray(256 * 64 * 4)

    bw, bh, bgrid = read_bmp(SCRATCH_SHADOWFANG)
    # Find clean horizontal split between top & bottom rows (~half height)
    split_y = bh // 2
    for yy in range(max(10, bh // 2 - 80), min(bh - 10, bh // 2 + 80)):
        if sum(1 for x in range(bw) if max(bgrid[yy][x][:3]) < 245) == 0:
            split_y = yy
            break
    bot_grid = bgrid[split_y:]
    bot_h = len(bot_grid)
    splits = [
        0,
        find_split_x(bot_grid, bw, bot_h, bw // 4),
        find_split_x(bot_grid, bw, bot_h, bw // 2),
        find_split_x(bot_grid, bw, bot_h, (bw * 3) // 4),
        bw,
    ]
    for col in range(4):
        ox = col * 64
        fr = extract_cell(bot_grid, splits[col], 0, splits[col + 1] - splits[col], bot_h, 64, pad=2)
        if col == 2:
            for cy in range(14):
                for cx in range(10):
                    fr[cy][cx] = (0, 0, 0, 0)
        for y in range(64):
            for x in range(64):
                c.put(ox + x, 64 + y, fr[y][x])

    c.save(OUT_DIR, "boss.png")


def build_outpost_buildings() -> None:
    """Create dedicated 96x80 Ranger Cabin (Forest) & Mountain Forge Outpost (Peaks)."""
    # 1) Ranger Timber Cabin (Wild Forest)
    W, H = 96, 80
    c = Canvas(W, H)
    c.ellipse(48, 74, 42, 6, hex_c("#000000", 85))
    c.rect(14, 34, 68, 38, OL)
    c.rect(15, 35, 66, 36, hex_c("#7a4e2b"))
    c.rect(15, 35, 66, 3, hex_c("#59361c"))
    c.rect(15, 64, 66, 7, hex_c("#546159"))
    for lx in [15, 38, 56, 78]:
        c.rect(lx, 35, 3, 30, hex_c("#523219"))
    # Window glow + cabin door + lantern
    c.rect(21, 44, 12, 11, OL)
    c.rect(22, 45, 10, 9, hex_c("#fef08a"))
    c.rect(26, 45, 2, 9, hex_c("#613b1e"))
    c.rect(42, 46, 12, 25, OL)
    c.rect(43, 47, 10, 23, hex_c("#5c361a"))
    c.rect(62, 44, 12, 11, OL)
    c.rect(63, 45, 10, 9, hex_c("#fef08a"))
    # Pitched mossy pine roof
    for ry in range(10, 38):
        hw = 10 + int((ry - 10) * 1.2)
        x0 = max(8, 48 - hw)
        x1 = min(88, 48 + hw)
        c.put(x0, ry, OL)
        c.put(x1, ry, OL)
        shade = hex_c("#1e5638") if ry % 5 == 0 else (hex_c("#2f7d50") if ry % 5 == 1 else hex_c("#266b43"))
        c.rect(x0 + 1, ry, x1 - x0 - 1, 1, shade)
    c.rect(10, 37, 76, 2, OL)
    c.save(OUT_DIR, "ranger_cabin.png")

    # 2) Mountain Prospector Outpost (Highland Peaks)
    c = Canvas(W, H)
    c.ellipse(48, 74, 42, 6, hex_c("#000000", 85))
    # Stone chimney
    c.rect(66, 8, 12, 24, OL)
    c.rect(67, 9, 10, 22, hex_c("#5a6475"))
    # Granite + timber lodge walls
    c.rect(14, 34, 68, 38, OL)
    c.rect(15, 35, 66, 36, hex_c("#5e697a"))
    c.rect(15, 62, 66, 9, hex_c("#434b59"))
    # Glowing hearth arch + blue cobalt shelf
    c.rect(22, 46, 14, 24, OL)
    c.rect(23, 47, 12, 22, hex_c("#2d190d"))
    c.ellipse(29, 60, 5, 7, hex_c("#ed8936"))
    c.ellipse(29, 61, 3, 5, hex_c("#fef08a"))
    c.rect(44, 46, 12, 25, OL)
    c.rect(45, 47, 10, 23, hex_c("#6e4425"))
    c.rect(64, 46, 11, 12, OL)
    c.rect(65, 47, 9, 10, hex_c("#90cdf4"))
    # Snow-dusted burgundy-slate pitched roof
    for ry in range(10, 38):
        hw = 10 + int((ry - 10) * 1.2)
        x0 = max(8, 48 - hw)
        x1 = min(88, 48 + hw)
        c.put(x0, ry, OL)
        c.put(x1, ry, OL)
        col = hex_c("#e2edf7") if ry < 19 or ry % 6 == 0 else hex_c("#742a2a")
        c.rect(x0 + 1, ry, x1 - x0 - 1, 1, col)
    c.rect(10, 37, 76, 2, OL)
    c.save(OUT_DIR, "mountain_camp.png")


def build_npc_kael() -> None:
    """Derive Kael (Forest Ranger) uniformly from player.png matching avatar_kael.jpg."""
    frames = read_sheet_frames(os.path.join(OUT_DIR, "player.png"))
    HAIR_HI = hex_c("#b5703b")
    HAIR_MID = hex_c("#8c5228")
    HAIR_SH = hex_c("#5c3314")
    CLOAK_HI = hex_c("#38a169")
    CLOAK_MID = hex_c("#276749")
    CLOAK_SH = hex_c("#1a4731")
    TUNIC_HI = hex_c("#d4995d")
    TUNIC_MID = hex_c("#ad743e")
    TUNIC_SH = hex_c("#784c23")
    GOLD_PIN = hex_c("#f6e05e")

    out: List[List[Frame]] = []
    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            fr = [[px for px in line] for line in frames[r][c]]
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    if max(pr, pg, pb) <= 44 and (max(pr, pg, pb) - min(pr, pg, pb)) <= 14:
                        continue
                    if is_skin_tone(pr, pg, pb):
                        continue
                    # Recolor hero teal-blue hair (around y <= 16) -> warm chestnut tousled hair
                    if y <= 16 and 0.45 <= h <= 0.65 and s >= 0.25:
                        fr[y][x] = HAIR_HI if v > 0.48 else (HAIR_MID if v > 0.30 else HAIR_SH)
                        continue
                    # Recolor green tunic/cloak shoulders (y 14..26) -> dark forest cloak top + tan leather tunic center
                    if 14 <= y <= 26 and 0.22 <= h <= 0.48 and s >= 0.2:
                        is_center = 12 <= x <= 19 and y >= 18
                        if is_center:
                            fr[y][x] = TUNIC_HI if v > 0.5 else (TUNIC_MID if v > 0.32 else TUNIC_SH)
                        else:
                            fr[y][x] = CLOAK_HI if v > 0.5 else (CLOAK_MID if v > 0.32 else CLOAK_SH)
            # Add bronze leaf brooch at chest
            if r == 0 and fr[18][15][3] > 0:
                fr[18][15] = GOLD_PIN
                fr[18][16] = GOLD_PIN
            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_kael.png")


def build_npc_torin() -> None:
    """Derive Torin (Highland Mountaineer) uniformly from npc_garrick.png matching avatar_torin.jpg."""
    frames = read_sheet_frames(os.path.join(OUT_DIR, "npc_garrick.png"))
    COAT_HI = hex_c("#9b2c2c")
    COAT_MID = hex_c("#742a2a")
    COAT_SH = hex_c("#4a1818")
    FUR = hex_c("#efe5d1")
    BEARD = hex_c("#b56235")
    SILVER = hex_c("#cbd5e0")
    GOGGLE_BRASS = hex_c("#d69e2e")
    GOGGLE_LENS = hex_c("#63b3ed")

    out: List[List[Frame]] = []
    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            fr = [[px for px in line] for line in frames[r][c]]
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    if max(pr, pg, pb) <= 44 and (max(pr, pg, pb) - min(pr, pg, pb)) <= 14:
                        continue
                    if is_skin_tone(pr, pg, pb):
                        continue
                    # Grey/slate blacksmith sleeves/shirt -> burgundy coat & fur collar
                    if 14 <= y <= 26 and s < 0.35 and v >= 0.25:
                        if y <= 17:
                            fr[y][x] = FUR
                        else:
                            fr[y][x] = COAT_HI if v > 0.5 else (COAT_MID if v > 0.32 else COAT_SH)
            # Sculpt brass mining goggles on forehead (rows 0, 2, 3) & braided auburn-silver beard
            if r == 0:
                for gx in [12, 13, 18, 19]:
                    fr[7][gx] = GOGGLE_BRASS
                    fr[8][gx] = GOGGLE_LENS
                fr[7][15] = GOGGLE_BRASS
                fr[7][16] = GOGGLE_BRASS
                for bx in range(13, 19):
                    for by in range(15, 19):
                        if fr[by][bx][3] > 0:
                            fr[by][bx] = SILVER if (bx + by) % 3 == 0 else BEARD
                for bx in range(12, 20):
                    if fr[17][bx][3] > 0:
                        fr[17][bx] = FUR
            elif r in (2, 3):
                fx = 12 if r == 2 else 17
                fr[7][fx] = GOGGLE_BRASS
                fr[8][fx] = GOGGLE_LENS
                fr[17][fx] = FUR
            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_torin.png")


def main() -> None:
    extend_tileset_wilds()
    extend_trees_sheet()
    extend_objects_sheet()
    extend_icons_sheet()
    extend_monsters_sheet()
    extend_boss_sheet()
    build_outpost_buildings()
    build_npc_kael()
    build_npc_torin()
    print("Generated all Forest & Mountain sprites, tiles, monsters, Alpha Wolf boss, & NPCs!")


if __name__ == "__main__":
    main()
