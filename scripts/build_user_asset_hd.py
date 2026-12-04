"""Build unified 96x96 HD player spritesheets from the user's uploaded base sprite sheet
plus the matched 4x4 action sheet (katana slash, hoeing, watering, planting):
  - public/assets/sprites/player_hd.png      (1344x384, 14 cols x 4 rows)
  - public/assets/sprites/player_hd_walk.png (768x384,   8 cols x 4 rows)
"""
from __future__ import annotations

import math
import os
from collections import Counter, deque
from typing import Dict, List, Tuple

from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, clean_cell_bg, find_split_x, read_bmp, write_png
from scripts.hd_character_rig import EMP, HD_FRAME_SIZE, HERO_PALETTE, CelCanvas, save_sheet_and_preview

USER_PNG = r"C:\Users\AlmaasRH\.gemini\antigravity\brain\5ad42028-6c07-45f7-b313-1f5263361b9c\.user_uploaded\media_1796300598420_6a10a756.png"
ACTIONS_BMP = r"C:\Users\AlmaasRH\.gemini\antigravity\brain\5ad42028-6c07-45f7-b313-1f5263361b9c\scratch\user_actions_v3.bmp"
SCRATCH_DIR = r"C:\Users\AlmaasRH\.gemini\antigravity\brain\5ad42028-6c07-45f7-b313-1f5263361b9c\scratch"

OUT_HD_PNG = os.path.join("public", "assets", "sprites", "player_hd.png")
OUT_WALK_PNG = os.path.join("public", "assets", "sprites", "player_hd_walk.png")

TARGET_IDLE_H = 84
FOOT_BASE_Y = 91
OUTLINE_DARK: RGBA = (14, 11, 18, 255)
PAL = HERO_PALETTE

# Exact material swatches sampled from the user's Idle sprite so procedural arms & tools blend 1:1
U_METAL_SPEC: RGBA = (244, 248, 255, 255)
U_METAL_HI: RGBA = (214, 222, 232, 255)
U_METAL_M: RGBA = (144, 156, 174, 255)
U_METAL_SH: RGBA = (74, 84, 104, 255)

U_BLUE_HI: RGBA = (56, 98, 178, 255)
U_BLUE_M: RGBA = (42, 70, 134, 255)
U_BLUE_SH: RGBA = (24, 40, 82, 255)

U_RED_HI: RGBA = (178, 46, 48, 255)
U_RED_M: RGBA = (132, 34, 38, 255)
U_RED_SH: RGBA = (84, 20, 26, 255)

U_WRAP_HI: RGBA = (236, 240, 248, 255)
U_WRAP_M: RGBA = (176, 186, 202, 255)
U_WRAP_SH: RGBA = (108, 118, 136, 255)

U_SKIN_HI: RGBA = (250, 200, 148, 255)
U_SKIN_M: RGBA = (238, 166, 112, 255)
U_SKIN_SH: RGBA = (196, 120, 78, 255)

WOOD_HI: RGBA = (198, 138, 76, 255)
WOOD_M: RGBA = (142, 88, 42, 255)
WOOD_SH: RGBA = (84, 46, 20, 255)
ROD_HI: RGBA = (240, 194, 66, 255)
ROD_M: RGBA = (188, 132, 30, 255)
ROD_SH: RGBA = (120, 72, 20, 255)
TIP_RED: RGBA = (224, 62, 68, 255)

# Crisp pixel-art water & seed palettes (high readability on brown farm soil & grass)
WATER_DEEP: RGBA = (32, 114, 210, 255)
WATER_MID: RGBA = (76, 180, 252, 255)
WATER_HI: RGBA = (158, 230, 255, 255)
WATER_GLINT: RGBA = (232, 249, 255, 255)

SEED_HI: RGBA = (252, 224, 108, 255)
SEED_MID: RGBA = (214, 148, 46, 255)
SEED_RIM: RGBA = (92, 50, 16, 255)


def clone_fr(fr: Frame) -> Frame:
    return [row[:] for row in fr]


def find_alpha_split(vals: List[int], approx: int, rad: int = 75) -> int:
    best_i, best_v = approx, 10**9
    for i in range(max(10, approx - rad), min(len(vals) - 10, approx + rad)):
        if vals[i] < best_v:
            best_v, best_i = vals[i], i
            if best_v == 0:
                return i
    return best_i


def is_bright_neutral(px: RGBA, thresh: int = 230, max_diff: int = 26) -> bool:
    r, g, b, a = px
    return a > 0 and r >= thresh and g >= thresh and b >= thresh and (max(r, g, b) - min(r, g, b)) <= max_diff


def clean_action_pockets(cell: Frame, is_attack: bool, is_water: bool) -> None:
    """Clear trapped white background pockets between legs, inside slash arcs, or under watering can handles."""
    ch, cw = len(cell), len(cell[0])
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    if not pts_y:
        return
    min_y, max_y = min(pts_y), max(pts_y)
    bh = max(1, max_y - min_y + 1)

    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx] or not is_bright_neutral(cell[sy][sx]):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            touches_cyan = False
            touches_skin = False
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cw and 0 <= ny < ch):
                        continue
                    nr, ng, nb, na = cell[ny][nx]
                    if na > 0:
                        if nb > 175 and nr < 140:
                            touches_cyan = True
                        if nr > 190 and 115 <= ng <= 195 and nb < 150:
                            touches_skin = True
                    if not vis[ny][nx] and is_bright_neutral((nr, ng, nb, na)):
                        vis[ny][nx] = True
                        q.append((nx, ny))
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_y = (cy_avg - min_y) / bh
            in_leg = rel_y >= 0.72 and len(comp) >= 14
            in_slash = is_attack and touches_cyan and len(comp) >= 14
            in_handle = is_water and rel_y >= 0.54 and len(comp) >= 16 and not touches_skin
            in_loop = rel_y <= 0.56 and len(comp) >= 65 and not touches_skin
            if in_leg or in_slash or in_handle or in_loop:
                for x, y in comp:
                    cell[y][x] = EMP


def trim_white_fringe(cell: Frame, passes: int = 3) -> None:
    ch, cw = len(cell), len(cell[0])
    for _ in range(passes):
        to_clear: List[Tuple[int, int]] = []
        for y in range(ch):
            for x in range(cw):
                r, g, b, a = cell[y][x]
                if a == 0:
                    continue
                if r >= 188 and g >= 188 and b >= 188 and (max(r, g, b) - min(r, g, b)) <= 30:
                    if any(
                        0 <= x + dx < cw and 0 <= y + dy < ch and cell[y + dy][x + dx][3] == 0
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    ):
                        to_clear.append((x, y))
        if not to_clear:
            break
        for x, y in to_clear:
            cell[y][x] = EMP


def downsample_cell_96(
    cell: Frame,
    scale: float,
    alpha_thresh: int = 128,
    flip_h: bool = False,
    foot_y: int = FOOT_BASE_Y,
    keep_small_fx: bool = False,
) -> Frame:
    """Crisp dominant-cluster mode downsampling onto 96x96 with zero blurry halo."""
    ch, cw = len(cell), len(cell[0])
    pts = [(x, y) for y in range(ch) for x in range(cw) if cell[y][x][3] >= alpha_thresh]
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    if not pts:
        return out

    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    min_y, max_y = min(p[1] for p in pts), max(p[1] for p in pts)
    bw, bh = max_x - min_x + 1, max_y - min_y + 1

    eff_scale = min(scale, (HD_FRAME_SIZE - 2) / bw, (HD_FRAME_SIZE - 2) / bh)
    dw, dh = max(1, round(bw * eff_scale)), max(1, round(bh * eff_scale))
    ox = (HD_FRAME_SIZE - dw) // 2
    oy = foot_y - dh + 1

    for dy in range(dh):
        sy0 = min_y + int(dy / eff_scale)
        sy1 = min(max_y + 1, max(sy0 + 1, min_y + int((dy + 1) / eff_scale)))
        for dx in range(dw):
            sx0 = min_x + int(dx / eff_scale)
            sx1 = min(max_x + 1, max(sx0 + 1, min_x + int((dx + 1) / eff_scale)))
            tot = (sy1 - sy0) * (sx1 - sx0)
            op = [cell[sy][sx] for sy in range(sy0, sy1) for sx in range(sx0, sx1) if cell[sy][sx][3] >= alpha_thresh]
            min_cov = 3 if keep_small_fx else 2
            if not op or len(op) * min_cov < tot:
                continue
            buckets = Counter((p[0] // 22, p[1] // 22, p[2] // 22) for p in op)
            tb = buckets.most_common(1)[0][0]
            cl = [p for p in op if (p[0] // 22, p[1] // 22, p[2] // 22) == tb]
            rr = sum(p[0] for p in cl) // len(cl)
            gg = sum(p[1] for p in cl) // len(cl)
            bb = sum(p[2] for p in cl) // len(cl)
            tx = ox + (dw - 1 - dx if flip_h else dx)
            ty = oy + dy
            if 0 <= tx < HD_FRAME_SIZE and 0 <= ty < HD_FRAME_SIZE:
                out[ty][tx] = (rr, gg, bb, 255)
    return out


def find_head_cx(fr: Frame) -> float:
    """Locate character head horizontal center cleanly (ignoring wide sword arcs/ribbons/tools)."""
    # Find largest dark-hair / head component in upper half (y=4..42)
    h_xs: List[int] = []
    for y in range(6, 40):
        for x in range(HD_FRAME_SIZE):
            r, g, b, a = fr[y][x]
            if a == 0:
                continue
            # Exclude bright cyan slash arcs & yellow-tan floating tools
            is_cyan = b > 165 and r < 140
            if not is_cyan:
                h_xs.append(x)
    if not h_xs:
        return 47.5
    h_xs.sort()
    return (h_xs[len(h_xs) // 8] + h_xs[(len(h_xs) * 7) // 8]) * 0.5


def shift_frame(fr: Frame, dx: int, dy: int) -> Frame:
    if dx == 0 and dy == 0:
        return clone_fr(fr)
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(HD_FRAME_SIZE):
        ny = y + dy
        if not (0 <= ny < HD_FRAME_SIZE):
            continue
        for x in range(HD_FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < HD_FRAME_SIZE and fr[y][x][3] > 0:
                out[ny][nx] = fr[y][x]
    return out


def align_frame_to_ref(fr: Frame, target_cx: float = 47.5, foot_y: int = FOOT_BASE_Y, clamp_bounds: bool = True) -> Frame:
    pts = [(x, y) for y in range(HD_FRAME_SIZE) for x in range(HD_FRAME_SIZE) if fr[y][x][3] > 0]
    if not pts:
        return fr
    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    max_y = max(p[1] for p in pts)
    dx = round(target_cx - find_head_cx(fr))
    dy = foot_y - max_y
    if clamp_bounds:
        if min_x + dx < 1:
            dx = 1 - min_x
        if max_x + dx > HD_FRAME_SIZE - 2:
            dx = (HD_FRAME_SIZE - 2) - max_x
    return shift_frame(fr, dx, dy)


def align_by_boot_y(fr: Frame, target_cx: float = 47.5, foot_y: int = FOOT_BASE_Y) -> Frame:
    """Align action frame using boots (warm dark brown pixels) so falling droplets/seeds don't push feet upward."""
    boot_ys = [
        y
        for y in range(60, HD_FRAME_SIZE)
        for x in range(24, 72)
        if fr[y][x][3] > 0 and fr[y][x][0] > fr[y][x][2] + 8 and fr[y][x][0] < 155 and fr[y][x][1] < 115
    ]
    pts = [(x, y) for y in range(HD_FRAME_SIZE) for x in range(HD_FRAME_SIZE) if fr[y][x][3] > 0]
    if not pts:
        return fr
    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    cur_foot = max(boot_ys) + 1 if boot_ys else max(p[1] for p in pts)
    dx = round(target_cx - find_head_cx(fr))
    dy = foot_y - cur_foot
    if min_x + dx < 1:
        dx = 1 - min_x
    if max_x + dx > HD_FRAME_SIZE - 2:
        dx = (HD_FRAME_SIZE - 2) - max_x
    return shift_frame(fr, dx, dy)


def strip_tiny_dust(fr: Frame, max_px: int = 3, protect_fx: bool = False) -> Frame:
    if protect_fx:
        return fr
    out = clone_fr(fr)
    vis = [[False] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for sy in range(HD_FRAME_SIZE):
        for sx in range(HD_FRAME_SIZE):
            if vis[sy][sx] or out[sy][sx][3] == 0:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for ny in range(max(0, y - 1), min(HD_FRAME_SIZE, y + 2)):
                    for nx in range(max(0, x - 1), min(HD_FRAME_SIZE, x + 2)):
                        if not vis[ny][nx] and out[ny][nx][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) <= max_px:
                for x, y in comp:
                    out[y][x] = EMP
    return out


def strip_detached_fx(fr: Frame) -> Frame:
    """Strip small detached water droplets or scattered seeds (keeping main character + held tool intact)."""
    out = clone_fr(fr)
    vis = [[False] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    comps: List[List[Tuple[int, int]]] = []
    for sy in range(HD_FRAME_SIZE):
        for sx in range(HD_FRAME_SIZE):
            if vis[sy][sx] or out[sy][sx][3] == 0:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for ny in range(max(0, y - 1), min(HD_FRAME_SIZE, y + 2)):
                    for nx in range(max(0, x - 1), min(HD_FRAME_SIZE, x + 2)):
                        if not vis[ny][nx] and out[ny][nx][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            comps.append(comp)
    if not comps:
        return out
    largest = max(len(c) for c in comps)
    for comp in comps:
        if len(comp) < largest * 0.15:
            for x, y in comp:
                out[y][x] = EMP
    return out


def copy_ribbon_patch(src: Frame, dst: Frame, side: str) -> Frame:
    """Copy trailing crimson ribbon from src onto dst when a walk frame omits the trailing ribbon."""
    out = clone_fr(dst)
    x_range = range(56, 86) if side == "right" else range(10, 40)
    for y in range(32, 52):
        for x in x_range:
            if src[y][x][3] > 0 and out[y][x][3] == 0:
                out[y][x] = src[y][x]
    return out


def recolor_left_plant_sleeve(fr: Frame) -> Frame:
    """Recolor flipped Left-facing plant pose's silver shoulder/upper-arm into Idle-matched cobalt + crimson armband."""
    out = clone_fr(fr)
    # Shoulder & upper sleeve sit on right side of torso (x=47..63, y=45..60) when facing left
    for y in range(45, 61):
        for x in range(47, 63):
            r, g, b, a = out[y][x]
            if a == 0:
                continue
            if r < 42 and g < 42 and b < 50:
                continue
            if abs(r - g) <= 22 and b >= r - 8 and max(r, g, b) >= 75:
                lum = (r + g + b) / 3.0
                if 54 <= y <= 57:
                    if lum > 170:
                        out[y][x] = (172, 46, 48, 255)
                    elif lum > 115:
                        out[y][x] = (132, 34, 38, 255)
                    else:
                        out[y][x] = (88, 22, 26, 255)
                elif y < 54:
                    if lum > 175:
                        out[y][x] = (58, 100, 178, 255)
                    elif lum > 125:
                        out[y][x] = (42, 70, 136, 255)
                    else:
                        out[y][x] = (24, 42, 86, 255)
    # Clean dark smudge inside the left-facing white cheek bandage (x=43..47, y=43..47)
    bandage_px = [
        (44, 44, (236, 240, 248, 255)),
        (45, 44, (248, 250, 254, 255)),
        (46, 44, (236, 240, 248, 255)),
        (44, 45, (248, 250, 254, 255)),
        (45, 45, (248, 250, 254, 255)),
        (46, 45, (214, 220, 232, 255)),
        (43, 46, (236, 240, 248, 255)),
        (44, 46, (214, 220, 232, 255)),
        (45, 46, (186, 194, 210, 255)),
    ]
    for bx, by, col in bandage_px:
        out[by][bx] = col
    # Clean dark stray pixel below bandage on cheek (x=46, y=46) back to warm cheek skin
    if max(out[46][46][:3]) < 120:
        out[46][46] = (224, 152, 102, 255)
    if max(out[47][44][:3]) < 120:
        out[47][44] = (212, 140, 92, 255)
    return out


def _clamp8(v: float) -> int:
    return 0 if v < 0 else (255 if v > 255 else int(round(v)))


def harmonize_action_tone_to_idle(fr: Frame, row: int, kind: str) -> Frame:
    """Align action frame material tones (skin, amber eyes, cobalt jacket, crimson, boots, ink) 1:1 to Idle."""
    out = clone_fr(fr)
    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            r, g, b, a = out[y][x]
            if a == 0:
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = mx - mn

            # 1. Protect bright tool / FX hues
            if kind == "atk" and b >= 158 and g >= 132 and b >= r - 12:
                continue
            if kind == "water" and y >= 62 and b > r + 10 and g >= 104:
                # Keep sky-blue watering can vivid & clean
                if b > 145 and r < 145:
                    out[y][x] = (_clamp8(r - 4), _clamp8(g + 2), _clamp8(b + 8), 255)
                continue
            if kind == "plant" and y >= 54:
                # Protect green leaf emblem & warm burlap seed pouch
                if g > r + 6 and g > b + 12:
                    continue
                if r >= 115 and g >= 88 and b < 112 and (r - g) < 40 and (r - b) >= 24:
                    continue
            if kind == "hoe" and y >= 48 and (x <= 44 or x >= 52 or y >= 66):
                # Protect wooden hoe handle
                if 92 <= r <= 195 and 54 <= g <= 135 and b < 78 and (r - b) >= 34 and (r - g) <= 68:
                    continue

            # 2. Deep crisp dark ink outlines (eliminate lifted JPEG purple-grey)
            if mx <= 44 and sat <= 22:
                out[y][x] = (_clamp8(r * 0.68), _clamp8(g * 0.78), _clamp8(b * 0.68), 255)
                continue

            # 3. Charcoal hair & dark trousers
            if 44 < mx <= 92 and sat <= 24:
                out[y][x] = (r, _clamp8(g + 2), _clamp8(b + 3), 255)
                continue

            # 4. Luminous golden-amber eye iris (strictly inside face eye band on non-back views)
            if (
                row != 1
                and 36 <= y <= 45
                and 34 <= x <= 62
                and 105 <= r <= 208
                and 58 <= g <= 152
                and 18 <= b <= 74
                and (r - b) >= 72
                and (g - b) >= 22
                and (r - g) >= 22
            ):
                lum = max(0.0, min(1.0, (r - 118.0) / 76.0))
                out[y][x] = (
                    _clamp8(206 + 44 * lum),
                    _clamp8(124 + 68 * lum),
                    _clamp8(14 + 22 * (1.0 - lum)),
                    255,
                )
                continue

            # 5. Warm golden-peach skin & terracotta-peach skin shadow
            if r >= 166 and g >= 98 and r > g + 14 and r > b + 26 and b < 178:
                t = max(0.0, min(1.0, (r - 192.0) / 48.0))
                dr = 8.0 * (1.0 - t) + 7.0 * t
                dg = -14.0 * (1.0 - t) + 2.0 * t
                db = -32.0 * (1.0 - t) - 13.0 * t
                out[y][x] = (_clamp8(r + dr), _clamp8(g + dg), _clamp8(b + db), 255)
                continue

            # 6. Rich royal cobalt jacket
            if b > r + 16 and b > g + 4 and g < 142 and b >= 56:
                out[y][x] = (_clamp8(r - 9), _clamp8(g - 3), _clamp8(b + 13), 255)
                continue

            # 7. Deep saturated crimson headband / ribbon / armband
            if r > g + 34 and r > b + 34 and g < 105 and r < 228:
                out[y][x] = (_clamp8(r + 9), _clamp8(g - 11), _clamp8(b - 11), 255)
                continue

            # 8. Warm dark mahogany-chestnut boots & leather belt/strap
            if y >= 48 and r > b + 8 and r < 148 and g < 100 and b < 88:
                out[y][x] = (_clamp8(r - 4), _clamp8(g - 12), _clamp8(b - 9), 255)
                continue

    # 9. Clean stray outer bright-grey JPEG halo specks (never touching katana slash FX)
    if kind != "atk":
        to_clean: List[Tuple[int, int]] = []
        for y in range(1, HD_FRAME_SIZE - 1):
            for x in range(1, HD_FRAME_SIZE - 1):
                r, g, b, a = out[y][x]
                if a == 0:
                    continue
                if min(r, g, b) >= 158 and (max(r, g, b) - min(r, g, b)) <= 22:
                    # Preserve cheek bandage, silver pauldron/vambrace, and white wraps
                    in_bandage = 40 <= y <= 49 and 34 <= x <= 60
                    in_arm_metal = 48 <= y <= 76 and 25 <= x <= 72
                    if in_bandage or in_arm_metal:
                        continue
                    empty_n = sum(
                        1
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                        if out[y + dy][x + dx][3] == 0
                    )
                    if empty_n >= 2:
                        to_clean.append((x, y))
        for x, y in to_clean:
            out[y][x] = EMP

    return out


def _put_px(fr: Frame, x: int, y: int, col: RGBA) -> None:
    if 0 <= x < HD_FRAME_SIZE and 0 <= y < HD_FRAME_SIZE:
        fr[y][x] = col


def _paint_water_drop(fr: Frame, cx: int, cy: int, size: int = 2) -> None:
    """Paint a crisp pixel-art cyan droplet with deep aqua edge and bright sky core (zero white blob)."""
    if size <= 1:
        _put_px(fr, cx, cy, WATER_HI)
        _put_px(fr, cx, cy + 1, WATER_DEEP)
    elif size == 2:
        _put_px(fr, cx, cy - 1, WATER_HI)
        _put_px(fr, cx, cy, WATER_MID)
        _put_px(fr, cx + 1, cy, WATER_DEEP)
        _put_px(fr, cx, cy + 1, WATER_DEEP)
    else:
        _put_px(fr, cx, cy - 1, WATER_GLINT)
        _put_px(fr, cx - 1, cy, WATER_MID)
        _put_px(fr, cx, cy, WATER_HI)
        _put_px(fr, cx + 1, cy, WATER_DEEP)
        _put_px(fr, cx - 1, cy + 1, WATER_DEEP)
        _put_px(fr, cx, cy + 1, WATER_MID)
        _put_px(fr, cx + 1, cy + 1, WATER_DEEP)


def build_water_pair(water_raw: Frame, row: int) -> Tuple[Frame, Frame]:
    """Strip ragged white-halo JPEG water splash and build crisp animated (water_tilt, water_pour)."""
    clean = clone_fr(water_raw)
    # 1. Cleanly remove ragged JPEG water spray past each row's exact watering can nozzle
    if row == 0:
        for y in range(72, HD_FRAME_SIZE):
            for x in range(0, 33):
                r, g, b, a = clean[y][x]
                if a == 0:
                    continue
                is_spray = x <= 26 or y >= 81 or (x <= 29 and min(r, g, b) >= 165)
                if is_spray:
                    clean[y][x] = EMP
        # Crisp dark cap on spout tip edge
        for cy in (75, 76, 77, 78):
            if clean[cy][28][3] > 0 and clean[cy][27][3] == 0:
                clean[cy][27] = OUTLINE_DARK
        nx, ny, dir_x = 26, 77, -1
    elif row == 1:
        # Clear stray 1px floating speck on far right (x>=78, y<=65)
        for y in range(0, 68):
            for x in range(76, HD_FRAME_SIZE):
                clean[y][x] = EMP
        for y in range(72, HD_FRAME_SIZE):
            for x in range(79, HD_FRAME_SIZE):
                r, g, b, a = clean[y][x]
                if a == 0:
                    continue
                is_spray = x >= 86 or y >= 80 or (x >= 83 and min(r, g, b) >= 165)
                if is_spray:
                    clean[y][x] = EMP
        for cy in (74, 75, 76, 77):
            if clean[cy][84][3] > 0 and clean[cy][85][3] == 0:
                clean[cy][85] = OUTLINE_DARK
        nx, ny, dir_x = 86, 76, 1
    elif row == 2:
        for y in range(73, HD_FRAME_SIZE):
            for x in range(0, 26):
                r, g, b, a = clean[y][x]
                if a == 0:
                    continue
                is_spray = x <= 17 or y >= 84 or (x <= 20 and min(r, g, b) >= 165)
                if is_spray:
                    clean[y][x] = EMP
        for cy in (77, 78, 79, 80):
            if clean[cy][19][3] > 0 and clean[cy][18][3] == 0:
                clean[cy][18] = OUTLINE_DARK
        nx, ny, dir_x = 17, 79, -1
    else:
        # Clear stray 1px white speck at top-left (x<=28, y<=24)
        for y in range(0, 26):
            for x in range(0, 30):
                clean[y][x] = EMP
        for y in range(74, HD_FRAME_SIZE):
            for x in range(75, HD_FRAME_SIZE):
                r, g, b, a = clean[y][x]
                if a == 0:
                    continue
                is_spray = x >= 80 or y >= 83 or (x >= 77 and min(r, g, b) >= 165)
                if is_spray:
                    clean[y][x] = EMP
        for cy in (78, 79, 80, 81):
            if clean[cy][78][3] > 0 and clean[cy][79][3] == 0:
                clean[cy][79] = OUTLINE_DARK
        nx, ny, dir_x = 80, 79, 1

    clean = strip_detached_fx(clean)

    # 2. Col 6 (Water Tilt): subtle -1px poise + 2 tiny crisp start-beads just leaving nozzle
    tilt = shift_upper_bob(clean, clean, -1)
    _paint_water_drop(tilt, nx + dir_x * 2, ny, size=1)
    _paint_water_drop(tilt, nx + dir_x * 4, ny + 2, size=1)

    # 3. Col 7 (Water Pour): crisp multi-arc sparkling pixel-art water streams + ground splash
    pour = clone_fr(clean)
    # Connect stream cleanly at nozzle mouth
    _put_px(pour, nx, ny, WATER_HI)
    _put_px(pour, nx, ny + 1, WATER_MID)
    # Three diverging parabolic water jets emerging cleanly from the spout nozzle
    streams = [
        # (vx, vy0, g, steps, thickness)
        (dir_x * 0.85, 0.35, 0.14, 13, 2),
        (dir_x * 0.58, 0.62, 0.16, 12, 2),
        (dir_x * 0.30, 0.82, 0.17, 11, 1),
    ]
    for si, (vx, vy0, grav, steps, thick) in enumerate(streams):
        for t in range(1, steps + 1):
            px = round(nx + vx * t)
            py = round(ny + vy0 * t + 0.5 * grav * t * t)
            if py > 91:
                break
            # Break lower stream into crisp animated droplet dashes instead of solid chunk
            if t >= 7 and (t + si) % 3 == 0:
                continue
            if thick == 2:
                _put_px(pour, px, py, WATER_HI if t % 3 == 1 else WATER_MID)
                _put_px(pour, px - dir_x, py, WATER_DEEP)
                if t in (2, 5, 8):
                    _put_px(pour, px, py - 1, WATER_GLINT)
            else:
                _put_px(pour, px, py, WATER_MID if t % 2 == 0 else WATER_HI)
                _put_px(pour, px, py + 1, WATER_DEEP)

    # Crisp scattered outer droplets + subtle ground splash droplets around y=89..91
    _paint_water_drop(pour, nx + dir_x * 9, min(88, ny + 8), size=2)
    _paint_water_drop(pour, nx + dir_x * 11, min(90, ny + 11), size=1)
    _paint_water_drop(pour, nx + dir_x * 5, min(90, ny + 12), size=2)
    _paint_water_drop(pour, nx + dir_x * 2, min(91, ny + 13), size=1)
    # Tiny upward splash glint at soil contact
    _put_px(pour, nx + dir_x * 12, 90, WATER_GLINT)
    _put_px(pour, nx + dir_x * 8, 91, WATER_HI)
    _put_px(pour, nx + dir_x * 4, 91, WATER_MID)

    return tilt, pour


def _paint_seed(fr: Frame, x: int, y: int, large: bool = False) -> None:
    """Paint a crisp golden-amber grain seed with dark-brown shadow rim (zero white halo)."""
    _put_px(fr, x, y, SEED_HI)
    _put_px(fr, x + 1, y, SEED_MID)
    _put_px(fr, x, y + 1, SEED_MID)
    _put_px(fr, x + 1, y + 1, SEED_RIM)
    if large:
        _put_px(fr, x - 1, y + 1, SEED_RIM)
        _put_px(fr, x + 1, y - 1, SEED_HI)


def build_plant_pair(plant_raw: Frame, row: int) -> Tuple[Frame, Frame]:
    """Strip ragged pale-grey JPEG seed specks and build crisp animated (plant_reach, plant_sow)."""
    clean = strip_detached_fx(plant_raw)
    # On Row 0 (Down), also clean any pale-grey speck pixels stuck on/between trousers/boots below pouch
    if row == 0:
        for y in range(77, 92):
            for x in range(36, 60):
                r, g, b, a = clean[y][x]
                if a > 0 and min(r, g, b) >= 130 and (max(r, g, b) - min(r, g, b)) <= 35:
                    # Replace with transparent if surrounded by empty or boot outline if on boot edge
                    empty_n = sum(1 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)) if clean[y + dy][x + dx][3] == 0)
                    if empty_n >= 2:
                        clean[y][x] = EMP
                    else:
                        clean[y][x] = (34, 34, 44, 255)

    # Col 8 (Plant Reach): spotless raised poise ready to sow
    reach = shift_upper_bob(clean, clean, -1)

    # Col 9 (Plant Sow): crisp golden-amber seeds scattering cleanly toward the soil
    sow = clone_fr(clean)
    if row == 0:
        seeds = [(35, 78, True), (59, 79, False), (32, 84, False), (62, 85, True), (39, 89, False), (56, 89, False), (47, 91, True)]
    elif row == 1:
        seeds = [(82, 74, True), (86, 78, False), (80, 81, False), (88, 83, True), (83, 86, False), (90, 88, False)]
    elif row == 2:
        seeds = [(14, 74, True), (10, 78, False), (16, 81, False), (8, 83, True), (13, 86, False), (6, 88, False)]
    else:
        seeds = [(81, 74, True), (85, 78, False), (79, 81, False), (87, 83, True), (82, 86, False), (89, 88, False)]
    for sx, sy, lg in seeds:
        _paint_seed(sow, sx, sy, large=lg)

    return reach, sow


def shift_upper_bob(src: Frame, idle_ref: Frame, bob: int) -> Frame:
    """Apply subtle 1px vertical bounce on upper body while keeping boots grounded and waist seamless."""
    if bob == 0:
        return clone_fr(src)
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(69, HD_FRAME_SIZE):
        out[y] = src[y][:]
    if bob < 0:
        for y in range(65, 70):
            for x in range(30, 66):
                if idle_ref[y][x][3] > 0:
                    out[y][x] = idle_ref[y][x]
    for y in range(70):
        ny = y + bob
        if 0 <= ny < HD_FRAME_SIZE:
            for x in range(HD_FRAME_SIZE):
                if src[y][x][3] > 0:
                    out[ny][x] = src[y][x]
    return out


def crouch_clean(idle: Frame, dip: int) -> Frame:
    if dip == 0:
        return clone_fr(idle)
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(75, HD_FRAME_SIZE):
        out[y] = idle[y][:]
    if dip > 0:
        for step in range(dip + 1):
            for y in range(72, 76):
                ny = y + step
                if 0 <= ny < HD_FRAME_SIZE:
                    for x in range(HD_FRAME_SIZE):
                        if idle[y][x][3] > 0:
                            out[ny][x] = idle[y][x]
    else:
        for y in range(73, 76):
            for x in range(34, 62):
                if idle[y][x][3] > 0:
                    out[y][x] = idle[y][x]
    for y in range(76):
        ny = y + dip
        if 0 <= ny < HD_FRAME_SIZE:
            for x in range(HD_FRAME_SIZE):
                if idle[y][x][3] > 0:
                    out[ny][x] = idle[y][x]
    return out


def draw_posed_arm_and_tool(
    fr: Frame,
    row: int,
    cv: CelCanvas,
    sh: Tuple[float, float],
    el: Tuple[float, float],
    ha: Tuple[float, float],
    style_override: str | None = None,
) -> None:
    """Composite crisp pixel-art tool + posed arm matched 1:1 to user Idle palette."""
    style = style_override if style_override else ("bandage" if row == 2 else "silver")
    if style == "silver":
        cv.draw_shaded_taper(sh, el, 3.0, 2.5, U_METAL_HI, U_METAL_M, U_METAL_SH, tag="arm_silver", c_spec=U_METAL_SPEC)
        cv.draw_shaded_taper(el, ha, 2.5, 2.0, U_METAL_HI, U_METAL_M, U_METAL_SH, tag="arm_silver", c_spec=U_METAL_SPEC)
        cv.draw_ellipse_shaded(sh[0], sh[1], 3.9, 3.2, U_METAL_HI, U_METAL_M, U_METAL_SH, tag="armor")
    else:
        cv.draw_shaded_taper(sh, el, 2.8, 2.4, U_BLUE_HI, U_BLUE_M, U_BLUE_SH, tag="arm_blue")
        bx = sh[0] + (el[0] - sh[0]) * 0.50
        by = sh[1] + (el[1] - sh[1]) * 0.50
        cv.draw_shaded_taper((bx - 1.1, by - 0.5), (bx + 1.1, by + 0.5), 2.4, 2.4, U_RED_HI, U_RED_M, U_RED_SH, tag="armband")
        cv.draw_shaded_taper(el, ha, 2.4, 2.0, U_WRAP_HI, U_WRAP_M, U_WRAP_SH, tag="arm_wrap")
    cv.draw_ellipse_shaded(ha[0], ha[1], 2.4, 2.2, U_SKIN_HI, U_SKIN_M, U_SKIN_SH, tag="hand")

    cv.outline_silhouette(OUTLINE_DARK, skip_tags=("fx",))
    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            if cv.px[y][x][3] > 0:
                fr[y][x] = cv.px[y][x]


def clear_near_forearm_user(fr: Frame, row: int, side: str = "default") -> None:
    """Cleanly remove ENTIRE resting arm + fingertips at dip=0 (before crouch_clean) with ZERO leftover stubs."""
    BELT_M: RGBA = (102, 54, 34, 255)
    PANTS_D: RGBA = (32, 33, 44, 255)
    if row == 0 and side == "right":
        # Viewer-RIGHT arm on Row 0 (blue sleeve + red armband + white wrap + hand down to y=74)
        # Keep torso (x<=59), katana hilt/belt at x<=60, and katana scabbard below y=75!
        for y in range(51, 75):
            x_start = 60 if y < 70 else 61
            for x in range(x_start, 71):
                fr[y][x] = EMP
            if y < 69 and fr[y][59][3] > 0:
                fr[y][59] = OUTLINE_DARK
    elif row == 0:
        # Viewer-LEFT silver arm + hand down to y=75 (zero fingertips left behind!)
        for y in range(51, 75):
            for x in range(25, 35):
                fr[y][x] = EMP
            if y < 71 and fr[y][35][3] > 0:
                fr[y][35] = OUTLINE_DARK
    elif row == 1:
        # Viewer-RIGHT silver arm + hand down to y=75
        for y in range(51, 75):
            for x in range(61, 71):
                fr[y][x] = EMP
            if y < 71 and fr[y][60][3] > 0:
                fr[y][60] = OUTLINE_DARK
    elif row == 2:
        # Left profile: clear ENTIRE hanging near sleeve + wrap + hand (y=49..75, x=53..66)
        # Restore clean jacket back, belt, dark trousers with crisp dark outline; keep back boot/scabbard (y>=76)
        for y in range(49, 76):
            for x in range(53, 67):
                if y < 63 and x <= 55:
                    fr[y][x] = OUTLINE_DARK if x == 55 else (U_BLUE_M if x == 53 else U_BLUE_SH)
                elif 63 <= y < 67 and x <= 55:
                    fr[y][x] = OUTLINE_DARK if x == 55 else BELT_M
                elif 67 <= y < 74 and x <= 55:
                    fr[y][x] = OUTLINE_DARK if x == 55 else PANTS_D
                elif y == 74 and x <= 56:
                    fr[y][x] = OUTLINE_DARK if x == 56 else PANTS_D
                elif y == 75 and x <= 57:
                    if x == 57:
                        fr[y][x] = OUTLINE_DARK
                    elif fr[y][x][3] == 0 or fr[y][x][0] > 140:
                        fr[y][x] = PANTS_D
                else:
                    fr[y][x] = EMP
    else:
        # Right profile: keep upper silver pauldron (y<=53), clear ENTIRE lower vambrace + hand (y=54..74, x=30..42)
        # Use organic curved back-jacket edge (x=40 -> 39 -> 40) so there is zero straight notch
        for y in range(54, 74):
            edge_x = 40 if (y <= 57 or y >= 68) else 39
            for x in range(30, 42):
                if y < 63 and x >= edge_x:
                    fr[y][x] = OUTLINE_DARK if x == edge_x else (U_BLUE_SH if x == edge_x + 1 else U_BLUE_M)
                elif 63 <= y < 67 and x >= edge_x:
                    fr[y][x] = OUTLINE_DARK if x == edge_x else BELT_M
                elif 67 <= y < 74 and x >= edge_x:
                    fr[y][x] = OUTLINE_DARK if x == edge_x else PANTS_D
                else:
                    fr[y][x] = EMP
        # Clear any lingering tan hand pixels on y=73..74 at x=36..39 without touching blue/dark scabbard (x<=35, y>=74)
        for x in range(36, 40):
            r, g, b, a = fr[73][x]
            if a > 0 and r > 120:
                fr[73][x] = EMP
            r, g, b, a = fr[74][x]
            if a > 0 and r > 120:
                fr[74][x] = EMP


def build_hoe_windup(idle: Frame, row: int) -> Frame:
    """Col 4: Clean hoe windup pose leading naturally into Col 5 hoe strike (zero stubs, zero face overlap)."""
    base_clean = clone_fr(idle)
    clear_near_forearm_user(base_clean, row)
    fr = crouch_clean(base_clean, dip=-1)
    cv = CelCanvas(HD_FRAME_SIZE)

    def draw_hoe(hx: float, hy: float, tx: float, ty: float, side: int) -> None:
        # Warm wooden handle matching Col 5 hoe
        cv.draw_shaded_taper((hx - (tx - hx) * 0.16, hy - (ty - hy) * 0.16), (tx, ty), 1.5, 1.35, WOOD_HI, WOOD_M, WOOD_SH, tag="tool")
        vx, vy = tx - hx, ty - hy
        L = max(1.0, math.hypot(vx, vy))
        ux, uy = vx / L, vy / L
        nx, ny = -uy * side, ux * side
        # Iron collar socket + curved steel hoe blade matching Col 5 style
        bx0, by0 = tx - ux * 3.0, ty - uy * 3.0
        mid_x, mid_y = tx + nx * 6.5 - ux * 0.8, ty + ny * 6.5 - uy * 0.8
        tip_x, tip_y = tx + nx * 11.2 - ux * 3.0, ty + ny * 11.2 - uy * 3.0
        cv.draw_shaded_poly(
            [(tx, ty), (mid_x, mid_y), (tip_x, tip_y), (bx0 + nx * 6.5 - ux * 1.4, by0 + ny * 6.5 - uy * 1.4), (bx0, by0)],
            U_METAL_SPEC,
            U_METAL_M,
            U_METAL_SH,
            tag="tool",
        )
        cv.draw_ellipse_shaded(tx - ux * 1.2, ty - uy * 1.2, 2.0, 1.8, U_METAL_HI, U_METAL_M, U_METAL_SH, tag="tool")

    if row == 0:
        sh, el, ha = (32.5, 48.0), (28.0, 44.5), (29.5, 39.0)
        draw_hoe(ha[0], ha[1], 14.5, 17.0, 1)
    elif row == 1:
        sh, el, ha = (63.5, 48.0), (68.0, 44.5), (66.5, 39.0)
        draw_hoe(ha[0], ha[1], 81.5, 17.0, -1)
    elif row == 2:
        sh, el, ha = (54.0, 48.5), (58.5, 44.5), (57.0, 39.0)
        draw_hoe(ha[0], ha[1], 73.5, 17.0, -1)
    else:
        sh, el, ha = (41.0, 48.5), (36.5, 44.5), (38.0, 39.0)
        draw_hoe(ha[0], ha[1], 22.5, 17.0, 1)

    draw_posed_arm_and_tool(fr, row, cv, sh, el, ha)
    return fr


def build_fishing_cols(idle: Frame, row: int) -> List[Frame]:
    """Cols 10..13: Spotless fishing poses with exact PlayerActionVisuals rod-tip alignment & zero face crossing."""
    rod_tips: Dict[int, Dict[str, Tuple[float, float]]] = {
        0: {"cast": (79.5, 19.5), "wait_a": (79.5, 85.5), "wait_b": (79.5, 88.5), "pull": (82.5, 22.5)},
        1: {"cast": (85.5, 43.5), "wait_a": (70.5, 10.5), "wait_b": (70.5, 13.5), "pull": (85.5, 19.5)},
        2: {"cast": (70.5, 16.5), "wait_a": (1.5, 31.5), "wait_b": (1.5, 34.5), "pull": (7.5, 31.5)},
        3: {"cast": (22.5, 16.5), "wait_a": (91.5, 31.5), "wait_b": (91.5, 34.5), "pull": (85.5, 31.5)},
    }
    base_clean = clone_fr(idle)
    clear_near_forearm_user(base_clean, row, side="right" if row == 0 else "default")

    frames: List[Frame] = []
    for phase in ("cast", "wait_a", "wait_b", "pull"):
        dip = 2 if phase == "wait_b" else (1 if phase == "pull" else 0)
        fr = crouch_clean(base_clean, dip=dip)
        cv = CelCanvas(HD_FRAME_SIZE)
        tip = rod_tips[row][phase]
        style_ov: str | None = None

        if row == 0:
            # Hold rod in viewer-RIGHT arm (x~61) so rod never crosses hero's face/eyes!
            style_ov = "bandage"
            sh = (61.5, 49.0 + dip)
            if phase == "cast":
                el, ha = (64.5, 46.5), (64.0, 41.5)
            elif phase == "pull":
                el, ha = (64.5, 48.5 + dip), (64.5, 44.0 + dip)
            else:
                el, ha = (63.5, 54.0 + dip), (62.0, 59.5 + dip)
        elif row == 1:
            sh = (63.0, 49.0 + dip)
            if phase == "cast":
                el, ha = (65.5, 47.0), (65.5, 43.0)
            elif phase == "pull":
                el, ha = (65.0, 47.5 + dip), (65.5, 42.5 + dip)
            else:
                el, ha = (65.0, 51.0 + dip), (64.0, 47.0 + dip)
        elif row == 2:
            sh = (54.0, 49.5 + dip)
            if phase == "cast":
                el, ha = (58.5, 46.5), (57.5, 41.5)
            elif phase == "pull":
                el, ha = (47.5, 52.0 + dip), (42.5, 48.5 + dip)
            else:
                el, ha = (46.5, 53.5 + dip), (38.5, 53.0 + dip)
        else:
            sh = (41.0, 49.5 + dip)
            if phase == "cast":
                el, ha = (36.5, 46.5), (37.5, 41.5)
            elif phase == "pull":
                el, ha = (47.5, 52.0 + dip), (52.5, 48.5 + dip)
            else:
                el, ha = (48.5, 53.5 + dip), (56.5, 53.0 + dip)

        if row == 0 and phase in ("wait_a", "wait_b"):
            # Downward-pointing rod bends gently outward instead of sharp upward kink
            mid_x = ha[0] + (tip[0] - ha[0]) * 0.56
            mid_y = ha[1] + (tip[1] - ha[1]) * 0.46
        else:
            mid_x = (ha[0] + tip[0]) * 0.52
            mid_y = (ha[1] + tip[1]) * 0.5 - (3.5 if phase in ("wait_a", "wait_b", "pull") else 1.5)
        cv.draw_shaded_taper(ha, (mid_x, mid_y), 1.35, 1.05, ROD_HI, ROD_M, ROD_SH, tag="tool")
        cv.draw_shaded_taper((mid_x, mid_y), tip, 1.05, 0.85, ROD_HI, ROD_M, ROD_SH, tag="tool")
        gx = ha[0] + (tip[0] - ha[0]) * 0.14
        gy = ha[1] + (tip[1] - ha[1]) * 0.14
        cv.draw_shaded_taper(ha, (gx, gy), 1.7, 1.6, WOOD_HI, WOOD_M, WOOD_SH, tag="tool")
        cv.draw_ellipse_shaded(gx + 0.8, gy + 1.4, 1.4, 1.4, U_METAL_SPEC, U_METAL_M, U_METAL_SH, tag="tool")
        cv.draw_ellipse_shaded(tip[0], tip[1], 1.35, 1.35, TIP_RED, U_RED_M, U_RED_SH, tag="tool")
        draw_posed_arm_and_tool(fr, row, cv, sh, el, ha, style_override=style_ov)
        frames.append(fr)
    return frames


def load_user_base_grid() -> List[List[Frame]]:
    """Load user's uploaded transparent 4x4 PNG and sort cleanly into [Down, Up, Left, Right] x 4 frames."""
    w, h, g = read_rgba_png(USER_PNG)
    col_cnt = [sum(1 for y in range(h) if g[y][x][3] > 60) for x in range(w)]
    row_cnt = [sum(1 for x in range(w) if g[y][x][3] > 60) for y in range(h)]
    xs = [0, find_alpha_split(col_cnt, 310), find_alpha_split(col_cnt, 505), find_alpha_split(col_cnt, 700), w]
    ys = [0, find_alpha_split(row_cnt, 238), find_alpha_split(row_cnt, 477), find_alpha_split(row_cnt, 707), h]

    def crop(r: int, c: int) -> Frame:
        return [g[y][xs[c] : xs[c + 1]] for y in range(ys[r], ys[r + 1])]

    raw = [[crop(r, c) for c in range(4)] for r in range(4)]

    # Sort cells into canonical rows: Down, Up, Left (True 3D bandage), Right (True 3D silver pauldron)
    sorted_raw = [
        [raw[0][0], raw[0][1], raw[0][2], raw[0][3]],  # Down: idle, idle_b, step_L, step_R
        [raw[1][0], raw[1][1], raw[1][2], raw[1][3]],  # Up:   idle, idle_b, step_L, step_R
        [raw[3][0], raw[2][0], raw[2][1], raw[2][2]],  # Left: idle_katana, stride_A, stride_A2, stride_B
        [raw[3][1], raw[2][3], raw[3][2], raw[3][3]],  # Right: idle_near, stride_A, stride_B, stride_katana
    ]

    out_rows: List[List[Frame]] = []
    for r in range(4):
        pts_y = [y for y in range(len(sorted_raw[r][0])) for x in range(len(sorted_raw[r][0][0])) if sorted_raw[r][0][y][x][3] >= 128]
        row_scale = TARGET_IDLE_H / max(1, (max(pts_y) - min(pts_y) + 1))
        frames = [
            strip_tiny_dust(align_frame_to_ref(downsample_cell_96(cell, row_scale, alpha_thresh=128)))
            for cell in sorted_raw[r]
        ]
        # Restore trailing crimson ribbon onto the walk frames that omitted it
        if r == 0:
            frames[2] = copy_ribbon_patch(frames[0], frames[2], side="right")
        elif r == 2:
            frames[3] = copy_ribbon_patch(frames[1], frames[3], side="right")
        elif r == 3:
            frames[2] = copy_ribbon_patch(frames[0], frames[2], side="left")
        out_rows.append(frames)
    return out_rows


def find_row_split_x(grid: List[List[RGBA]], y0: int, y1: int, approx_x: int, rad: int = 85) -> int:
    """Find cleanest pure-white vertical separator strictly within one row band [y0..y1)."""
    w = len(grid[0])
    best_x = approx_x
    best_score = 10**9
    for x in range(max(10, approx_x - rad), min(w - 10, approx_x + rad)):
        non_bg = 0
        for y in range(y0, y1):
            r, g, b, _ = grid[y][x]
            if not (r >= 232 and g >= 232 and b >= 232 and (max(r, g, b) - min(r, g, b)) <= 22):
                non_bg += 1
        if non_bg < best_score:
            best_score = non_bg
            best_x = x
            if non_bg == 0:
                # Prefer middle of white corridor rather than hugging left edge of next sprite
                end_x = x
                while end_x + 1 < min(w - 10, approx_x + rad):
                    nxt_non = sum(
                        1
                        for y in range(y0, y1)
                        if not (
                            grid[y][end_x + 1][0] >= 232
                            and grid[y][end_x + 1][1] >= 232
                            and grid[y][end_x + 1][2] >= 232
                            and (max(grid[y][end_x + 1][:3]) - min(grid[y][end_x + 1][:3])) <= 22
                        )
                    )
                    if nxt_non > 0:
                        break
                    end_x += 1
                return (x + end_x) // 2
    return best_x


def load_action_grid() -> List[List[Frame]]:
    """Load generated 4x4 action sheet (Katana Slash, Hoe Strike, Water Pour, Plant Sow) with per-row splits."""
    w, h, grid = read_bmp(ACTIONS_BMP)
    ys = [0, find_split_y(grid, w, h, 240), find_split_y(grid, w, h, 480), find_split_y(grid, w, h, 720), h]

    out_rows: List[List[Frame]] = []
    for r in range(4):
        y0, y1 = ys[r], ys[r + 1]
        # Per-row vertical cuts cleanly isolate left/right water sprays & ribbon tips!
        approx_xs = (
            (310, 495, 705)
            if r in (0, 2)
            else (310, 540, 745)
        )
        xs = [0, find_row_split_x(grid, y0, y1, approx_xs[0]), find_row_split_x(grid, y0, y1, approx_xs[1]), find_row_split_x(grid, y0, y1, approx_xs[2]), w]

        row_cells: List[Frame] = []
        for c in range(4):
            cx0, cx1 = xs[c], xs[c + 1]
            # For Row 1 & Row 3 Watering (c==2), capture lower-right splash extending beneath Col 3's ribbon!
            if r in (1, 3) and c == 2:
                ext_x1 = min(w, cx1 + 42)
                cell = clean_cell_bg(grid, cx0, y0, ext_x1 - cx0, y1 - y0)
                # Clear upper-right portion (y < 60% of row) past original split so Col 3's ribbon never enters
                cut_x = cx1 - cx0
                cut_y = int((y1 - y0) * 0.62)
                for yy in range(cut_y):
                    for xx in range(cut_x, len(cell[0])):
                        cell[yy][xx] = EMP
            else:
                cell = clean_cell_bg(grid, cx0, y0, cx1 - cx0, y1 - y0)
            clean_action_pockets(cell, is_attack=(c == 0), is_water=(c == 2))
            trim_white_fringe(cell, passes=3)
            row_cells.append(cell)

        ref_cell = row_cells[1]
        ys_ref = [y for y in range(len(ref_cell)) for x in range(len(ref_cell[0])) if ref_cell[y][x][3] > 0]
        row_scale = TARGET_IDLE_H / max(1, (max(ys_ref) - min(ys_ref) + 1))

        row_96: List[Frame] = []
        for c in range(4):
            flip_h = (r == 2 and c == 3) or (r == 3 and c == 0)
            keep_fx = c in (0, 2, 3)
            ds = downsample_cell_96(row_cells[c], row_scale, alpha_thresh=128, flip_h=flip_h, keep_small_fx=keep_fx)
            if c in (2, 3):
                aligned = align_by_boot_y(ds)
            else:
                aligned = align_frame_to_ref(ds)
            if r in (1, 3) and c == 3:
                # Clear ONLY detached leaked water droplets on far bottom-left (x < 34, y >= 68), keeping body & right-side seeds 100% intact
                vis = [[False] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
                for sy in range(HD_FRAME_SIZE):
                    for sx in range(HD_FRAME_SIZE):
                        if vis[sy][sx] or aligned[sy][sx][3] == 0:
                            continue
                        comp: List[Tuple[int, int]] = []
                        q: deque[Tuple[int, int]] = deque([(sx, sy)])
                        vis[sy][sx] = True
                        while q:
                            x, y = q.popleft()
                            comp.append((x, y))
                            for ny in range(max(0, y - 1), min(HD_FRAME_SIZE, y + 2)):
                                for nx in range(max(0, x - 1), min(HD_FRAME_SIZE, x + 2)):
                                    if not vis[ny][nx] and aligned[ny][nx][3] > 0:
                                        vis[ny][nx] = True
                                        q.append((nx, ny))
                        if len(comp) < 260 and max(p[0] for p in comp) < 36 and min(p[1] for p in comp) >= 60:
                            for x, y in comp:
                                aligned[y][x] = EMP
            if r == 2 and c == 3:
                aligned = recolor_left_plant_sleeve(aligned)
            if r == 0 and c == 0:
                # Clear stray white/cyan slash-floor speck between boots (y>=87, x=40..62)
                for yy in range(87, HD_FRAME_SIZE):
                    for xx in range(40, 62):
                        if aligned[yy][xx][3] > 0 and min(aligned[yy][xx][:3]) > 155:
                            aligned[yy][xx] = EMP
            if c == 1:
                aligned = strip_detached_fx(aligned)
            kind = ("atk", "hoe", "water", "plant")[c]
            aligned = harmonize_action_tone_to_idle(aligned, r, kind)
            row_96.append(aligned)
        out_rows.append(row_96)
    return out_rows


def build_walk_8_from_user(base: List[List[Frame]]) -> List[List[Frame]]:
    """Build smooth 8-frame walk cycle directly from the user's real pixel-art frames (max 1px vertical bob)."""
    walk_rows: List[List[Frame]] = []
    for r in range(4):
        f_idle0, f_idle1, f_s1, f_s2 = base[r]
        if r in (0, 1):
            # Down & Up: 0=idle, 1=idle_b, 2=step_L, 3=step_R
            seq = [
                shift_upper_bob(f_s1, f_idle0, 0),
                shift_upper_bob(f_s1, f_idle0, 1),
                shift_upper_bob(f_idle0, f_idle0, 0),
                shift_upper_bob(f_idle1, f_idle0, -1),
                shift_upper_bob(f_s2, f_idle0, 0),
                shift_upper_bob(f_s2, f_idle0, 1),
                shift_upper_bob(f_idle1, f_idle0, 0),
                shift_upper_bob(f_idle0, f_idle0, -1),
            ]
        elif r == 2:
            # Left: 0=idle_katana(3,0), 1=strideA(2,0), 2=strideA2(2,1), 3=strideB(2,2)+ribbon
            seq = [
                shift_upper_bob(f_idle1, f_idle0, 0),
                shift_upper_bob(f_s1, f_idle0, 1),
                shift_upper_bob(f_idle0, f_idle0, 0),
                shift_upper_bob(f_idle0, f_idle0, -1),
                shift_upper_bob(f_s2, f_idle0, 0),
                shift_upper_bob(f_s2, f_idle0, 1),
                shift_upper_bob(f_idle0, f_idle0, 0),
                shift_upper_bob(f_idle1, f_idle0, -1),
            ]
        else:
            # Right: 0=stride/idle(3,1), 1=strideA(2,3), 2=strideB(3,2)+ribbon, 3=stride_katana(3,3)
            seq = [
                shift_upper_bob(f_idle1, f_idle0, 0),
                shift_upper_bob(f_idle1, f_idle0, 1),
                shift_upper_bob(f_idle0, f_idle0, 0),
                shift_upper_bob(f_s2, f_idle0, -1),
                shift_upper_bob(f_s1, f_idle0, 0),
                shift_upper_bob(f_s1, f_idle0, 1),
                shift_upper_bob(f_s2, f_idle0, 0),
                shift_upper_bob(f_idle0, f_idle0, -1),
            ]
        walk_rows.append(seq)
    return walk_rows


def build_all() -> None:
    base = load_user_base_grid()
    actions = load_action_grid()
    walk_8 = build_walk_8_from_user(base)

    full_14: List[List[Frame]] = []
    for r in range(4):
        if r in (0, 1):
            idle_fr, walk_a, walk_b = base[r][0], base[r][2], base[r][3]
        elif r == 2:
            idle_fr, walk_a, walk_b = base[r][0], base[r][1], base[r][3]
        else:
            idle_fr, walk_a, walk_b = base[r][3], base[r][1], base[r][2]

        atk_fr = actions[r][0]
        hoe_strike = actions[r][1]
        hoe_windup = build_hoe_windup(idle_fr, r)

        water_tilt, water_pour = build_water_pair(actions[r][2], r)
        plant_reach, plant_sow = build_plant_pair(actions[r][3], r)

        fish_4 = build_fishing_cols(idle_fr, r)

        row_14 = [
            idle_fr,
            walk_a,
            walk_b,
            atk_fr,
            hoe_windup,
            hoe_strike,
            water_tilt,
            water_pour,
            plant_reach,
            plant_sow,
            *fish_4,
        ]
        assert len(row_14) == 14
        full_14.append(row_14)

    save_sheet_and_preview(
        full_14,
        OUT_HD_PNG,
        os.path.join(SCRATCH_DIR, "user_final_player_hd_preview.png"),
        preview_scale=2,
    )
    save_sheet_and_preview(
        walk_8,
        OUT_WALK_PNG,
        os.path.join(SCRATCH_DIR, "user_final_player_hd_walk_preview.png"),
        preview_scale=2,
    )
    # Also save 3x zoom of all generated action poses (Cols 3, 5, 7, 9) for crisp inspection
    action_zoom = [[full_14[r][c] for c in (0, 3, 5, 7, 9)] for r in range(4)]
    save_sheet_and_preview(
        action_zoom,
        os.path.join(SCRATCH_DIR, "user_actions_check_raw.png"),
        os.path.join(SCRATCH_DIR, "user_actions_check_3x.png"),
        preview_scale=3,
    )
    print(f"Wrote {OUT_HD_PNG} (1344x384) and {OUT_WALK_PNG} (768x384)")


if __name__ == "__main__":
    build_all()
