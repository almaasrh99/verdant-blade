"""Build unified 96x96 HD player spritesheets from the crisp extracted 4x4 core:
  - public/assets/sprites/player_hd.png      (1344x384, 14 cols x 4 rows)
  - public/assets/sprites/player_hd_walk.png (768x384,   8 cols x 4 rows)
"""
from __future__ import annotations

import math
import os
from collections import deque
from typing import Dict, List, Tuple

from scripts.extract_hero_hd_core import OUTLINE_DARK, SCRATCH_DIR, build_core_4x4
from scripts.extract_npc_sheets import Frame
from scripts.extract_sprites import RGBA
from scripts.hd_character_rig import (
    EMP,
    HD_FRAME_SIZE,
    HERO_PALETTE,
    CelCanvas,
    save_sheet_and_preview,
)

OUT_HD_PNG = os.path.join("public", "assets", "sprites", "player_hd.png")
OUT_WALK_PNG = os.path.join("public", "assets", "sprites", "player_hd_walk.png")

PAL = HERO_PALETTE

# Tool palettes harmonized with HERO_PALETTE outline (#181420)
WOOD_HI: RGBA = (218, 162, 78, 255)
WOOD_M: RGBA = (164, 108, 42, 255)
WOOD_SH: RGBA = (104, 58, 22, 255)

CAN_HI: RGBA = (138, 208, 248, 255)
CAN_M: RGBA = (62, 146, 218, 255)
CAN_SH: RGBA = (32, 88, 158, 255)
BRASS_HI: RGBA = (246, 206, 88, 255)
BRASS_M: RGBA = (200, 146, 38, 255)
BRASS_SH: RGBA = (136, 88, 20, 255)

BAG_HI: RGBA = (244, 216, 128, 255)
BAG_M: RGBA = (208, 164, 72, 255)
BAG_SH: RGBA = (146, 100, 36, 255)
LEAF_HI: RGBA = (118, 222, 148, 255)
LEAF_M: RGBA = (54, 152, 94, 255)
LEAF_SH: RGBA = (34, 102, 62, 255)

ROD_HI: RGBA = (244, 200, 62, 255)
ROD_M: RGBA = (192, 136, 26, 255)
ROD_SH: RGBA = (124, 74, 18, 255)
TIP_RED: RGBA = (242, 86, 92, 255)


def clone_fr(fr: Frame) -> Frame:
    return [row[:] for row in fr]


def shift_upper_clean(src: Frame, idle_ref: Frame, bob: int) -> Frame:
    """Shift upper body (y < 68) smoothly by bob (-1..+2) while keeping lower legs planted & seamless."""
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(67, HD_FRAME_SIZE):
        out[y] = src[y][:]
    if bob < 0:
        for y in range(64, 68):
            for x in range(32, 64):
                if idle_ref[y][x][3] > 0:
                    out[y][x] = idle_ref[y][x]
    for y in range(68):
        ny = y + bob
        if 0 <= ny < HD_FRAME_SIZE:
            for x in range(HD_FRAME_SIZE):
                if src[y][x][3] > 0:
                    out[ny][x] = src[y][x]
    return out


def lift_foot_clean(fr: Frame, x0: int, x1: int, lift_px: int = 2) -> Frame:
    """Lift one foot/lower-shin patch upward cleanly by lift_px for passing walk phases."""
    out = clone_fr(fr)
    for x in range(max(0, x0), min(HD_FRAME_SIZE, x1 + 1)):
        col = [fr[y][x] for y in range(74, HD_FRAME_SIZE)]
        for y in range(74, HD_FRAME_SIZE):
            idx = y - 74 + lift_px
            if 0 <= idx < len(col):
                out[y][x] = col[idx]
            else:
                out[y][x] = EMP
    return out


def wipe_ribbon_tail_clean(fr: Frame, row: int) -> None:
    """Clear static crimson ribbon tail + dark edges + tiny specks without touching head/jacket."""
    if row in (0, 2):
        bx0, by0, bx1, by1 = 59, 34, 88, 54
    else:
        bx0, by0, bx1, by1 = 8, 34, 37, 54

    is_red = [[False] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(by0, by1):
        for x in range(bx0, bx1):
            r, g, b, a = fr[y][x]
            if a > 0 and r > b + 12 and r > g + 6:
                is_red[y][x] = True

    for y in range(by0, by1):
        for x in range(bx0, bx1):
            if is_red[y][x]:
                fr[y][x] = EMP
            elif fr[y][x][3] > 0:
                near_red = any(
                    0 <= y + oy < HD_FRAME_SIZE and 0 <= x + ox < HD_FRAME_SIZE and is_red[y + oy][x + ox]
                    for oy in range(-2, 3)
                    for ox in range(-2, 3)
                )
                if near_red:
                    fr[y][x] = EMP

    vis = [[False] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for sy in range(by0, by1):
        for sx in range(bx0, bx1):
            if vis[sy][sx] or fr[sy][sx][3] == 0:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for ny in range(max(by0, y - 1), min(by1, y + 2)):
                    for nx in range(max(bx0, x - 1), min(bx1, x + 2)):
                        if not vis[ny][nx] and fr[ny][nx][3] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) <= 10:
                for x, y in comp:
                    fr[y][x] = EMP


def animate_walk_ribbon(fr: Frame, row: int, phase_idx: int, bob: int) -> Frame:
    """Animate traveling crimson ribbon wave cleanly anchored at the collar/nape."""
    out = clone_fr(fr)
    theta = 2.0 * math.pi * phase_idx / 8.0
    wipe_ribbon_tail_clean(out, row)

    cv = CelCanvas(HD_FRAME_SIZE)

    def stroke(ax: float, ay: float, direction: int, length: float, amp: float, shift: float) -> None:
        pts: List[Tuple[float, float]] = []
        segs = 12
        for i in range(segs + 1):
            s = i / segs
            px = ax + direction * length * s
            py = ay + s * 1.4 + amp * (0.2 + 0.8 * s) * math.sin(theta - s * 2.2 + shift)
            pts.append((px, py))
        for i in range(len(pts) - 1):
            t_mid = (i + 0.5) / (len(pts) - 1)
            r = 1.25 * (1.0 - 0.3 * t_mid)
            cv.draw_shaded_taper(pts[i], pts[i + 1], r, max(0.75, r * 0.9), PAL.accent_hi, PAL.accent_m, PAL.accent_sh, tag="ribbon")

    if row == 0:
        stroke(58.0, 41.5 + bob, +1, 18.0, 2.0, 0.0)
        stroke(59.0, 43.2 + bob, +1, 13.0, 1.6, 0.9)
    elif row == 1:
        stroke(38.0, 41.5 + bob, -1, 18.0, 2.0, 0.0)
        stroke(37.0, 43.2 + bob, -1, 13.0, 1.6, 0.9)
    elif row == 2:
        stroke(57.5, 41.0 + bob, +1, 17.5, 2.0, 0.0)
        stroke(58.5, 42.8 + bob, +1, 12.5, 1.6, 0.9)
    else:
        stroke(38.5, 41.0 + bob, -1, 17.5, 2.0, 0.0)
        stroke(37.5, 42.8 + bob, -1, 12.5, 1.6, 0.9)

    cv.outline_silhouette(OUTLINE_DARK)
    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            if cv.px[y][x][3] > 0:
                if out[y][x][3] == 0 or (row in (0, 2) and x >= 61) or (row in (1, 3) and x <= 35):
                    out[y][x] = cv.px[y][x]
    return out


def build_walk_8_sheet(core: List[List[Frame]]) -> List[List[Frame]]:
    """Build 8-frame pixel-art walk sheet matching player_hd.png (Turn 3 baseline)."""
    walk_rows: List[List[Frame]] = []
    for r in range(4):
        idle = core[r][0]
        s_a = core[r][1]
        s_b = core[r][2]

        f0 = shift_upper_clean(s_a, idle, bob=1)
        f1 = shift_upper_clean(s_a, idle, bob=2)
        if r in (0, 1):
            f2 = shift_upper_clean(lift_foot_clean(idle, 34, 46, 2), idle, bob=-1)
            f6 = shift_upper_clean(lift_foot_clean(idle, 49, 61, 2), idle, bob=-1)
        else:
            f2 = shift_upper_clean(lift_foot_clean(idle, 38, 48, 2), idle, bob=-1)
            f6 = shift_upper_clean(lift_foot_clean(idle, 47, 57, 2), idle, bob=-1)
        f3 = shift_upper_clean(s_b, idle, bob=0)
        f4 = shift_upper_clean(s_b, idle, bob=1)
        f5 = shift_upper_clean(s_b, idle, bob=2)
        f7 = shift_upper_clean(s_a, idle, bob=0)

        bobs = [1, 2, -1, 0, 1, 2, -1, 0]
        raw_8 = [f0, f1, f2, f3, f4, f5, f6, f7]
        row_8 = [animate_walk_ribbon(raw_8[i], r, i, bobs[i]) for i in range(8)]
        walk_rows.append(row_8)
    return walk_rows


# ---------------------------------------------------------------------------
# Action Poses (Cols 4..13) built cleanly from new 96x96 Idle frames
# ---------------------------------------------------------------------------

def crouch_clean(idle: Frame, dip: int, dx: int = 0) -> Frame:
    """Shift upper body cleanly down `dip` px while bending knees seamlessly (NO leg holes!)."""
    if dip == 0 and dx == 0:
        return clone_fr(idle)
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(75, HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < HD_FRAME_SIZE and idle[y][x][3] > 0:
                out[y][nx] = idle[y][x]
    for step in range(max(1, dip) + 1):
        for y in range(72, 76):
            ny = y + step
            if 0 <= ny < HD_FRAME_SIZE:
                for x in range(HD_FRAME_SIZE):
                    nx = x + dx
                    if 0 <= nx < HD_FRAME_SIZE and idle[y][x][3] > 0:
                        out[ny][nx] = idle[y][x]
    for y in range(76):
        ny = y + dip
        if 0 <= ny < HD_FRAME_SIZE:
            for x in range(HD_FRAME_SIZE):
                nx = x + dx
                if 0 <= nx < HD_FRAME_SIZE and idle[y][x][3] > 0:
                    out[ny][nx] = idle[y][x]
    return out


def clear_active_arm_clean(fr: Frame, row: int, dip: int = 0) -> None:
    """Surgically remove resting near/tool arm & cleanly restore shaded jacket/belt/pants edge."""
    BLUE_M: RGBA = (32, 74, 146, 255)
    BLUE_SH: RGBA = (20, 48, 102, 255)
    BELT_M: RGBA = (114, 66, 34, 255)
    BELT_SH: RGBA = (78, 42, 22, 255)
    PANTS_D: RGBA = (28, 30, 40, 255)

    y_off = dip
    if row == 0:
        for y in range(52 + y_off, 74 + y_off):
            if not (0 <= y < HD_FRAME_SIZE):
                continue
            for x in range(23, 36):
                if x <= 34:
                    fr[y][x] = EMP
                elif fr[y][x][3] > 0 and y < 63 + y_off:
                    fr[y][x] = OUTLINE_DARK
    elif row == 1:
        for y in range(52 + y_off, 74 + y_off):
            if not (0 <= y < HD_FRAME_SIZE):
                continue
            for x in range(61, 74):
                if x >= 62:
                    fr[y][x] = EMP
                elif fr[y][x][3] > 0 and y < 63 + y_off:
                    fr[y][x] = OUTLINE_DARK
    elif row == 2:
        for y in range(47 + y_off, 74 + y_off):
            if not (0 <= y < HD_FRAME_SIZE):
                continue
            for x in range(52, 68):
                if y < 62 + y_off:
                    if x <= 55:
                        fr[y][x] = OUTLINE_DARK if x == 55 else (BLUE_M if x <= 53 else BLUE_SH)
                    else:
                        fr[y][x] = EMP
                elif y < 66 + y_off:
                    if x <= 55:
                        fr[y][x] = OUTLINE_DARK if x == 55 else (BELT_M if y == 63 + y_off else BELT_SH)
                    else:
                        fr[y][x] = EMP
                else:
                    if x <= 54:
                        fr[y][x] = OUTLINE_DARK if x == 54 else PANTS_D
                    else:
                        fr[y][x] = EMP
    else:
        for y in range(52 + y_off, 74 + y_off):
            if not (0 <= y < HD_FRAME_SIZE):
                continue
            for x in range(27, 45):
                if y < 62 + y_off:
                    if x >= 41:
                        fr[y][x] = OUTLINE_DARK if x == 41 else (BLUE_SH if x == 42 else BLUE_M)
                    else:
                        fr[y][x] = EMP
                elif y < 66 + y_off:
                    if x >= 41:
                        fr[y][x] = OUTLINE_DARK if x == 41 else (BELT_M if y == 63 + y_off else BELT_SH)
                    else:
                        fr[y][x] = EMP
                else:
                    if x >= 42:
                        fr[y][x] = OUTLINE_DARK if x == 42 else PANTS_D
                    else:
                        fr[y][x] = EMP


def draw_posed_pixel_arm(cv: CelCanvas, sh: Tuple[float, float], el: Tuple[float, float], ha: Tuple[float, float], style: str) -> None:
    if style == "silver":
        cv.draw_shaded_taper(sh, el, 3.3, 2.8, PAL.metal_hi, PAL.metal_m, PAL.metal_sh, tag="arm_silver", c_spec=PAL.metal_spec)
        cv.draw_shaded_taper(el, ha, 2.8, 2.3, PAL.metal_hi, PAL.metal_m, PAL.metal_sh, tag="arm_silver", c_spec=PAL.metal_spec)
        cv.draw_ellipse_shaded(sh[0], sh[1], 4.2, 3.5, PAL.metal_hi, PAL.metal_m, PAL.metal_sh, tag="armor")
    else:
        cv.draw_shaded_taper(sh, el, 3.1, 2.6, PAL.primary_hi, PAL.primary_m, PAL.primary_sh, tag="arm_blue")
        bx = sh[0] + (el[0] - sh[0]) * 0.52
        by = sh[1] + (el[1] - sh[1]) * 0.52
        cv.draw_shaded_taper((bx - 1.2, by - 0.5), (bx + 1.2, by + 0.5), 2.5, 2.5, PAL.accent_hi, PAL.accent_m, PAL.accent_sh, tag="armband")
        cv.draw_shaded_taper(el, ha, 2.7, 2.2, PAL.white_hi, PAL.white_m, PAL.white_sh, tag="arm_wrap")
    cv.draw_ellipse_shaded(ha[0], ha[1], 2.7, 2.5, PAL.skin_hi, PAL.skin_m, PAL.skin_sh, tag="hand")


def overlay_canvas_crisp(dst: Frame, cv: CelCanvas) -> None:
    cv.outline_silhouette(OUTLINE_DARK, skip_tags=("fx",))
    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            if cv.px[y][x][3] > 0:
                dst[y][x] = cv.px[y][x]


def draw_hoe_on(cv: CelCanvas, hx: float, hy: float, tx: float, ty: float, blade_side: int) -> None:
    cv.draw_shaded_taper((hx - (tx - hx) * 0.14, hy - (ty - hy) * 0.14), (tx, ty), 1.6, 1.4, WOOD_HI, WOOD_M, WOOD_SH, tag="tool")
    vx, vy = tx - hx, ty - hy
    length = max(1.0, math.hypot(vx, vy))
    nx, ny = -vy / length * blade_side, vx / length * blade_side
    bx0, by0 = tx - vx / length * 2.6, ty - vy / length * 2.6
    pts = [(tx, ty), (tx + nx * 9.5, ty + ny * 9.5), (bx0 + nx * 7.2, by0 + ny * 7.2), (bx0, by0)]
    cv.draw_shaded_poly(pts, PAL.metal_hi, PAL.metal_m, PAL.metal_sh, tag="tool")


def draw_can_on(cv: CelCanvas, hx: float, hy: float, facing_sign: int, pour: bool) -> None:
    tilt = 3.0 if pour else 0.0
    cx = hx + facing_sign * 7.5
    cy = hy + 2.5
    cv.draw_shaded_taper((cx - facing_sign * 4.2, cy - 4.5), (cx + facing_sign * 3.0, cy - 6.0), 1.1, 1.1, BRASS_HI, BRASS_M, BRASS_SH, tag="tool")
    sx1 = cx + facing_sign * 12.0
    sy1 = cy - 2.0 + tilt * 1.4
    cv.draw_shaded_taper((cx + facing_sign * 4.0, cy + 0.5), (sx1, sy1), 1.6, 1.2, CAN_HI, CAN_M, CAN_SH, tag="tool")
    cv.draw_ellipse_shaded(sx1, sy1, 2.3, 2.3, BRASS_HI, BRASS_M, BRASS_SH, tag="tool")
    cv.draw_shaded_poly([(cx - 4.8, cy - 4.0), (cx + 4.8, cy - 4.0), (cx + 5.2, cy + 4.5), (cx - 5.2, cy + 4.5)], CAN_HI, CAN_M, CAN_SH, tag="tool")
    if pour:
        for k in range(5):
            wx = sx1 + facing_sign * (2.8 + k * 2.1)
            wy = sy1 + 3.0 + k * 2.4 + (k % 2)
            cv.draw_line(wx, wy, wx + facing_sign * 1.4, wy + 2.5, (148, 224, 255, 255) if k % 2 else (228, 250, 255, 255), tag="fx", thick=0.95)


def draw_pouch_on(cv: CelCanvas, hx: float, hy: float, sow: bool, facing_sign: int) -> None:
    cx = hx + facing_sign * 3.5
    cy = hy + 3.0
    cv.draw_ellipse_shaded(cx, cy + 1.5, 5.2, 5.4, BAG_HI, BAG_M, BAG_SH, tag="tool")
    cv.draw_shaded_taper((cx - 2.5, cy - 4.2), (cx + 2.5, cy - 4.2), 1.3, 1.3, WOOD_HI, WOOD_M, WOOD_SH, tag="tool")
    cv.draw_ellipse_shaded(cx, cy + 1.8, 2.0, 2.0, LEAF_HI, LEAF_M, LEAF_SH, tag="tool")
    if sow:
        for ox, oy in ((7, 6), (11, 11), (5, 12), (13, 7)):
            cv.draw_ellipse_shaded(cx + facing_sign * ox, cy + oy, 1.3, 1.0, BAG_HI, BAG_M, WOOD_SH, tag="fx")


def build_action_cols(idle: Frame, row: int) -> List[Frame]:
    arm_style = "bandage" if row == 2 else "silver"

    c4 = crouch_clean(idle, dip=-1)
    c5 = crouch_clean(idle, dip=3)
    clear_active_arm_clean(c4, row, dip=-1)
    clear_active_arm_clean(c5, row, dip=3)
    for fr, is_strike in ((c4, False), (c5, True)):
        dip = 3 if is_strike else -1
        cv = CelCanvas(HD_FRAME_SIZE)
        if row == 0:
            sh, el, ha = ((33.5, 47.0 + dip), (32.5, 42.0 + dip), (35.5, 39.0 + dip)) if not is_strike else ((33.5, 47.0 + dip), (35.0, 54.0 + dip), (38.0, 59.0 + dip))
            draw_hoe_on(cv, ha[0], ha[1], 18.0 if not is_strike else 62.0, 18.0 if not is_strike else 82.0, 1)
            if is_strike:
                cv.draw_ellipse_shaded(63.0, 86.0, 2.2, 1.6, WOOD_HI, WOOD_M, WOOD_SH, tag="fx")
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        elif row == 1:
            sh, el, ha = ((62.5, 47.0 + dip), (63.5, 42.0 + dip), (60.5, 39.0 + dip)) if not is_strike else ((62.5, 47.0 + dip), (63.5, 50.0 + dip), (60.0, 49.0 + dip))
            draw_hoe_on(cv, ha[0], ha[1], 76.0 if not is_strike else 42.0, 18.0 if not is_strike else 24.0, -1)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        elif row == 2:
            sh, el, ha = ((54.5, 48.0 + dip), (55.5, 43.0 + dip), (53.5, 40.0 + dip)) if not is_strike else ((54.5, 48.0 + dip), (44.0, 53.0 + dip), (35.5, 58.0 + dip))
            draw_hoe_on(cv, ha[0], ha[1], 72.0 if not is_strike else 12.0, 18.0 if not is_strike else 77.0, -1 if not is_strike else 1)
            if is_strike:
                cv.draw_ellipse_shaded(10.5, 82.0, 2.2, 1.6, WOOD_HI, WOOD_M, WOOD_SH, tag="fx")
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        else:
            sh, el, ha = ((40.5, 48.0 + dip), (39.5, 43.0 + dip), (41.5, 40.0 + dip)) if not is_strike else ((40.5, 48.0 + dip), (51.0, 53.0 + dip), (59.5, 58.0 + dip))
            draw_hoe_on(cv, ha[0], ha[1], 23.0 if not is_strike else 83.0, 18.0 if not is_strike else 77.0, 1 if not is_strike else -1)
            if is_strike:
                cv.draw_ellipse_shaded(84.5, 82.0, 2.2, 1.6, WOOD_HI, WOOD_M, WOOD_SH, tag="fx")
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        overlay_canvas_crisp(fr, cv)

    c6 = crouch_clean(idle, dip=1)
    c7 = crouch_clean(idle, dip=2)
    clear_active_arm_clean(c6, row, dip=1)
    clear_active_arm_clean(c7, row, dip=2)
    for fr, is_pour, dip in ((c6, False, 1), (c7, True, 2)):
        cv = CelCanvas(HD_FRAME_SIZE)
        d = 1 if is_pour else 0
        if row == 0:
            sh, el, ha = (33.5, 47.0 + dip), (34.0, 54.0 + dip), (37.0, 59.5 + dip + d)
            draw_can_on(cv, ha[0], ha[1], 1, is_pour)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        elif row == 1:
            sh, el, ha = (62.5, 47.0 + dip), (64.5, 51.0 + dip), (66.5, 48.0 + dip + d)
            draw_can_on(cv, ha[0] - 2.0, ha[1] - 2.0, 1, is_pour)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        elif row == 2:
            sh, el, ha = (54.5, 48.0 + dip), (44.0, 53.5 + dip), (35.5, 57.0 + dip + d)
            draw_can_on(cv, ha[0], ha[1], -1, is_pour)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        else:
            sh, el, ha = (40.5, 48.0 + dip), (51.0, 53.5 + dip), (59.5, 57.0 + dip + d)
            draw_can_on(cv, ha[0], ha[1], 1, is_pour)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        overlay_canvas_crisp(fr, cv)

    c8 = crouch_clean(idle, dip=1)
    c9 = crouch_clean(idle, dip=3)
    clear_active_arm_clean(c8, row, dip=1)
    clear_active_arm_clean(c9, row, dip=3)
    for fr, is_sow, dip in ((c8, False, 1), (c9, True, 3)):
        cv = CelCanvas(HD_FRAME_SIZE)
        d = 2 if is_sow else 0
        if row == 0:
            sh, el, ha = (33.5, 47.0 + dip), (34.5, 54.0 + dip), (38.0, 59.5 + dip + d)
            draw_pouch_on(cv, ha[0], ha[1], is_sow, 1)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        elif row == 1:
            sh, el, ha = (62.5, 47.0 + dip), (64.5, 52.0 + dip), (65.5, 55.0 + dip + d)
            draw_pouch_on(cv, ha[0] - 1.0, ha[1], is_sow, 1)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        elif row == 2:
            sh, el, ha = (54.5, 48.0 + dip), (44.0, 53.5 + dip), (34.5, 57.5 + dip + d)
            draw_pouch_on(cv, ha[0], ha[1], is_sow, -1)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        else:
            sh, el, ha = (40.5, 48.0 + dip), (51.0, 53.5 + dip), (60.5, 57.5 + dip + d)
            draw_pouch_on(cv, ha[0], ha[1], is_sow, 1)
            draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        overlay_canvas_crisp(fr, cv)

    rod_tips: Dict[int, Dict[str, Tuple[float, float]]] = {
        0: {"cast": (79.5, 19.5), "wait_a": (79.5, 85.5), "wait_b": (79.5, 88.5), "pull": (82.5, 22.5)},
        1: {"cast": (85.5, 43.5), "wait_a": (70.5, 10.5), "wait_b": (70.5, 13.5), "pull": (85.5, 19.5)},
        2: {"cast": (70.5, 16.5), "wait_a": (1.5, 31.5), "wait_b": (1.5, 34.5), "pull": (7.5, 31.5)},
        3: {"cast": (22.5, 16.5), "wait_a": (91.5, 31.5), "wait_b": (91.5, 34.5), "pull": (85.5, 31.5)},
    }
    fish_frames: List[Frame] = []
    for phase in ("cast", "wait_a", "wait_b", "pull"):
        dip = 2 if phase == "wait_b" else (1 if phase == "pull" else 0)
        fr = crouch_clean(idle, dip=dip)
        clear_active_arm_clean(fr, row, dip=dip)
        cv = CelCanvas(HD_FRAME_SIZE)
        tip = rod_tips[row][phase]

        if row == 0:
            sh, el = (33.5, 47.0 + dip), (35.0, 51.0 + dip)
            ha = (37.0, 41.0) if phase == "cast" else (39.0, 56.5 + dip)
        elif row == 1:
            sh, el = (62.5, 47.0 + dip), (63.5, 49.0 + dip)
            ha = (63.5, 41.0) if phase == "cast" else (61.5, 51.5 + dip)
        elif row == 2:
            sh, el = (54.5, 48.0 + dip), (47.0, 51.5 + dip)
            ha = (54.0, 42.0) if phase == "cast" else ((44.0, 49.5 + dip) if phase == "pull" else (39.0, 53.5 + dip))
        else:
            sh, el = (40.5, 48.0 + dip), (48.0, 51.5 + dip)
            ha = (41.0, 42.0) if phase == "cast" else ((51.0, 49.5 + dip) if phase == "pull" else (56.0, 53.5 + dip))

        mid_x = (ha[0] + tip[0]) * 0.52
        mid_y = (ha[1] + tip[1]) * 0.5 - (4.0 if phase in ("wait_a", "wait_b", "pull") else 1.5)
        cv.draw_shaded_taper(ha, (mid_x, mid_y), 1.4, 1.1, ROD_HI, ROD_M, ROD_SH, tag="tool")
        cv.draw_shaded_taper((mid_x, mid_y), tip, 1.1, 0.85, ROD_HI, ROD_M, ROD_SH, tag="tool")
        gx = ha[0] + (tip[0] - ha[0]) * 0.14
        gy = ha[1] + (tip[1] - ha[1]) * 0.14
        cv.draw_shaded_taper(ha, (gx, gy), 1.8, 1.7, WOOD_HI, WOOD_M, WOOD_SH, tag="tool")
        cv.draw_ellipse_shaded(gx + 0.8, gy + 1.4, 1.5, 1.5, PAL.metal_spec, PAL.metal_m, PAL.metal_sh, tag="tool")
        cv.draw_ellipse_shaded(tip[0], tip[1], 1.4, 1.4, TIP_RED, PAL.accent_m, PAL.accent_sh, tag="tool")
        draw_posed_pixel_arm(cv, sh, el, ha, arm_style)
        overlay_canvas_crisp(fr, cv)
        fish_frames.append(fr)

    return [c4, c5, c6, c7, c8, c9, *fish_frames]


def build_final_player_assets() -> None:
    core = build_core_4x4()
    walk_8 = build_walk_8_sheet(core)

    full_14: List[List[Frame]] = []
    for r in range(4):
        full_14.append(core[r] + build_action_cols(core[r][0], r))

    save_sheet_and_preview(
        full_14,
        OUT_HD_PNG,
        os.path.join(SCRATCH_DIR, "final_player_hd_preview.png"),
        preview_scale=2,
    )
    save_sheet_and_preview(
        walk_8,
        OUT_WALK_PNG,
        os.path.join(SCRATCH_DIR, "final_player_hd_walk_preview.png"),
        preview_scale=2,
    )
    print(f"Replaced {OUT_HD_PNG} (1344x384) and {OUT_WALK_PNG} (768x384)")


if __name__ == "__main__":
    build_final_player_assets()
