"""Build silky-smooth anti-aliased 256x256 HD player spritesheets from the user's 3 uploaded HD anime-chibi sheets:
  - hd_player_walk.bmp : 4x4 Idle & Walk
  - hd_player_fish.bmp : 4x4 Hoe Windup + Fishing (Cast, Wait, Pull)
  - hd_player_act.bmp  : 4x4 Katana Slash, Hoe Strike, Water Pour, Plant Sow

Outputs:
  - public/assets/sprites/player_hd.png      (3584x1024, 14 cols x 4 rows of 256x256)
  - public/assets/sprites/player_hd_walk.png (2048x1024,  8 cols x 4 rows of 256x256)
"""
from __future__ import annotations

import os
from collections import deque
from typing import Dict, List, Tuple

from scripts.build_npc_hd_256 import (
    FOOT_Y_256,
    HD_SIZE,
    clean_cell_bg_smooth,
    save_sheet_256,
    unpremultiply_white_fringe,
)
from scripts.build_user_asset_hd import (
    OUT_HD_PNG,
    OUT_WALK_PNG,
    SCRATCH_DIR,
    _clamp8,
    clean_action_pockets,
    clone_fr,
    find_row_split_x,
)
from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, read_bmp, write_png
from scripts.hd_character_rig import EMP

WALK_BMP = os.path.join(SCRATCH_DIR, "hd_player_walk.bmp")
FISH_BMP = os.path.join(SCRATCH_DIR, "hd_player_fish.bmp")
ACT_BMP = os.path.join(SCRATCH_DIR, "hd_player_act.bmp")

TARGET_BODY_H_256 = 224  # Matches Mira (220), Bram (228), Garrick (232) smoothly!
S = HD_SIZE / 96.0


def load_4x4_smooth(bmp_path: str, action_mode: str = "walk") -> List[List[Frame]]:
    """Load a 4x4 white-background 1024x1024 BMP into clean smooth-alpha cells."""
    w, h, grid = read_bmp(bmp_path)
    ys = [
        0,
        find_split_y(grid, w, h, h // 4),
        find_split_y(grid, w, h, h // 2),
        find_split_y(grid, w, h, (3 * h) // 4),
        h,
    ]
    cells: List[List[Frame]] = []
    for r in range(4):
        y0, y1 = ys[r], ys[r + 1]
        xs = [
            0,
            find_row_split_x(grid, y0, y1, w // 4),
            find_row_split_x(grid, y0, y1, w // 2),
            find_row_split_x(grid, y0, y1, (3 * w) // 4),
            w,
        ]
        row_cells: List[Frame] = []
        for c in range(4):
            cx0, cx1 = xs[c], xs[c + 1]
            # Capture lower-right water droplets on Row 1 Water Pour without pulling in Col 3's ribbon
            if action_mode == "act" and r == 1 and c == 2:
                ext_x1 = min(w, cx1 + 36)
                cell = clean_cell_bg_smooth(grid, cx0, y0, ext_x1 - cx0, y1 - y0)
                cut_x = cx1 - cx0
                cut_y = int((y1 - y0) * 0.52)
                for yy in range(cut_y):
                    for xx in range(cut_x, len(cell[0])):
                        cell[yy][xx] = EMP
            else:
                cell = clean_cell_bg_smooth(grid, cx0, y0, cx1 - cx0, y1 - y0)
            is_atk = action_mode == "act" and c == 0
            is_water = action_mode == "act" and c == 2
            clean_action_pockets(cell, is_attack=is_atk, is_water=is_water)
            unpremultiply_white_fringe(cell, passes=2)
            row_cells.append(cell)
        cells.append(row_cells)
    return cells


def _find_body_anchors(cell: Frame) -> Tuple[float, int, int, int, int]:
    """Locate character head center X and boot sole bottom Y (ignoring cyan slash FX, thin bamboo rods, droplets, seeds)."""
    ch, cw = len(cell), len(cell[0])
    # Solid opaque pixels belonging to the main character (exclude bright cyan FX and small detached drops/seeds)
    pts_x: List[int] = []
    pts_y: List[int] = []
    hair_xs: List[int] = []
    hair_ys: List[int] = []
    boot_ys: List[int] = []

    for y in range(ch):
        row = cell[y]
        for x in range(cw):
            r, g, b, a = row[x]
            if a < 140:
                continue
            pts_x.append(x)
            pts_y.append(y)
            # Dark charcoal hair in upper half (ignores cyan slash, yellow rods, hoe heads)
            if y < int(ch * 0.52) and max(r, g, b) <= 72 and (max(r, g, b) - min(r, g, b)) <= 22:
                hair_xs.append(x)
                hair_ys.append(y)
            # Dark brown boots / trouser bottoms in lower 30%
            if y > int(ch * 0.65) and r < 125 and g < 92 and b < 85 and not (b > r + 15):
                boot_ys.append(y)

    if not pts_x:
        return cw * 0.5, ch - 1, 0, cw - 1, ch - 1

    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)

    if len(hair_xs) >= 40:
        hair_xs.sort()
        head_cx = (hair_xs[len(hair_xs) // 8] + hair_xs[(len(hair_xs) * 7) // 8]) * 0.5
    else:
        head_cx = (min_x + max_x) * 0.5

    if len(boot_ys) >= 20:
        boot_ys.sort()
        foot_src_y = boot_ys[int(len(boot_ys) * 0.99)]
    else:
        foot_src_y = max_y

    return head_cx, foot_src_y, min_x, max_x, max_y


def fit_player_cell_256(
    cell: Frame,
    char_scale: float,
    flip_h: bool = False,
    foot_y: int = FOOT_Y_256,
) -> Frame:
    """Smooth bilinear fit onto 256x256 keeping constant character body scale, grounded boots, and centered head."""
    ch, cw = len(cell), len(cell[0])
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 32]
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 32]
    out: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    if not pts_x:
        return out

    pad_x0 = max(0, min(pts_x) - 1)
    pad_x1 = min(cw - 1, max(pts_x) + 1)
    pad_y0 = max(0, min(pts_y) - 1)
    pad_y1 = min(ch - 1, max(pts_y) + 1)
    bw = pad_x1 - pad_x0 + 1
    bh = pad_y1 - pad_y0 + 1

    head_cx, foot_src_y, _, _, _ = _find_body_anchors(cell)

    # Keep exact uniform body scale unless a tall rod/slash exceeds the 256px frame
    eff = min(char_scale, (HD_SIZE - 4) / bw, (HD_SIZE - 4) / bh)
    dw = max(1, round(bw * eff))
    dh = max(1, round(bh * eff))

    head_rel = (pad_x1 - head_cx) if flip_h else (head_cx - pad_x0)
    ox = round(HD_SIZE * 0.5 - head_rel * eff)
    ox = max(2, min(HD_SIZE - dw - 2, ox))

    foot_rel = (foot_src_y - pad_y0) * eff
    oy = round(foot_y - foot_rel)
    oy = max(2, min(HD_SIZE - dh - 2, oy))

    inv_eff = 1.0 / eff
    for dy in range(dh):
        ty = oy + dy
        sy = pad_y0 + (dy + 0.5) * inv_eff - 0.5
        iy0 = max(0, min(ch - 1, int(sy)))
        iy1 = min(ch - 1, iy0 + 1)
        fy = max(0.0, min(1.0, sy - iy0))
        row0 = cell[iy0]
        row1 = cell[iy1]
        wy0, wy1 = 1.0 - fy, fy

        for dx in range(dw):
            tx = ox + dx
            src_dx = (dw - 1 - dx) if flip_h else dx
            sx = pad_x0 + (src_dx + 0.5) * inv_eff - 0.5
            ix0 = max(0, min(cw - 1, int(sx)))
            ix1 = min(cw - 1, ix0 + 1)
            fx = max(0.0, min(1.0, sx - ix0))
            wx0, wx1 = 1.0 - fx, fx

            p00 = row0[ix0]
            p10 = row0[ix1]
            p01 = row1[ix0]
            p11 = row1[ix1]

            w00 = wx0 * wy0
            w10 = wx1 * wy0
            w01 = wx0 * wy1
            w11 = wx1 * wy1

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


def unify_player_tone_256(fr: Frame) -> Frame:
    """Apply identical subtle warm skin + crisp dark ink polish across ALL 3 player sheets so Idle/Walk/Action match 100% AND blend with Mira/Bram/Garrick."""
    out = clone_fr(fr)
    for y in range(HD_SIZE):
        row = out[y]
        for x in range(HD_SIZE):
            r, g, b, a = row[x]
            if a == 0:
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = mx - mn
            # Crisp dark ink matching Mira/Bram/Garrick (~13, 11, 16)
            if mx <= 48 and sat <= 24:
                row[x] = (_clamp8(r * 0.62), _clamp8(g * 0.65), _clamp8(b * 0.68), a)
                continue
            # Warm golden-peach skin matching NPCs (~245, 182, 128) — protect golden bamboo rods & seeds (b < 88)
            if r >= 186 and g >= 118 and 90 <= b <= 172 and (r - g) >= 16 and (r - b) >= 34:
                row[x] = (_clamp8(r + 8), _clamp8(g + 5), _clamp8(b - 3), a)
    return out


def strip_detached_fx_256(fr: Frame, frac: float = 0.08) -> Frame:
    """Cleanly remove detached water droplets or scattered seeds (keeping character + held tool 100% intact)."""
    out = clone_fr(fr)
    vis = [[False] * HD_SIZE for _ in range(HD_SIZE)]
    comps: List[List[Tuple[int, int]]] = []
    for sy in range(HD_SIZE):
        for sx in range(HD_SIZE):
            if vis[sy][sx] or out[sy][sx][3] < 24:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < HD_SIZE and 0 <= ny < HD_SIZE and not vis[ny][nx] and out[ny][nx][3] >= 24:
                        vis[ny][nx] = True
                        q.append((nx, ny))
            comps.append(comp)
    if not comps:
        return out
    largest = max(len(c) for c in comps)
    for comp in comps:
        if len(comp) < largest * frac:
            for x, y in comp:
                out[y][x] = EMP
    return out


def shift_frame_256(fr: Frame, dy: int) -> Frame:
    if dy == 0:
        return clone_fr(fr)
    out: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    for y in range(HD_SIZE):
        ny = y + dy
        if 0 <= ny < HD_SIZE:
            out[ny] = fr[y][:]
    return out


def copy_ribbon_256(src: Frame, dst: Frame, side: str) -> Frame:
    """Copy trailing crimson headband ribbon from src onto dst when a walk frame omits it."""
    out = clone_fr(dst)
    if side == "left":
        x0, x1, y0, y1 = 36, 114, 72, 165
    else:
        x0, x1, y0, y1 = 142, 224, 72, 165
    for y in range(y0, y1):
        for x in range(x0, x1):
            sr, sg, sb, sa = src[y][x]
            if sa > 24 and out[y][x][3] < 24:
                # Copy crimson ribbon & its immediate dark outline pixels only
                is_red = sr > sg + 25 and sr > sb + 20
                is_ol = max(sr, sg, sb) < 55
                if is_red or is_ol:
                    out[y][x] = (sr, sg, sb, sa)
    return out


def unify_front_mouth_256(src_idle: Frame, dst_walk: Frame) -> Frame:
    """Match lower face / mouth expression of Down Walk B to Idle so walking down never flickers frown<->smile."""
    out = clone_fr(dst_walk)
    # Soft-feathered patch strictly over mouth area (x=112..144, y=116..131, safely below eyes y<=107 and above chin y>=132)
    x0, x1, y0, y1 = 112, 144, 116, 131
    for y in range(y0, y1):
        wy = min(1.0, min(y - y0, y1 - 1 - y) / 3.0)
        for x in range(x0, x1):
            wx = min(1.0, min(x - x0, x1 - 1 - x) / 3.0)
            w = wx * wy
            sr, sg, sb, sa = src_idle[y][x]
            dr, dg, db, da = out[y][x]
            if sa > 200 and da > 200:
                out[y][x] = (
                    _clamp8(sr * w + dr * (1.0 - w)),
                    _clamp8(sg * w + dg * (1.0 - w)),
                    _clamp8(sb * w + db * (1.0 - w)),
                    da,
                )
    return out


def shift_upper_bob_256(src: Frame, bob_px: int, sway_x: int = 0) -> Frame:
    """Smooth vertical stride bounce (keeping boots grounded) + optional subtle horizontal weight sway."""
    if bob_px == 0 and sway_x == 0:
        return clone_fr(src)
    out: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    split_y = round(68 * S)
    for y in range(split_y, HD_SIZE):
        for x in range(HD_SIZE):
            nx = x + sway_x
            if 0 <= nx < HD_SIZE and src[y][x][3] > 0:
                out[y][nx] = src[y][x]
    if bob_px < 0:
        # Bridge waist seam cleanly when lifting upper body
        for y in range(split_y + bob_px, split_y + 2):
            if 0 <= y < HD_SIZE:
                for x in range(HD_SIZE):
                    nx = x + sway_x
                    if 0 <= nx < HD_SIZE and src[split_y][x][3] > 0:
                        out[y][nx] = src[split_y][x]
    for y in range(split_y + 1):
        ny = y + bob_px
        if 0 <= ny < HD_SIZE:
            for x in range(HD_SIZE):
                nx = x + sway_x
                if 0 <= nx < HD_SIZE and src[y][x][3] > 0:
                    out[ny][nx] = src[y][x]
    return out


def detect_rod_tip_32(fr: Frame, row: int, col: int) -> Tuple[float, float]:
    """Locate the furthest yellow-tan bamboo rod tip pixel and return world 32x32 offset from center (128,128)."""
    # Bamboo rod pixels are warm golden-tan outside the center head/torso box
    pts: List[Tuple[int, int]] = []
    for y in range(HD_SIZE):
        for x in range(HD_SIZE):
            r, g, b, a = fr[y][x]
            if a < 140:
                continue
            # Exclude hero head & torso core (center column x=85..170, y=35..245)
            in_core = 88 <= x <= 168 and 36 <= y <= 245
            if in_core:
                continue
            # Warm bamboo yellow/gold OR dark outline immediately attached to rod far from body
            if r >= 140 and g >= 95 and b < 115 and (r - b) >= 40:
                pts.append((x, y))
    if not pts:
        return (0.0, 0.0)
    # Furthest rod pixel from character torso center (128, 150)
    best = max(pts, key=lambda p: (p[0] - 128) ** 2 + (p[1] - 150) ** 2)
    ox = round((best[0] - 128.0) / 8.0 * 2.0) / 2.0
    oy = round((best[1] - 128.0) / 8.0 * 2.0) / 2.0
    return (ox, oy)


def build_all_256() -> None:
    walk_raw = load_4x4_smooth(WALK_BMP, action_mode="walk")
    fish_raw = load_4x4_smooth(FISH_BMP, action_mode="fish")
    act_raw = load_4x4_smooth(ACT_BMP, action_mode="act")

    # Compute ONE uniform body scale from Walk (0,0) standing Idle height!
    ref = walk_raw[0][0]
    ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
    char_scale = TARGET_BODY_H_256 / max(1, (max(ref_ys) - min(ref_ys) + 1))
    print(f"Uniform player body scale = {char_scale:.4f} (target_h={TARGET_BODY_H_256})")

    def mk(raw_grid: List[List[Frame]], sr: int, sc: int, flip: bool = False) -> Frame:
        return unify_player_tone_256(fit_player_cell_256(raw_grid[sr][sc], char_scale, flip_h=flip))

    # 1. Build sorted 4x4 base poses (Idle, WalkA, WalkB, Pass/Idle2) with 100% consistent ribbons & expressions!
    down_idle = mk(walk_raw, 0, 0)
    down_a = mk(walk_raw, 0, 1)
    down_b = unify_front_mouth_256(down_idle, mk(walk_raw, 0, 2))

    up_idle = mk(walk_raw, 1, 0)
    up_a = mk(walk_raw, 1, 1)
    up_b = mk(walk_raw, 1, 2)
    up_pass = copy_ribbon_256(up_idle, mk(walk_raw, 1, 3), side="left")

    left_idle = mk(walk_raw, 2, 0)
    left_a = mk(walk_raw, 3, 1)
    left_b = copy_ribbon_256(left_idle, mk(walk_raw, 2, 2, True), side="right")
    left_pass = mk(walk_raw, 2, 3, True)

    # Mirror feet-together standing Idle (3,0) -> Right Idle (full silver vambrace + feet planted together!)
    # and exact symmetric mirror of Left's smooth stride sequence -> Right Walk!
    right_idle = mk(walk_raw, 3, 0, True)
    right_a = mk(walk_raw, 3, 1, True)
    right_b = copy_ribbon_256(right_idle, mk(walk_raw, 2, 2), side="left")
    right_pass = mk(walk_raw, 2, 3)

    base_4x4: List[List[Frame]] = [
        [down_idle, down_a, down_b, down_idle],      # Down
        [up_idle, up_a, up_b, up_pass],              # Up
        [left_idle, left_a, left_b, left_pass],      # Left
        [right_idle, right_a, right_b, right_pass],  # Right
    ]

    # 2. Build silky-smooth 8-frame walk sheet (player_hd_walk.png, 2048x1024)
    # Classic 8-frame Contact -> Down/Recoil (+5) -> Passing (0) -> High/Apex (-4) cadence!
    walk_8: List[List[Frame]] = []
    for r in range(4):
        f_idle, f_a, f_b, f_pass = base_4x4[r]
        sw = 2 if r in (0, 1) else 0  # Subtle weight transfer sway on front/back views
        walk_8.append([
            shift_upper_bob_256(f_a, 0, -sw),
            shift_upper_bob_256(f_a, 5, -sw),
            shift_upper_bob_256(f_pass, 0, 0),
            shift_upper_bob_256(f_idle, -4, 0),
            shift_upper_bob_256(f_b, 0, sw),
            shift_upper_bob_256(f_b, 5, sw),
            shift_upper_bob_256(f_pass, 0, 0),
            shift_upper_bob_256(f_idle, -4, 0),
        ])

    # 3. Build full 14-column action sheet (player_hd.png, 3584x1024)
    # Verified cell map for all 4 directions:
    #   Atk       (col 3):  Down=(0,0), Up=(1,0), Left=(2,0),       Right=flip(2,0)
    #   HoeWindup (col 4):  Down=(0,0), Up=(1,0), Left=(3,0),       Right=flip(3,0)
    #   HoeStrike (col 5):  Down=(0,1), Up=(1,1), Left=(3,1),       Right=(2,1)
    #   WaterPour (col 7):  Down=(0,2), Up=(1,2), Left=flip(2,2),   Right=(2,2)
    #   PlantSow  (col 9):  Down=(0,3), Up=(1,3), Left=flip(2,3),   Right=(2,3)
    #   FishCast  (col 10): Down=(0,1), Up=(1,1), Left=(3,1),       Right=(2,1)
    #   FishWaitA (col 11): Down=(0,2), Up=(1,2), Left=flip(2,2),   Right=(2,2)
    #   FishWaitB (col 12): Down=bob+1, Up=bob+1, Left=flip(3,2),   Right=(3,2)
    #   FishPull  (col 13): Down=(0,3), Up=(1,3), Left=flip(2,3),   Right=(2,3)
    atk_map = [(0, 0, False), (1, 0, False), (2, 0, False), (2, 0, True)]
    hoe_w_map = [(0, 0, False), (1, 0, False), (3, 0, False), (3, 0, True)]
    hoe_s_map = [(0, 1, False), (1, 1, False), (3, 1, False), (2, 1, False)]
    wat_map = [(0, 2, False), (1, 2, False), (2, 2, True), (2, 2, False)]
    plt_map = [(0, 3, False), (1, 3, False), (2, 3, True), (2, 3, False)]
    fc_map = [(0, 1, False), (1, 1, False), (3, 1, False), (2, 1, False)]
    fw_map = [(0, 2, False), (1, 2, False), (2, 2, True), (2, 2, False)]
    fp_map = [(0, 3, False), (1, 3, False), (2, 3, True), (2, 3, False)]

    full_14: List[List[Frame]] = []
    dir_names = ("down", "up", "left", "right")
    print("=== MEASURED FISHING ROD TIP OFFSETS (32x32 world coords) ===")
    for r in range(4):
        idle_fr, walk_a, walk_b, _ = base_4x4[r]
        atk_fr = mk(act_raw, *atk_map[r])
        hoe_windup = mk(fish_raw, *hoe_w_map[r])
        hoe_strike = mk(act_raw, *hoe_s_map[r])

        water_pour = mk(act_raw, *wat_map[r])
        water_tilt = shift_upper_bob_256(strip_detached_fx_256(water_pour), -3)

        plant_sow = mk(act_raw, *plt_map[r])
        # Strip any tiny cyan-blue water droplets that drifted across the cell border from adjacent Col 2 (Water)
        for yy in range(round(140), HD_SIZE):
            for xx in range(HD_SIZE):
                rr, gg, bb, aa = plant_sow[yy][xx]
                if aa > 0 and bb > rr + 18 and gg >= 110 and (xx < 65 or xx > 195):
                    plant_sow[yy][xx] = EMP
        # Also remove any detached non-gold dust on the far opposite side of the sowing hand
        if r == 1:
            for yy in range(155, HD_SIZE):
                for xx in range(0, 62):
                    plant_sow[yy][xx] = EMP
        elif r == 2:
            for yy in range(155, HD_SIZE):
                for xx in range(195, HD_SIZE):
                    plant_sow[yy][xx] = EMP
        elif r == 3:
            for yy in range(155, HD_SIZE):
                for xx in range(0, 62):
                    plant_sow[yy][xx] = EMP
        plant_reach = shift_upper_bob_256(strip_detached_fx_256(plant_sow), -3)

        fish_cast = mk(fish_raw, *fc_map[r])
        fish_wait_a = mk(fish_raw, *fw_map[r])
        if r in (0, 1):
            fish_wait_b = shift_upper_bob_256(fish_wait_a, 8)  # exact +1px world dip (8px at 256)
        elif r == 2:
            fish_wait_b = mk(fish_raw, 3, 2, True)
        else:
            fish_wait_b = mk(fish_raw, 3, 2, False)
        fish_pull = mk(fish_raw, *fp_map[r])

        for col_idx, fr_f in ((10, fish_cast), (11, fish_wait_a), (12, fish_wait_b), (13, fish_pull)):
            tip = detect_rod_tip_32(fr_f, r, col_idx)
            print(f"  {dir_names[r]:5s} col {col_idx}: x={tip[0]:+5.1f}, y={tip[1]:+5.1f}")

        full_14.append([
            idle_fr, walk_a, walk_b, atk_fr,
            hoe_windup, hoe_strike,
            water_tilt, water_pour,
            plant_reach, plant_sow,
            fish_cast, fish_wait_a, fish_wait_b, fish_pull,
        ])

    save_sheet_256(full_14, OUT_HD_PNG)
    save_sheet_256(walk_8, OUT_WALK_PNG)
    print(f"Wrote smooth HD {OUT_HD_PNG} (3584x1024) and {OUT_WALK_PNG} (2048x1024)")

    # 4. Render crisp diagnostic sheets on brown dirt for visual inspection
    bg = (152, 118, 84)

    def render_composite(rows_frames: List[List[Frame]], out_path: str, cell_step: int = 2) -> None:
        sz = HD_SIZE // cell_step
        nr, nc = len(rows_frames), len(rows_frames[0])
        cw, ch = nc * sz, nr * sz
        buf = bytearray(cw * ch * 4)
        for rr in range(nr):
            for cc in range(nc):
                fr = rows_frames[rr][cc]
                for y in range(sz):
                    sy = y * cell_step
                    ro = (rr * sz + y) * cw * 4 + cc * sz * 4
                    for x in range(sz):
                        r_, g_, b_, a_ = fr[sy][x * cell_step]
                        af = a_ / 255.0
                        i = ro + x * 4
                        buf[i] = int(r_ * af + bg[0] * (1.0 - af))
                        buf[i + 1] = int(g_ * af + bg[1] * (1.0 - af))
                        buf[i + 2] = int(b_ * af + bg[2] * (1.0 - af))
                        buf[i + 3] = 255
        write_png(out_path, cw, ch, bytes(buf))

    # All 14 cols at 128x128 preview (1792x512)
    render_composite(full_14, os.path.join(SCRATCH_DIR, "diag_new_player_14cols_smooth.png"), cell_step=2)

    # Full 256x256 1:1 comparison: Player Idle, Player Water, Player Fish, Mira, Bram, Garrick!
    _, _, mg = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_mira_hd.png"))
    _, _, brg = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_bram_hd.png"))
    _, _, gag = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_garrick_hd.png"))
    c256 = lambda g, rr: [g[rr * 256 + y][0:256] for y in range(256)]
    cast_rows = [
        [full_14[r][0], full_14[r][7], c256(mg, r), c256(brg, r), c256(gag, r)]
        for r in range(4)
    ]
    render_composite(cast_rows, os.path.join(SCRATCH_DIR, "diag_cast_smooth_256_4dir.png"), cell_step=1)
    print("Saved smooth diagnostic sheets.")


if __name__ == "__main__":
    build_all_256()
