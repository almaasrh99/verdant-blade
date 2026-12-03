"""Extend 96x96 HD anime-hero core sheet -> 1344x384 (14x4) with HD cel-shaded Hoe, Water, Plant, and Fishing poses."""
from __future__ import annotations

import math
import os
import struct
import zlib
from typing import List, Tuple

from scripts.extract_npc_sheets import Frame
from scripts.extract_sprites import RGBA, write_png
from scripts.generate_hero_hd import CORE_HD_PNG, FRAME_SIZE, blend_pixel

OUT_HD_PNG = os.path.join("public", "assets", "sprites", "player_hd.png")
PREVIEW_HD_PNG = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch\player_hd_actions_preview.png"

EMP: RGBA = (0, 0, 0, 0)
OL: RGBA = (22, 18, 28, 255)
WOOD_D: RGBA = (104, 56, 16, 255)
WOOD_M: RGBA = (176, 114, 32, 255)
WOOD_L: RGBA = (232, 192, 76, 255)
STEEL_D: RGBA = (88, 102, 122, 255)
STEEL_M: RGBA = (158, 174, 196, 255)
STEEL_L: RGBA = (228, 236, 246, 255)

CAN_D: RGBA = (36, 98, 168, 255)
CAN_M: RGBA = (68, 154, 224, 255)
CAN_L: RGBA = (152, 212, 248, 255)
BRASS_M: RGBA = (212, 164, 48, 255)
WATER_D: RGBA = (52, 138, 218, 255)
WATER_L: RGBA = (198, 248, 255, 255)

BAG_D: RGBA = (164, 112, 32, 255)
BAG_M: RGBA = (228, 186, 78, 255)
BAG_L: RGBA = (252, 236, 144, 255)
LEAF_D: RGBA = (42, 128, 86, 255)
LEAF_L: RGBA = (108, 214, 146, 255)

ROD_D: RGBA = (112, 62, 16, 255)
ROD_M: RGBA = (196, 134, 14, 255)
ROD_L: RGBA = (246, 200, 38, 255)
TIP_RED: RGBA = (244, 96, 96, 255)

# Matching anime-hero palette
BLUE_D: RGBA = (24, 58, 120, 255)
BLUE_M: RGBA = (42, 100, 182, 255)
ARMOR_D: RGBA = (108, 118, 136, 255)
ARMOR_M: RGBA = (168, 180, 198, 255)
ARMOR_L: RGBA = (226, 234, 246, 255)
WRAP_D: RGBA = (180, 188, 200, 255)
WRAP_L: RGBA = (240, 244, 250, 255)
RED_BAND: RGBA = (188, 38, 48, 255)
SKIN_M: RGBA = (226, 168, 124, 255)
SKIN_L: RGBA = (246, 194, 150, 255)
DIRT_D: RGBA = (118, 70, 32, 255)
DIRT_L: RGBA = (182, 122, 60, 255)


def read_rgba_png(path: str) -> Tuple[int, int, List[List[RGBA]]]:
    """Decode an RGBA 8-bit PNG into a 2D RGBA frame grid cleanly in pure Python."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    w = h = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        tag = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            w, h = struct.unpack(">II", chunk[:8])
        elif tag == b"IDAT":
            idat.extend(chunk)
        elif tag == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    stride = w * 4
    grid: List[List[RGBA]] = [[EMP] * w for _ in range(h)]
    prev = bytearray(stride)
    for y in range(h):
        ftype = raw[y * (stride + 1)]
        row_bytes = bytearray(raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)])
        if ftype == 1:
            for i in range(4, stride):
                row_bytes[i] = (row_bytes[i] + row_bytes[i - 4]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row_bytes[i] = (row_bytes[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = row_bytes[i - 4] if i >= 4 else 0
                row_bytes[i] = (row_bytes[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = row_bytes[i - 4] if i >= 4 else 0
                b = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row_bytes[i] = (row_bytes[i] + pr) & 0xFF
        prev = row_bytes
        row = grid[y]
        for x in range(w):
            row[x] = (row_bytes[x * 4], row_bytes[x * 4 + 1], row_bytes[x * 4 + 2], row_bytes[x * 4 + 3])
    return w, h, grid


def clone_frame(fr: Frame) -> Frame:
    return [row[:] for row in fr]


def make_crouch_hd(fr: Frame, dip: int = 3, dx: int = 0) -> Frame:
    """Shift upper body smoothly down `dip` px while locking boots solidly at y = 78..91."""
    out: Frame = [[EMP] * FRAME_SIZE for _ in range(FRAME_SIZE)]
    for y in range(78, FRAME_SIZE):
        for x in range(FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < FRAME_SIZE and fr[y][x][3] > 0:
                out[y][nx] = fr[y][x]
    for y in range(78):
        ny = y + dip
        if not (0 <= ny < FRAME_SIZE):
            continue
        for x in range(FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < FRAME_SIZE and fr[y][x][3] > 0:
                out[ny][nx] = fr[y][x]
    return out


def shift_hd(fr: Frame, dx: int, dy: int) -> Frame:
    out: Frame = [[EMP] * FRAME_SIZE for _ in range(FRAME_SIZE)]
    for y in range(FRAME_SIZE):
        ny = y + dy
        if not (0 <= ny < FRAME_SIZE):
            continue
        for x in range(FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < FRAME_SIZE and fr[y][x][3] > 0:
                out[ny][nx] = fr[y][x]
    return out


def draw_disc(fr: Frame, cx: float, cy: float, radius: float, col: RGBA) -> None:
    r2 = radius * radius
    x0 = max(0, int(math.floor(cx - radius - 1)))
    x1 = min(FRAME_SIZE - 1, int(math.ceil(cx + radius + 1)))
    y0 = max(0, int(math.floor(cy - radius - 1)))
    y1 = min(FRAME_SIZE - 1, int(math.ceil(cy + radius + 1)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= r2:
                fr[y][x] = col


def draw_capsule(
    fr: Frame,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    radius: float,
    fill_col: RGBA,
    outline: float = 1.3,
    highlight_col: RGBA | None = None,
) -> None:
    steps = max(4, int(math.hypot(x1 - x0, y1 - y0) * 2.5))
    if outline > 0:
        for i in range(steps + 1):
            t = i / steps
            draw_disc(fr, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, radius + outline, OL)
    for i in range(steps + 1):
        t = i / steps
        px = x0 + (x1 - x0) * t
        py = y0 + (y1 - y0) * t
        draw_disc(fr, px, py, radius, fill_col)
        if highlight_col and radius >= 1.8:
            draw_disc(fr, px - 0.6, py - 0.6, max(0.8, radius * 0.45), highlight_col)


def draw_poly_filled(fr: Frame, pts: List[Tuple[float, float]], col: RGBA, ol: bool = True) -> None:
    if ol:
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            draw_capsule(fr, a[0], a[1], b[0], b[1], 0.9, OL, outline=0.0)
    ys = [p[1] for p in pts]
    xs = [p[0] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(FRAME_SIZE - 1, int(math.ceil(max(ys))))
    x0 = max(0, int(math.floor(min(xs))))
    x1 = min(FRAME_SIZE - 1, int(math.ceil(max(xs))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
                    inside = not inside
                j = i
            if inside:
                fr[y][x] = col


def clear_resting_near_arm(fr: Frame, row: int) -> None:
    """Clean resting down-hanging arm while restoring shaded cobalt jacket, belt & black pants on torso."""
    PANTS_D: RGBA = (22, 22, 30, 255)
    BELT_D: RGBA = (98, 56, 26, 255)
    BELT_L: RGBA = (146, 88, 42, 255)
    BLUE_L: RGBA = (62, 124, 206, 255)
    if row == 0:
        for y in range(54, 71):
            for x in range(25, 35):
                if fr[y][x][3] == 0:
                    continue
                if x <= 32:
                    fr[y][x] = EMP
                elif y < 62:
                    fr[y][x] = OL if x == 33 else BLUE_D
                elif y < 65:
                    fr[y][x] = OL if x == 33 else BELT_D
                else:
                    fr[y][x] = EMP if x <= 33 else PANTS_D
    elif row == 2:
        # Left profile: clear hanging silver arm (x=47..62) & back overhang; paint shaded blue coat, belt, pants
        for y in range(49, 74):
            for x in range(44, 62):
                if y < 61:
                    if 44 <= x <= 53:
                        if x == 53:
                            fr[y][x] = OL
                        elif x <= 46:
                            fr[y][x] = BLUE_L if y < 56 else BLUE_M
                        elif x <= 50:
                            fr[y][x] = BLUE_M
                        else:
                            fr[y][x] = BLUE_D
                    else:
                        fr[y][x] = EMP
                elif y < 64:
                    if 44 <= x <= 53:
                        fr[y][x] = OL if x == 53 else (BELT_L if (y == 62 and x <= 49) else BELT_D)
                    else:
                        fr[y][x] = EMP
                else:
                    if 44 <= x <= 52:
                        fr[y][x] = OL if x == 52 else PANTS_D
                    else:
                        fr[y][x] = EMP
    elif row == 3:
        # Right profile: clear hanging blue+bandaged arm (x=34..49) & back overhang; paint shaded blue coat, belt, pants
        for y in range(49, 74):
            for x in range(34, 51):
                if y < 61:
                    if 42 <= x <= 50:
                        if x == 42:
                            fr[y][x] = OL
                        elif x <= 44:
                            fr[y][x] = BLUE_D
                        elif x <= 48:
                            fr[y][x] = BLUE_M
                        else:
                            fr[y][x] = BLUE_L if y < 56 else BLUE_M
                    else:
                        fr[y][x] = EMP
                elif y < 64:
                    if 42 <= x <= 50:
                        fr[y][x] = OL if x == 42 else (BELT_L if (y == 62 and x >= 46) else BELT_D)
                    else:
                        fr[y][x] = EMP
                else:
                    if 43 <= x <= 50:
                        fr[y][x] = OL if x == 43 else PANTS_D
                    else:
                        fr[y][x] = EMP


def draw_posed_arm(fr: Frame, sx: float, sy: float, hx: float, hy: float, row: int) -> None:
    """Draw smooth HD hero arm from shoulder (sx,sy) to hand (hx,hy) preserving silver vs bandage gear."""
    mx = (sx + hx) * 0.52
    my = (sy + hy) * 0.52
    if row == 3:
        # Right-facing view: cobalt blue upper sleeve + red armband + white wrapped forearm
        draw_capsule(fr, sx, sy, mx, my, 3.6, BLUE_M, outline=1.3, highlight_col=(72, 136, 214, 255))
        bx = sx + (mx - sx) * 0.55
        by = sy + (my - sy) * 0.55
        draw_capsule(fr, bx - 1.5, by, bx + 1.5, by + 1, 2.5, RED_BAND, outline=0.6)
        draw_capsule(fr, mx, my, hx, hy, 3.0, WRAP_L, outline=1.2, highlight_col=(252, 252, 255, 255))
    elif row == 2 or row == 0:
        # Silver pauldron shoulder & silver steel vambrace
        draw_capsule(fr, sx, sy, mx, my, 4.0, ARMOR_M, outline=1.3, highlight_col=ARMOR_L)
        draw_capsule(fr, mx, my, hx, hy, 3.1, ARMOR_M, outline=1.2, highlight_col=ARMOR_L)
    else:
        draw_capsule(fr, sx, sy, hx, hy, 3.2, BLUE_M, outline=1.2, highlight_col=(72, 136, 214, 255))
    # Clean gloved/skin hand orb
    draw_disc(fr, hx, hy, 3.6, OL)
    draw_disc(fr, hx, hy, 2.5, SKIN_L)
    draw_disc(fr, hx + 0.5, hy + 0.5, 1.4, SKIN_M)


def draw_hd_hoe(fr: Frame, hx: float, hy: float, tx: float, ty: float, side: int) -> None:
    draw_capsule(fr, hx - (tx - hx) * 0.12, hy - (ty - hy) * 0.12, tx, ty, 1.8, WOOD_M, outline=1.2, highlight_col=WOOD_L)
    # Beveled steel hoe head perpendicular toward forward/down direction
    vx, vy = tx - hx, ty - hy
    L = max(1.0, math.hypot(vx, vy))
    nx, ny = -vy / L * side, vx / L * side
    bx0, by0 = tx - vx / L * 2.5, ty - vy / L * 2.5
    pts = [
        (tx, ty),
        (tx + nx * 10.5, ty + ny * 10.5),
        (bx0 + nx * 8.0, by0 + ny * 8.0),
        (bx0, by0),
    ]
    draw_poly_filled(fr, pts, STEEL_M, ol=True)
    draw_capsule(fr, tx + nx * 8.5, ty + ny * 8.5, bx0 + nx * 7.0, by0 + ny * 7.0, 1.0, STEEL_L, outline=0.0)


def draw_hd_watering_can(fr: Frame, hx: float, hy: float, facing_sign: int, pour: bool, down_mode: bool = False) -> None:
    tilt = 3.0 if pour else 0.0
    cx = hx + facing_sign * 7.0
    cy = hy + 2.0 + (2.0 if down_mode else 0.0)
    # Handle hoop
    draw_capsule(fr, cx - facing_sign * 5, cy - 6, cx + facing_sign * 3, cy - 8, 1.2, BRASS_M, outline=1.1)
    # Spout
    sx1 = cx + facing_sign * 13.0
    sy1 = cy - 2.0 + tilt * 1.4
    draw_capsule(fr, cx + facing_sign * 4, cy + 1, sx1, sy1, 1.7, CAN_M, outline=1.2, highlight_col=CAN_L)
    # Sprinkler rose head
    draw_disc(fr, sx1, sy1, 3.0, OL)
    draw_disc(fr, sx1, sy1, 2.0, BRASS_M)
    # Main cylindrical body
    draw_capsule(fr, cx - 4.0, cy - 2.5, cx + 4.0, cy + 3.5, 5.2, CAN_M, outline=1.3, highlight_col=CAN_L)
    draw_capsule(fr, cx - 2.5, cy + 3.2, cx + 2.5, cy + 4.2, 1.4, CAN_D, outline=0.0)
    if pour:
        for k in range(5):
            wx = sx1 + facing_sign * (3 + k * 2.1)
            wy = sy1 + 3.5 + k * 2.6 + (k % 2)
            draw_capsule(fr, wx, wy, wx + facing_sign * 1.5, wy + 2.8, 1.1, WATER_D if k % 2 else WATER_L, outline=0.0)


def draw_hd_seed_pouch(fr: Frame, hx: float, hy: float, sow: bool, facing_sign: int) -> None:
    cx = hx + facing_sign * 3.0
    cy = hy + 3.0
    # Pouch rounded sack
    draw_capsule(fr, cx - 1.5, cy - 1.0, cx + 1.5, cy + 4.0, 5.4, BAG_M, outline=1.3, highlight_col=BAG_L)
    # Tied neck & cord
    draw_capsule(fr, cx - 2.5, cy - 5.5, cx + 2.5, cy - 5.5, 1.6, WOOD_D, outline=1.0)
    # Leaf emblem
    draw_disc(fr, cx, cy + 1.5, 2.4, LEAF_D)
    draw_disc(fr, cx - 0.5, cy + 1.0, 1.4, LEAF_L)
    if sow:
        for ox, oy in ((7, 7), (11, 12), (5, 13), (13, 8)):
            sx = cx + facing_sign * ox
            sy = cy + oy
            draw_disc(fr, sx, sy, 1.8, WOOD_D)
            draw_disc(fr, sx - 0.3, sy - 0.3, 1.1, BAG_L)


def build_fishing_pose(idle_fr: Frame, row: int, phase: str) -> Frame:
    # Phase rod tip positions match PLAYER_RENDER_SCALE (1/3) * getFishingRodTipOffset + (48,48)
    dip = 3 if phase == "wait_b" else (2 if phase == "pull" else 0)
    fr = make_crouch_hd(idle_fr, dip=dip) if dip > 0 else clone_frame(idle_fr)
    clear_resting_near_arm(fr, row)

    if row == 0:
        sx, sy = 31.0, 49.0 + dip
        hx, hy = (36, 40) if phase == "cast" else (37, 56 + dip)
        tip = {"cast": (79.5, 19.5), "wait_a": (79.5, 85.5), "wait_b": (79.5, 88.5), "pull": (82.5, 22.5)}[phase]
    elif row == 1:
        sx, sy = 64.0, 49.0 + dip
        hx, hy = (63, 41) if phase == "cast" else (61, 51 + dip)
        tip = {"cast": (85.5, 43.5), "wait_a": (70.5, 10.5), "wait_b": (70.5, 13.5), "pull": (85.5, 19.5)}[phase]
    elif row == 2:
        sx, sy = 50.0, 49.0 + dip
        hx, hy = (55, 42) if phase == "cast" else (39, 53 + dip)
        if phase == "pull":
            hx, hy = 44, 49 + dip
        tip = {"cast": (70.5, 16.5), "wait_a": (1.5, 31.5), "wait_b": (1.5, 34.5), "pull": (7.5, 31.5)}[phase]
    else:
        sx, sy = 45.0, 49.0 + dip
        hx, hy = (41, 42) if phase == "cast" else (57, 53 + dip)
        if phase == "pull":
            hx, hy = 52, 49 + dip
        tip = {"cast": (22.5, 16.5), "wait_a": (91.5, 31.5), "wait_b": (91.5, 34.5), "pull": (85.5, 31.5)}[phase]

    # Bamboo fishing rod shaft with slight curved flex + brass reel + red float tip
    mid_x = (hx + tip[0]) * 0.52
    mid_y = (hy + tip[1]) * 0.5 - (4.5 if phase in ("wait_a", "wait_b", "pull") else 1.5)
    draw_capsule(fr, hx, hy, mid_x, mid_y, 1.5, ROD_M, outline=1.1, highlight_col=ROD_L)
    draw_capsule(fr, mid_x, mid_y, tip[0], tip[1], 1.1, ROD_L, outline=0.9)
    # Dark cork grip & metallic reel
    gx = hx + (tip[0] - hx) * 0.14
    gy = hy + (tip[1] - hy) * 0.14
    draw_capsule(fr, hx, hy, gx, gy, 2.0, WOOD_D, outline=1.1)
    draw_disc(fr, gx + 1.0, gy + 1.5, 2.4, OL)
    draw_disc(fr, gx + 1.0, gy + 1.5, 1.5, STEEL_L)
    draw_disc(fr, tip[0], tip[1], 1.6, TIP_RED)

    if row != 1:
        draw_posed_arm(fr, sx, sy, hx, hy, row)
    return fr


def build_action_columns(idle_fr: Frame, row: int) -> List[Frame]:
    """Generate Cols 4..13 cleanly for one facing row in 96x96 HD."""
    # Col 4: Hoe Windup | Col 5: Hoe Strike
    c4 = shift_hd(idle_fr, 0, -1)
    c5 = make_crouch_hd(idle_fr, dip=4)
    clear_resting_near_arm(c4, row)
    clear_resting_near_arm(c5, row)

    if row == 0:
        draw_hd_hoe(c4, 34, 41, 16, 17, side=1)
        draw_posed_arm(c4, 31, 48, 34, 41, row)
        draw_hd_hoe(c5, 36, 61, 61, 83, side=1)
        draw_posed_arm(c5, 31, 52, 36, 61, row)
        draw_disc(c5, 62, 87, 2.6, DIRT_D)
        draw_disc(c5, 67, 85, 2.0, DIRT_L)
    elif row == 1:
        draw_hd_hoe(c4, 62, 40, 77, 17, side=-1)
        draw_capsule(c4, 61, 49, 62, 40, 2.8, BLUE_M, outline=1.1)
        draw_hd_hoe(c5, 59, 48, 41, 22, side=-1)
        draw_capsule(c5, 59, 53, 59, 48, 2.8, BLUE_M, outline=1.1)
    elif row == 2:
        draw_hd_hoe(c4, 54, 41, 74, 17, side=-1)
        draw_posed_arm(c4, 50, 48, 54, 41, row)
        draw_hd_hoe(c5, 35, 59, 10, 77, side=1)
        draw_posed_arm(c5, 49, 52, 35, 59, row)
        draw_disc(c5, 9, 83, 2.8, DIRT_D)
        draw_disc(c5, 14, 80, 2.0, DIRT_L)
    else:
        draw_hd_hoe(c4, 41, 41, 22, 17, side=1)
        draw_posed_arm(c4, 45, 48, 41, 41, row)
        draw_hd_hoe(c5, 61, 59, 85, 77, side=-1)
        draw_posed_arm(c5, 46, 52, 61, 59, row)
        draw_disc(c5, 86, 83, 2.8, DIRT_D)
        draw_disc(c5, 81, 80, 2.0, DIRT_L)

    # Col 6: Water Tilt | Col 7: Water Pour
    c6 = make_crouch_hd(idle_fr, dip=2)
    c7 = make_crouch_hd(idle_fr, dip=3)
    for col_fr, is_pour in ((c6, False), (c7, True)):
        clear_resting_near_arm(col_fr, row)
        d = 1 if is_pour else 0
        if row == 0:
            draw_hd_watering_can(col_fr, 34, 60 + d, 1, is_pour, down_mode=True)
            draw_posed_arm(col_fr, 31, 51 + d, 34, 60 + d, row)
        elif row == 1:
            draw_capsule(col_fr, 61, 52 + d, 65, 47 + d, 2.8, BLUE_M, outline=1.1)
            draw_disc(col_fr, 68, 46 + d, 5.2, OL)
            draw_disc(col_fr, 68, 46 + d, 4.0, CAN_M)
            draw_disc(col_fr, 67, 45 + d, 2.0, CAN_L)
        elif row == 2:
            draw_hd_watering_can(col_fr, 35, 58 + d, -1, is_pour)
            draw_posed_arm(col_fr, 49, 51 + d, 35, 58 + d, row)
        else:
            draw_hd_watering_can(col_fr, 60, 58 + d, 1, is_pour)
            draw_posed_arm(col_fr, 46, 51 + d, 60, 58 + d, row)

    # Col 8: Plant Reach | Col 9: Plant Sow
    c8 = make_crouch_hd(idle_fr, dip=2)
    c9 = make_crouch_hd(idle_fr, dip=4)
    for col_fr, is_sow in ((c8, False), (c9, True)):
        clear_resting_near_arm(col_fr, row)
        d = 2 if is_sow else 0
        if row == 0:
            draw_hd_seed_pouch(col_fr, 37, 61 + d, is_sow, 1)
            draw_posed_arm(col_fr, 31, 51 + d, 37, 61 + d, row)
        elif row == 1:
            draw_disc(col_fr, 65, 54 + d, 5.0, OL)
            draw_disc(col_fr, 65, 54 + d, 3.8, BAG_M)
            draw_disc(col_fr, 65, 54 + d, 1.8, LEAF_L)
        elif row == 2:
            draw_hd_seed_pouch(col_fr, 33, 58 + d, is_sow, -1)
            draw_posed_arm(col_fr, 49, 51 + d, 33, 58 + d, row)
        else:
            draw_hd_seed_pouch(col_fr, 62, 58 + d, is_sow, 1)
            draw_posed_arm(col_fr, 46, 51 + d, 62, 58 + d, row)

    c10 = build_fishing_pose(idle_fr, row, "cast")
    c11 = build_fishing_pose(idle_fr, row, "wait_a")
    c12 = build_fishing_pose(idle_fr, row, "wait_b")
    c13 = build_fishing_pose(idle_fr, row, "pull")
    return [c4, c5, c6, c7, c8, c9, c10, c11, c12, c13]


def build_full_hd_sheet() -> None:
    cw, ch, grid = read_rgba_png(CORE_HD_PNG)
    assert cw == 4 * FRAME_SIZE and ch == 4 * FRAME_SIZE

    full_rows: List[List[Frame]] = []
    for r in range(4):
        core4: List[Frame] = []
        for c in range(4):
            cx, cy = c * FRAME_SIZE, r * FRAME_SIZE
            core4.append([grid[cy + y][cx : cx + FRAME_SIZE] for y in range(FRAME_SIZE)])
        full_rows.append(core4 + build_action_columns(core4[0], r))

    rows, cols = 4, 14
    out_w, out_h = cols * FRAME_SIZE, rows * FRAME_SIZE
    buf = bytearray(out_w * out_h * 4)
    for r in range(rows):
        for c in range(cols):
            fr = full_rows[r][c]
            for y in range(FRAME_SIZE):
                for x in range(FRAME_SIZE):
                    idx = ((r * FRAME_SIZE + y) * out_w + (c * FRAME_SIZE + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(OUT_HD_PNG, out_w, out_h, buf)

    # Save 1x checker-backed preview showing all 14 cols cleanly (1344x384 is crisp directly in viewer)
    pbuf = bytearray(out_w * out_h * 4)
    for py in range(out_h):
        for px in range(out_w):
            idx = (py * out_w + px) * 4
            sr, sg, sb, sa = buf[idx : idx + 4]
            chk = ((px // 16 + py // 16) % 2) * 18 + 36
            if sa == 255:
                pbuf[idx : idx + 4] = bytes((sr, sg, sb, 255))
            elif sa == 0:
                pbuf[idx : idx + 4] = bytes((chk, chk + 5, chk + 10, 255))
            else:
                af = sa / 255.0
                pbuf[idx : idx + 4] = bytes((
                    int(sr * af + chk * (1 - af)),
                    int(sg * af + (chk + 5) * (1 - af)),
                    int(sb * af + (chk + 10) * (1 - af)),
                    255,
                ))
    write_png(PREVIEW_HD_PNG, out_w, out_h, pbuf)
    print(f"Wrote {OUT_HD_PNG} ({out_w}x{out_h}) & {PREVIEW_HD_PNG}")


if __name__ == "__main__":
    build_full_hd_sheet()
