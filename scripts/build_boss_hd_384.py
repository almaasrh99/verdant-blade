"""Build smooth anti-aliased 384x384 HD Boss spritesheet (9 cols x 2 rows = 3456x768).

Columns per boss (all facing LEFT by default so flipX handles facing right):
  0: Idle (Phase 1)
  1: Walk / Run Stride A
  2: Walk / Run Stride B
  3: Telegraph / Windup
  4: Melee Slam / Claw Strike
  5: Ranged / Radial Shockwave Cast
  6: Phase 2 Enraged Roar / Transformation
  7: Hurt Recoil
  8: Hurt Flash

Rows (matching src/data/monsters.ts spriteRow 0..1):
  0: elder_bramble_warden
  1: shadowfang_alpha
"""
from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass
from typing import List, Set, Tuple

from scripts.build_icons_hd import unpremultiply_outer_glow
from scripts.build_npc_hd_256 import clean_cell_bg_smooth, unpremultiply_white_fringe
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8, clone_fr, find_row_split_x
from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, read_bmp, write_png
from scripts.hd_character_rig import EMP

BOSS_HD_SIZE = 384
BOSS_FOOT_Y = 358
OUT_BOSS_PNG = os.path.join("public", "assets", "sprites", "boss_hd.png")


@dataclass(frozen=True)
class BossSpec:
    boss_id: str
    bmp_a: str
    bmp_b: str
    target_w: int
    target_h: int
    world_size_px: float
    # Flip flags for Sheet A (0,0),(0,1),(1,0),(1,1) and Sheet B (0,0),(0,1),(1,0),(1,1)
    flip_a: Tuple[bool, bool, bool, bool]
    flip_b: Tuple[bool, bool, bool, bool]
    glow_b_cells: Set[Tuple[int, int]]


BOSS_SPECS: List[BossSpec] = [
    BossSpec(
        boss_id="elder_bramble_warden",
        bmp_a=os.path.join(SCRATCH_DIR, "hd_boss_0_bramble_a.bmp"),
        bmp_b=os.path.join(SCRATCH_DIR, "hd_boss_0_bramble_b.bmp"),
        target_w=328,
        target_h=338,
        world_size_px=68.0,
        flip_a=(True, True, True, True),
        flip_b=(False, True, True, False),
        glow_b_cells={(0, 1), (1, 0)},
    ),
    BossSpec(
        boss_id="shadowfang_alpha",
        bmp_a=os.path.join(SCRATCH_DIR, "hd_boss_1_wolf_a.bmp"),
        bmp_b=os.path.join(SCRATCH_DIR, "hd_boss_1_wolf_b.bmp"),
        target_w=340,
        target_h=316,
        world_size_px=72.0,
        flip_a=(True, True, True, True),
        flip_b=(False, False, False, False),
        glow_b_cells={(0, 0), (0, 1), (1, 0)},
    ),
]


def clean_boss_pockets(cell: Frame, boss_id: str) -> None:
    """Clear trapped #FFFFFF background pockets between boss legs, under raised arms, and inside wind/vine loops."""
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
            if not (a > 0 and r >= 236 and g >= 236 and b >= 236 and (max(r, g, b) - min(r, g, b)) <= 14):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                r0, g0, b0, _ = cell[y][x]
                if r0 >= 245 and g0 >= 245 and b0 >= 245 and (max(r0, g0, b0) - min(r0, g0, b0)) <= 8:
                    pure_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx]:
                        nr, ng, nb, na = cell[ny][nx]
                        if na > 0 and nr >= 236 and ng >= 236 and nb >= 236 and (max(nr, ng, nb) - min(nr, ng, nb)) <= 14:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) < 20:
                continue
            cx_avg = sum(p[0] for p in comp) / len(comp)
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_x = (cx_avg - min_x) / bw
            rel_y = (cy_avg - min_y) / bh
            # Clear enclosed pure-white leg/arm/vine/vortex pockets (strictly protecting wolf white fangs & bramble chest crystal!)
            if boss_id == "elder_bramble_warden":
                # Bramble Warden is dark slate/brown; its ONLY bright center is the cyan chest crystal (0.40..0.60, 0.28..0.52, b>r+12)
                in_chest_crystal = 0.40 <= rel_x <= 0.60 and 0.28 <= rel_y <= 0.52
                is_gap = (not in_chest_crystal) and (pure_cnt / len(comp)) >= 0.25
            else:
                is_gap = (
                    (rel_y >= 0.62 and 0.18 <= rel_x <= 0.88 and (pure_cnt / len(comp)) >= 0.30)
                    or (len(comp) >= 85 and (pure_cnt / len(comp)) >= 0.40)
                )
            if is_gap:
                for x, y in comp:
                    cell[y][x] = EMP


def fit_boss_384(cell: Frame, scale: float, flip_h: bool = False, foot_y: int = BOSS_FOOT_Y) -> Frame:
    """Smooth bilinear rescale onto 384x384 keeping uniform boss scale, centered X, and grounded feet."""
    ch, cw = len(cell), len(cell[0])
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 48]
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 48]
    out: Frame = [[EMP] * BOSS_HD_SIZE for _ in range(BOSS_HD_SIZE)]
    if not pts_x:
        return out

    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)
    pad_x0 = max(0, min_x - 3)
    pad_x1 = min(cw - 1, max_x + 3)
    pad_y0 = max(0, min_y - 3)
    pad_y1 = min(ch - 1, max_y + 3)
    bw = pad_x1 - pad_x0 + 1
    bh = pad_y1 - pad_y0 + 1

    eff = min(scale, (BOSS_HD_SIZE - 8) / bw, (BOSS_HD_SIZE - 8) / bh)
    dw = max(1, round(bw * eff))
    dh = max(1, round(bh * eff))

    ox = round((BOSS_HD_SIZE - dw) * 0.5)
    ox = max(2, min(BOSS_HD_SIZE - dw - 2, ox))
    foot_rel = (max_y - pad_y0) * eff
    oy = round(foot_y - foot_rel)
    oy = max(2, min(BOSS_HD_SIZE - dh - 2, oy))

    inv_eff = 1.0 / eff
    for dy in range(dh):
        ty = oy + dy
        sy = pad_y0 + (dy + 0.5) * inv_eff - 0.5
        iy0 = max(0, min(ch - 1, int(sy)))
        iy1 = min(ch - 1, iy0 + 1)
        fy = max(0.0, min(1.0, sy - iy0))
        row0, row1 = cell[iy0], cell[iy1]
        wy0, wy1 = 1.0 - fy, fy

        for dx in range(dw):
            tx = ox + dx
            src_dx = (dw - 1 - dx) if flip_h else dx
            sx = pad_x0 + (src_dx + 0.5) * inv_eff - 0.5
            ix0 = max(0, min(cw - 1, int(sx)))
            ix1 = min(cw - 1, ix0 + 1)
            fx = max(0.0, min(1.0, sx - ix0))
            wx0, wx1 = 1.0 - fx, fx

            p00, p10 = row0[ix0], row0[ix1]
            p01, p11 = row1[ix0], row1[ix1]
            w00, w10, w01, w11 = wx0 * wy0, wx1 * wy0, wx0 * wy1, wx1 * wy1
            a_sum = p00[3] * w00 + p10[3] * w10 + p01[3] * w01 + p11[3] * w11
            if a_sum < 4.0:
                continue
            r_sum = p00[0] * p00[3] * w00 + p10[0] * p10[3] * w10 + p01[0] * p01[3] * w01 + p11[0] * p11[3] * w11
            g_sum = p00[1] * p00[3] * w00 + p10[1] * p10[3] * w10 + p01[1] * p01[3] * w01 + p11[1] * p11[3] * w11
            b_sum = p00[2] * p00[3] * w00 + p10[2] * p10[3] * w10 + p01[2] * p01[3] * w01 + p11[2] * p11[3] * w11
            out[ty][tx] = (
                _clamp8(r_sum / a_sum),
                _clamp8(g_sum / a_sum),
                _clamp8(b_sum / a_sum),
                _clamp8(a_sum),
            )
    return out


def make_boss_flash_384(fr: Frame) -> Frame:
    out = clone_fr(fr)
    for y in range(BOSS_HD_SIZE):
        row = out[y]
        for x in range(BOSS_HD_SIZE):
            r, g, b, a = row[x]
            if a == 0:
                continue
            mix = 0.42 if max(r, g, b) <= 48 else 0.78
            row[x] = (
                _clamp8(r + (255.0 - r) * mix),
                _clamp8(g + (250.0 - g) * mix),
                _clamp8(b + (242.0 - b) * mix),
                a,
            )
    return out


def load_2x2_boss(bmp_path: str, boss_id: str, glow_cells: Set[Tuple[int, int]]) -> List[List[Frame]]:
    w, h, grid = read_bmp(bmp_path)
    mid_y = find_split_y(grid, w, h, h // 2)
    ys = [0, mid_y, h]
    out: List[List[Frame]] = []
    for r in range(2):
        y0, y1 = ys[r], ys[r + 1]
        mid_x = find_row_split_x(grid, y0, y1, w // 2)
        xs = [0, mid_x, w]
        row_c: List[Frame] = []
        for c in range(2):
            cell = clean_cell_bg_smooth(grid, xs[c], y0, xs[c + 1] - xs[c], y1 - y0)
            clean_boss_pockets(cell, boss_id)
            if (r, c) in glow_cells:
                unpremultiply_outer_glow(cell)
            unpremultiply_white_fringe(cell, passes=3)
            row_c.append(cell)
        out.append(row_c)
    return out


def build_bosses_384() -> List[List[Frame]]:
    sheet_2x9: List[List[Frame]] = []
    for spec in BOSS_SPECS:
        raw_a = load_2x2_boss(spec.bmp_a, spec.boss_id, set())
        raw_b = load_2x2_boss(spec.bmp_b, spec.boss_id, spec.glow_b_cells)

        ref = raw_a[0][0]
        ref_xs = [x for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_w = max(1, max(ref_xs) - min(ref_xs) + 1)
        ref_h = max(1, max(ref_ys) - min(ref_ys) + 1)
        scale = min(spec.target_w / ref_w, spec.target_h / ref_h)

        fa = spec.flip_a
        fb = spec.flip_b
        cols_9 = [
            fit_boss_384(raw_a[0][0], scale, flip_h=fa[0]),  # 0: Idle (Phase 1)
            fit_boss_384(raw_a[0][1], scale, flip_h=fa[1]),  # 1: Walk / Run Stride A
            fit_boss_384(raw_a[1][0], scale, flip_h=fa[2]),  # 2: Walk / Run Stride B
            fit_boss_384(raw_b[0][0], scale, flip_h=fb[0]),  # 3: Telegraph / Windup
            fit_boss_384(raw_b[0][1], scale, flip_h=fb[1]),  # 4: Melee Slam / Claw Strike
            fit_boss_384(raw_b[1][0], scale, flip_h=fb[2]),  # 5: Ranged / Shockwave Cast
            fit_boss_384(raw_a[1][1], scale, flip_h=fa[3]),  # 6: Phase 2 Enraged Roar
            fit_boss_384(raw_b[1][1], scale, flip_h=fb[3]),  # 7: Hurt Recoil
        ]
        cols_9.append(make_boss_flash_384(cols_9[7]))        # 8: Hurt Flash
        sheet_2x9.append(cols_9)
        print(f"Built HD boss '{spec.boss_id:20s}': scale={scale:.4f} (src={ref_w}x{ref_h})")

    # Save 3456x768 boss_hd.png
    W, H = 9 * BOSS_HD_SIZE, 2 * BOSS_HD_SIZE
    buf = bytearray(W * H * 4)
    for r in range(2):
        for c in range(9):
            fr = sheet_2x9[r][c]
            for y in range(BOSS_HD_SIZE):
                row_off = ((r * BOSS_HD_SIZE + y) * W + c * BOSS_HD_SIZE) * 4
                row_fr = fr[y]
                for x in range(BOSS_HD_SIZE):
                    px = row_fr[x]
                    i = row_off + x * 4
                    buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = px[0], px[1], px[2], px[3]
    write_png(OUT_BOSS_PNG, W, H, bytes(buf))
    print(f"Wrote smooth HD {OUT_BOSS_PNG} ({W}x{H}, 9 cols x 2 rows of {BOSS_HD_SIZE}x{BOSS_HD_SIZE})")

    # Render dark-backdrop 18-frame diagnostic preview (192x192 per cell -> 1728x384)
    bg = (22, 16, 30)
    sz = 192
    cw, ch = 9 * sz, 2 * sz
    dbuf = bytearray(cw * ch * 4)
    for r in range(2):
        for c in range(9):
            fr = sheet_2x9[r][c]
            for y in range(sz):
                ro = (r * sz + y) * cw * 4 + c * sz * 4
                for x in range(sz):
                    rv, gv, bv, av = fr[y * 2][x * 2]
                    af = av / 255.0
                    i = ro + x * 4
                    dbuf[i] = int(rv * af + bg[0] * (1.0 - af))
                    dbuf[i + 1] = int(gv * af + bg[1] * (1.0 - af))
                    dbuf[i + 2] = int(bv * af + bg[2] * (1.0 - af))
                    dbuf[i + 3] = 255
    write_png(os.path.join(SCRATCH_DIR, "diag_boss_hd_18frames.png"), cw, ch, bytes(dbuf))
    print("Saved diag_boss_hd_18frames.png")
    return sheet_2x9


if __name__ == "__main__":
    build_bosses_384()
