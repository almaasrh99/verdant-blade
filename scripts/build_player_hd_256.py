"""Build silky-smooth anti-aliased 256x256 HD player spritesheets from the user's 3 uploaded HD anime-chibi sheets,
harmonized 100% in color palette, body scale, head design, and Left/Right symmetry to player_hd_walk:
  - hd_player_walk.bmp : 4x4 Idle & Walk (Master Reference)
  - hd_player_fish.bmp : 4x4 Hoe Windup + Fishing (Cast, Wait, Pull)
  - hd_player_act.bmp  : 4x4 Sword Slash, Hoe Strike, Water Pour, Plant Sow

Outputs:
  - public/assets/sprites/player_hd.png      (3584x1024, 14 cols x 4 rows of 256x256)
  - public/assets/sprites/player_hd_walk.png (2048x1024,  8 cols x 4 rows of 256x256)
"""
from __future__ import annotations

import os
from collections import deque
from typing import Dict, List, Optional, Tuple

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
    clone_fr,
    find_row_split_x,
)
from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import find_split_y
from scripts.extract_sprites import RGBA, read_bmp, write_png
from scripts.hd_character_rig import EMP

WALK_BMP = os.path.join(SCRATCH_DIR, "hd_player_walk.bmp")
FISH_BMP = os.path.join(SCRATCH_DIR, "hd_player_fish.bmp")
ACT_BMP = os.path.join(SCRATCH_DIR, "hd_player_act.bmp")

TARGET_BODY_H_256 = 224  # Matches Mira (220), Bram (228), Garrick (232) smoothly!
TARGET_BODY_H_UP_256 = 220  # Matches Walk Up natural 239/243 height ratio
S = HD_SIZE / 96.0


# ---------------------------------------------------------------------------
# 1. Background & Trapped-Pocket Cleanup
# ---------------------------------------------------------------------------

def _is_pure_white(px: RGBA, thr: int = 244, max_sat: int = 10) -> bool:
    r, g, b, a = px
    return a > 0 and r >= thr and g >= thr and b >= thr and (max(r, g, b) - min(r, g, b)) <= max_sat


def clean_player_pockets(
    cell: Frame,
    action_mode: str,
    row_idx: int,
    col_idx: int,
) -> None:
    """Clear trapped #FFFFFF background pockets (between boots, watering-can handle, fishing rod/line loops,
    and raised-arm gaps on Up view) while 100% protecting white shirt/sleeves, eyes, teeth, and glowing cyan slash core."""
    ch, cw = len(cell), len(cell[0])
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    if not pts_y:
        return
    min_y, max_y = min(pts_y), max(pts_y)
    bh = max(1, max_y - min_y + 1)
    head_cx, _, _, _, _, _ = _find_body_anchors(cell)

    is_water = action_mode == "act" and col_idx == 2
    is_fish_rod = action_mode == "fish" and col_idx >= 1
    is_raised_up = row_idx == 1 and col_idx == 0 and action_mode in ("act", "fish")

    # Use strict pure-white threshold (protecting pale bamboo highlights on thin fishing rods!)
    thr = 242 if is_raised_up else 244
    max_sat = 12 if is_raised_up else 9

    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx] or not _is_pure_white(cell[sy][sx], thr, max_sat):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            touches_cyan = False
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cw and 0 <= ny < ch):
                        continue
                    nr, ng, nb, na = cell[ny][nx]
                    if na > 0 and nb > 170 and nr < 145:
                        touches_cyan = True
                    if not vis[ny][nx] and _is_pure_white((nr, ng, nb, na), thr, max_sat):
                        vis[ny][nx] = True
                        q.append((nx, ny))

            cx_avg = sum(p[0] for p in comp) / len(comp)
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_y = (cy_avg - min_y) / bh
            dx_head = cx_avg - head_cx

            # Leg gap strictly underneath torso (never touches glowing white core inside cyan slash!)
            in_leg = rel_y >= 0.74 and len(comp) >= 14 and abs(dx_head) <= 46 and not touches_cyan
            in_can_handle = is_water and touches_cyan and rel_y >= 0.62 and len(comp) >= 14
            # Raised right arm triangle on Atk Up (act 1,0) & HoeWindup Up (fish 1,0)
            in_raised_arm = is_raised_up and len(comp) >= 40 and dx_head >= 26 and 82 <= cy_avg <= 132
            # Trapped white loops between bamboo fishing rod & fishing line (strictly protecting eyes, gritting teeth, & shirt core!)
            in_rod_loop = (
                is_fish_rod
                and len(comp) >= 14
                and (abs(dx_head) >= 38 or cy_avg < 78)
            )
            # Behind-back-hair rod gap on FishCast Side (fish 2,1 facing right)
            in_cast_neck_gap = (
                action_mode == "fish"
                and row_idx == 2
                and col_idx == 1
                and len(comp) >= 12
                and dx_head <= -26
                and cy_avg <= 125
            )
            # Trapped gap between hoe handle & back hair on HoeWindup Down (fish 0,0)
            in_hoe_gap = (
                action_mode == "fish"
                and row_idx == 0
                and col_idx == 0
                and len(comp) >= 14
                and dx_head <= -38
                and cy_avg <= 125
            )

            if in_leg or in_can_handle or in_raised_arm or in_rod_loop or in_cast_neck_gap or in_hoe_gap:
                for x, y in comp:
                    cell[y][x] = EMP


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
            # Capture lower-right water droplets on Row 1 Water Pour without pulling in Col 3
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
            clean_player_pockets(cell, action_mode=action_mode, row_idx=r, col_idx=c)
            unpremultiply_white_fringe(cell, passes=2)
            row_cells.append(cell)
        cells.append(row_cells)
    return cells


# ---------------------------------------------------------------------------
# 2. Body Anchor Detection & Uniform Scale-Locked 256x256 Fitting
# ---------------------------------------------------------------------------

def _find_body_anchors(cell: Frame) -> Tuple[float, int, int, int, int, int]:
    """Locate character head center X, boot sole bottom Y, and true hair top Y
    (ignoring cyan slash FX, thin bamboo rods, hoe heads, droplets, and seeds)."""
    ch, cw = len(cell), len(cell[0])
    pts_x: List[int] = []
    pts_y: List[int] = []
    hair_xs: List[int] = []
    hair_pts: List[Tuple[int, int]] = []
    boot_ys: List[int] = []

    for y in range(ch):
        row = cell[y]
        for x in range(cw):
            r, g, b, a = row[x]
            if a < 140:
                continue
            pts_x.append(x)
            pts_y.append(y)
            # Dark charcoal hair in upper half (ignores cyan slash, yellow rods, metallic hoe blades)
            if y < int(ch * 0.52) and max(r, g, b) <= 74 and (max(r, g, b) - min(r, g, b)) <= 24:
                hair_xs.append(x)
                hair_pts.append((x, y))
            # Dark brown boots / trouser bottoms in lower 30%
            if y > int(ch * 0.65) and r < 125 and g < 92 and b < 85 and not (b > r + 15):
                boot_ys.append(y)

    if not pts_x:
        return cw * 0.5, ch - 1, 0, cw - 1, ch - 1, 0

    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)

    if len(hair_xs) >= 40:
        hair_xs.sort()
        head_cx = (hair_xs[len(hair_xs) // 8] + hair_xs[(len(hair_xs) * 7) // 8]) * 0.5
    else:
        head_cx = (min_x + max_x) * 0.5

    # True head top Y strictly near head_cx (excludes hoe heads/rod tips far to the side)
    near_hair_ys = [y for x, y in hair_pts if abs(x - head_cx) <= 52]
    hair_top_y = min(near_hair_ys) if len(near_hair_ys) >= 20 else min_y

    if len(boot_ys) >= 20:
        boot_ys.sort()
        foot_src_y = boot_ys[int(len(boot_ys) * 0.99)]
    else:
        foot_src_y = max_y

    return head_cx, foot_src_y, min_x, max_x, max_y, hair_top_y


def fit_player_cell_256(
    cell: Frame,
    target_body_h: float,
    flip_h: bool = False,
    foot_y: int = FOOT_Y_256,
) -> Frame:
    """Smooth bilinear fit onto 256x256 keeping 100% uniform body height across all sheets/poses,
    grounded boots, and centered head."""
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

    head_cx, foot_src_y, _, _, _, hair_top_y = _find_body_anchors(cell)
    src_body_h = max(120, foot_src_y - hair_top_y + 1)
    desired_scale = target_body_h / src_body_h

    # Keep exact uniform body scale unless a wide/tall tool genuinely exceeds the 256px frame
    eff = min(desired_scale, (HD_SIZE - 2) / bw, (HD_SIZE - 2) / bh)
    dw = max(1, round(bw * eff))
    dh = max(1, round(bh * eff))

    head_rel = (pad_x1 - head_cx) if flip_h else (head_cx - pad_x0)
    ox = round(HD_SIZE * 0.5 - head_rel * eff)
    ox = max(1, min(HD_SIZE - dw - 1, ox))

    foot_rel = (foot_src_y - pad_y0) * eff
    oy = round(foot_y - foot_rel)
    oy = max(1, min(HD_SIZE - dh - 1, oy))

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


# ---------------------------------------------------------------------------
# 3. Master-Reference Full-Material Palette Harmonization (Locked to player_hd_walk)
# ---------------------------------------------------------------------------

# Master targets derived from player_hd_walk (harmonized cleanly with HD NPCs Mira/Bram/Garrick/Sera/Rowan/Pip)
MASTER_SKIN = (253.0, 188.0, 132.0)       # Warm golden-peach (unifies Walk Down & Side + Act + Fish!)
MASTER_HAIR = (45.0, 46.0, 58.0)          # Soft cool charcoal-slate from Walk
MASTER_VEST = (53.0, 78.0, 122.0)         # Vivid royal-cobalt navy from Walk Down/Side
MASTER_VEST_UP = (55.0, 83.0, 130.0)      # Vivid royal-cobalt navy from Walk Up back
MASTER_PANTS = (121.0, 109.0, 91.0)       # Light warm khaki-taupe from Walk
MASTER_SHIRT = (250.0, 243.0, 236.0)      # Crisp clean white linen from Walk
MASTER_BOOTS = (78.0, 56.0, 50.0)         # Warm dark brown boots from Walk


def _median_rgb(samples: List[Tuple[int, int, int]]) -> Optional[Tuple[float, float, float]]:
    if len(samples) < 12:
        return None
    n = len(samples)
    return (
        float(sorted(p[0] for p in samples)[n // 2]),
        float(sorted(p[1] for p in samples)[n // 2]),
        float(sorted(p[2] for p in samples)[n // 2]),
    )


def _is_hair_body(r: int, g: int, b: int, x: int, y: int) -> bool:
    mx, mn = max(r, g, b), min(r, g, b)
    return y < 146 and 60 <= x <= 196 and 28 <= mx <= 96 and (mx - mn) <= 24 and b >= r - 2


def _is_vest_navy(r: int, g: int, b: int, x: int, y: int) -> bool:
    # Strictly royal/dark navy in torso; 100% disjoint from cyan slash (g>=145,b>=180) and sky-blue watering can (g>=140,b>=185)
    return 112 <= y <= 214 and 66 <= x <= 190 and b > r + 13 and r <= 108 and g <= 135 and 58 <= b <= 174


def _is_skin_px(r: int, g: int, b: int, x: int, y: int) -> bool:
    # Face/neck/hands warm peach skin; protects bamboo rods far outside body & golden seeds (b < 86)
    return (
        50 <= y <= 195
        and 58 <= x <= 198
        and r >= 176
        and g >= 112
        and 86 <= b <= 184
        and (r - g) >= 13
        and (r - b) >= 24
        and (g - b) <= 68
    )


def _is_pants_px(r: int, g: int, b: int, x: int, y: int) -> bool:
    # Warm taupe/khaki trousers including deep shadow creases in lower body; excludes dark boots (y>=224 & r<86) & belt (y<184)
    if not (172 <= y <= 238 and 70 <= x <= 186):
        return False
    if y >= 224 and r < 86:
        return False
    # Below leather belt (y>=184), allow slightly warmer crease shadows (r-b<=54, r-g<=44) so zero shadow blotches remain
    max_rb = 54 if y >= 184 else 38
    max_rg = 44 if y >= 184 else 24
    return (
        50 <= r <= 165
        and 34 <= g <= 148
        and 28 <= b <= 128
        and 2 <= (r - b) <= max_rb
        and -2 <= (r - g) <= max_rg
    )


def _is_shirt_px(r: int, g: int, b: int, x: int, y: int) -> bool:
    # White linen shirt & rolled sleeves in torso/arms (strictly excludes face/teeth y<126 and bright cyan slash)
    mx, mn = max(r, g, b), min(r, g, b)
    return 126 <= y <= 208 and 56 <= x <= 200 and mn >= 176 and (mx - mn) <= 30 and not (b > r + 14)


def _is_boots_px(r: int, g: int, b: int, x: int, y: int) -> bool:
    # Dark brown leather boots at bottom of legs
    return (
        218 <= y <= 254
        and 64 <= x <= 192
        and 48 <= r <= 116
        and 30 <= g <= 82
        and 24 <= b <= 72
        and (r - b) >= 10
        and (r - g) >= 8
    )


def _is_boot_cuff_px(r: int, g: int, b: int, x: int, y: int) -> bool:
    # Light cream/grey-tan trim band right above the boots
    return (
        214 <= y <= 238
        and 68 <= x <= 188
        and 126 <= r <= 212
        and 108 <= g <= 196
        and 96 <= b <= 188
        and (r - b) <= 38
    )


def harmonize_to_walk_palette_256(
    fr: Frame,
    sheet_kind: str = "walk",
    is_up: bool = False,
) -> Frame:
    """Per-frame adaptive multi-material color transfer anchoring Hair, Skin, Vest, Trousers,
    Shirt, Boots, and Ink Outlines 100% identically to player_hd_walk."""
    out = clone_fr(fr)

    # Pass 1: Measure this frame's actual material medians
    skin_s: List[Tuple[int, int, int]] = []
    hair_s: List[Tuple[int, int, int]] = []
    vest_s: List[Tuple[int, int, int]] = []
    pants_s: List[Tuple[int, int, int]] = []
    shirt_s: List[Tuple[int, int, int]] = []
    boots_s: List[Tuple[int, int, int]] = []

    for y in range(HD_SIZE):
        row = out[y]
        for x in range(HD_SIZE):
            r, g, b, a = row[x]
            if a < 200:
                continue
            if _is_skin_px(r, g, b, x, y) and r >= 215:
                skin_s.append((r, g, b))
            if _is_hair_body(r, g, b, x, y) and max(r, g, b) <= 72:
                hair_s.append((r, g, b))
            if _is_vest_navy(r, g, b, x, y):
                vest_s.append((r, g, b))
            if _is_pants_px(r, g, b, x, y) and r >= 74 and (r - g) <= 24:
                pants_s.append((r, g, b))
            if _is_shirt_px(r, g, b, x, y) and min(r, g, b) >= 215:
                shirt_s.append((r, g, b))
            if _is_boots_px(r, g, b, x, y):
                boots_s.append((r, g, b))

    med_skin = _median_rgb(skin_s)
    med_hair = _median_rgb(hair_s)
    med_vest = _median_rgb(vest_s)
    med_pants = _median_rgb(pants_s)
    med_shirt = _median_rgb(shirt_s)
    med_boots = _median_rgb(boots_s)

    vest_tgt = MASTER_VEST_UP if is_up else MASTER_VEST

    def _safe_ratio(tgt: Tuple[float, float, float], cur: Optional[Tuple[float, float, float]], lo: float, hi: float) -> Tuple[float, float, float]:
        if cur is None:
            return (1.0, 1.0, 1.0)
        return (
            max(lo, min(hi, tgt[0] / max(1.0, cur[0]))),
            max(lo, min(hi, tgt[1] / max(1.0, cur[1]))),
            max(lo, min(hi, tgt[2] / max(1.0, cur[2]))),
        )

    # Compute smooth per-channel ratios / shifts
    # On Walk itself, only normalize skin (so Walk Down & Side share exact same warm peach) and crisp ink!
    r_hair = _safe_ratio(MASTER_HAIR, med_hair, 0.85, 1.38) if sheet_kind != "walk" else (1.0, 1.0, 1.0)
    r_vest = _safe_ratio(vest_tgt, med_vest, 0.85, 1.65) if sheet_kind != "walk" else (1.0, 1.0, 1.0)
    r_pants = _safe_ratio(MASTER_PANTS, med_pants, 0.88, 1.38) if sheet_kind != "walk" else (1.0, 1.0, 1.0)
    r_boots = _safe_ratio(MASTER_BOOTS, med_boots, 0.88, 1.28) if sheet_kind != "walk" else (1.0, 1.0, 1.0)

    if med_skin is not None:
        # Blend skin shifts gently on Up back view (tiny ear/hand skin) and exact on Down/Left/Right
        skin_strength = 0.70 if is_up else 1.0
        d_skin = (
            (MASTER_SKIN[0] - med_skin[0]) * skin_strength,
            (MASTER_SKIN[1] - med_skin[1]) * skin_strength,
            (MASTER_SKIN[2] - med_skin[2]) * skin_strength,
        )
    else:
        d_skin = (0.0, 0.0, 0.0)

    if med_shirt is not None and sheet_kind != "walk":
        d_shirt = (
            max(-8.0, min(14.0, MASTER_SHIRT[0] - med_shirt[0])),
            max(-8.0, min(16.0, MASTER_SHIRT[1] - med_shirt[1])),
            max(-8.0, min(16.0, MASTER_SHIRT[2] - med_shirt[2])),
        )
    else:
        d_shirt = (0.0, 0.0, 0.0)

    # Pass 2: Apply exact smooth remapping per material
    for y in range(HD_SIZE):
        row = out[y]
        for x in range(HD_SIZE):
            r, g, b, a = row[x]
            if a == 0:
                continue
            mx, mn = max(r, g, b), min(r, g, b)
            sat = mx - mn

            # 1. True dark ink linework ONLY (mx <= 28 -> NEVER accidentally darkens hair!)
            if mx <= 28 and sat <= 18:
                row[x] = (_clamp8(r * 0.72), _clamp8(g * 0.74), _clamp8(b * 0.78), a)
                continue

            # 2. Charcoal-slate hair (lifted cleanly on Act/Fish to match Walk's soft charcoal-slate!)
            if sheet_kind != "walk" and _is_hair_body(r, g, b, x, y):
                row[x] = (
                    _clamp8(r * r_hair[0]),
                    _clamp8(g * r_hair[1]),
                    _clamp8(b * r_hair[2]),
                    a,
                )
                continue

            # 3. Royal-cobalt navy vest
            if sheet_kind != "walk" and _is_vest_navy(r, g, b, x, y):
                row[x] = (
                    _clamp8(r * r_vest[0]),
                    _clamp8(g * r_vest[1]),
                    _clamp8(b * r_vest[2]),
                    a,
                )
                continue

            # 4. Warm golden-peach skin (proportional to brightness so cheek shadows stay rich!)
            if _is_skin_px(r, g, b, x, y):
                w_l = min(1.0, max(0.55, r / 248.0))
                row[x] = (
                    _clamp8(r + d_skin[0] * w_l),
                    _clamp8(g + d_skin[1] * w_l),
                    _clamp8(b + d_skin[2] * w_l),
                    a,
                )
                continue

            # 5. Crisp white linen shirt & rolled sleeves
            if sheet_kind != "walk" and _is_shirt_px(r, g, b, x, y):
                w_s = min(1.0, max(0.55, mn / 235.0))
                nr = r + d_shirt[0] * w_s
                ng = g + d_shirt[1] * w_s
                nb = b + d_shirt[2] * w_s
                # Gently neutralize warm pinkish shirt shadow tint toward Walk's crisp neutral-cool shadow
                if mn < 224 and nr > nb + 6:
                    nb += (nr - nb - 4) * 0.45
                    ng += (nr - ng - 2) * 0.30
                row[x] = (_clamp8(nr), _clamp8(ng), _clamp8(nb), a)
                continue

            # 6. Warm khaki-taupe trousers (smoothly feathered into deep folds & de-reddened so zero shadow blotches appear!)
            if sheet_kind != "walk" and _is_pants_px(r, g, b, x, y):
                wp = min(1.0, max(0.0, (r - 48.0) / 24.0))
                # Gently lift overly reddish crease shadows (y>=184, r-g>24) back toward neutral taupe before scaling
                g_adj = g + max(0.0, (r - g) - 18.0) * 0.55 if y >= 184 else float(g)
                b_adj = b + max(0.0, (r - b) - 28.0) * 0.45 if y >= 184 else float(b)
                nr = r * (1.0 + (r_pants[0] - 1.0) * wp)
                ng = g_adj * (1.0 + (r_pants[1] - 1.0) * wp)
                nb = b_adj * (1.0 + (r_pants[2] - 1.0) * wp)
                row[x] = (_clamp8(nr), _clamp8(ng), _clamp8(nb), a)
                continue

            # 7. Light cream boot cuffs (lift dim cuffs on Fish/Act toward Walk's light cuff)
            if sheet_kind != "walk" and _is_boot_cuff_px(r, g, b, x, y):
                lift = 1.12 if sheet_kind == "fish" else 1.06
                row[x] = (
                    _clamp8(r * lift),
                    _clamp8(g * (lift + 0.02)),
                    _clamp8(b * (lift + 0.05)),
                    a,
                )
                continue

            # 8. Dark brown boots
            if sheet_kind != "walk" and _is_boots_px(r, g, b, x, y):
                row[x] = (
                    _clamp8(r * r_boots[0]),
                    _clamp8(g * r_boots[1]),
                    _clamp8(b * r_boots[2]),
                    a,
                )
                continue

    return out


# ---------------------------------------------------------------------------
# 4. Precision Head Extraction & Seam-Clean Compositing from player_hd_walk
# ---------------------------------------------------------------------------

def _is_torso_garment(r: int, g: int, b: int) -> bool:
    """Return True if pixel belongs to the white shirt collar or navy vest (stop boundary for head mask)."""
    mx, mn = max(r, g, b), min(r, g, b)
    is_vest = b > r + 14 and r < 115 and g < 140 and b >= 62
    is_shirt = mn >= 182 and (mx - mn) <= 30
    return is_vest or is_shirt


def _head_center_and_top(fr: Frame) -> Tuple[float, int]:
    """Measure exact head center X and top hair Y on a 256x256 frame (ignoring tools/cyan/rods)."""
    hair_xs: List[int] = []
    hair_pts: List[Tuple[int, int]] = []
    for y in range(135):
        row = fr[y]
        for x in range(56, 200):
            r, g, b, a = row[x]
            if a >= 150 and max(r, g, b) <= 84 and (max(r, g, b) - min(r, g, b)) <= 24:
                hair_xs.append(x)
                hair_pts.append((x, y))
    if len(hair_xs) < 40:
        return 128.0, 24
    hair_xs.sort()
    cx = (hair_xs[len(hair_xs) // 8] + hair_xs[(len(hair_xs) * 7) // 8]) * 0.5
    near_ys = [y for x, y in hair_pts if abs(x - cx) <= 46]
    top_y = min(near_ys) if near_ys else 24
    return cx, top_y


def _collar_top_y(fr: Frame, head_cx: float) -> int:
    """Measure exact top Y of the white shirt collar / navy vest right underneath the head."""
    x0 = max(60, int(head_cx - 26))
    x1 = min(HD_SIZE - 60, int(head_cx + 27))
    ys = [
        y
        for y in range(112, 162)
        for x in range(x0, x1)
        if fr[y][x][3] >= 180 and _is_torso_garment(fr[y][x][0], fr[y][x][1], fr[y][x][2])
    ]
    return min(ys) if ys else 124


def extract_ref_head_256(ref_fr: Frame, direction: str) -> Tuple[Frame, float, int, int]:
    """Extract a razor-clean head cutout (hair, face, ears, eyes, dark chin outline) directly from
    player_hd_walk's canonical idle frame, stopping cleanly right at the white collar & navy vest."""
    mask = [[False] * HD_SIZE for _ in range(HD_SIZE)]
    cx, top_y = _head_center_and_top(ref_fr)
    collar_y = _collar_top_y(ref_fr, cx)

    # Max Y curve below which torso/collar/shoulders live (tuned from exact collar scan of Walk 0,0 / 1,0 / 2,0)
    def max_head_y(x: int) -> int:
        dx = abs(x - cx)
        if direction == "down":
            return 136 if dx <= 24 else (130 if dx <= 34 else 118)
        if direction == "up":
            return 135 if dx <= 26 else (128 if dx <= 36 else 118)
        # Side (left or right): chin hangs cleanly at y=126..127; neck/collar starts at y=122..126
        return 128 if dx <= 34 else 118

    # Seed flood-fill from upper head (y < 110) so disconnected sleeves/hands can never enter
    q: deque[Tuple[int, int]] = deque()
    for y in range(max(0, top_y - 2), 112):
        for x in range(max(0, int(cx - 60)), min(HD_SIZE, int(cx + 61))):
            if ref_fr[y][x][3] >= 12:
                mask[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if not (0 <= nx < HD_SIZE and 0 <= ny < HD_SIZE) or mask[ny][nx]:
                continue
            if ny > max_head_y(nx) or abs(nx - cx) > 62:
                continue
            r, g, b, a = ref_fr[ny][nx]
            if a < 12:
                continue
            # Stop right before white shirt collar or navy vest below y=112
            if ny >= 112 and _is_torso_garment(r, g, b):
                continue
            mask[ny][nx] = True
            q.append((nx, ny))

    head_fr: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    for y in range(HD_SIZE):
        for x in range(HD_SIZE):
            if mask[y][x]:
                head_fr[y][x] = ref_fr[y][x]
    return head_fr, cx, top_y, collar_y


def _is_tool_pixel(r: int, g: int, b: int, x: int, y: int, head_cx: float, mode: str) -> bool:
    """Detect pixels belonging to foreground/background tools (cyan slash, steel sword, wooden hoe shaft,
    iron hoe head, bamboo fishing rod) so head replacement never erases or clips tools."""
    mx, mn = max(r, g, b), min(r, g, b)
    sat = mx - mn
    # Cyan slash & sky-blue watering can
    if b > r + 22 and g >= 110 and b >= 145:
        return True
    if mode == "atk_up":
        # Steel sword blade + glowing white/cyan slash passing across top of head
        if b > r + 15 and b >= 120:
            return True
        if mn >= 108 and sat <= 46 and y <= 118:
            return True
        # Raised hand & hilt on right side of head (dx >= 28)
        if x - head_cx >= 26 and y >= 72:
            return True
    if mode in ("hoe_w_down", "hoe_w_up", "hoe_w_left", "hoe_w_right"):
        # Warm wooden hoe shaft (warm mid-brown with r-b >= 22) or steel hoe blade far from face center
        if abs(x - head_cx) >= 34 and r >= 85 and g >= 55 and b <= 105 and (r - b) >= 22:
            return True
        if abs(x - head_cx) >= 44 and mn >= 90 and sat <= 38:
            return True
        # Raised hand/sleeve on HoeWindup Down (left side of head) or Up (right side of head)
        if mode == "hoe_w_down" and (x - head_cx) <= -26 and y >= 92:
            return True
        if mode == "hoe_w_up" and (x - head_cx) >= 28 and y >= 82:
            return True
    if mode in ("fish_cast_down", "fish_cast_side"):
        # Warm golden-tan bamboo fishing rod (high r, warm yellow-tan)
        if r >= 135 and g >= 92 and b <= 118 and (r - b) >= 34 and (abs(x - head_cx) >= 22 or y >= 112):
            return True
    if mode == "fish_up":
        # Protect entire bamboo fishing rod & thin dark fishing line to the right of back hair (dx >= 46)
        if (x - head_cx) >= 46:
            return True
    return False


def _is_fg_tool_overlay(r: int, g: int, b: int, x: int, y: int, head_cx: float, mode: str) -> bool:
    """Pixels from the original action frame that sit IN FRONT OF the transplanted head (e.g. sword/slash on Atk Up,
    raised hand/hoe shaft on HoeWindup Down, bamboo rod on FishCast Down)."""
    mx, mn = max(r, g, b), min(r, g, b)
    sat = mx - mn
    if mode == "atk_up":
        # Cyan overhead slash + bright metallic steel blade (strictly mn>=138 so faint hair highlights never trigger!)
        if b > r + 16 and b >= 125:
            return True
        if mn >= 138 and sat <= 38 and y <= 106 and (x - head_cx) >= -16:
            return True
        if (x - head_cx) >= 34 and y >= 74:
            return True
    elif mode == "hoe_w_down":
        # Raised right hand + hoe shaft strictly outside cheek/brow (x <= head_cx - 34) or warm wood handle at cheek edge
        if (x - head_cx) <= -34 and y >= 86:
            return True
        if (x - head_cx) <= -26 and y >= 104 and r >= 95 and g >= 62 and b <= 110 and (r - b) >= 24:
            return True
    elif mode == "fish_cast_down":
        # Bamboo rod passing diagonally across far-left edge or lower chin/neck (NEVER upper cheek!)
        if ((x - head_cx) <= -28 or y >= 118) and (x - head_cx) <= -12 and y >= 96 and r >= 125 and g >= 85 and b <= 120 and (r - b) >= 28:
            return True
    return False


def transplant_head_256(
    dst_fr: Frame,
    ref_head: Frame,
    ref_cx: float,
    ref_top_y: int,
    ref_collar_y: int,
    direction: str,
    tool_mode: str = "none",
) -> Frame:
    """Replace the action frame's slightly mismatched head with player_hd_walk's canonical head,
    aligned seamlessly to the action frame's collar/neck while preserving all tools in back & front."""
    out = clone_fr(dst_fr)
    dst_cx, dst_top_y = _head_center_and_top(dst_fr)
    dst_collar_y = _collar_top_y(dst_fr, dst_cx)

    # Shift smoothly to match exact head X (even when long fishing rods shift torso to x=157!)
    dx_shift = max(-48, min(48, round(dst_cx - ref_cx)))
    if direction in ("left", "right"):
        # Anchor vertically to actual chin/collar seam (robust against leaning forward poses like FishWait!)
        dy_shift = max(-4, min(9, round(dst_collar_y - ref_collar_y)))
        # If leaning forward (FishWait), ensure chin seats snugly down onto collar
        if dst_collar_y - ref_collar_y <= 2 and abs(dx_shift) >= 16:
            dy_shift = max(dy_shift, 4)
    else:
        dy_shift = max(-6, min(8, round(dst_top_y - ref_top_y)))

    # 1. Capture foreground tool/slash pixels (plus their 1px dark outline) before modifying head zone
    fg_pixels: Dict[Tuple[int, int], RGBA] = {}
    if tool_mode in ("atk_up", "hoe_w_down", "fish_cast_down"):
        fg_core = [[False] * HD_SIZE for _ in range(HD_SIZE)]
        for y in range(HD_SIZE):
            for x in range(HD_SIZE):
                r, g, b, a = dst_fr[y][x]
                if a >= 32 and _is_fg_tool_overlay(r, g, b, x, y, dst_cx, tool_mode):
                    fg_core[y][x] = True
                    fg_pixels[(x, y)] = (r, g, b, a)
        # Filter tiny isolated < 10px noise specks on atk_up (prevents stray hair highlights under sword blade!)
        if tool_mode == "atk_up":
            vis_fg = [[False] * HD_SIZE for _ in range(HD_SIZE)]
            for sy in range(HD_SIZE):
                for sx in range(HD_SIZE):
                    if not fg_core[sy][sx] or vis_fg[sy][sx]:
                        continue
                    comp: List[Tuple[int, int]] = []
                    fq: deque[Tuple[int, int]] = deque([(sx, sy)])
                    vis_fg[sy][sx] = True
                    while fq:
                        fx, fy = fq.popleft()
                        comp.append((fx, fy))
                        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            nx, ny = fx + ox, fy + oy
                            if 0 <= nx < HD_SIZE and 0 <= ny < HD_SIZE and fg_core[ny][nx] and not vis_fg[ny][nx]:
                                vis_fg[ny][nx] = True
                                fq.append((nx, ny))
                    if len(comp) < 16:
                        for fx, fy in comp:
                            fg_core[fy][fx] = False
                            fg_pixels.pop((fx, fy), None)
        # Preserve immediate dark outline hugging foreground tools/sword blade
        for y in range(1, HD_SIZE - 1):
            for x in range(1, HD_SIZE - 1):
                if fg_core[y][x]:
                    continue
                r, g, b, a = dst_fr[y][x]
                if a < 48 or max(r, g, b) > 75:
                    continue
                if any(fg_core[y + oy][x + ox] for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0), (0, -2), (0, 2))
                       if 0 <= x + ox < HD_SIZE and 0 <= y + oy < HD_SIZE):
                    fg_pixels[(x, y)] = (r, g, b, a)

    # 2. Erase old action head pixels (strictly protecting torso shirt/vest & any tool pixels!)
    def erase_max_y(x: int) -> int:
        dx = abs(x - dst_cx)
        if direction == "down":
            return 135 + dy_shift if dx <= 24 else (127 + dy_shift if dx <= 36 else 118 + dy_shift)
        if direction == "up":
            return 134 + dy_shift if dx <= 28 else (126 + dy_shift if dx <= 40 else 118 + dy_shift)
        # Side view: erase cleanly down to collar + 6 (stopping strictly before white shirt/navy vest!)
        base_c = max(126 + dy_shift, dst_collar_y + 6)
        return base_c if dx <= 36 else (120 + dy_shift)

    # Mark tool pixels (and their 2px dark outline) as protected from head erasure
    prot_tool = [[False] * HD_SIZE for _ in range(HD_SIZE)]
    if tool_mode != "none":
        tool_core = [[False] * HD_SIZE for _ in range(HD_SIZE)]
        for y in range(150):
            for x in range(HD_SIZE):
                r, g, b, a = out[y][x]
                if a >= 24 and _is_tool_pixel(r, g, b, x, y, dst_cx, tool_mode):
                    tool_core[y][x] = True
                    prot_tool[y][x] = True
        for y in range(2, 148):
            for x in range(2, HD_SIZE - 2):
                if tool_core[y][x]:
                    continue
                r, g, b, a = out[y][x]
                if a >= 24 and max(r, g, b) <= 85:
                    if any(tool_core[y + oy][x + ox] for oy in range(-2, 3) for ox in range(-2, 3)):
                        prot_tool[y][x] = True

    # Connected erase of old head from upper head center so stray outer spikes never peek behind ref_head
    erased = [[False] * HD_SIZE for _ in range(HD_SIZE)]
    eq: deque[Tuple[int, int]] = deque()
    for y in range(max(0, dst_top_y - 4), min(145, 114 + dy_shift)):
        for x in range(max(0, int(dst_cx - 72)), min(HD_SIZE, int(dst_cx + 73))):
            if out[y][x][3] >= 8 and not prot_tool[y][x]:
                erased[y][x] = True
                eq.append((x, y))
    while eq:
        x, y = eq.popleft()
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + ox, y + oy
            if not (0 <= nx < HD_SIZE and 0 <= ny < HD_SIZE) or erased[ny][nx] or prot_tool[ny][nx]:
                continue
            if ny > erase_max_y(nx) or abs(nx - dst_cx) > 74:
                continue
            r, g, b, a = out[ny][nx]
            if a < 8:
                continue
            if ny >= 110 + dy_shift and _is_torso_garment(r, g, b):
                continue
            erased[ny][nx] = True
            eq.append((nx, ny))

    for y in range(HD_SIZE):
        for x in range(HD_SIZE):
            if erased[y][x]:
                out[y][x] = EMP

    # 3. Alpha-composite canonical player_hd_walk head cleanly onto the neck/collar
    for y in range(HD_SIZE):
        ty = y + dy_shift
        if not (0 <= ty < HD_SIZE):
            continue
        for x in range(HD_SIZE):
            tx = x + dx_shift
            if not (0 <= tx < HD_SIZE):
                continue
            sr, sg, sb, sa = ref_head[y][x]
            if sa == 0:
                continue
            if sa >= 250 or out[ty][tx][3] == 0:
                out[ty][tx] = (sr, sg, sb, sa)
            else:
                dr, dg, db, da = out[ty][tx]
                af = sa / 255.0
                daf = da / 255.0
                oa = af + daf * (1.0 - af)
                if oa > 0:
                    out[ty][tx] = (
                        _clamp8((sr * af + dr * daf * (1.0 - af)) / oa),
                        _clamp8((sg * af + dg * daf * (1.0 - af)) / oa),
                        _clamp8((sb * af + db * daf * (1.0 - af)) / oa),
                        _clamp8(oa * 255.0),
                    )

    # 4. Re-layer foreground tool/sword/hand pixels cleanly ON TOP of the transplanted head
    for (fx, fy), px in fg_pixels.items():
        sr, sg, sb, sa = px
        if sa >= 240 or out[fy][fx][3] == 0:
            out[fy][fx] = px
        else:
            dr, dg, db, da = out[fy][fx]
            af = sa / 255.0
            daf = da / 255.0
            oa = af + daf * (1.0 - af)
            if oa > 0:
                out[fy][fx] = (
                    _clamp8((sr * af + dr * daf * (1.0 - af)) / oa),
                    _clamp8((sg * af + dg * daf * (1.0 - af)) / oa),
                    _clamp8((sb * af + db * daf * (1.0 - af)) / oa),
                    _clamp8(oa * 255.0),
                )

    return out


# ---------------------------------------------------------------------------
# 5. Utility Helpers (FX stripping, smooth stride bob, rod tip detection)
# ---------------------------------------------------------------------------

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


def shift_upper_bob_256(src: Frame, bob_px: int, sway_x: int = 0) -> Frame:
    """Smooth vertical stride/breathing bounce (keeping boots grounded) + optional subtle horizontal weight sway."""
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
    pts: List[Tuple[int, int]] = []
    for y in range(HD_SIZE):
        for x in range(HD_SIZE):
            r, g, b, a = fr[y][x]
            if a < 140:
                continue
            in_core = 88 <= x <= 168 and 36 <= y <= 245
            if in_core:
                continue
            if r >= 140 and g >= 95 and b < 115 and (r - b) >= 40:
                pts.append((x, y))
    if not pts:
        return (0.0, 0.0)
    best = max(pts, key=lambda p: (p[0] - 128) ** 2 + (p[1] - 150) ** 2)
    ox = round((best[0] - 128.0) / 8.0 * 2.0) / 2.0
    oy = round((best[1] - 128.0) / 8.0 * 2.0) / 2.0
    return (ox, oy)


# ---------------------------------------------------------------------------
# 6. Main Builder
# ---------------------------------------------------------------------------

def build_all_256() -> None:
    walk_raw = load_4x4_smooth(WALK_BMP, action_mode="walk")
    fish_raw = load_4x4_smooth(FISH_BMP, action_mode="fish")
    act_raw = load_4x4_smooth(ACT_BMP, action_mode="act")

    def mk(
        raw_grid: List[List[Frame]],
        sr: int,
        sc: int,
        flip: bool = False,
        kind: str = "walk",
        is_up: bool = False,
    ) -> Frame:
        tgt_h = TARGET_BODY_H_UP_256 if is_up else TARGET_BODY_H_256
        fitted = fit_player_cell_256(raw_grid[sr][sc], tgt_h, flip_h=flip)
        return harmonize_to_walk_palette_256(fitted, sheet_kind=kind, is_up=is_up)

    # 1. Master Reference 4x4 Walk Base (Idle, WalkA, WalkB, Pass) — 100% symmetric Left/Right & uniform warm skin!
    down_idle = mk(walk_raw, 0, 0, False, "walk", False)
    down_a = mk(walk_raw, 0, 1, False, "walk", False)
    down_b = mk(walk_raw, 0, 2, False, "walk", False)

    up_idle = mk(walk_raw, 1, 0, False, "walk", True)
    up_a = mk(walk_raw, 1, 1, False, "walk", True)
    up_b = mk(walk_raw, 1, 2, False, "walk", True)
    up_pass = mk(walk_raw, 1, 3, False, "walk", True)

    left_idle = mk(walk_raw, 2, 0, False, "walk", False)
    left_a = mk(walk_raw, 2, 1, True, "walk", False)
    left_b = mk(walk_raw, 2, 2, True, "walk", False)
    left_pass = mk(walk_raw, 2, 3, True, "walk", False)

    right_idle = mk(walk_raw, 2, 0, True, "walk", False)
    right_a = mk(walk_raw, 2, 1, False, "walk", False)
    right_b = mk(walk_raw, 2, 2, False, "walk", False)
    right_pass = mk(walk_raw, 2, 3, False, "walk", False)

    base_4x4: List[List[Frame]] = [
        [down_idle, down_a, down_b, down_idle],      # Down
        [up_idle, up_a, up_b, up_pass],              # Up
        [left_idle, left_a, left_b, left_pass],      # Left
        [right_idle, right_a, right_b, right_pass],  # Right
    ]

    # Extract pixel-clean canonical heads from player_hd_walk for seamless design unification
    ref_heads: Dict[int, Tuple[Frame, float, int, int]] = {
        0: extract_ref_head_256(down_idle, "down"),
        1: extract_ref_head_256(up_idle, "up"),
        2: extract_ref_head_256(left_idle, "left"),
        3: extract_ref_head_256(right_idle, "right"),
    }

    # 2. Build silky-smooth 8-frame walk sheet (player_hd_walk.png, 2048x1024)
    walk_8: List[List[Frame]] = []
    for r in range(4):
        f_idle, f_a, f_b, f_pass = base_4x4[r]
        sw = 2 if r in (0, 1) else 0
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

    # 3. Build full 14-column action sheet (player_hd.png, 3584x1024) with 100% symmetric Left/Right pose pairs!
    atk_map = [(0, 0, False), (1, 0, False), (3, 0, True), (3, 0, False)]
    hoe_w_map = [(0, 0, False), (1, 0, False), (3, 0, False), (3, 0, True)]
    hoe_s_map = [(0, 1, False), (1, 1, False), (2, 1, True), (2, 1, False)]   # 100% symmetric friendly row!
    wat_map = [(0, 2, False), (1, 2, False), (2, 2, True), (2, 2, False)]
    plt_map = [(0, 3, False), (1, 3, False), (2, 3, True), (2, 3, False)]
    fc_map = [(0, 1, False), (1, 1, False), (2, 1, True), (2, 1, False)]      # 100% symmetric over-shoulder cast!
    fw_map = [(0, 2, False), (1, 2, False), (2, 2, True), (2, 2, False)]
    fp_map = [(0, 3, False), (1, 3, False), (2, 3, True), (2, 3, False)]

    dir_names = ("down", "up", "left", "right")
    full_14: List[List[Frame]] = []
    print("=== MEASURED FISHING ROD TIP OFFSETS (32x32 world coords) ===")
    for r in range(4):
        dname = dir_names[r]
        is_up = r == 1
        ref_h, ref_cx, ref_top, ref_collar = ref_heads[r]
        idle_fr, walk_a, walk_b, _ = base_4x4[r]

        # Sword Attack: keep expressive focused combat face on Down/Side (100% palette & scale matched!),
        # and unify back-of-head silhouette on Up while keeping sword + cyan slash cleanly on top!
        atk_fr = mk(act_raw, *atk_map[r], "act", is_up)
        if is_up:
            atk_fr = transplant_head_256(atk_fr, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode="atk_up")

        # Hoe Windup: unify head to player_hd_walk while keeping hoe shaft/blade & raised hand intact
        hoe_w_mode = ("hoe_w_down", "hoe_w_up", "hoe_w_left", "hoe_w_right")[r]
        hoe_windup = mk(fish_raw, *hoe_w_map[r], "fish", is_up)
        hoe_windup = transplant_head_256(hoe_windup, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode=hoe_w_mode)

        # Hoe Strike: unify head to player_hd_walk (zero tools near head)
        hoe_strike = mk(act_raw, *hoe_s_map[r], "act", is_up)
        hoe_strike = transplant_head_256(hoe_strike, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode="none")

        # Watering: unify head to player_hd_walk (friendly smile instead of angry V-brows!)
        water_pour = mk(act_raw, *wat_map[r], "act", is_up)
        water_pour = transplant_head_256(water_pour, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode="none")
        water_tilt = shift_upper_bob_256(strip_detached_fx_256(water_pour), -3)

        # Planting: unify head to player_hd_walk (friendly smile instead of angry V-brows!)
        plant_sow = mk(act_raw, *plt_map[r], "act", is_up)
        for yy in range(140, HD_SIZE):
            for xx in range(HD_SIZE):
                rr, gg, bb, aa = plant_sow[yy][xx]
                if aa > 0 and bb > rr + 18 and gg >= 110 and (xx < 65 or xx > 195):
                    plant_sow[yy][xx] = EMP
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
        plant_sow = transplant_head_256(plant_sow, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode="none")
        plant_reach = shift_upper_bob_256(strip_detached_fx_256(plant_sow), -3)

        # Fishing Cast: unify head to player_hd_walk (keeping bamboo rod cleanly in front/behind!)
        fc_mode = "fish_cast_down" if r == 0 else ("fish_up" if is_up else "fish_cast_side")
        fish_cast = mk(fish_raw, *fc_map[r], "fish", is_up)
        fish_cast = transplant_head_256(fish_cast, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode=fc_mode)

        # Fishing Wait A & B: unify head to player_hd_walk + derive WaitB via smooth breathing bob (ZERO flicker!)
        fw_mode = "fish_up" if is_up else "none"
        fish_wait_a = mk(fish_raw, *fw_map[r], "fish", is_up)
        fish_wait_a = transplant_head_256(fish_wait_a, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode=fw_mode)
        fish_wait_b = shift_upper_bob_256(fish_wait_a, 6)

        # Fishing Pull: keep expressive gritting-teeth leaning pull on Down/Side (100% palette & scale matched!),
        # unify back-of-head silhouette on Up (strictly protecting bamboo rod!)
        fish_pull = mk(fish_raw, *fp_map[r], "fish", is_up)
        if is_up:
            fish_pull = transplant_head_256(fish_pull, ref_h, ref_cx, ref_top, ref_collar, dname, tool_mode="fish_up")

        for col_idx, fr_f in ((10, fish_cast), (11, fish_wait_a), (12, fish_wait_b), (13, fish_pull)):
            tip = detect_rod_tip_32(fr_f, r, col_idx)
            print(f"  {dname:5s} col {col_idx}: x={tip[0]:+5.1f}, y={tip[1]:+5.1f}")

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

    # Full 14-col overview (128x128 per cell)
    render_composite(full_14, os.path.join(SCRATCH_DIR, "diag_new_player_14cols_smooth.png"), cell_step=2)

    # Full 1:1 256x256 zoom strips per direction (Idle, Atk, HoeW, HoeS, Water, Plant, FCast, FWait, FPull)
    cols_pick = [0, 3, 4, 5, 7, 9, 10, 11, 13]
    for r, dname in enumerate(dir_names):
        render_composite([[full_14[r][c] for c in cols_pick]], os.path.join(SCRATCH_DIR, f"diag_zoom_{dname}.png"), cell_step=1)

    # 8-frame walk filmstrip preview
    render_composite(walk_8, os.path.join(SCRATCH_DIR, "diag_walk8_filmstrip.png"), cell_step=2)

    # Full 256x256 1:1 cast comparison: Player Idle, Player Water, Mira, Bram, Garrick
    _, _, mg = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_mira_hd.png"))
    _, _, brg = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_bram_hd.png"))
    _, _, gag = read_rgba_png(os.path.join("public", "assets", "sprites", "npc_garrick_hd.png"))
    c256 = lambda g, rr: [g[rr * 256 + y][0:256] for y in range(256)]
    cast_rows = [
        [full_14[r][0], full_14[r][7], c256(mg, r), c256(brg, r), c256(gag, r)]
        for r in range(4)
    ]
    render_composite(cast_rows, os.path.join(SCRATCH_DIR, "diag_cast_smooth_256_4dir.png"), cell_step=1)
    print("Saved smooth diagnostic sheets & 1:1 zoom strips.")


if __name__ == "__main__":
    build_all_256()
