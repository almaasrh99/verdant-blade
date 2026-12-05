"""Build smooth transparent HD Title Screen foreground assets:
  - public/assets/art/title_hero_art.png
  - public/assets/art/title_mira_art.png
  - public/assets/art/title_logo_hd.png
And save a full composite preview on title_bg_hd.jpg to scratch/diag_title_screen_preview.png.
"""
from __future__ import annotations

import os
from collections import deque
from typing import List, Tuple

from scripts.build_buildings_hd import crop_tight
from scripts.build_icons_hd import unpremultiply_outer_glow
from scripts.build_npc_hd_256 import clean_cell_bg_smooth, unpremultiply_white_fringe
from scripts.build_user_asset_hd import SCRATCH_DIR
from scripts.extract_npc_sheets import Frame
from scripts.extract_sprites import read_bmp, write_png
from scripts.hd_character_rig import EMP

ART_DIR = os.path.join("public", "assets", "art")


def clear_trapped_pure_white(cell: Frame, kind: str) -> None:
    """Clear trapped pure-white background pockets inside character arms/handles/legs
    and inside logo letters/vines while protecting clothing, collars, and highlights."""
    ch, cw = len(cell), len(cell[0])
    ys_op = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 128]
    if not ys_op:
        return
    min_y, max_y = min(ys_op), max(ys_op)
    bh = max(1, max_y - min_y + 1)

    if kind == "logo":
        lo, sat_max, pure_lo, pure_ratio_min, min_area = 236, 16, 245, 0.30, 12
    else:
        # Characters: super strict pure #FFFFFF only so off-white shirts/aprons/collars stay 100% solid
        lo, sat_max, pure_lo, pure_ratio_min, min_area = 245, 6, 250, 0.72, 24

    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx]:
                continue
            r, g, b, a = cell[sy][sx]
            if not (a > 0 and r >= lo and g >= lo and b >= lo and (max(r, g, b) - min(r, g, b)) <= sat_max):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                r0, g0, b0, _ = cell[y][x]
                if r0 >= pure_lo and g0 >= pure_lo and b0 >= pure_lo and (max(r0, g0, b0) - min(r0, g0, b0)) <= 4:
                    pure_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx]:
                        nr, ng, nb, na = cell[ny][nx]
                        if na > 0 and nr >= lo and ng >= lo and nb >= lo and (max(nr, ng, nb) - min(nr, ng, nb)) <= sat_max:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) < min_area:
                continue
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_y = (cy_avg - min_y) / bh
            # Protect Mira's lace collar & hero's eyes/collar region
            if kind == "mira" and rel_y < 0.32:
                continue
            if kind == "hero" and rel_y < 0.22:
                continue
            if pure_cnt / len(comp) >= pure_ratio_min:
                for x, y in comp:
                    cell[y][x] = EMP


def process_one(bmp_name: str, out_name: str, kind: str) -> Frame:
    w, h, grid = read_bmp(os.path.join(SCRATCH_DIR, bmp_name))
    cell = clean_cell_bg_smooth(grid, 0, 0, w, h)
    clear_trapped_pure_white(cell, kind)
    unpremultiply_outer_glow(cell)
    unpremultiply_white_fringe(cell, passes=3)
    cropped = crop_tight(cell, pad=6)
    ch, cw = len(cropped), len(cropped[0])

    out_path = os.path.join(ART_DIR, out_name)
    buf = bytearray(cw * ch * 4)
    for y in range(ch):
        row = cropped[y]
        ro = y * cw * 4
        for x in range(cw):
            r, g, b, a = row[x]
            i = ro + x * 4
            buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = r, g, b, a
    write_png(out_path, cw, ch, bytes(buf))
    print(f"Wrote {out_path} ({cw}x{ch})")
    return cropped


def blit_scaled(dst: bytearray, dw: int, dh: int, src: Frame, cx: int, cy: int, scale: float) -> None:
    sh, sw = len(src), len(src[0])
    tw = max(1, int(round(sw * scale)))
    th = max(1, int(round(sh * scale)))
    x0 = cx - tw // 2
    y0 = cy - th // 2
    for dy in range(th):
        ty = y0 + dy
        if not (0 <= ty < dh):
            continue
        sy = min(sh - 1, int(dy / scale))
        srow = src[sy]
        for dx in range(tw):
            tx = x0 + dx
            if not (0 <= tx < dw):
                continue
            sx = min(sw - 1, int(dx / scale))
            r, g, b, a = srow[sx]
            if a == 0:
                continue
            af = a / 255.0
            i = (ty * dw + tx) * 4
            dst[i] = int(r * af + dst[i] * (1.0 - af))
            dst[i + 1] = int(g * af + dst[i + 1] * (1.0 - af))
            dst[i + 2] = int(b * af + dst[i + 2] * (1.0 - af))


def main() -> None:
    hero = process_one("hd_title_hero.bmp", "title_hero_art.png", "hero")
    mira = process_one("hd_title_mira.bmp", "title_mira_art.png", "mira")
    logo = process_one("hd_title_logo.bmp", "title_logo_hd.png", "logo")

    # Composite full 1024x571 preview on title_bg_hd
    bw, bh, bgrid = read_bmp(os.path.join(SCRATCH_DIR, "hd_title_bg.bmp"))
    buf = bytearray(bw * bh * 4)
    for y in range(bh):
        row = bgrid[y]
        ro = y * bw * 4
        for x in range(bw):
            r, g, b, _ = row[x]
            i = ro + x * 4
            buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = r, g, b, 255

    # Rune Factory 4 Special framing: tall Hero on left, tall Mira on right, Logo centered above
    hero_sc = (bh * 0.90) / len(hero)
    mira_sc = (bh * 0.88) / len(mira)
    logo_sc = (bw * 0.44) / len(logo[0])
    blit_scaled(buf, bw, bh, hero, int(bw * 0.17), int(bh * 0.57), hero_sc)
    blit_scaled(buf, bw, bh, mira, int(bw * 0.84), int(bh * 0.56), mira_sc)
    blit_scaled(buf, bw, bh, logo, int(bw * 0.50), int(bh * 0.25), logo_sc)

    prev_path = os.path.join(SCRATCH_DIR, "diag_title_screen_preview.png")
    write_png(prev_path, bw, bh, bytes(buf))
    print(f"Saved {prev_path}")


if __name__ == "__main__":
    main()
