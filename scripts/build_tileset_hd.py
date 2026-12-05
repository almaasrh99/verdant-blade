"""Build 2.5D HD tileset_hd.png (8x7 grid of 256x256 tiles = 2048x1792, frames 0..51)
with mathematically seamless, gradient-flattened terrain textures and clean water.
"""
from __future__ import annotations

import math
import os
from typing import Dict, List, Set, Tuple

from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8
from scripts.extract_sprites import read_bmp, write_png

OUT_PATH = os.path.join("public", "assets", "sprites", "tileset_hd.png")
TILE_PX = 256
GRID_COLS = 8
GRID_ROWS = 7

# Maps T.* frame index (0..51) -> (bmp_filename, col_0_3, row_0_3)
TILE_MAP: Dict[int, Tuple[str, int, int]] = {
    0: ("hd_tile_sheet1.bmp", 0, 0),   # GRASS_A
    1: ("hd_tile_sheet1.bmp", 0, 0),   # GRASS_B
    2: ("hd_tile_sheet1.bmp", 1, 0),   # GRASS_FLOWER
    3: ("hd_tile_sheet1.bmp", 2, 0),   # DIRT_PATH
    4: ("hd_tile_sheet1.bmp", 3, 0),   # SOIL_UNTILLED (warm flat unhoed garden earth)
    5: ("hd_tile_sheet1.bmp", 0, 1),   # SOIL_TILLED (rich furrowed hoed soil)
    6: ("hd_tile_sheet1.bmp", 1, 1),   # SOIL_WATERED (deep glossy wet soil)
    7: ("hd_tile_sheet3.bmp", 1, 3),   # WATER (clean pure water, zero corner grass!)
    8: ("hd_tile_sheet1.bmp", 3, 1),   # WOOD_FLOOR
    9: ("hd_tile_sheet1.bmp", 0, 2),   # STONE_WALL
    10: ("hd_tile_sheet2.bmp", 0, 1),  # DUNGEON_FLOOR
    11: ("hd_tile_sheet2.bmp", 1, 1),  # DUNGEON_MOSS
    12: ("hd_tile_sheet2.bmp", 2, 1),  # DUNGEON_WALL
    13: ("hd_tile_sheet2.bmp", 3, 1),  # BOSS_FLOOR
    14: ("hd_tile_sheet1.bmp", 3, 2),  # FENCE
    15: ("hd_tile_sheet2.bmp", 0, 3),  # PORTAL
    16: ("hd_tile_sheet3.bmp", 3, 0),  # CARPET
    17: ("hd_tile_sheet1.bmp", 1, 2),  # PLAZA_TILE
    18: ("hd_tile_sheet1.bmp", 2, 2),  # HEDGE
    19: ("hd_tile_sheet2.bmp", 2, 1),  # BARRIER
    20: ("hd_tile_sheet3.bmp", 1, 3),  # WATER_F1 (clean pure water)
    21: ("hd_tile_sheet3.bmp", 1, 3),  # WATER_F2 (offset shimmer water)
    22: ("hd_tile_sheet1.bmp", 0, 3),  # BRIDGE
    23: ("hd_tile_sheet1.bmp", 3, 0),  # FARM_EDGE
    24: ("hd_tile_sheet1.bmp", 1, 3),  # FOREST_GRASS
    25: ("hd_tile_sheet1.bmp", 2, 3),  # FOREST_LEAVES
    26: ("hd_tile_sheet3.bmp", 2, 3),  # FOREST_PATH
    27: ("hd_tile_sheet1.bmp", 3, 3),  # MOUNTAIN_GRASS
    28: ("hd_tile_sheet2.bmp", 0, 0),  # MOUNTAIN_ROCK
    29: ("hd_tile_sheet2.bmp", 1, 0),  # SNOW_GROUND
    30: ("hd_tile_sheet2.bmp", 2, 0),  # MOUNTAIN_CLIFF
    31: ("hd_tile_sheet2.bmp", 3, 0),  # HOT_SPRING
    32: ("hd_tile_sheet3.bmp", 0, 0),  # WOOD_PLANK_WARM
    33: ("hd_tile_sheet3.bmp", 1, 0),  # INN_PARQUET
    34: ("hd_tile_sheet3.bmp", 2, 1),  # WALL_TOP_TRIM
    35: ("hd_tile_sheet3.bmp", 3, 1),  # WALL_WAINSCOT
    36: ("hd_tile_sheet3.bmp", 0, 2),  # WALL_WINDOW_SUN
    37: ("hd_tile_sheet3.bmp", 1, 1),  # WALL_HEARTH_STONE
    38: ("hd_tile_sheet3.bmp", 1, 2),  # HEARTH_SLAB
    39: ("hd_tile_sheet3.bmp", 0, 1),  # RUG_EMERALD_GOLD
    40: ("hd_tile_sheet2.bmp", 3, 3),  # DOORMAT_COZY
    41: ("hd_tile_sheet3.bmp", 2, 2),  # WALL_PARTITION
    42: ("hd_tile_sheet3.bmp", 2, 0),  # KITCHEN_TILE
    43: ("hd_tile_sheet2.bmp", 0, 2),  # FOREST_DUNG_FLOOR
    44: ("hd_tile_sheet2.bmp", 1, 2),  # FOREST_DUNG_MOSS
    45: ("hd_tile_sheet2.bmp", 2, 2),  # FOREST_DUNG_WALL
    46: ("hd_tile_sheet2.bmp", 1, 3),  # FOREST_PORTAL
    47: ("hd_tile_sheet2.bmp", 3, 2),  # PEAK_STAIRS
    48: ("hd_tile_sheet3.bmp", 0, 3),  # PIER_PLANK
    49: ("hd_tile_sheet3.bmp", 3, 3),  # STONE_CURB
    50: ("hd_tile_sheet3.bmp", 3, 2),  # WOVEN_RUG
    51: ("hd_tile_sheet2.bmp", 2, 3),  # PURPLE_PORTAL
}

# Tiles that should be flattened (gradient removed) and made toroidally seamless
SEAMLESS_TILES: Set[int] = {
    0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 17, 20, 21, 23, 24, 25, 26, 27, 28, 29, 32, 33, 43, 44, 48
}

TileRGB = List[List[Tuple[int, int, int]]]


def extract_tile_cropped(grid, qx: int, qy: int, margin: int = 8) -> TileRGB:
    """Extract a 256x256 tile trimming outer border vignette/bleed by `margin` pixels and scaling back to 256."""
    sx0 = qx * TILE_PX + margin
    sy0 = qy * TILE_PX + margin
    span = TILE_PX - 2 * margin
    out: TileRGB = [[(0, 0, 0)] * TILE_PX for _ in range(TILE_PX)]
    for y in range(TILE_PX):
        fy = sy0 + (y * (span - 1)) / (TILE_PX - 1)
        y0 = int(fy)
        y1 = min(sy0 + span - 1, y0 + 1)
        wy = fy - y0
        r0_arr = grid[y0]
        r1_arr = grid[y1]
        row = out[y]
        for x in range(TILE_PX):
            fx = sx0 + (x * (span - 1)) / (TILE_PX - 1)
            x0 = int(fx)
            x1 = min(sx0 + span - 1, x0 + 1)
            wx = fx - x0
            c00 = r0_arr[x0]
            c10 = r0_arr[x1]
            c01 = r1_arr[x0]
            c11 = r1_arr[x1]
            r = (c00[0] * (1 - wx) + c10[0] * wx) * (1 - wy) + (c01[0] * (1 - wx) + c11[0] * wx) * wy
            g = (c00[1] * (1 - wx) + c10[1] * wx) * (1 - wy) + (c01[1] * (1 - wx) + c11[1] * wx) * wy
            b = (c00[2] * (1 - wx) + c10[2] * wx) * (1 - wy) + (c01[2] * (1 - wx) + c11[2] * wx) * wy
            row[x] = (_clamp8(r), _clamp8(g), _clamp8(b))
    return out


def flatten_lighting(tile: TileRGB, strength: float = 0.88) -> TileRGB:
    """Remove low-frequency horizontal & vertical brightness gradients (e.g. light top / dark bottom)."""
    n = TILE_PX
    mr = mg = mb = 0.0
    row_r = [0.0] * n
    row_g = [0.0] * n
    row_b = [0.0] * n
    col_r = [0.0] * n
    col_g = [0.0] * n
    col_b = [0.0] * n
    for y in range(n):
        row = tile[y]
        sr = sg = sb = 0.0
        for x in range(n):
            r, g, b = row[x]
            sr += r
            sg += g
            sb += b
            col_r[x] += r
            col_g[x] += g
            col_b[x] += b
        row_r[y] = sr / n
        row_g[y] = sg / n
        row_b[y] = sb / n
        mr += row_r[y]
        mg += row_g[y]
        mb += row_b[y]
    mr /= n
    mg /= n
    mb /= n
    for x in range(n):
        col_r[x] /= n
        col_g[x] /= n
        col_b[x] /= n

    # Smooth row/col profiles with a wide kernel so fine details (planks/stones) are preserved
    def smooth_1d(arr: List[float], rad: int = 28) -> List[float]:
        res = [0.0] * n
        for i in range(n):
            s = 0.0
            cnt = 0
            for d in range(-rad, rad + 1):
                j = min(n - 1, max(0, i + d))
                s += arr[j]
                cnt += 1
            res[i] = s / cnt
        return res

    sr_r, sr_g, sr_b = smooth_1d(row_r), smooth_1d(row_g), smooth_1d(row_b)
    sc_r, sc_g, sc_b = smooth_1d(col_r), smooth_1d(col_g), smooth_1d(col_b)

    out: TileRGB = [[(0, 0, 0)] * n for _ in range(n)]
    for y in range(n):
        dr_y = (sr_r[y] - mr) * strength
        dg_y = (sr_g[y] - mg) * strength
        db_y = (sr_b[y] - mb) * strength
        src_row = tile[y]
        dst_row = out[y]
        for x in range(n):
            r, g, b = src_row[x]
            dr = dr_y + (sc_r[x] - mr) * strength
            dg = dg_y + (sc_g[x] - mg) * strength
            db = db_y + (sc_b[x] - mb) * strength
            dst_row[x] = (_clamp8(r - dr), _clamp8(g - dg), _clamp8(b - db))
    return out


def make_toroidal_seamless(tile: TileRGB) -> TileRGB:
    """Blend tile with its half-shifted copy using a smooth C1 cosine weight so all 4 edges wrap seamlessly."""
    n = TILE_PX
    half = n // 2
    out: TileRGB = [[(0, 0, 0)] * n for _ in range(n)]
    # Precompute 1D raised-cosine window: 1.0 in center (n/2), 0.0 at edges (0, n-1)
    wx_arr = [0.5 - 0.5 * math.cos(2.0 * math.pi * i / n) for i in range(n)]
    for y in range(n):
        wy = wx_arr[y]
        sy = (y + half) % n
        row_a = tile[y]
        row_b = tile[sy]
        dst = out[y]
        for x in range(n):
            wx = wx_arr[x]
            # Smooth weight: 1 near center, 0 near borders; b_weight = 1 near borders, 0 near center
            wa = wx * wy
            wb = (1.0 - wx) * (1.0 - wy)
            # Also blend side-midpoints smoothly
            denom = wa + wb
            if denom < 1e-6:
                t = 0.5
            else:
                t = wa / denom
            r0, g0, b0 = row_a[x]
            r1, g1, b1 = row_b[(x + half) % n]
            dst[x] = (
                _clamp8(r0 * t + r1 * (1.0 - t)),
                _clamp8(g0 * t + g1 * (1.0 - t)),
                _clamp8(b0 * t + b1 * (1.0 - t)),
            )
    return out


def shift_tile(tile: TileRGB, dx: int, dy: int, tint: Tuple[int, int, int] = (0, 0, 0)) -> TileRGB:
    n = TILE_PX
    tr, tg, tb = tint
    return [
        [
            (
                _clamp8(tile[(y + dy) % n][(x + dx) % n][0] + tr),
                _clamp8(tile[(y + dy) % n][(x + dx) % n][1] + tg),
                _clamp8(tile[(y + dy) % n][(x + dx) % n][2] + tb),
            )
            for x in range(n)
        ]
        for y in range(n)
    ]


def mean_rgb(tile: TileRGB) -> Tuple[float, float, float]:
    sr = sg = sb = 0.0
    tot = TILE_PX * TILE_PX
    for row in tile:
        for r, g, b in row:
            sr += r
            sg += g
            sb += b
    return sr / tot, sg / tot, sb / tot


def match_mean_tone(tile: TileRGB, target_mean: Tuple[float, float, float], factor: float = 0.75) -> TileRGB:
    cr, cg, cb = mean_rgb(tile)
    dr = (target_mean[0] - cr) * factor
    dg = (target_mean[1] - cg) * factor
    db = (target_mean[2] - cb) * factor
    return [
        [(_clamp8(r + dr), _clamp8(g + dg), _clamp8(b + db)) for r, g, b in row]
        for row in tile
    ]


def main() -> None:
    sheets = {}
    for name in ("hd_tile_sheet1.bmp", "hd_tile_sheet2.bmp", "hd_tile_sheet3.bmp"):
        sheets[name] = read_bmp(os.path.join(SCRATCH_DIR, name))

    processed: Dict[int, TileRGB] = {}
    for idx, (sname, qx, qy) in TILE_MAP.items():
        _, _, grid = sheets[sname]
        if idx in SEAMLESS_TILES:
            margin = 16 if idx in (7, 20, 21) else 10
            base = extract_tile_cropped(grid, qx, qy, margin=margin)
            flat = flatten_lighting(base, strength=0.90 if idx in (0, 1, 2, 7, 20, 21, 24, 25) else 0.72)
            processed[idx] = make_toroidal_seamless(flat)
        else:
            processed[idx] = extract_tile_cropped(grid, qx, qy, margin=2)

    # Harmonize GRASS_B and GRASS_FLOWER seamlessly to GRASS_A's tone
    grass_mean = mean_rgb(processed[0])
    processed[1] = shift_tile(processed[0], 96, 128, tint=(3, 2, -2))
    processed[2] = match_mean_tone(processed[2], grass_mean, factor=0.80)

    # Lighten SOIL_UNTILLED (4) into warm light sandy-tan earth so hoed (5) & watered (6) mounds pop clearly!
    processed[4] = shift_tile(processed[4], 0, 0, tint=(46, 38, 24))
    processed[23] = shift_tile(processed[23], 0, 0, tint=(24, 18, 10))

    # Create animated offset shimmer frame for WATER_F2
    processed[21] = shift_tile(processed[20], 96, 64, tint=(4, 7, 6))

    # Write final tileset_hd.png (8x7 grid of 256x256 = 2048x1792)
    sw = GRID_COLS * TILE_PX
    sh = GRID_ROWS * TILE_PX
    buf = bytearray(sw * sh * 4)
    for idx, tile in processed.items():
        dx0 = (idx % GRID_COLS) * TILE_PX
        dy0 = (idx // GRID_COLS) * TILE_PX
        for y in range(TILE_PX):
            src_row = tile[y]
            ro = ((dy0 + y) * sw + dx0) * 4
            for x in range(TILE_PX):
                r, g, b = src_row[x]
                i = ro + x * 4
                buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = r, g, b, 255

    write_png(OUT_PATH, sw, sh, bytes(buf))
    print(f"Wrote {OUT_PATH} ({sw}x{sh})")

    # Save 2x2 seamless repetition test for Grass, Water, Forest Grass, Dirt, Plaza, Pier
    sample_ids = [0, 7, 24, 3, 17, 48]
    dw, dh = 3 * 256, 2 * 256
    dbuf = bytearray(dw * dh * 4)
    for si, tid in enumerate(sample_ids):
        ox = (si % 3) * 256
        oy = (si // 3) * 256
        tile = processed[tid]
        for y in range(256):
            sy = (y * 2) % 256
            ro = ((oy + y) * dw + ox) * 4
            for x in range(256):
                sx = (x * 2) % 256
                r, g, b = tile[sy][sx]
                i = ro + x * 4
                dbuf[i], dbuf[i + 1], dbuf[i + 2], dbuf[i + 3] = r, g, b, 255
    diag_path = os.path.join(SCRATCH_DIR, "diag_seamless_tiles.png")
    write_png(diag_path, dw, dh, bytes(dbuf))
    print(f"Saved {diag_path}")


if __name__ == "__main__":
    main()
