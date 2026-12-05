"""Build smooth anti-aliased 2.5D HD building PNGs from the 8 uploaded architectural illustrations:
  - farmhouse_ext_hd.png
  - ranch_barn_hd.png
  - inn_tavern_hd.png
  - gear_smith_hd.png
  - material_shop_hd.png
  - shop_stall_hd.png
  - ranger_cabin_hd.png
  - fisherman_dock_hd.png
"""
from __future__ import annotations

import os
from collections import deque
from typing import Dict, List, Tuple

from scripts.build_icons_hd import unpremultiply_outer_glow
from scripts.build_npc_hd_256 import clean_cell_bg_smooth, unpremultiply_white_fringe
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8
from scripts.extract_npc_sheets import Frame
from scripts.extract_sprites import read_bmp, write_png
from scripts.hd_character_rig import EMP

OUT_DIR = os.path.join("public", "assets", "sprites")

BUILDING_NAMES: List[str] = [
    "farmhouse_ext",
    "ranch_barn",
    "inn_tavern",
    "gear_smith",
    "material_shop",
    "shop_stall",
    "ranger_cabin",
    "fisherman_dock",
    "dungeon_arch",
    "mountain_camp",
    "dock_boat",
]


def clean_building_pockets(cell: Frame, bname: str) -> None:
    """Clear trapped pure-white #FFFFFF background pockets (under stall poles, awning corners,
    ladders, and barrel gaps) while 100% protecting cream plaster walls, striped awnings, and milk jugs."""
    ch, cw = len(cell), len(cell[0])
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 128]
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 128]
    if not pts_y:
        return
    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)
    bw = max(1, max_x - min_x + 1)
    bh = max(1, max_y - min_y + 1)

    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx]:
                continue
            r, g, b, a = cell[sy][sx]
            if not (a > 0 and r >= 238 and g >= 238 and b >= 238 and (max(r, g, b) - min(r, g, b)) <= 12):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                r0, g0, b0, _ = cell[y][x]
                if r0 >= 247 and g0 >= 247 and b0 >= 247 and (max(r0, g0, b0) - min(r0, g0, b0)) <= 6:
                    pure_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx]:
                        nr, ng, nb, na = cell[ny][nx]
                        if na > 0 and nr >= 238 and ng >= 238 and nb >= 238 and (max(nr, ng, nb) - min(nr, ng, nb)) <= 12:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) < 24:
                continue
            cx_avg = sum(p[0] for p in comp) / len(comp)
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_x = (cx_avg - min_x) / bw
            rel_y = (cy_avg - min_y) / bh
            pure_ratio = pure_cnt / len(comp)

            # Clear pure #FFFFFF background holes under outer poles/ladders/barrels/stalls (away from cream plaster walls!)
            is_outer_gap = (rel_x <= 0.22 or rel_x >= 0.78) and rel_y >= 0.42 and pure_ratio >= 0.45
            is_stall_gap = bname == "shop_stall" and rel_y >= 0.42 and pure_ratio >= 0.45
            is_porch_gap = bname in ("material_shop", "gear_smith", "fisherman_dock") and rel_y >= 0.75 and pure_ratio >= 0.45
            if is_outer_gap or is_stall_gap or is_porch_gap:
                for x, y in comp:
                    cell[y][x] = EMP


def crop_tight(cell: Frame, pad: int = 4) -> Frame:
    ch, cw = len(cell), len(cell[0])
    xs = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 12]
    ys = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 12]
    if not xs:
        return cell
    x0 = max(0, min(xs) - pad)
    x1 = min(cw - 1, max(xs) + pad)
    y0 = max(0, min(ys) - pad)
    y1 = min(ch - 1, max(ys) + pad)
    return [cell[y][x0 : x1 + 1] for y in range(y0, y1 + 1)]


def build_all_buildings() -> Dict[str, Frame]:
    built: Dict[str, Frame] = {}
    for bname in BUILDING_NAMES:
        bmp_path = os.path.join(SCRATCH_DIR, f"hd_bld_{bname}.bmp")
        w, h, grid = read_bmp(bmp_path)
        cell = clean_cell_bg_smooth(grid, 0, 0, w, h)
        clean_building_pockets(cell, bname)
        unpremultiply_outer_glow(cell)  # Turns chimney smoke & warm lantern glow into translucent alpha!
        unpremultiply_white_fringe(cell, passes=3)
        cropped = crop_tight(cell, pad=4)
        ch, cw = len(cropped), len(cropped[0])

        out_png = os.path.join(OUT_DIR, f"{bname}_hd.png")
        buf = bytearray(cw * ch * 4)
        for y in range(ch):
            ro = y * cw * 4
            row = cropped[y]
            for x in range(cw):
                r, g, b, a = row[x]
                i = ro + x * 4
                buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = r, g, b, a
        write_png(out_png, cw, ch, bytes(buf))
        built[bname] = cropped
        print(f"Wrote {out_png} ({cw}x{ch})")

    # Render 4x2 grid diagnostic preview on cozy meadow grass (96, 134, 68)
    bg = (96, 134, 68)
    cell_w, cell_h = 380, 240
    gw, gh = 4 * cell_w, 2 * cell_h
    gbuf = bytearray(gw * gh * 4)
    for y in range(gh):
        for x in range(gw):
            i = (y * gw + x) * 4
            gbuf[i], gbuf[i + 1], gbuf[i + 2], gbuf[i + 3] = bg[0], bg[1], bg[2], 255

    for idx, bname in enumerate(BUILDING_NAMES[:8]):
        fr = built[bname]
        fh, fw = len(fr), len(fr[0])
        sc = min((cell_w - 20) / fw, (cell_h - 20) / fh)
        dw, dh = int(fw * sc), int(fh * sc)
        gx0 = (idx % 4) * cell_w + (cell_w - dw) // 2
        gy0 = (idx // 4) * cell_h + (cell_h - dh) // 2
        for dy in range(dh):
            sy = min(fh - 1, int(dy / sc))
            ty = gy0 + dy
            for dx in range(dw):
                sx = min(fw - 1, int(dx / sc))
                tx = gx0 + dx
                rv, gv, bv, av = fr[sy][sx]
                if av == 0:
                    continue
                af = av / 255.0
                i = (ty * gw + tx) * 4
                gbuf[i] = int(rv * af + gbuf[i] * (1.0 - af))
                gbuf[i + 1] = int(gv * af + gbuf[i + 1] * (1.0 - af))
                gbuf[i + 2] = int(bv * af + gbuf[i + 2] * (1.0 - af))
    write_png(os.path.join(SCRATCH_DIR, "diag_buildings_hd_8.png"), gw, gh, bytes(gbuf))
    print("Saved diag_buildings_hd_8.png")

    # Render 3x1 diagnostic preview for Batch 4B (dungeon_arch, mountain_camp, dock_boat)
    b4b = BUILDING_NAMES[8:]
    if b4b:
        gw2, gh2 = len(b4b) * cell_w, cell_h
        gbuf2 = bytearray(gw2 * gh2 * 4)
        for y in range(gh2):
            for x in range(gw2):
                i = (y * gw2 + x) * 4
                gbuf2[i], gbuf2[i + 1], gbuf2[i + 2], gbuf2[i + 3] = bg[0], bg[1], bg[2], 255
        for idx, bname in enumerate(b4b):
            fr = built[bname]
            fh, fw = len(fr), len(fr[0])
            sc = min((cell_w - 20) / fw, (cell_h - 20) / fh)
            dw, dh = int(fw * sc), int(fh * sc)
            gx0 = idx * cell_w + (cell_w - dw) // 2
            gy0 = (cell_h - dh) // 2
            for dy in range(dh):
                sy = min(fh - 1, int(dy / sc))
                ty = gy0 + dy
                for dx in range(dw):
                    sx = min(fw - 1, int(dx / sc))
                    tx = gx0 + dx
                    rv, gv, bv, av = fr[sy][sx]
                    if av == 0:
                        continue
                    af = av / 255.0
                    i = (ty * gw2 + tx) * 4
                    gbuf2[i] = int(rv * af + gbuf2[i] * (1.0 - af))
                    gbuf2[i + 1] = int(gv * af + gbuf2[i + 1] * (1.0 - af))
                    gbuf2[i + 2] = int(bv * af + gbuf2[i + 2] * (1.0 - af))
        write_png(os.path.join(SCRATCH_DIR, "diag_buildings_hd_batch4b.png"), gw2, gh2, bytes(gbuf2))
        print("Saved diag_buildings_hd_batch4b.png")
    return built


if __name__ == "__main__":
    build_all_buildings()
