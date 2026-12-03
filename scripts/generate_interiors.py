"""Generate high-craft 16-bit interior tiles (tileset Row 2) & detailed 32x32 furniture sprite sheet (interior_props.png)."""
from __future__ import annotations

import os
import random
from typing import Tuple

from scripts.generate_expanded_town import Canvas, Color, OL, WHT, hex_c, read_png_rgba, write_png

OUT_DIR = os.path.join("public", "assets", "sprites")


def copy_region_to_canvas(src_buf: bytearray, src_w: int, src_h: int, dst_w: int, dst_h: int) -> Canvas:
    c = Canvas(dst_w, dst_h)
    for y in range(min(src_h, dst_h)):
        for x in range(min(src_w, dst_w)):
            i = (y * src_w + x) * 4
            c.put(x, y, (src_buf[i], src_buf[i + 1], src_buf[i + 2], src_buf[i + 3]))
    return c


def upgrade_tileset_with_interiors() -> None:
    path = os.path.join(OUT_DIR, "tileset.png")
    w, h, buf = read_png_rgba(path)
    # Ensure 256 x 64 (16 cols x 4 rows); Row 2 (tiles 32..47) holds interior architecture & floors
    c = copy_region_to_canvas(buf, w, h, 256, max(64, h))
    T = 16
    rng = random.Random(2026)

    def clear_tile(col: int, row: int, base: Color) -> Tuple[int, int]:
        ox, oy = col * T, row * T
        for yy in range(oy, oy + T):
            for xx in range(ox, ox + T):
                idx = (yy * c.w + xx) * 4
                c.buf[idx : idx + 4] = bytes(base)
        return ox, oy

    # 8 (upgrade Row 0 Col 8): Rich Hero House Honey-Oak Floor Planks
    ox, oy = clear_tile(8, 0, hex_c("#a36b3e"))
    for y_row, plank_col, hi_col, seam_col in [
        (0, "#a87043", "#bf8554", "#663d1e"),
        (4, "#996439", "#b37949", "#663d1e"),
        (8, "#ac7346", "#c48a58", "#663d1e"),
        (12, "#9e673b", "#b87d4c", "#663d1e"),
    ]:
        c.rect(ox, oy + y_row, 16, 4, hex_c(plank_col))
        c.rect(ox, oy + y_row, 16, 1, hex_c(seam_col))
        c.rect(ox, oy + y_row + 1, 16, 1, hex_c(hi_col))
    for vx, vy in [(6, 1), (12, 5), (3, 9), (10, 13)]:
        c.rect(ox + vx, oy + vy, 1, 3, hex_c("#663d1e"))
        c.put(ox + max(0, vx - 2), oy + vy + 1, hex_c("#7d4d27"))

    # 16 (upgrade Row 1 Col 0): Ornate Crimson Woven Carpet
    ox, oy = clear_tile(0, 1, hex_c("#8c2632"))
    c.rect(ox + 1, oy + 1, 14, 14, hex_c("#a8323e"))
    c.rect(ox + 2, oy + 2, 12, 12, hex_c("#e2b458"))
    c.rect(ox + 3, oy + 3, 10, 10, hex_c("#9b2c38"))
    for px, py in [(7, 5), (8, 5), (6, 6), (9, 6), (7, 7), (8, 7), (7, 8), (8, 8), (6, 9), (9, 9), (7, 10), (8, 10)]:
        c.put(ox + px, oy + py, hex_c("#f6d57a"))

    # Row 2 tiles (indices 32..43):
    # 32: Warm Amber Plank Variant (natural grain offset for varied floorboards)
    ox, oy = clear_tile(0, 2, hex_c("#986238"))
    for y_row, plank_col, hi_col in [
        (0, "#9c673d", "#b57c4e"),
        (4, "#ab7244", "#c28757"),
        (8, "#945f35", "#ad7446"),
        (12, "#a36b3e", "#bc8151"),
    ]:
        c.rect(ox, oy + y_row, 16, 4, hex_c(plank_col))
        c.rect(ox, oy + y_row, 16, 1, hex_c("#633b1d"))
        c.rect(ox, oy + y_row + 1, 16, 1, hex_c(hi_col))
    for vx, vy in [(11, 1), (4, 5), (14, 9), (7, 13)]:
        c.rect(ox + vx, oy + vy, 1, 3, hex_c("#633b1d"))

    # 33: Verdant Inn Parquet Checkered Warm Floor
    ox, oy = clear_tile(1, 2, hex_c("#87522c"))
    for qy in (0, 8):
        for qx in (0, 8):
            alt = ((qx // 8) + (qy // 8)) % 2 == 0
            base = hex_c("#9e6438" if alt else "#84502b")
            hi = hex_c("#b87948" if alt else "#9a6035")
            edge = hex_c("#593317")
            c.rect(ox + qx, oy + qy, 8, 8, base)
            c.rect(ox + qx, oy + qy, 8, 1, edge)
            c.rect(ox + qx, oy + qy, 1, 8, edge)
            c.rect(ox + qx + 1, oy + qy + 1, 6, 1, hi)
            if alt:
                c.rect(ox + qx + 2, oy + qy + 4, 4, 1, hex_c("#754422"))
            else:
                c.rect(ox + qx + 4, oy + qy + 2, 1, 4, hex_c("#6b3c1d"))

    # 34: Interior Top Wall Cornice / Timber Beam (ty=0)
    ox, oy = clear_tile(2, 2, hex_c("#3a2416"))
    c.rect(ox, oy, 16, 3, hex_c("#26160d"))
    c.rect(ox, oy + 3, 16, 9, hex_c("#593722"))
    c.rect(ox, oy + 5, 16, 2, hex_c("#73492e"))
    c.rect(ox, oy + 12, 16, 4, hex_c("#472b1a"))
    c.rect(ox, oy + 15, 16, 1, OL)
    c.rect(ox + 7, oy + 4, 2, 10, hex_c("#382113"))

    # 35: Interior Cream Plaster + Oak Wainscoting Wall (ty=1)
    ox, oy = clear_tile(3, 2, hex_c("#efe0c4"))
    c.rect(ox, oy, 16, 1, hex_c("#cbb491"))
    c.rect(ox + 2, oy + 2, 12, 5, hex_c("#f7ebd2"))
    # Wainscoting lower oak panels
    c.rect(ox, oy + 8, 16, 2, hex_c("#633b1d"))
    c.rect(ox, oy + 9, 16, 1, hex_c("#9c673d"))
    c.rect(ox, oy + 10, 16, 5, hex_c("#7d4d27"))
    for px in [1, 6, 11]:
        c.rect(ox + px, oy + 11, 4, 3, hex_c("#633b1d"))
        c.rect(ox + px + 1, oy + 11, 2, 2, hex_c("#8c5832"))
    c.rect(ox, oy + 15, 16, 1, hex_c("#3b2212"))

    # 36: Sunlit Leaded-Glass Cottage/Tavern Window Wall (ty=1)
    ox, oy = clear_tile(4, 2, hex_c("#efe0c4"))
    c.rect(ox, oy + 10, 16, 6, hex_c("#7d4d27"))
    c.rect(ox, oy + 15, 16, 1, hex_c("#3b2212"))
    # Timber window frame + sunlit glass
    c.rect(ox + 2, oy + 1, 12, 11, hex_c("#4a2d1b"))
    c.rect(ox + 3, oy + 2, 10, 8, hex_c("#fef08a"))
    c.rect(ox + 3, oy + 2, 4, 3, hex_c("#fffbeb"))
    c.rect(ox + 9, oy + 2, 4, 3, hex_c("#fde68a"))
    # Window muntins cross
    c.rect(ox + 7, oy + 2, 2, 8, hex_c("#5c391e"))
    c.rect(ox + 3, oy + 5, 10, 2, hex_c("#5c391e"))
    # Sill & tiny flower petals
    c.rect(ox + 1, oy + 11, 14, 2, hex_c("#9c673d"))
    c.put(ox + 4, oy + 10, hex_c("#48bb78"))
    c.put(ox + 5, oy + 9, hex_c("#f687b3"))
    c.put(ox + 11, oy + 10, hex_c("#48bb78"))
    c.put(ox + 12, oy + 9, hex_c("#fef08a"))

    # 37: Hearth Chimney Stone Wall Backsplash (ty=1)
    ox, oy = clear_tile(5, 2, hex_c("#555c6e"))
    for ry in [0, 5, 10]:
        c.rect(ox, oy + ry, 16, 1, hex_c("#2d3240"))
        c.rect(ox, oy + ry + 1, 16, 1, hex_c("#778099"))
    for vx, vy in [(5, 1), (12, 6), (4, 11), (13, 11)]:
        c.rect(ox + vx, oy + vy, 1, 4, hex_c("#2d3240"))
    c.rect(ox, oy + 14, 16, 2, hex_c("#3b4152"))

    # 38: Slate Stone Hearth Floor Slab
    ox, oy = clear_tile(6, 2, hex_c("#525866"))
    c.rect(ox, oy, 16, 1, hex_c("#363b47"))
    c.rect(ox, oy, 1, 16, hex_c("#363b47"))
    c.rect(ox + 1, oy + 1, 6, 6, hex_c("#697082"))
    c.rect(ox + 8, oy + 1, 7, 6, hex_c("#5f6678"))
    c.rect(ox + 1, oy + 8, 7, 7, hex_c("#5a6173"))
    c.rect(ox + 9, oy + 8, 6, 7, hex_c("#697082"))

    # 39: Woven Forest-Emerald & Gold Inn Carpet
    ox, oy = clear_tile(7, 2, hex_c("#1f573d"))
    c.rect(ox + 1, oy + 1, 14, 14, hex_c("#296e4d"))
    c.rect(ox + 2, oy + 2, 12, 12, hex_c("#e0b153"))
    c.rect(ox + 3, oy + 3, 10, 10, hex_c("#225c41"))
    c.rect(ox + 6, oy + 6, 4, 4, hex_c("#f6d57a"))
    c.rect(ox + 7, oy + 7, 2, 2, hex_c("#1f573d"))

    # 40: Cozy Braided Welcome Doormat (on warm oak plank)
    ox, oy = clear_tile(8, 2, hex_c("#9e673b"))
    c.rect(ox, oy, 16, 1, hex_c("#633b1d"))
    c.rect(ox, oy + 8, 16, 1, hex_c("#633b1d"))
    c.rect(ox + 1, oy + 2, 14, 12, OL)
    c.rect(ox + 2, oy + 3, 12, 10, hex_c("#c28946"))
    c.rect(ox + 3, oy + 4, 10, 8, hex_c("#e3b668"))
    c.rect(ox + 4, oy + 5, 8, 6, hex_c("#9e4a31"))
    for fx in [2, 5, 8, 11, 13]:
        c.put(ox + fx, oy + 1, hex_c("#e3b668"))
        c.put(ox + fx, oy + 14, hex_c("#e3b668"))

    # 41: Interior Timber Room Partition / Arch Pillar
    ox, oy = clear_tile(9, 2, hex_c("#6e4321"))
    c.rect(ox, oy, 16, 16, hex_c("#593518"))
    c.rect(ox + 2, oy + 1, 12, 13, hex_c("#8c5832"))
    c.rect(ox + 3, oy + 2, 10, 10, hex_c("#a66e42"))
    c.rect(ox, oy + 14, 16, 2, OL)

    # 42: Warm Kitchen Quarry Checkered Terracotta & Cream Tile
    ox, oy = clear_tile(10, 2, hex_c("#d8be98"))
    for qy in (0, 8):
        for qx in (0, 8):
            is_warm = ((qx // 8) + (qy // 8)) % 2 == 0
            c.rect(ox + qx, oy + qy, 8, 8, hex_c("#c9734f" if is_warm else "#ebd8b9"))
            c.rect(ox + qx, oy + qy, 8, 1, hex_c("#8f6246"))
            c.rect(ox + qx, oy + qy, 1, 8, hex_c("#8f6246"))
            c.rect(ox + qx + 1, oy + qy + 1, 6, 1, hex_c("#db8965" if is_warm else "#fff5e4"))

    # Slight organic highlight shimmer on tiles
    for x in range(16 * T):
        for y in range(2 * T, 3 * T):
            if rng.random() < 0.005:
                pass

    write_png(path, c.w, c.h, c.buf)


def build_interior_props_sheet() -> None:
    """256x128 (8 cols x 4 rows of 32x32 rich 16-bit interior furniture & stations)."""
    S = 32
    c = Canvas(S * 8, S * 4)

    def draw_fireplace(col: int, row: int, flame_alt: bool) -> None:
        ox, oy = col * S, row * S
        # Hearth shadow & chimney brickwork
        c.rect(ox + 3, oy + 2, 26, 28, OL)
        c.rect(ox + 4, oy + 3, 24, 26, hex_c("#5c6375"))
        for by in [6, 11, 16]:
            c.rect(ox + 4, oy + by, 24, 1, hex_c("#343947"))
        # Mantle shelf
        c.rect(ox + 2, oy + 11, 28, 3, OL)
        c.rect(ox + 3, oy + 12, 26, 2, hex_c("#9c673d"))
        # Bottles & brass clock on mantle
        c.rect(ox + 6, oy + 6, 4, 5, hex_c("#48bb78"))
        c.rect(ox + 13, oy + 5, 6, 6, hex_c("#ecc94b"))
        c.rect(ox + 14, oy + 6, 4, 4, hex_c("#fffbeb"))
        c.rect(ox + 22, oy + 7, 3, 4, hex_c("#4299e1"))
        # Dark arched firebox + crackling flames
        c.rect(ox + 8, oy + 16, 16, 12, hex_c("#1a1412"))
        c.rect(ox + 10, oy + 24, 12, 3, hex_c("#633b1d"))
        if not flame_alt:
            c.rect(ox + 11, oy + 19, 10, 6, hex_c("#ed8936"))
            c.rect(ox + 13, oy + 17, 6, 7, hex_c("#f6e05e"))
            c.rect(ox + 14, oy + 21, 4, 3, hex_c("#fffbeb"))
        else:
            c.rect(ox + 10, oy + 18, 12, 7, hex_c("#dd6b20"))
            c.rect(ox + 12, oy + 16, 7, 8, hex_c("#f6e05e"))
            c.rect(ox + 15, oy + 20, 3, 4, hex_c("#fffbeb"))
        # Brick hearth apron
        c.rect(ox + 5, oy + 27, 22, 3, hex_c("#7d8599"))

    # 0 & 1: Animated Stone Fireplace
    draw_fireplace(0, 0, False)
    draw_fireplace(1, 0, True)

    # 2: Tall Mahogany Bookshelf
    ox, oy = 2 * S, 0
    c.rect(ox + 3, oy + 2, 26, 28, OL)
    c.rect(ox + 4, oy + 3, 24, 26, hex_c("#6e4321"))
    c.rect(ox + 5, oy + 4, 22, 24, hex_c("#3e2412"))
    for sy in [10, 17, 24]:
        c.rect(ox + 4, oy + sy, 24, 2, hex_c("#9c673d"))
    books = [
        (6, 5, 3, 5, "#e53e3e"), (10, 4, 3, 6, "#4299e1"), (14, 5, 4, 5, "#48bb78"), (20, 6, 4, 4, "#ecc94b"),
        (6, 12, 4, 5, "#9f7aea"), (11, 11, 3, 6, "#ed8936"), (16, 12, 5, 5, "#f5f0e1"),
        (7, 19, 3, 5, "#38b2ac"), (11, 18, 4, 6, "#c53030"), (17, 19, 6, 5, "#d69e2e"),
    ]
    for bx, by, bw, bh, bc in books:
        c.rect(ox + bx, oy + by, bw, bh, hex_c(bc))
        c.rect(ox + bx, oy + by, 1, bh, WHT)
    # Ivy trailing on top corner
    c.circle(ox + 24, oy + 4, 2, hex_c("#48bb78"))

    # 3: Kitchen Pantry & Potion/Spice Hutch
    ox, oy = 3 * S, 0
    c.rect(ox + 3, oy + 3, 26, 27, OL)
    c.rect(ox + 4, oy + 4, 24, 25, hex_c("#8c5832"))
    c.rect(ox + 5, oy + 5, 22, 12, hex_c("#472b1a"))
    c.rect(ox + 5, oy + 17, 22, 2, hex_c("#b57c4e"))
    c.rect(ox + 7, oy + 7, 4, 5, hex_c("#63b3ed"))  # azure jar
    c.rect(ox + 13, oy + 6, 5, 6, hex_c("#f6e05e"))  # honey jar
    c.rect(ox + 20, oy + 8, 5, 4, hex_c("#fc8181"))  # spice tin
    c.rect(ox + 7, oy + 13, 6, 4, hex_c("#fffbeb"))  # plates
    c.rect(ox + 17, oy + 13, 6, 4, hex_c("#ed8936"))  # copper pot
    c.rect(ox + 6, oy + 20, 9, 7, hex_c("#6e4321"))
    c.rect(ox + 17, oy + 20, 9, 7, hex_c("#6e4321"))
    c.put(ox + 13, oy + 23, hex_c("#ecc94b"))
    c.put(ox + 19, oy + 23, hex_c("#ecc94b"))

    # 4: Tavern Feast Table (Stew + Bread + Candle + Stools)
    ox, oy = 4 * S, 0
    # Back stools
    c.rect(ox + 8, oy + 5, 6, 4, hex_c("#7d4d27"))
    c.rect(ox + 18, oy + 5, 6, 4, hex_c("#7d4d27"))
    # Oval shadow + Table top
    c.rect(ox + 3, oy + 9, 26, 17, OL)
    c.rect(ox + 4, oy + 10, 24, 13, hex_c("#b57c4e"))
    c.rect(ox + 5, oy + 11, 22, 10, hex_c("#cc8e5c"))
    # Runner cloth
    c.rect(ox + 11, oy + 10, 10, 13, hex_c("#c53030"))
    c.rect(ox + 12, oy + 10, 8, 13, hex_c("#f7fafc"))
    # Stew bowl, bread, candle & mug
    c.circle(ox + 9, oy + 16, 3, hex_c("#e2e8f0"))
    c.circle(ox + 9, oy + 16, 2, hex_c("#ed8936"))
    c.rect(ox + 15, oy + 14, 4, 4, hex_c("#fef08a"))
    c.rect(ox + 16, oy + 12, 2, 2, hex_c("#f6e05e"))
    c.rect(ox + 21, oy + 15, 5, 4, hex_c("#d69e2e"))
    c.rect(ox + 5, oy + 23, 22, 3, hex_c("#754422"))
    # Front stools
    c.rect(ox + 8, oy + 26, 6, 4, hex_c("#8c5832"))
    c.rect(ox + 18, oy + 26, 6, 4, hex_c("#8c5832"))

    # 5: Cozy Round Cafe Table & Teapot
    ox, oy = 5 * S, 0
    c.circle(ox + 16, oy + 17, 10, OL)
    c.circle(ox + 16, oy + 16, 9, hex_c("#b57c4e"))
    c.circle(ox + 16, oy + 16, 7, hex_c("#d49b6a"))
    c.circle(ox + 16, oy + 16, 4, hex_c("#f7fafc"))
    c.rect(ox + 14, oy + 13, 4, 4, hex_c("#e53e3e"))
    c.rect(ox + 18, oy + 17, 3, 3, hex_c("#68d391"))
    c.rect(ox + 4, oy + 15, 4, 6, hex_c("#7d4d27"))
    c.rect(ox + 24, oy + 15, 4, 6, hex_c("#7d4d27"))

    # 6: Verdant Hero Crest & Weapon Display Rack
    ox, oy = 6 * S, 0
    c.rect(ox + 5, oy + 6, 22, 22, OL)
    c.rect(ox + 6, oy + 7, 20, 20, hex_c("#5c391e"))
    c.rect(ox + 7, oy + 8, 18, 18, hex_c("#7d4d27"))
    # Green Heraldry Banner center
    c.rect(ox + 13, oy + 9, 6, 14, hex_c("#2f855a"))
    c.rect(ox + 14, oy + 11, 4, 4, hex_c("#f6e05e"))
    # Display Sword & Shield
    c.rect(ox + 8, oy + 9, 2, 14, hex_c("#cbd5e1"))
    c.rect(ox + 7, oy + 19, 4, 2, hex_c("#ecc94b"))
    c.circle(ox + 22, oy + 15, 4, hex_c("#4299e1"))
    c.circle(ox + 22, oy + 15, 2, hex_c("#fef08a"))

    # 7: Lush Potted Indoor Fern Planter
    ox, oy = 7 * S, 0
    c.rect(ox + 10, oy + 19, 12, 10, OL)
    c.rect(ox + 11, oy + 20, 10, 8, hex_c("#c05621"))
    c.rect(ox + 9, oy + 18, 14, 3, hex_c("#dd6b20"))
    c.circle(ox + 16, oy + 13, 7, hex_c("#22543d"))
    c.circle(ox + 13, oy + 11, 5, hex_c("#38a169"))
    c.circle(ox + 19, oy + 12, 5, hex_c("#38a169"))
    c.circle(ox + 16, oy + 9, 4, hex_c("#68d391"))
    c.put(ox + 12, oy + 10, hex_c("#f6e05e"))
    c.put(ox + 20, oy + 13, hex_c("#fbb6ce"))

    # Row 1: Enhanced Interactive Stations & Verdant Inn Bar/Beds
    # 8: Master Forge Furnace + Anvil (tight non-boxy L-silhouette!)
    ox, oy = 0, S
    c.rect(ox + 2, oy + 3, 18, 27, OL)
    c.rect(ox + 3, oy + 4, 16, 25, hex_c("#4a5568"))
    c.rect(ox + 4, oy + 5, 14, 4, hex_c("#718096"))
    c.rect(ox + 5, oy + 14, 12, 11, hex_c("#1a202c"))
    c.rect(ox + 6, oy + 17, 10, 7, hex_c("#dd6b20"))
    c.rect(ox + 8, oy + 19, 6, 5, hex_c("#fef08a"))
    # Standalone Anvil & Quench Bucket beside Furnace (clean transparent sky/floor above!)
    c.rect(ox + 20, oy + 13, 10, 17, OL)
    c.rect(ox + 20, oy + 14, 10, 4, hex_c("#a0aec0"))
    c.rect(ox + 22, oy + 18, 6, 4, hex_c("#2d3748"))
    c.rect(ox + 22, oy + 23, 6, 6, hex_c("#8c5832"))
    c.rect(ox + 23, oy + 24, 4, 2, hex_c("#4299e1"))

    # 9: Upgraded Rustic Country Kitchen Counter & Cauldron
    ox, oy = S, S
    c.rect(ox + 2, oy + 5, 28, 24, OL)
    c.rect(ox + 3, oy + 6, 26, 22, hex_c("#a66e42"))
    c.rect(ox + 4, oy + 7, 24, 12, hex_c("#cc9a6b"))
    c.rect(ox + 5, oy + 8, 11, 11, hex_c("#4a5568"))
    c.circle(ox + 10, oy + 12, 4, hex_c("#2d3748"))
    c.circle(ox + 10, oy + 12, 3, hex_c("#ed8936"))
    c.put(ox + 9, oy + 5, WHT)
    c.put(ox + 11, oy + 3, WHT)
    c.rect(ox + 18, oy + 10, 9, 6, hex_c("#f6e05e"))
    c.rect(ox + 20, oy + 11, 4, 4, hex_c("#f7fafc"))
    c.put(ox + 21, oy + 10, hex_c("#48bb78"))
    c.rect(ox + 5, oy + 20, 22, 6, hex_c("#754422"))

    # 10: Upgraded Hero Oak Bed + Separate Nightstand & Diary (transparent below nightstand!)
    ox, oy = 2 * S, S
    c.rect(ox + 2, oy + 3, 20, 27, OL)
    c.rect(ox + 3, oy + 4, 18, 25, hex_c("#6e4321"))
    c.rect(ox + 4, oy + 5, 16, 5, hex_c("#8c5832"))
    c.rect(ox + 5, oy + 10, 14, 5, hex_c("#fffbeb"))
    c.rect(ox + 4, oy + 15, 16, 13, hex_c("#2f855a"))
    c.rect(ox + 5, oy + 15, 14, 2, hex_c("#ecc94b"))
    c.rect(ox + 6, oy + 19, 12, 6, hex_c("#38a169"))
    # Standalone Nightstand + Lamp + Diary
    c.rect(ox + 22, oy + 7, 8, 14, OL)
    c.rect(ox + 23, oy + 8, 6, 12, hex_c("#8c5832"))
    c.rect(ox + 24, oy + 5, 4, 4, hex_c("#fef08a"))
    c.rect(ox + 24, oy + 13, 4, 3, hex_c("#4299e1"))

    # 11: Deluxe Verdant Inn Guest Bed (Crimson Plaid)
    ox, oy = 3 * S, S
    c.rect(ox + 4, oy + 3, 24, 27, OL)
    c.rect(ox + 5, oy + 4, 22, 25, hex_c("#744210"))
    c.rect(ox + 6, oy + 5, 20, 5, hex_c("#9c673d"))
    c.rect(ox + 7, oy + 10, 18, 5, hex_c("#fffbeb"))
    c.rect(ox + 6, oy + 15, 20, 13, hex_c("#9b2c2c"))
    c.rect(ox + 6, oy + 15, 20, 2, hex_c("#f6e05e"))
    c.rect(ox + 8, oy + 19, 16, 6, hex_c("#c53030"))
    c.rect(ox + 11, oy + 23, 10, 4, hex_c("#f7fafc"))

    # 12: Verdant Inn Tavern Bar Counter Left (Cider Keg, Chalkboard & Lantern)
    ox, oy = 4 * S, S
    c.rect(ox + 1, oy + 7, 31, 22, OL)
    c.rect(ox + 2, oy + 8, 30, 7, hex_c("#9c673d"))
    c.rect(ox + 3, oy + 9, 29, 4, hex_c("#c28955"))
    c.rect(ox + 2, oy + 15, 30, 13, hex_c("#5c391e"))
    c.rect(ox + 4, oy + 17, 26, 8, hex_c("#754422"))
    c.rect(ox + 4, oy + 26, 28, 2, hex_c("#ecc94b"))
    c.rect(ox + 6, oy + 4, 5, 6, hex_c("#fef08a"))
    c.rect(ox + 15, oy + 6, 4, 5, hex_c("#ed8936"))
    c.rect(ox + 22, oy + 5, 7, 6, hex_c("#7d4d27"))

    # 13: Verdant Inn Tavern Bar Counter Right (Serving Stew, Pastry Tray & Inn Ledger)
    ox, oy = 5 * S, S
    c.rect(ox, oy + 7, 31, 22, OL)
    c.rect(ox, oy + 8, 30, 7, hex_c("#9c673d"))
    c.rect(ox, oy + 9, 29, 4, hex_c("#c28955"))
    c.rect(ox, oy + 15, 30, 13, hex_c("#5c391e"))
    c.rect(ox + 2, oy + 17, 26, 8, hex_c("#754422"))
    c.rect(ox, oy + 26, 28, 2, hex_c("#ecc94b"))
    c.circle(ox + 8, oy + 10, 4, hex_c("#e2e8f0"))
    c.circle(ox + 8, oy + 10, 2, hex_c("#f6ad55"))
    c.rect(ox + 14, oy + 8, 7, 4, hex_c("#ed8936"))
    c.rect(ox + 23, oy + 8, 5, 4, hex_c("#fffbeb"))
    c.rect(ox + 24, oy + 9, 3, 2, hex_c("#718096"))

    # 14: Oak Cider Barrel & Flour Burlap Sack
    ox, oy = 6 * S, S
    c.rect(ox + 4, oy + 10, 12, 18, OL)
    c.rect(ox + 5, oy + 11, 10, 16, hex_c("#8c5832"))
    c.rect(ox + 5, oy + 14, 10, 2, hex_c("#718096"))
    c.rect(ox + 5, oy + 22, 10, 2, hex_c("#718096"))
    c.ellipse(ox + 22, oy + 21, 6, 7, OL)
    c.ellipse(ox + 22, oy + 21, 5, 6, hex_c("#d6b57c"))
    c.rect(ox + 19, oy + 13, 6, 3, hex_c("#9c673d"))

    # 15: Tall Pendulum Clock
    ox, oy = 7 * S, S
    c.rect(ox + 9, oy + 3, 14, 26, OL)
    c.rect(ox + 10, oy + 4, 12, 24, hex_c("#5c391e"))
    c.circle(ox + 16, oy + 9, 4, hex_c("#fffbeb"))
    c.put(ox + 16, oy + 8, OL)
    c.put(ox + 17, oy + 9, OL)
    c.rect(ox + 12, oy + 15, 8, 10, hex_c("#2d1b0f"))
    c.rect(ox + 15, oy + 17, 2, 6, hex_c("#f6e05e"))

    # Row 2 (frames 16..20): Wall Decor & Cozy Interior Accents
    # 16: Wall Mounted Landscape Painting (Verdant Valley gold-framed!)
    ox, oy = 0, 2 * S
    c.rect(ox + 5, oy + 8, 22, 15, OL)
    c.rect(ox + 6, oy + 9, 20, 13, hex_c("#d69e2e"))
    c.rect(ox + 8, oy + 11, 16, 9, hex_c("#63b3ed"))
    c.rect(ox + 8, oy + 16, 16, 4, hex_c("#2f855a"))
    c.circle(ox + 19, oy + 13, 2, hex_c("#fef08a"))

    # 17: Tavern Brass Wall Sconce / Lantern
    ox, oy = S, 2 * S
    c.rect(ox + 12, oy + 11, 8, 12, OL)
    c.rect(ox + 14, oy + 9, 4, 3, hex_c("#718096"))
    c.rect(ox + 13, oy + 12, 6, 9, hex_c("#fef08a"))
    c.rect(ox + 15, oy + 14, 2, 5, WHT)

    # 18: Inn Menu Slate Chalkboard (wall-mounted!)
    ox, oy = 2 * S, 2 * S
    c.rect(ox + 5, oy + 7, 22, 17, OL)
    c.rect(ox + 6, oy + 8, 20, 15, hex_c("#744210"))
    c.rect(ox + 8, oy + 10, 16, 11, hex_c("#2d3748"))
    for ly in [12, 15, 18]:
        c.rect(ox + 10, oy + ly, 11, 1, hex_c("#fef08a" if ly == 12 else "#e2e8f0"))

    # 19: Stacked Chopped Firewood & Bellows Basket
    ox, oy = 3 * S, 2 * S
    c.rect(ox + 6, oy + 16, 20, 12, OL)
    c.rect(ox + 7, oy + 17, 18, 10, hex_c("#633b1d"))
    for lx, ly in [(8, 18), (13, 18), (18, 18), (10, 22), (16, 22)]:
        c.rect(ox + lx, oy + ly, 5, 4, hex_c("#a66e42"))
        c.rect(ox + lx + 1, oy + ly + 1, 3, 2, hex_c("#deb887"))

    # 20: Framed Emerald Shield & Sword Plaque (wall mount!)
    ox, oy = 4 * S, 2 * S
    c.rect(ox + 8, oy + 7, 16, 17, OL)
    c.rect(ox + 9, oy + 8, 14, 15, hex_c("#5c391e"))
    c.rect(ox + 15, oy + 9, 2, 13, hex_c("#e2e8f0"))
    c.circle(ox + 16, oy + 15, 4, hex_c("#2f855a"))
    c.circle(ox + 16, oy + 15, 2, hex_c("#f6e05e"))

    write_png(os.path.join(OUT_DIR, "interior_props.png"), c.w, c.h, c.buf)


def main() -> None:
    upgrade_tileset_with_interiors()
    build_interior_props_sheet()
    print("Upgraded interior tileset (tiles 32..42) and generated interior_props.png cleanly!")


if __name__ == "__main__":
    main()
