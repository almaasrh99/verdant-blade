"""Build smooth 2.5D HD spritesheets for world props, trees, and objects:
  - public/assets/sprites/town_props_hd.png  (4x3 grid of 256x256 = 1024x768, 12 frames)
  - public/assets/sprites/trees_sheet_hd.png (2x2 grid of 256x256 = 512x512, 4 frames)
  - public/assets/sprites/objects_hd.png     (4x4 grid of 256x256 = 1024x1024, 16 frames)
"""
from __future__ import annotations

import os
from collections import deque
from typing import Dict, List, Tuple

from scripts.build_icons_hd import unpremultiply_outer_glow
from scripts.build_npc_hd_256 import (
    clean_cell_bg_smooth,
    unpremultiply_white_fringe,
)
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8
from scripts.extract_npc_sheets import Frame
from scripts.extract_sprites import read_bmp, write_png
from scripts.hd_character_rig import EMP

OUT_DIR = os.path.join("public", "assets", "sprites")
CELL_SIZE = 256


def clear_open_frame_pockets(cell: Frame, kind: str) -> None:
    """Clear trapped pure-white background holes inside open-frame props
    (notice board legs, well posts, sword rack bars, bench legs, herb stand legs)
    without touching snow, parchment, water foam, or glowing magic."""
    if kind not in ("fountain", "fountain_2", "bench", "notice_board", "well", "anvil_rack", "herb_stand", "lantern"):
        return
    ch, cw = len(cell), len(cell[0])
    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx]:
                continue
            r, g, b, a = cell[sy][sx]
            if not (a > 0 and r >= 242 and g >= 242 and b >= 242 and (max(r, g, b) - min(r, g, b)) <= 8):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                r0, g0, b0, _ = cell[y][x]
                if r0 >= 248 and g0 >= 248 and b0 >= 248 and (max(r0, g0, b0) - min(r0, g0, b0)) <= 5:
                    pure_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx]:
                        nr, ng, nb, na = cell[ny][nx]
                        if na > 0 and nr >= 242 and ng >= 242 and nb >= 242 and (max(nr, ng, nb) - min(nr, ng, nb)) <= 8:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) < 20:
                continue
            threshold = 0.72 if kind in ("fountain", "fountain_2") else 0.55
            if pure_cnt / len(comp) >= threshold:
                for x, y in comp:
                    cell[y][x] = EMP


def fit_tree_to_256(cell: Frame, anchor_y_ratio: float = 0.86) -> Frame:
    """Fit a tree/bush frame into 256x256 with its trunk/base anchored near anchor_y_ratio
    to match Phaser's setOrigin(0.5, 0.85)."""
    ch, cw = len(cell), len(cell[0])
    xs = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 12]
    ys = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 12]
    out: Frame = [[EMP] * CELL_SIZE for _ in range(CELL_SIZE)]
    if not xs:
        return out
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    bw, bh = max(1, x1 - x0 + 1), max(1, y1 - y0 + 1)

    target_base_y = int(CELL_SIZE * anchor_y_ratio)
    max_w = CELL_SIZE - 16
    max_h = target_base_y - 8
    sc = min(max_w / bw, max_h / bh)
    dw = max(1, int(round(bw * sc)))
    dh = max(1, int(round(bh * sc)))
    ox = (CELL_SIZE - dw) // 2
    oy = target_base_y - dh

    for dy in range(dh):
        sy = min(ch - 1, y0 + int(dy / sc))
        ty = oy + dy
        if not (0 <= ty < CELL_SIZE):
            continue
        for dx in range(dw):
            sx = min(cw - 1, x0 + int(dx / sc))
            tx = ox + dx
            if 0 <= tx < CELL_SIZE:
                out[ty][tx] = cell[sy][sx]
    return out


def extract_quadrant(bmp_name: str, qx: int, qy: int, kind: str, is_tree: bool = False) -> Frame:
    bmp_path = os.path.join(SCRATCH_DIR, bmp_name)
    w, h, grid = read_bmp(bmp_path)
    cw, ch = w // 2, h // 2
    x0, y0 = qx * cw, qy * ch
    cell = clean_cell_bg_smooth(grid, x0, y0, cw, ch)
    clear_open_frame_pockets(cell, kind)
    unpremultiply_outer_glow(cell)
    unpremultiply_white_fringe(cell, passes=2)
    if is_tree:
        return fit_tree_to_256(cell)
    return fit_cell_centered(cell, pad=10)


def fit_cell_centered(cell: Frame, pad: int = 10) -> Frame:
    ch, cw = len(cell), len(cell[0])
    xs = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 12]
    ys = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 12]
    out: Frame = [[EMP] * CELL_SIZE for _ in range(CELL_SIZE)]
    if not xs:
        return out
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    bw, bh = max(1, x1 - x0 + 1), max(1, y1 - y0 + 1)
    max_dim = CELL_SIZE - 2 * pad
    sc = min(max_dim / bw, max_dim / bh)
    dw = max(1, int(round(bw * sc)))
    dh = max(1, int(round(bh * sc)))
    ox = (CELL_SIZE - dw) // 2
    oy = (CELL_SIZE - dh) // 2
    for dy in range(dh):
        sy = min(ch - 1, y0 + int(dy / sc))
        ty = oy + dy
        for dx in range(dw):
            sx = min(cw - 1, x0 + int(dx / sc))
            tx = ox + dx
            if 0 <= tx < CELL_SIZE and 0 <= ty < CELL_SIZE:
                out[ty][tx] = cell[sy][sx]
    return out


def write_sheet(frames_by_idx: Dict[int, Frame], cols: int, rows: int, out_path: str) -> None:
    sw, sh = cols * CELL_SIZE, rows * CELL_SIZE
    buf = bytearray(sw * sh * 4)
    for idx, fr in frames_by_idx.items():
        cx = (idx % cols) * CELL_SIZE
        cy = (idx // cols) * CELL_SIZE
        for y in range(CELL_SIZE):
            row = fr[y]
            ro = ((cy + y) * sw + cx) * 4
            for x in range(CELL_SIZE):
                r, g, b, a = row[x]
                i = ro + x * 4
                buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = r, g, b, a
    write_png(out_path, sw, sh, bytes(buf))
    print(f"Wrote {out_path} ({sw}x{sh})")


def render_diag(frames: List[Tuple[str, Frame]], cols: int, out_name: str) -> None:
    rows = (len(frames) + cols - 1) // cols
    cell = 180
    gw, gh = cols * cell, rows * cell
    bg = (96, 134, 68)
    buf = bytearray(gw * gh * 4)
    for y in range(gh):
        for x in range(gw):
            i = (y * gw + x) * 4
            buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = bg[0], bg[1], bg[2], 255
    for idx, (_, fr) in enumerate(frames):
        ox = (idx % cols) * cell + 8
        oy = (idx // cols) * cell + 8
        d = cell - 16
        sc = d / CELL_SIZE
        for dy in range(d):
            sy = min(CELL_SIZE - 1, int(dy / sc))
            ty = oy + dy
            for dx in range(d):
                sx = min(CELL_SIZE - 1, int(dx / sc))
                tx = ox + dx
                r, g, b, a = fr[sy][sx]
                if a == 0:
                    continue
                af = a / 255.0
                i = (ty * gw + tx) * 4
                buf[i] = int(r * af + buf[i] * (1.0 - af))
                buf[i + 1] = int(g * af + buf[i + 1] * (1.0 - af))
                buf[i + 2] = int(b * af + buf[i + 2] * (1.0 - af))
    write_png(os.path.join(SCRATCH_DIR, out_name), gw, gh, bytes(buf))
    print(f"Saved {out_name}")


def main() -> None:
    # 1. town_props_hd.png (12 frames, 4x3)
    town_specs = [
        (0, "hd_props_town1.bmp", 0, 0, "fountain"),
        (1, "hd_props_town1.bmp", 1, 0, "fountain_2"),
        (2, "hd_props_town1.bmp", 0, 1, "lantern"),
        (3, "hd_props_town1.bmp", 1, 1, "bench"),
        (4, "hd_props_town3.bmp", 0, 0, "notice_board"),
        (5, "hd_props_town3.bmp", 1, 0, "well"),
        (6, "hd_props_town3.bmp", 0, 1, "anvil_rack"),
        (7, "hd_props_town3.bmp", 1, 1, "planter"),
        (8, "hd_props_town2.bmp", 0, 0, "herb_stand"),
        (9, "hd_props_town2.bmp", 1, 0, "market_crates"),
        (10, "hd_props_town2.bmp", 0, 1, "hay_bale"),
        (11, "hd_props_town2.bmp", 1, 1, "campfire"),
    ]
    town_frames: Dict[int, Frame] = {}
    for idx, bmp, qx, qy, kind in town_specs:
        town_frames[idx] = extract_quadrant(bmp, qx, qy, kind, is_tree=False)
    write_sheet(town_frames, 4, 3, os.path.join(OUT_DIR, "town_props_hd.png"))

    # 2. trees_sheet_hd.png (4 frames, 2x2)
    tree_specs = [
        (0, "hd_props_trees.bmp", 0, 0, "oak"),
        (1, "hd_props_trees.bmp", 1, 0, "blossom"),
        (2, "hd_props_trees.bmp", 0, 1, "bush"),
        (3, "hd_props_trees.bmp", 1, 1, "snow_pine"),
    ]
    tree_frames: Dict[int, Frame] = {}
    for idx, bmp, qx, qy, kind in tree_specs:
        tree_frames[idx] = extract_quadrant(bmp, qx, qy, kind, is_tree=True)
    write_sheet(tree_frames, 2, 2, os.path.join(OUT_DIR, "trees_sheet_hd.png"))

    # 3. objects_hd.png (16-slot 4x4 grid, matching legacy frame indices)
    obj_specs = [
        (1, "hd_props_obj2.bmp", 0, 0, "iron_rock"),
        (2, "hd_props_obj2.bmp", 1, 0, "crystal_rock"),
        (14, "hd_props_obj2.bmp", 0, 1, "cobalt_rock"),
        (3, "hd_props_obj2.bmp", 1, 1, "monster_gate"),
        (4, "hd_props_obj1.bmp", 0, 0, "chest_closed"),
        (5, "hd_props_obj1.bmp", 1, 0, "chest_open"),
        (6, "hd_props_obj1.bmp", 0, 1, "shipping_bin"),
        (13, "hd_props_obj1.bmp", 1, 1, "world_drop"),
    ]
    obj_frames: Dict[int, Frame] = {}
    for idx, bmp, qx, qy, kind in obj_specs:
        obj_frames[idx] = extract_quadrant(bmp, qx, qy, kind, is_tree=False)
    write_sheet(obj_frames, 4, 4, os.path.join(OUT_DIR, "objects_hd.png"))

    diag_items: List[Tuple[str, Frame]] = (
        [(k, town_frames[i]) for i, _, _, _, k in town_specs]
        + [(k, tree_frames[i]) for i, _, _, _, k in tree_specs]
        + [(k, obj_frames[i]) for i, _, _, _, k in obj_specs]
    )
    render_diag(diag_items, 6, "diag_world_props_hd_24.png")


if __name__ == "__main__":
    main()
