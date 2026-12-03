"""Generate crisp 96x96 HD 2D anime hero spritesheet prototype (player_hd.png)."""
from __future__ import annotations

import math
import os
from collections import Counter, deque
from typing import Dict, List, Tuple

from scripts.extract_npc_sheets import Frame, clean_cell_bg, find_split_y
from scripts.extract_sprites import RGBA, find_split_x, read_bmp, write_png
from scripts.polish_hero_v2 import clean_downsampled_slash_pockets, clean_hero_pockets, is_red_ribbon_px

SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"
HERO_BMP = os.path.join(SCRATCH_DIR, "hero_fixed.bmp")
AVATAR_BMP = os.path.join(SCRATCH_DIR, "avatar_hero.bmp")
CORE_HD_PNG = os.path.join(SCRATCH_DIR, "hero_hd_core_4x4.png")
CORE_PREVIEW = os.path.join(SCRATCH_DIR, "hero_hd_core_preview.png")

FRAME_SIZE = 96
FOOT_BASE_Y = 91


def eq_col(a: RGBA, b: RGBA, tol: int = 24) -> bool:
    if a[3] == 0 and b[3] == 0:
        return True
    if a[3] == 0 or b[3] == 0:
        return False
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) <= tol


def scale2x_epx(src: Frame) -> Frame:
    """Classic Eric's Pixel Expansion (EPX / Scale2x) turning jagged 90-deg corners into smooth diagonals."""
    h = len(src)
    w = len(src[0])
    out: Frame = [[(0, 0, 0, 0)] * (w * 2) for _ in range(h * 2)]

    def px(x: int, y: int) -> RGBA:
        if 0 <= x < w and 0 <= y < h:
            return src[y][x]
        return (0, 0, 0, 0)

    for y in range(h):
        for x in range(w):
            P = px(x, y)
            A = px(x, y - 1)
            B = px(x + 1, y)
            C = px(x - 1, y)
            D = px(x, y + 1)
            p1, p2, p3, p4 = P, P, P, P
            if not eq_col(C, B) and not eq_col(A, D):
                if eq_col(C, A):
                    p1 = A
                if eq_col(A, B):
                    p2 = B
                if eq_col(C, D):
                    p3 = C
                if eq_col(D, B):
                    p4 = D
            ox, oy = x * 2, y * 2
            out[oy][ox] = p1
            out[oy][ox + 1] = p2
            out[oy + 1][ox] = p3
            out[oy + 1][ox + 1] = p4
    return out


def extract_clean_native_grid(cell: Frame, pitch_x: float, pitch_y: float) -> Frame:
    """Sample clean color-mode pixels from upscaled JPEG/BMP cell at native virtual grid pitch."""
    ch = len(cell)
    cw = len(cell[0])
    pts = [(x, y) for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    if not pts:
        return [[(0, 0, 0, 0)]]
    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    min_y, max_y = min(p[1] for p in pts), max(p[1] for p in pts)

    nw = max(1, int(math.ceil((max_x - min_x + 1) / pitch_x)) + 2)
    nh = max(1, int(math.ceil((max_y - min_y + 1) / pitch_y)) + 2)
    out: Frame = [[(0, 0, 0, 0)] * nw for _ in range(nh)]

    for ny in range(nh - 2):
        sy0 = min(max_y, max(min_y, int(round(min_y + ny * pitch_y))))
        sy1 = min(max_y + 1, max(sy0 + 1, int(round(min_y + (ny + 1) * pitch_y))))
        for nx in range(nw - 2):
            sx0 = min(max_x, max(min_x, int(round(min_x + nx * pitch_x))))
            sx1 = min(max_x + 1, max(sx0 + 1, int(round(min_x + (nx + 1) * pitch_x))))
            cx = min(cw - 1, (sx0 + sx1) // 2)
            cy = min(ch - 1, (sy0 + sy1) // 2)
            c = cell[cy][cx]
            if c[3] > 0:
                out[ny + 1][nx + 1] = c
            else:
                opaque = [cell[yy][xx] for yy in range(sy0, sy1) for xx in range(sx0, sx1) if cell[yy][xx][3] > 0]
                if len(opaque) * 2 >= (sy1 - sy0) * (sx1 - sx0):
                    # Quantize slightly to pick true center color
                    out[ny + 1][nx + 1] = opaque[len(opaque) // 2]
    return out


def resample_premultiplied(src: Frame, dw: int, dh: int) -> Frame:
    """High-quality area-averaged premultiplied alpha resampling for smooth anti-aliased cel curves."""
    sh = len(src)
    sw = len(src[0])
    out: Frame = [[(0, 0, 0, 0)] * dw for _ in range(dh)]
    sx_ratio = sw / dw
    sy_ratio = sh / dh

    for dy in range(dh):
        y0f = dy * sy_ratio
        y1f = (dy + 1) * sy_ratio
        y0i = max(0, int(math.floor(y0f)))
        y1i = min(sh - 1, int(math.floor(y1f - 1e-6)))
        for dx in range(dw):
            x0f = dx * sx_ratio
            x1f = (dx + 1) * sx_ratio
            x0i = max(0, int(math.floor(x0f)))
            x1i = min(sw - 1, int(math.floor(x1f - 1e-6)))
            ar = ag = ab = aa = tot_w = 0.0
            for sy in range(y0i, y1i + 1):
                wy = min(y1f, sy + 1.0) - max(y0f, float(sy))
                if wy <= 0:
                    continue
                for sx in range(x0i, x1i + 1):
                    wx = min(x1f, sx + 1.0) - max(x0f, float(sx))
                    if wx <= 0:
                        continue
                    w = wx * wy
                    r, g, b, a = src[sy][sx]
                    af = a / 255.0
                    ar += r * af * w
                    ag += g * af * w
                    ab += b * af * w
                    aa += a * w
                    tot_w += w
            if tot_w <= 0 or aa <= 0:
                continue
            avg_a = aa / tot_w
            if avg_a < 28:
                out[dy][dx] = (0, 0, 0, 0)
            else:
                # Slight alpha boost keeps cel outlines crisp while anti-aliasing boundary curves smoothly
                a_out = min(255, int(round(avg_a * 1.15))) if avg_a < 220 else 255
                af_sum = aa / 255.0
                r_out = max(0, min(255, int(round(ar / af_sum))))
                g_out = max(0, min(255, int(round(ag / af_sum))))
                b_out = max(0, min(255, int(round(ab / af_sum))))
                out[dy][dx] = (r_out, g_out, b_out, a_out)
    return out


def crop_non_empty(fr: Frame) -> Frame:
    h, w = len(fr), len(fr[0])
    pts = [(x, y) for y in range(h) for x in range(w) if fr[y][x][3] > 0]
    if not pts:
        return fr
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    return [fr[y][x0 : x1 + 1] for y in range(y0, y1 + 1)]


def place_in_frame(sprite: Frame, target_size: int = FRAME_SIZE, foot_y: int = FOOT_BASE_Y, x_shift: int = 0) -> Frame:
    sh, sw = len(sprite), len(sprite[0])
    out: Frame = [[(0, 0, 0, 0)] * target_size for _ in range(target_size)]
    ox = (target_size - sw) // 2 + x_shift
    oy = foot_y - sh + 1
    for y in range(sh):
        ty = oy + y
        if not (0 <= ty < target_size):
            continue
        for x in range(sw):
            tx = ox + x
            if 0 <= tx < target_size and sprite[y][x][3] > 0:
                out[ty][tx] = sprite[y][x]
    return out


def align_by_torso_center(ref: Frame, target: Frame) -> Frame:
    """Shift target horizontally so its head/torso aligns smoothly with ref centered frame."""
    ref_xs = [x for y in range(18, 48) for x in range(FRAME_SIZE) if ref[y][x][3] > 40]
    tgt_xs = [x for y in range(18, 48) for x in range(FRAME_SIZE) if target[y][x][3] > 40]
    if not ref_xs or not tgt_xs:
        return target
    dx = round((min(ref_xs) + max(ref_xs)) / 2 - (min(tgt_xs) + max(tgt_xs)) / 2)
    if dx == 0:
        return target
    out: Frame = [[(0, 0, 0, 0)] * FRAME_SIZE for _ in range(FRAME_SIZE)]
    for y in range(FRAME_SIZE):
        for x in range(FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < FRAME_SIZE:
                out[y][nx] = target[y][x]
    return out


def extract_avatar_head_hd(target_h: int = 37) -> Frame:
    """Extract clean anime head strictly above jawline outline from avatar_hero.bmp."""
    w, h, grid = read_bmp(AVATAR_BMP)
    bg = [[False] * w for _ in range(h)]
    q: deque[Tuple[int, int]] = deque()

    def is_nav_bg(px: RGBA) -> bool:
        r, g, b, _ = px
        return abs(r - 25) <= 22 and abs(g - 37) <= 22 and abs(b - 53) <= 22

    for x in range(w):
        for y in (0, h - 1):
            if is_nav_bg(grid[y][x]):
                bg[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not bg[y][x] and is_nav_bg(grid[y][x]):
                bg[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx] and is_nav_bg(grid[ny][nx]):
                bg[ny][nx] = True
                q.append((nx, ny))

    # Build tight anime jawline contour peaking cleanly at chin tip (518, 480)
    head_rgba: Frame = [[(0, 0, 0, 0)] * w for _ in range(486)]
    for y in range(484):
        for x in range(w):
            if bg[y][x]:
                continue
            r, g, b, _ = grid[y][x]
            if y > 380 and (x < 340 or x > 655):
                continue
            if y > 395:
                if x < 424 or x > 598:
                    is_hair = max(r, g, b) < 68
                    if not (is_hair and y < 438):
                        continue
                else:
                    if x < 518:
                        t = (518 - x) / 86.0
                        jaw_max_y = 478.0 - (t ** 1.05) * 62.0
                    else:
                        t = (x - 518) / 80.0
                        jaw_max_y = 478.0 - (t ** 1.25) * 58.0
                    if y > jaw_max_y:
                        continue
                    # Crisp unified #1A1722 dark anime ink contour along bottom jaw border
                    if y >= jaw_max_y - 7.5 and max(r, g, b) > 70:
                        r, g, b = 26, 23, 34
            if y > 416 and ((b > r + 15 and max(r, g, b) > 70) or (r > 218 and g > 218 and b > 224)):
                continue
            head_rgba[y][x] = (r, g, b, 255)

    cropped = crop_non_empty(head_rgba)
    ch, cw = len(cropped), len(cropped[0])
    tw = max(1, round(cw * (target_h / ch)))
    return resample_premultiplied(cropped, tw, target_h)


def blend_pixel(dst: Frame, x: int, y: int, src_px: RGBA) -> None:
    if not (0 <= x < len(dst[0]) and 0 <= y < len(dst)) or src_px[3] == 0:
        return
    sa = src_px[3] / 255.0
    if sa >= 0.99 or dst[y][x][3] == 0:
        dst[y][x] = src_px
        return
    dr, dg, db, da = dst[y][x]
    inv = 1.0 - sa
    out_a = sa + (da / 255.0) * inv
    if out_a <= 0:
        return
    r = int(round((src_px[0] * sa + dr * (da / 255.0) * inv) / out_a))
    g = int(round((src_px[1] * sa + dg * (da / 255.0) * inv) / out_a))
    b = int(round((src_px[2] * sa + db * (da / 255.0) * inv) / out_a))
    dst[y][x] = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), min(255, int(round(out_a * 255))))


def strip_tiny_floating_specks(fr: Frame, max_pixels: int = 8) -> Frame:
    """Remove tiny disconnected halo/hair specks left behind after regional cleanup."""
    h, w = len(fr), len(fr[0])
    out = [row[:] for row in fr]
    vis = [[False] * w for _ in range(h)]
    for sy in range(h):
        for sx in range(w):
            if vis[sy][sx] or out[sy][sx][3] == 0:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for ny in range(max(0, y - 1), min(h, y + 2)):
                    for nx in range(max(0, x - 1), min(w, x + 2)):
                        if not vis[ny][nx] and out[ny][nx][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) <= max_pixels:
                for x, y in comp:
                    out[y][x] = (0, 0, 0, 0)
    return out


def overlay_avatar_head_down(fr: Frame, avatar_head: Frame, dx: int = 0, dy: int = 0) -> Frame:
    """Replace Row 0 head cleanly with smooth crystal-clear anime head from avatar_hero."""
    out = [row[:] for row in fr]
    ys = [y for y in range(FRAME_SIZE) for x in range(FRAME_SIZE) if out[y][x][3] > 60]
    if not ys:
        return out
    top_y = min(ys)
    face_xs = [
        x
        for y in range(top_y + 16, min(FRAME_SIZE, top_y + 38))
        for x in range(FRAME_SIZE)
        if out[y][x][3] > 140 and out[y][x][0] >= 180 and 115 <= out[y][x][1] <= 215 and out[y][x][2] <= 175
    ]
    if face_xs:
        cx = round((min(face_xs) + max(face_xs)) / 2)
    else:
        xs = [x for y in range(top_y + 10, top_y + 28) for x in range(FRAME_SIZE) if out[y][x][3] > 60]
        cx = round((min(xs) + max(xs)) / 2) if xs else 48
    ah, aw = len(avatar_head), len(avatar_head[0])
    ox = cx - aw // 2 + dx
    oy = max(1, top_y - 1) + dy

    # Clear entire old head + swollen old neck skin strictly down to collar seam
    collar_cut = min(FRAME_SIZE, oy + ah)
    for y in range(0, min(FRAME_SIZE, collar_cut + 5)):
        for x in range(max(0, ox - 7), min(FRAME_SIZE, ox + aw + 7)):
            p = out[y][x]
            if p[3] > 0 and p[2] > 170 and p[0] < 130:
                continue
            if p[3] > 0 and p[0] > p[2] + 35 and p[0] > p[1] + 20 and y >= oy + ah - 10:
                continue
            # Clear old exposed neck skin below y=collar_cut-4 across x=cx-14..cx+14
            if y >= collar_cut - 2:
                is_old_skin = p[3] > 0 and p[0] > 165 and p[1] > 105 and p[2] < 170
                if is_old_skin and (cx - 15 <= x <= cx + 15):
                    out[y][x] = (28, 30, 40, 255) if y >= collar_cut + 2 else (0, 0, 0, 0)
                continue
            if y >= oy + ah - 7 and (x < cx - 11 or x > cx + 11):
                continue
            out[y][x] = (0, 0, 0, 0)

    # Clear any old orange/tan neck or wide cheek pixels cleanly around collar (y=37..46)
    for y in range(max(0, collar_cut - 2), min(FRAME_SIZE, collar_cut + 5)):
        for x in range(cx - 14, cx + 15):
            if 0 <= x < FRAME_SIZE and out[y][x][3] > 0:
                r, g, b, _ = out[y][x]
                is_blue = b > r + 18 and b > 95
                if not is_blue:
                    out[y][x] = (24, 24, 34, 255) if y >= collar_cut + 2 else (0, 0, 0, 0)

    # Natural shaded neck column + clean white open-collar lapels framing neck into black shirt
    NECK_L = (232, 174, 132, 255)
    NECK_SH = (188, 124, 96, 255)
    NECK_OL = (26, 23, 34, 255)
    COLLAR_W = (234, 238, 246, 255)
    for y in range(max(0, collar_cut - 2), min(FRAME_SIZE, collar_cut + 5)):
        for x in range(cx - 5, cx + 6):
            if y >= collar_cut + 4 and out[y][x][3] > 120:
                continue
            if abs(x - cx) == 5 and y <= collar_cut + 2:
                out[y][x] = NECK_OL
            elif abs(x - cx) == 4 and y <= collar_cut + 2:
                out[y][x] = COLLAR_W
            elif abs(x - cx) == 3:
                out[y][x] = NECK_OL
            elif abs(x - cx) <= 2:
                out[y][x] = NECK_SH if y <= collar_cut + 1 else NECK_L

    for y in range(ah):
        for x in range(aw):
            blend_pixel(out, ox + x, oy + y, avatar_head[y][x])
    return out


def refine_side_profile_face(fr: Frame, facing_left: bool) -> Frame:
    """Paint crisp 96x96 HD anime eye, brow, sclera, pupil, white shine & cheek plaster on profile rows."""
    out = [row[:] for row in fr]
    skin_pts = [
        (x, y)
        for y in range(16, 44)
        for x in range(25, 72)
        if out[y][x][3] > 140 and out[y][x][0] >= 180 and 110 <= out[y][x][1] <= 215 and out[y][x][2] <= 175
    ]
    if not skin_pts:
        return out
    min_sx = min(p[0] for p in skin_pts)
    max_sx = max(p[0] for p in skin_pts)
    min_sy = min(p[1] for p in skin_pts)
    max_sy = max(p[1] for p in skin_pts)

    skin_colors = [out[y][x] for x, y in skin_pts if out[y][x][0] > 215]
    skin_base = skin_colors[len(skin_colors) // 2] if skin_colors else (246, 189, 144, 255)

    ex = (min_sx + 4) if facing_left else (max_sx - 8)
    ey = min_sy + (max_sy - min_sy) // 2 - 2

    # Clean entire eye & cheek area back to smooth skin before drawing crisp eye + plaster
    for yy in range(ey - 2, ey + 7):
        for xx in range(ex - 2, ex + 8):
            if 0 <= xx < FRAME_SIZE and 0 <= yy < FRAME_SIZE and out[yy][xx][3] > 190:
                r, g, b, _ = out[yy][xx]
                is_hair_edge = (yy < ey and max(r, g, b) < 55) or (facing_left and xx > ex + 5 and max(r, g, b) < 60) or ((not facing_left) and xx < ex - 1 and max(r, g, b) < 60)
                if not is_hair_edge and not (yy == ey + 6 and max(r, g, b) < 65):
                    out[yy][xx] = skin_base

    # Clean any pale JPEG white/grey anti-halo pixels along the forehead bangs edge (especially Row 3 Right)
    for yy in range(10, max(24, ey + 2)):
        for xx in range(min_sx - 4, min(FRAME_SIZE, max_sx + 16)):
            if 0 <= xx < FRAME_SIZE and 0 <= yy < FRAME_SIZE and out[yy][xx][3] > 0:
                r, g, b, a = out[yy][xx]
                if yy >= ey and ex <= xx <= ex + 4:
                    continue
                if min(r, g, b) > 105 and abs(r - b) < 35 and (a < 245 or xx >= 64):
                    out[yy][xx] = (0, 0, 0, 0)

    LASH = (22, 18, 28, 255)
    BROW = (30, 26, 36, 255)
    SCLERA = (252, 252, 255, 255)
    AMBER_D = (158, 92, 22, 255)
    AMBER_L = (232, 162, 54, 255)
    PUPIL = (42, 24, 16, 255)
    PLASTER = (244, 246, 250, 255)
    PLASTER_SH = (196, 206, 220, 255)

    for bx in range(5):
        blend_pixel(out, ex + bx, ey - 2, BROW)
    blend_pixel(out, ex + (4 if facing_left else 0), ey - 1, BROW)

    for bx in range(5):
        blend_pixel(out, ex + bx, ey, LASH)
    blend_pixel(out, ex + (0 if facing_left else 4), ey + 1, LASH)

    if facing_left:
        eye_map = [
            (0, 1, LASH), (1, 1, PUPIL), (2, 1, AMBER_D), (3, 1, SCLERA), (4, 1, SCLERA),
            (0, 2, LASH), (1, 2, (255, 255, 255, 255)), (2, 2, AMBER_L), (3, 2, SCLERA),
            (1, 3, AMBER_D), (2, 3, AMBER_L), (3, 3, (235, 232, 238, 255)),
        ]
    else:
        eye_map = [
            (4, 1, LASH), (3, 1, PUPIL), (2, 1, AMBER_D), (1, 1, SCLERA), (0, 1, SCLERA),
            (4, 2, LASH), (3, 2, (255, 255, 255, 255)), (2, 2, AMBER_L), (1, 2, SCLERA),
            (3, 3, AMBER_D), (2, 3, AMBER_L), (1, 3, (235, 232, 238, 255)),
        ]
    for dx_e, dy_e, col in eye_map:
        blend_pixel(out, ex + dx_e, ey + dy_e, col)

    px_base = ex + (5 if facing_left else -3)
    py_base = ey + 4
    for dx_p in range(3):
        blend_pixel(out, px_base + dx_p, py_base, PLASTER)
        blend_pixel(out, px_base + dx_p, py_base + 1, PLASTER_SH if dx_p == 1 else PLASTER)
    return out


def overlay_ribbon_hd(fr: Frame, row: int, step: int) -> Frame:
    """Enhance & animate smooth HD crimson ribbon fluttering behind neck on walk steps."""
    if step == 0:
        return fr
    out = [r[:] for r in fr]
    R_DARK = (118, 24, 30, 255)
    R_MID = (194, 42, 48, 255)
    R_LIGHT = (232, 74, 74, 255)

    def clear_ribbon_box(x0: int, y0: int, x1: int, y1: int) -> None:
        # Remove BOTH red ribbon fill AND neighboring dark outline pixels inside free trailing zone
        x_lo, x_hi = max(0, x0), min(FRAME_SIZE, x1)
        y_lo, y_hi = max(0, y0), min(FRAME_SIZE, y1)
        is_red = [[False] * FRAME_SIZE for _ in range(FRAME_SIZE)]
        for y in range(y_lo, y_hi):
            for x in range(x_lo, x_hi):
                p = out[y][x]
                if p[3] > 0 and p[0] > p[2] + 30 and p[0] > p[1] + 20:
                    is_red[y][x] = True
        for y in range(y_lo, y_hi):
            for x in range(x_lo, x_hi):
                if is_red[y][x]:
                    out[y][x] = (0, 0, 0, 0)
                    continue
                p = out[y][x]
                if p[3] > 0 and max(p[0], p[1], p[2]) < 95:
                    # Only clear outline pixel if near cleared red and outside jacket blue
                    near_red = any(
                        0 <= y + oy < FRAME_SIZE and 0 <= x + ox < FRAME_SIZE and is_red[y + oy][x + ox]
                        for oy in range(-2, 3)
                        for ox in range(-2, 3)
                    )
                    if near_red:
                        out[y][x] = (0, 0, 0, 0)

    def draw_capsule_ribbon(pts: List[Tuple[float, float]]) -> None:
        # Dark outline pass
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            steps = max(4, int(math.hypot(x1 - x0, y1 - y0) * 3))
            for s in range(steps + 1):
                t = s / steps
                cx = x0 + (x1 - x0) * t
                cy = y0 + (y1 - y0) * t
                for oy in range(-2, 3):
                    for ox in range(-2, 3):
                        if ox * ox + oy * oy <= 4:
                            blend_pixel(out, int(round(cx + ox)), int(round(cy + oy)), (26, 18, 24, 255))
        # Crimson fill + highlight pass
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            steps = max(4, int(math.hypot(x1 - x0, y1 - y0) * 3))
            for s in range(steps + 1):
                t = s / steps
                cx = x0 + (x1 - x0) * t
                cy = y0 + (y1 - y0) * t
                blend_pixel(out, int(round(cx)), int(round(cy)), R_LIGHT if i < len(pts) - 2 else R_MID)
                blend_pixel(out, int(round(cx)), int(round(cy + 1)), R_MID)
                blend_pixel(out, int(round(cx + 1)), int(round(cy)), R_DARK if i == len(pts) - 2 else R_MID)

    if row == 0:
        clear_ribbon_box(59, 35, 78, 51)
        if step == 1:
            draw_capsule_ribbon([(57, 42), (62, 40), (68, 39), (73, 41)])
            draw_capsule_ribbon([(60, 44), (65, 45), (71, 44)])
        else:
            draw_capsule_ribbon([(57, 43), (62, 44), (68, 46), (73, 44)])
            draw_capsule_ribbon([(60, 44), (65, 42), (70, 42)])
    elif row == 1:
        clear_ribbon_box(22, 36, 42, 52)
        if step == 1:
            draw_capsule_ribbon([(38, 41), (32, 39), (26, 40), (22, 38)])
            draw_capsule_ribbon([(35, 43), (29, 45), (24, 44)])
        else:
            draw_capsule_ribbon([(38, 42), (32, 44), (27, 45), (21, 43)])
            draw_capsule_ribbon([(35, 42), (30, 40), (25, 41)])
    elif row == 2:
        clear_ribbon_box(55, 35, 76, 52)
        if step == 1:
            draw_capsule_ribbon([(57, 40), (63, 38), (69, 39), (74, 37)])
            draw_capsule_ribbon([(60, 42), (66, 44), (71, 43)])
        else:
            draw_capsule_ribbon([(57, 41), (63, 43), (69, 45), (74, 43)])
            draw_capsule_ribbon([(60, 41), (65, 39), (71, 40)])
    else:
        clear_ribbon_box(20, 35, 42, 52)
        if step == 1:
            draw_capsule_ribbon([(39, 40), (33, 38), (27, 39), (22, 37)])
            draw_capsule_ribbon([(36, 42), (30, 44), (25, 43)])
        else:
            draw_capsule_ribbon([(39, 41), (33, 43), (27, 45), (22, 43)])
            draw_capsule_ribbon([(36, 41), (31, 39), (25, 40)])
    return out


def save_rgba_sheet(frames: List[List[Frame]], path: str, preview_path: str | None = None) -> None:
    rows = len(frames)
    cols = len(frames[0])
    w, h = cols * FRAME_SIZE, rows * FRAME_SIZE
    buf = bytearray(w * h * 4)
    for r in range(rows):
        for c in range(cols):
            fr = frames[r][c]
            for y in range(FRAME_SIZE):
                for x in range(FRAME_SIZE):
                    idx = ((r * FRAME_SIZE + y) * w + (c * FRAME_SIZE + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(path, w, h, buf)
    if preview_path:
        pw, ph = w * 2, h * 2
        pbuf = bytearray(pw * ph * 4)
        for py in range(ph):
            sy = py // 2
            for px in range(pw):
                sx = px // 2
                sidx = (sy * w + sx) * 4
                sr, sg, sb, sa = buf[sidx : sidx + 4]
                chk = ((px // 16 + py // 16) % 2) * 18 + 36
                if sa == 255:
                    rgba = bytes((sr, sg, sb, 255))
                elif sa == 0:
                    rgba = bytes((chk, chk + 5, chk + 10, 255))
                else:
                    af = sa / 255.0
                    rgba = bytes((
                        int(sr * af + chk * (1 - af)),
                        int(sg * af + (chk + 5) * (1 - af)),
                        int(sb * af + (chk + 10) * (1 - af)),
                        255,
                    ))
                pidx = (py * pw + px) * 4
                pbuf[pidx : pidx + 4] = rgba
        write_png(preview_path, pw, ph, pbuf)


def clean_idle_ribbon_halo(fr: Frame, row: int) -> Frame:
    """Remove any pale white/grey JPEG halo pixels sticking to crimson ribbon on idle frames."""
    out = [r[:] for r in fr]
    bx0, by0, bx1, by1 = (56, 36, 76, 52) if row in (0, 2) else (20, 36, 40, 52)
    red_pts = [
        (x, y)
        for y in range(by0, by1)
        for x in range(bx0, bx1)
        if out[y][x][3] > 0 and out[y][x][0] > out[y][x][2] + 30
    ]
    if not red_pts:
        return out
    red_set = set(red_pts)
    for y in range(by0, by1):
        for x in range(bx0, bx1):
            r, g, b, a = out[y][x]
            if a > 0 and r > 175 and g > 175 and b > 175 and abs(r - b) < 25:
                near_red = any((x + ox, y + oy) in red_set for oy in range(-2, 3) for ox in range(-2, 3))
                if near_red:
                    out[y][x] = (0, 0, 0, 0)
    return out


def build_core_hd_prototype() -> List[List[Frame]]:
    w, h, grid = read_bmp(HERO_BMP)
    xs = [0, find_split_x(grid, w, h, w // 4), find_split_x(grid, w, h, w // 2), find_split_x(grid, w, h, (w * 3) // 4), w]
    ys = [0, find_split_y(grid, w, h, h // 4), find_split_y(grid, w, h, h // 2), find_split_y(grid, w, h, (h * 3) // 4), h]

    cleaned: List[List[Frame]] = []
    idle_heights: List[int] = []
    for r in range(4):
        row_cells = []
        for c in range(4):
            cx, cy = xs[c], ys[r]
            cw, ch = xs[c + 1] - xs[c], ys[r + 1] - ys[r]
            cell = clean_cell_bg(grid, cx, cy, cw, ch)
            clean_hero_pockets(cell, r, c)
            row_cells.append(cell)
            if c == 0:
                pts_y = [y for y in range(len(cell)) for x in range(len(cell[0])) if cell[y][x][3] > 0]
                if pts_y:
                    idle_heights.append(max(pts_y) - min(pts_y) + 1)
        cleaned.append(row_cells)

    avg_idle_h = sum(idle_heights) / max(1, len(idle_heights))
    # Native grid pitch inside hero_fixed.bmp (~4.84px per virtual pixel -> ~50px tall virtual sprite)
    pitch = avg_idle_h / 50.0
    avatar_head = extract_avatar_head_hd(target_h=37)

    def upsample_smooth(r: int, c: int) -> Frame:
        native = extract_clean_native_grid(cleaned[r][c], pitch, pitch)
        # Double-EPX (50 -> 100 -> 200) turns jagged corners into curved contours
        up = scale2x_epx(scale2x_epx(native))
        up = crop_non_empty(up)
        # Target uniform height ~86px (scaled relative to original cell bbox / avg_idle_h)
        cell = cleaned[r][c]
        pts_y = [y for y in range(len(cell)) for x in range(len(cell[0])) if cell[y][x][3] > 0]
        raw_h = (max(pts_y) - min(pts_y) + 1) if pts_y else avg_idle_h
        target_h = min(92, max(16, round(86.0 * (raw_h / avg_idle_h))))
        uh, uw = len(up), len(up[0])
        target_w = min(92, max(16, round(uw * (target_h / uh))))
        if target_w * uh > uw * target_h:
            target_h = round(uh * (target_w / uw))
        smooth = resample_premultiplied(up, target_w, target_h)
        return place_in_frame(smooth, FRAME_SIZE, FOOT_BASE_Y)

    frames: List[List[Frame]] = []
    for r in range(4):
        idle = upsample_smooth(r, 0)
        s1 = align_by_torso_center(idle, upsample_smooth(r, 1))
        s2 = align_by_torso_center(idle, upsample_smooth(r, 2))
        atk = upsample_smooth(r, 3)

        # Draw ribbon wave BEFORE grafting Down head so hair & collar overlap cleanly above it
        s1 = overlay_ribbon_hd(s1, r, 1)
        s2 = overlay_ribbon_hd(s2, r, 2)

        idle = clean_idle_ribbon_halo(idle, r)
        if r == 0:
            idle = strip_tiny_floating_specks(overlay_avatar_head_down(idle, avatar_head, dx=0, dy=0))
            s1 = strip_tiny_floating_specks(overlay_avatar_head_down(s1, avatar_head, dx=0, dy=1))
            s2 = strip_tiny_floating_specks(overlay_avatar_head_down(s2, avatar_head, dx=0, dy=1))
            atk = strip_tiny_floating_specks(overlay_avatar_head_down(atk, avatar_head, dx=-1, dy=1))
        elif r in (2, 3):
            fl = r == 2
            idle = strip_tiny_floating_specks(refine_side_profile_face(idle, fl))
            s1 = strip_tiny_floating_specks(refine_side_profile_face(s1, fl))
            s2 = strip_tiny_floating_specks(refine_side_profile_face(s2, fl))
            atk = strip_tiny_floating_specks(refine_side_profile_face(atk, fl))
        else:
            idle = strip_tiny_floating_specks(idle)
            s1 = strip_tiny_floating_specks(s1)
            s2 = strip_tiny_floating_specks(s2)

        frames.append([idle, s1, s2, atk])

    save_rgba_sheet(frames, CORE_HD_PNG, CORE_PREVIEW)
    print(f"Wrote {CORE_HD_PNG} & {CORE_PREVIEW} (pitch={pitch:.2f}, avatar_head={len(avatar_head[0])}x{len(avatar_head)})")
    return frames


if __name__ == "__main__":
    build_core_hd_prototype()
