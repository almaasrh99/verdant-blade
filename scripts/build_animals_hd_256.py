"""Build smooth anti-aliased 256x256 HD village & ranch animal spritesheet (and ready for wild prey).

Outputs:
  - public/assets/sprites/animals_hd.png (1024x1536, 4 cols x 6 rows of 256x256)
    Rows:
      0: cat            (Idle A, Idle B blink, Walk A, Walk B)
      1: chicken_white  (Idle A, Peck, Walk A, Walk B)
      2: chicken_brown  (Idle A, Peck, Walk A, Walk B)
      3: bird           (Perch, Hop/Chirp, Fly Up, Fly Down)
      4: cow            (Idle A, Graze, Walk A, Walk B)
      5: sheep          (Idle A, Graze, Walk A, Walk B)
"""
from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from scripts.build_npc_hd_256 import (
    HD_SIZE,
    clean_cell_bg_smooth,
    save_sheet_256,
    unpremultiply_white_fringe,
)
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8, clone_fr, find_row_split_x
from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, read_bmp, write_png
from scripts.hd_character_rig import EMP

OUT_ANIMALS_PNG = os.path.join("public", "assets", "sprites", "animals_hd.png")
OUT_PREY_PNG = os.path.join("public", "assets", "sprites", "prey_hd.png")
ANIMAL_FOOT_Y = 236


@dataclass(frozen=True)
class AnimalSpec:
    kind: str
    bmp_path: str
    # Target visual bounding size inside 256x256 (based on Standing Idle 0,0)
    target_w: int
    target_h: int
    # In-world pixel size for scale lineup preview (Player is 32px)
    world_size_px: float
    # Protect pure white/cream coat pixels (cow, sheep, white chicken, bird)
    protect_white_coat: bool = False
    # True if col 3 should synthesize an alternate planted-step bob from (0,0) (when 1,1 is a right-facing mirror)
    walk_b_from_idle: bool = False
    # True if col 3 should synthesize an alternate quad-stride from (1,0) (sitting cat cannot alternate with sitting)
    walk_b_cat_stride: bool = False
    # True for flying frames on cols 2 & 3 (centered vertically in mid-air instead of grounded)
    flying_cols_23: bool = False


VILLAGE_ANIMAL_SPECS: List[AnimalSpec] = [
    AnimalSpec(
        kind="cat",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_animal_cat.bmp"),
        target_w=192,
        target_h=186,
        world_size_px=22.0,
        protect_white_coat=False,
        walk_b_cat_stride=False,
    ),
    AnimalSpec(
        kind="chicken_white",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_animal_chicken_white.bmp"),
        target_w=192,
        target_h=198,
        world_size_px=19.0,
        protect_white_coat=True,
    ),
    AnimalSpec(
        kind="chicken_brown",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_animal_chicken_brown.bmp"),
        target_w=192,
        target_h=198,
        world_size_px=19.0,
        protect_white_coat=False,
        walk_b_from_idle=True,
    ),
    AnimalSpec(
        kind="bird",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_animal_bird.bmp"),
        target_w=196,
        target_h=178,
        world_size_px=16.0,
        protect_white_coat=True,
        flying_cols_23=True,
    ),
    AnimalSpec(
        kind="cow",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_animal_cow.bmp"),
        target_w=224,
        target_h=198,
        world_size_px=34.0,
        protect_white_coat=True,
        walk_b_from_idle=True,
    ),
    AnimalSpec(
        kind="sheep",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_animal_sheep.bmp"),
        target_w=220,
        target_h=194,
        world_size_px=29.0,
        protect_white_coat=True,
        walk_b_from_idle=True,
    ),
]

WILD_PREY_SPECS: List[AnimalSpec] = [
    AnimalSpec(
        kind="wild_rabbit",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_prey_wild_rabbit.bmp"),
        target_w=204,
        target_h=204,
        world_size_px=18.0,
        protect_white_coat=False,  # Fluffy tail sits at rel_y=0.53; legs at rel_y>=0.72 are brown
    ),
    AnimalSpec(
        kind="forest_deer",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_prey_forest_deer.bmp"),
        target_w=216,
        target_h=224,
        world_size_px=40.0,
        protect_white_coat=False,
    ),
    AnimalSpec(
        kind="wild_boar",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_prey_wild_boar.bmp"),
        target_w=224,
        target_h=196,
        world_size_px=31.0,
        protect_white_coat=False,
    ),
    AnimalSpec(
        kind="mountain_ibex",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_prey_mountain_ibex.bmp"),
        target_w=216,
        target_h=220,
        world_size_px=36.0,
        protect_white_coat=True,
    ),
]


def _is_pure_white(px: RGBA, thr: int = 244, max_sat: int = 9) -> bool:
    r, g, b, a = px
    return a > 0 and r >= thr and g >= thr and b >= thr and (max(r, g, b) - min(r, g, b)) <= max_sat


def clean_animal_pockets(cell: Frame, kind: str, protect_white_coat: bool) -> None:
    """Clear ALL trapped pure-white #FFFFFF background pockets (between legs, paws, deer antlers/ears,
    and ibex curved horns) while 100% protecting white/cream fur, wool, feathers, and rabbit cottontail."""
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
            if vis[sy][sx] or not _is_pure_white(cell[sy][sx], thr=238, max_sat=12):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_white_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                r0, g0, b0, _ = cell[y][x]
                if r0 >= 246 and g0 >= 246 and b0 >= 246 and (max(r0, g0, b0) - min(r0, g0, b0)) <= 7:
                    pure_white_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cw and 0 <= ny < ch):
                        continue
                    nr, ng, nb, na = cell[ny][nx]
                    if not vis[ny][nx] and _is_pure_white((nr, ng, nb, na), thr=238, max_sat=12):
                        vis[ny][nx] = True
                        q.append((nx, ny))

            if len(comp) < 18:
                continue
            cx_avg = sum(p[0] for p in comp) / len(comp)
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_x = (cx_avg - min_x) / bw
            rel_y = (cy_avg - min_y) / bh
            pure_ratio = pure_white_cnt / len(comp)

            # 1. Trapped pure-white leg/paw gap strictly inside central leg span (never cow cream fur which has r-b~20,
            #    never sheep/chicken/bird/ibex body coat at rel_y<=0.60, never rabbit cottontail at rel_x<0.28!)
            in_leg_gap = (
                rel_y >= 0.72
                and 0.28 <= rel_x <= 0.82
                and (pure_ratio >= 0.35 or (not protect_white_coat and rel_y >= 0.76))
            )
            # 2. Deer antler/ear enclosed gaps (rel_y 0.22..0.36, rel_x >= 0.62)
            in_deer_antler = kind == "forest_deer" and 0.22 <= rel_y <= 0.36 and rel_x >= 0.62 and pure_ratio >= 0.30
            # 3. Mountain ibex curved-horn enclosed gaps (rel_y 0.08..0.20, rel_x >= 0.66, >=45px)
            in_ibex_horn = kind == "mountain_ibex" and 0.08 <= rel_y <= 0.20 and rel_x >= 0.66 and len(comp) >= 45 and pure_ratio >= 0.35

            if in_leg_gap or in_deer_antler or in_ibex_horn:
                for x, y in comp:
                    cell[y][x] = EMP


def load_2x2_smooth(bmp_path: str, kind: str, protect_white_coat: bool) -> List[List[Frame]]:
    """Load a 2x2 white-background 1024x1024 BMP into 4 smooth-alpha cells."""
    w, h, grid = read_bmp(bmp_path)
    mid_y = find_split_y(grid, w, h, h // 2)
    ys = [0, mid_y, h]
    cells: List[List[Frame]] = []
    for r in range(2):
        y0, y1 = ys[r], ys[r + 1]
        mid_x = find_row_split_x(grid, y0, y1, w // 2)
        xs = [0, mid_x, w]
        row_cells: List[Frame] = []
        for c in range(2):
            cell = clean_cell_bg_smooth(grid, xs[c], y0, xs[c + 1] - xs[c], y1 - y0)
            clean_animal_pockets(cell, kind=kind, protect_white_coat=protect_white_coat)
            unpremultiply_white_fringe(cell, passes=3)
            row_cells.append(cell)
        cells.append(row_cells)
    return cells


def fit_animal_cell_256(
    cell: Frame,
    scale: float,
    flip_h: bool = False,
    foot_y: int = ANIMAL_FOOT_Y,
    center_vertical: bool = False,
) -> Frame:
    """Smooth bilinear rescale onto 256x256 keeping constant animal scale across poses, centered X, grounded feet."""
    ch, cw = len(cell), len(cell[0])
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 48]
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 48]
    out: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    if not pts_x:
        return out

    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)
    pad_x0 = max(0, min_x - 2)
    pad_x1 = min(cw - 1, max_x + 2)
    pad_y0 = max(0, min_y - 2)
    pad_y1 = min(ch - 1, max_y + 2)
    bw = pad_x1 - pad_x0 + 1
    bh = pad_y1 - pad_y0 + 1

    eff = min(scale, (HD_SIZE - 8) / bw, (HD_SIZE - 8) / bh)
    dw = max(1, round(bw * eff))
    dh = max(1, round(bh * eff))

    ox = round((HD_SIZE - dw) * 0.5)
    ox = max(2, min(HD_SIZE - dw - 2, ox))
    if center_vertical:
        oy = round((HD_SIZE - dh) * 0.48)
    else:
        foot_rel = (max_y - pad_y0) * eff
        oy = round(foot_y - foot_rel)
    oy = max(2, min(HD_SIZE - dh - 2, oy))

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


def harmonize_animal_ink_256(fr: Frame) -> Frame:
    """Keep true dark outlines crisp (#100d16) matching Player & 11 HD NPCs while protecting cow spots, sheep face, and dark feathers."""
    out = clone_fr(fr)
    for y in range(HD_SIZE):
        row = out[y]
        for x in range(HD_SIZE):
            r, g, b, a = row[x]
            if a == 0:
                continue
            mx, mn = max(r, g, b), min(r, g, b)
            if mx <= 28 and (mx - mn) <= 18:
                row[x] = (_clamp8(r * 0.72), _clamp8(g * 0.74), _clamp8(b * 0.78), a)
    return out


def shift_body_bob_256(fr: Frame, bob_y: int, leg_shift_x: int = 0, split_y: int = 185) -> Frame:
    """Create a lively alternate walk-cycle step with gentle upper-body bounce and optional subtle leg phase shift."""
    out: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    # Lower legs (grounded, optionally nudged slightly to alternate stride)
    for y in range(split_y, HD_SIZE):
        for x in range(HD_SIZE):
            nx = x + leg_shift_x
            if 0 <= nx < HD_SIZE and fr[y][x][3] > 0:
                out[y][nx] = fr[y][x]
    # Bridge tiny vertical gap if lifting upper body
    if bob_y < 0:
        for y in range(split_y + bob_y, split_y + 2):
            if 0 <= y < HD_SIZE:
                for x in range(HD_SIZE):
                    if fr[split_y][x][3] > 0 and out[y][x][3] == 0:
                        out[y][x] = fr[split_y][x]
    # Upper body / head / tail gently bobbed
    for y in range(split_y + 1):
        ny = y + bob_y
        if 0 <= ny < HD_SIZE:
            for x in range(HD_SIZE):
                if fr[y][x][3] > 0:
                    out[ny][x] = fr[y][x]
    return out


def strip_detached_faint_dust(fr: Frame) -> Frame:
    """Remove tiny semi-transparent stray blur artifacts (e.g. faint tail smudge) while preserving grazing grass & full animal."""
    out = clone_fr(fr)
    vis = [[False] * HD_SIZE for _ in range(HD_SIZE)]
    for sy in range(HD_SIZE):
        for sx in range(HD_SIZE):
            if vis[sy][sx] or out[sy][sx][3] < 8:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            max_a = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                if out[y][x][3] > max_a:
                    max_a = out[y][x][3]
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < HD_SIZE and 0 <= ny < HD_SIZE and not vis[ny][nx] and out[ny][nx][3] >= 8:
                        vis[ny][nx] = True
                        q.append((nx, ny))
            # Only delete tiny faint dust specks (not opaque grass tufts!)
            if len(comp) < 40 and max_a < 180:
                for x, y in comp:
                    out[y][x] = EMP
    return out


def build_village_animals_256() -> List[List[Frame]]:
    sheet_6x4: List[List[Frame]] = []
    for spec in VILLAGE_ANIMAL_SPECS:
        cells = load_2x2_smooth(spec.bmp_path, kind=spec.kind, protect_white_coat=spec.protect_white_coat)
        ref = cells[0][0]
        ref_xs = [x for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_w = max(1, max(ref_xs) - min(ref_xs) + 1)
        ref_h = max(1, max(ref_ys) - min(ref_ys) + 1)
        scale = min(spec.target_w / ref_w, spec.target_h / ref_h)

        def mk(r: int, c: int, flip: bool = False, center_v: bool = False) -> Frame:
            fr = fit_animal_cell_256(cells[r][c], scale, flip_h=flip, center_vertical=center_v)
            fr = strip_detached_faint_dust(fr)
            return harmonize_animal_ink_256(fr)

        f0 = mk(0, 0)
        f1 = mk(0, 1)
        f2 = mk(1, 0, center_v=spec.flying_cols_23)
        if spec.walk_b_from_idle:
            # Planted-step bounce from standing idle so walk alternates cleanly between lifted stride & planted step!
            f3 = shift_body_bob_256(f0, bob_y=-5, leg_shift_x=0, split_y=198)
        elif spec.walk_b_cat_stride:
            # Clean vertical stride bounce for cat without shearing ankle linework
            f3 = shift_body_bob_256(f2, bob_y=-6, leg_shift_x=0, split_y=196)
        else:
            f3 = mk(1, 1, center_v=spec.flying_cols_23)

        sheet_6x4.append([f0, f1, f2, f3])
        print(f"Built HD animal row '{spec.kind:13s}': scale={scale:.4f} (src={ref_w}x{ref_h})")

    save_sheet_256(sheet_6x4, OUT_ANIMALS_PNG)
    print(f"Wrote smooth HD {OUT_ANIMALS_PNG} (1024x1536, 4 cols x 6 rows of 256x256)")
    return sheet_6x4


def render_diagnostics(sheet_6x4: List[List[Frame]]) -> None:
    # 1. All 24 frames (6 rows x 4 cols at 128x128) on warm farm grass-brown
    bg = (122, 152, 86)
    sz = 128
    cw, ch = 4 * sz, 6 * sz
    buf = bytearray(cw * ch * 4)
    for rr in range(6):
        for cc in range(4):
            fr = sheet_6x4[rr][cc]
            for y in range(sz):
                ro = (rr * sz + y) * cw * 4 + cc * sz * 4
                for x in range(sz):
                    r_, g_, b_, a_ = fr[y * 2][x * 2]
                    af = a_ / 255.0
                    i = ro + x * 4
                    buf[i] = int(r_ * af + bg[0] * (1.0 - af))
                    buf[i + 1] = int(g_ * af + bg[1] * (1.0 - af))
                    buf[i + 2] = int(b_ * af + bg[2] * (1.0 - af))
                    buf[i + 3] = 255
    write_png(os.path.join(SCRATCH_DIR, "diag_animals_hd_24frames.png"), cw, ch, bytes(buf))

    # 2. True in-world relative scale lineup next to Player & Hana (rendered at 6x camera zoom, 1 world px = 6 canvas px)
    _, _, pg = read_rgba_png(os.path.join("public", "assets", "sprites", "player_hd.png"))
    _, _, hg = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_hana_hd.png"))
    p_idle = [pg[y][0:256] for y in range(256)]
    h_idle = [hg[y][0:256] for y in range(256)]

    lineup: List[Tuple[Frame, float]] = [
        (p_idle, 32.0),
        (h_idle, 32.0),
        (sheet_6x4[4][0], VILLAGE_ANIMAL_SPECS[4].world_size_px),  # Cow
        (sheet_6x4[5][0], VILLAGE_ANIMAL_SPECS[5].world_size_px),  # Sheep
        (sheet_6x4[0][0], VILLAGE_ANIMAL_SPECS[0].world_size_px),  # Cat
        (sheet_6x4[1][0], VILLAGE_ANIMAL_SPECS[1].world_size_px),  # Chicken White
        (sheet_6x4[2][0], VILLAGE_ANIMAL_SPECS[2].world_size_px),  # Chicken Brown
        (sheet_6x4[3][0], VILLAGE_ANIMAL_SPECS[3].world_size_px),  # Bird
    ]
    zoom = 6.0
    lw = 1280
    lh = 240
    ground_y = 212
    lbuf = bytearray(lw * lh * 4)
    for y in range(lh):
        for x in range(lw):
            i = (y * lw + x) * 4
            lbuf[i], lbuf[i + 1], lbuf[i + 2], lbuf[i + 3] = bg[0], bg[1], bg[2], 255

    cx = 85
    for fr, world_px in lineup:
        disp = int(round(world_px * zoom))
        # Find lowest opaque foot row in 256 frame
        fys = [y for y in range(256) for x in range(256) if fr[y][x][3] >= 128]
        foot_256 = max(fys) if fys else 240
        foot_disp = int(round((foot_256 / 256.0) * disp))
        oy = ground_y - foot_disp
        ox = cx - disp // 2
        for dy in range(disp):
            ty = oy + dy
            if not (0 <= ty < lh):
                continue
            sy = min(255, int(dy * 256 / disp))
            for dx in range(disp):
                tx = ox + dx
                if not (0 <= tx < lw):
                    continue
                sx = min(255, int(dx * 256 / disp))
                r_, g_, b_, a_ = fr[sy][sx]
                if a_ == 0:
                    continue
                af = a_ / 255.0
                i = (ty * lw + tx) * 4
                lbuf[i] = int(r_ * af + lbuf[i] * (1.0 - af))
                lbuf[i + 1] = int(g_ * af + lbuf[i + 1] * (1.0 - af))
                lbuf[i + 2] = int(b_ * af + lbuf[i + 2] * (1.0 - af))
        cx += max(115, int(disp * 0.88))

    write_png(os.path.join(SCRATCH_DIR, "diag_animals_scale_vs_player.png"), lw, lh, bytes(lbuf))
    print("Saved animal diagnostics.")


def make_hit_flash_256(fr: Frame) -> Frame:
    """Create a crisp stylized white hit-flash frame (keeping subtle dark outline readability)."""
    out = clone_fr(fr)
    for y in range(HD_SIZE):
        row = out[y]
        for x in range(HD_SIZE):
            r, g, b, a = row[x]
            if a == 0:
                continue
            mx = max(r, g, b)
            # Keep dark outlines softly tinted warm charcoal so silhouette stays razor-crisp on flash
            mix = 0.42 if mx <= 48 else 0.78
            row[x] = (
                _clamp8(r + (255.0 - r) * mix),
                _clamp8(g + (250.0 - g) * mix),
                _clamp8(b + (242.0 - b) * mix),
                a,
            )
    return out


def build_wild_prey_256() -> List[List[Frame]]:
    sheet_4x4: List[List[Frame]] = []
    for spec in WILD_PREY_SPECS:
        cells = load_2x2_smooth(spec.bmp_path, kind=spec.kind, protect_white_coat=spec.protect_white_coat)
        ref = cells[0][0]
        ref_xs = [x for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_w = max(1, max(ref_xs) - min(ref_xs) + 1)
        ref_h = max(1, max(ref_ys) - min(ref_ys) + 1)
        scale = min(spec.target_w / ref_w, spec.target_h / ref_h)

        def mk(r: int, c: int, foot_y: int = ANIMAL_FOOT_Y) -> Frame:
            fr = fit_animal_cell_256(cells[r][c], scale, flip_h=False, foot_y=foot_y)
            fr = strip_detached_faint_dust(fr)
            return harmonize_animal_ink_256(fr)

        f_idle = mk(0, 0)
        # Leaping/running stride A (raise rabbit hop gently by 10px for bouncy mid-air hop!)
        hop_y = ANIMAL_FOOT_Y - 12 if spec.kind == "wild_rabbit" else ANIMAL_FOOT_Y
        f_run_a = mk(0, 1, foot_y=hop_y)
        f_run_b = mk(1, 0)
        f_alert = mk(1, 1)
        f_hurt = make_hit_flash_256(f_alert)

        sheet_4x4.append([f_idle, f_run_a, f_run_b, f_hurt])
        print(f"Built HD prey row '{spec.kind:14s}': scale={scale:.4f} (src={ref_w}x{ref_h})")

    save_sheet_256(sheet_4x4, OUT_PREY_PNG)
    print(f"Wrote smooth HD {OUT_PREY_PNG} (1024x1024, 4 cols x 4 rows of 256x256)")
    return sheet_4x4


def render_prey_diagnostics(sheet_4x4: List[List[Frame]]) -> None:
    bg = (96, 128, 76)
    sz = 128
    cw, ch = 4 * sz, 4 * sz
    buf = bytearray(cw * ch * 4)
    for rr in range(4):
        for cc in range(4):
            fr = sheet_4x4[rr][cc]
            for y in range(sz):
                ro = (rr * sz + y) * cw * 4 + cc * sz * 4
                for x in range(sz):
                    r_, g_, b_, a_ = fr[y * 2][x * 2]
                    af = a_ / 255.0
                    i = ro + x * 4
                    buf[i] = int(r_ * af + bg[0] * (1.0 - af))
                    buf[i + 1] = int(g_ * af + bg[1] * (1.0 - af))
                    buf[i + 2] = int(b_ * af + bg[2] * (1.0 - af))
                    buf[i + 3] = 255
    write_png(os.path.join(SCRATCH_DIR, "diag_prey_hd_16frames.png"), cw, ch, bytes(buf))

    _, _, pg = read_rgba_png(os.path.join("public", "assets", "sprites", "player_hd.png"))
    _, _, kg = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_kael_hd.png"))
    p_idle = [pg[y][0:256] for y in range(256)]
    k_idle = [kg[y][0:256] for y in range(256)]

    lineup: List[Tuple[Frame, float]] = [
        (p_idle, 32.0),
        (k_idle, 32.0),
        (sheet_4x4[1][0], WILD_PREY_SPECS[1].world_size_px),  # Forest Deer
        (sheet_4x4[3][0], WILD_PREY_SPECS[3].world_size_px),  # Mountain Ibex
        (sheet_4x4[2][0], WILD_PREY_SPECS[2].world_size_px),  # Wild Boar
        (sheet_4x4[0][0], WILD_PREY_SPECS[0].world_size_px),  # Wild Rabbit
    ]
    zoom = 6.0
    lw, lh, ground_y = 1220, 260, 232
    lbuf = bytearray(lw * lh * 4)
    for y in range(lh):
        for x in range(lw):
            i = (y * lw + x) * 4
            lbuf[i], lbuf[i + 1], lbuf[i + 2], lbuf[i + 3] = bg[0], bg[1], bg[2], 255

    cx = 90
    for fr, world_px in lineup:
        disp = int(round(world_px * zoom))
        fys = [y for y in range(256) for x in range(256) if fr[y][x][3] >= 128]
        foot_256 = max(fys) if fys else 240
        foot_disp = int(round((foot_256 / 256.0) * disp))
        oy = ground_y - foot_disp
        ox = cx - disp // 2
        for dy in range(disp):
            ty = oy + dy
            if not (0 <= ty < lh):
                continue
            sy = min(255, int(dy * 256 / disp))
            for dx in range(disp):
                tx = ox + dx
                if not (0 <= tx < lw):
                    continue
                sx = min(255, int(dx * 256 / disp))
                r_, g_, b_, a_ = fr[sy][sx]
                if a_ == 0:
                    continue
                af = a_ / 255.0
                i = (ty * lw + tx) * 4
                lbuf[i] = int(r_ * af + lbuf[i] * (1.0 - af))
                lbuf[i + 1] = int(g_ * af + lbuf[i + 1] * (1.0 - af))
                lbuf[i + 2] = int(b_ * af + lbuf[i + 2] * (1.0 - af))
        cx += max(130, int(disp * 0.92))

    write_png(os.path.join(SCRATCH_DIR, "diag_prey_scale_vs_player.png"), lw, lh, bytes(lbuf))
    print("Saved wild prey diagnostics.")


if __name__ == "__main__":
    sh_a = build_village_animals_256()
    render_diagnostics(sh_a)
    sh_p = build_wild_prey_256()
    render_prey_diagnostics(sh_p)
