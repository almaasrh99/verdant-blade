"""Extend new anime-hero player.png (128x128 4x4) -> 448x128 (14 cols x 4 rows) with Hoe, Watering Can, Seeds, and Fishing Rod."""
from __future__ import annotations

import os
from typing import List, Literal, Tuple

from scripts.extract_npc_sheets import Frame, read_sheet_frames
from scripts.extract_sprites import RGBA, write_png

OUT_PNG = os.path.join("public", "assets", "sprites", "player.png")
PREVIEW_PNG = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch\player_actions_preview_4x.png"

OL: RGBA = (6, 4, 8, 255)
WOOD_D: RGBA = (107, 59, 16, 255)
WOOD_M: RGBA = (183, 121, 31, 255)
WOOD_L: RGBA = (236, 201, 75, 255)
STEEL_D: RGBA = (90, 104, 124, 255)
STEEL_M: RGBA = (160, 174, 192, 255)
STEEL_L: RGBA = (226, 232, 240, 255)

CAN_D: RGBA = (43, 108, 176, 255)
CAN_M: RGBA = (66, 153, 225, 255)
CAN_L: RGBA = (144, 205, 244, 255)
WATER_D: RGBA = (49, 130, 206, 255)
WATER_L: RGBA = (190, 248, 255, 255)

BAG_D: RGBA = (180, 124, 34, 255)
BAG_M: RGBA = (236, 196, 86, 255)
BAG_L: RGBA = (254, 240, 138, 255)
LEAF_D: RGBA = (47, 133, 90, 255)
LEAF_L: RGBA = (104, 211, 145, 255)

ROD_D: RGBA = (116, 66, 16, 255)
ROD_M: RGBA = (202, 138, 4, 255)
ROD_L: RGBA = (250, 204, 21, 255)
REEL_L: RGBA = (226, 232, 240, 255)
TIP_RED: RGBA = (245, 101, 101, 255)

# New Hero Palette (Royal Blue Jacket, Silver Pauldron/Vambrace, White Cloth Wraps, Red Armband)
BLUE_D: RGBA = (22, 56, 118, 255)
BLUE_M: RGBA = (36, 94, 174, 255)
BLUE_L: RGBA = (66, 132, 212, 255)
BELT_D: RGBA = (92, 52, 24, 255)
ARMOR_D: RGBA = (104, 114, 132, 255)
ARMOR_M: RGBA = (166, 176, 194, 255)
ARMOR_L: RGBA = (224, 232, 244, 255)
WRAP_D: RGBA = (176, 182, 194, 255)
WRAP_L: RGBA = (238, 242, 248, 255)
RED_BAND: RGBA = (182, 36, 46, 255)
SKIN_L: RGBA = (242, 192, 146, 255)

DIRT_D: RGBA = (120, 72, 34, 255)
DIRT_L: RGBA = (184, 124, 62, 255)
EMP: RGBA = (0, 0, 0, 0)


def clone_frame(fr: Frame) -> Frame:
    return [row[:] for row in fr]


def shift_frame(fr: Frame, dx: int, dy: int) -> Frame:
    out: Frame = [[EMP] * 32 for _ in range(32)]
    for y in range(32):
        ny = y + dy
        if not (0 <= ny < 32):
            continue
        for x in range(32):
            nx = x + dx
            if 0 <= nx < 32 and fr[y][x][3] > 0:
                out[ny][nx] = fr[y][x]
    return out


def make_crouch_frame(fr: Frame, dip: int = 2, dx: int = 0) -> Frame:
    """Drop upper body/head down by `dip` pixels while keeping boots anchored solidly at y=30."""
    out: Frame = [[EMP] * 32 for _ in range(32)]
    for y in range(27, 31):
        for x in range(32):
            nx = x + dx
            if 0 <= nx < 32 and fr[y][x][3] > 0:
                out[y][nx] = fr[y][x]
    for y in range(26):
        ny = y + dip
        if not (0 <= ny < 31):
            continue
        for x in range(32):
            nx = x + dx
            if 0 <= nx < 32 and fr[y][x][3] > 0:
                out[ny][nx] = fr[y][x]
    return out


def put_px(fr: Frame, x: int, y: int, col: RGBA) -> None:
    if 0 <= x < 32 and 0 <= y < 32:
        fr[y][x] = col


def paint_line(fr: Frame, x0: int, y0: int, x1: int, y1: int, col: RGBA) -> List[Tuple[int, int]]:
    pts: List[Tuple[int, int]] = []
    steps = max(1, max(abs(x1 - x0), abs(y1 - y0)))
    for i in range(steps + 1):
        px = round(x0 + (x1 - x0) * (i / steps))
        py = round(y0 + (y1 - y0) * (i / steps))
        put_px(fr, px, py, col)
        pts.append((px, py))
    return pts


def outline_points(fr: Frame, pts: List[Tuple[int, int]], outline_col: RGBA = OL) -> None:
    pt_set = set(pts)
    for x, y in pts:
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + ox, y + oy
            if 0 <= nx < 32 and 0 <= ny < 32 and (nx, ny) not in pt_set and fr[ny][nx][3] == 0:
                fr[ny][nx] = outline_col


def clear_down_arms(fr: Frame, clear_left: bool = True, clear_right: bool = True, y0: int = 18, y1: int = 25) -> None:
    """Clear hero hanging outer arms cleanly while keeping silver pauldron cap (y<=17) & torso intact."""
    for y in range(y0, y1):
        if clear_left:
            for x in range(6, 11):
                fr[y][x] = EMP
            fr[y][10] = OL if fr[y][11][3] > 0 else EMP
        if clear_right:
            for x in range(20, 24):
                fr[y][x] = EMP
            fr[y][20] = OL if fr[y][19][3] > 0 else EMP


def clear_right_hanging_arm(fr: Frame, y0: int = 17, y1: int = 24) -> None:
    """Replace Right-facing hanging left-arm wraps (x=10..13) with clean cobalt jacket back shading."""
    for y in range(y0, y1):
        for x in range(9, 14):
            if fr[y][x][3] == 0:
                continue
            if x <= 9:
                fr[y][x] = EMP
            elif x == 10:
                fr[y][x] = OL
            elif y >= 22:
                fr[y][x] = BELT_D if y == 23 else BLUE_D
            elif y == 18:
                fr[y][x] = BLUE_M
            else:
                fr[y][x] = BLUE_M if x >= 12 else BLUE_D


def clear_left_hanging_arm(fr: Frame, y0: int = 17, y1: int = 25) -> None:
    """Replace Left-facing hanging silver vambrace forearm (x=16..21) while preserving shoulder crest."""
    for y in range(y0, y1):
        for x in range(16, 22):
            if fr[y][x][3] == 0:
                continue
            if x >= 20:
                fr[y][x] = EMP
            elif x == 19:
                fr[y][x] = OL
            elif y >= 23:
                fr[y][x] = BELT_D if y == 23 else (8, 10, 14, 255)
            else:
                fr[y][x] = BLUE_M if x <= 17 else BLUE_D


def draw_arm_reach(
    fr: Frame,
    sx: int,
    sy: int,
    hx: int,
    hy: int,
    mode: Literal["silver", "bandage"] = "bandage",
) -> None:
    pts = paint_line(fr, sx, sy, hx, hy, ARMOR_M if mode == "silver" else WRAP_L)
    outline_points(fr, pts, OL)
    n = len(pts)
    for idx, (ax, ay) in enumerate(pts):
        if mode == "silver":
            if idx == 0:
                col = ARMOR_L
            elif idx == n - 1:
                col = WRAP_L
            else:
                col = ARMOR_M if idx % 2 == 1 else ARMOR_L
        else:
            if idx == 0:
                col = BLUE_M
            elif idx == 1 and n >= 4:
                col = RED_BAND
            elif idx == n - 1:
                col = SKIN_L if n >= 5 else WRAP_L
            else:
                col = WRAP_L if idx % 2 == 0 else WRAP_D
        put_px(fr, ax, ay, col)


def draw_hoe(fr: Frame, hx0: int, hy0: int, hx1: int, hy1: int, blade_pts: List[Tuple[int, int]], hilite_pts: List[Tuple[int, int]]) -> None:
    handle = paint_line(fr, hx0, hy0, hx1, hy1, WOOD_M)
    for bx, by in blade_pts:
        put_px(fr, bx, by, STEEL_M)
    for bx, by in hilite_pts:
        put_px(fr, bx, by, STEEL_L)
    outline_points(fr, handle + blade_pts + hilite_pts, OL)


def draw_watering_can(
    fr: Frame,
    bx: int,
    by: int,
    pour_tick: int = 0,
    facing_dir: Literal["down", "up", "right", "left"] = "right",
) -> None:
    """Draw chunky 16-bit sky-blue watering can with brass spout & pouring water."""
    body: List[Tuple[int, int]] = []
    if facing_dir == "up":
        for yy in range(by, by + 5):
            for xx in range(bx, bx + 5):
                c = CAN_L if yy == by else (CAN_D if yy >= by + 3 else CAN_M)
                put_px(fr, xx, yy, c)
                body.append((xx, yy))
        for xx in range(bx, bx + 3):
            put_px(fr, xx, by - 1, STEEL_L)
            body.append((xx, by - 1))
        for k in range(3):
            sx, sy = bx + 4 + k, by - k
            put_px(fr, sx, sy, CAN_L if k < 2 else WOOD_L)
            body.append((sx, sy))
        outline_points(fr, body, OL)
        d = pour_tick % 2
        for dx, dy in [(bx + 7, by - 3 - d), (bx + 8, by - 4), (bx + 6, by - 4 - d)]:
            put_px(fr, dx, dy, WATER_L if (dx + dy) % 2 == 0 else CAN_M)
        return

    if facing_dir == "left":
        w, h = 6, 5
        for yy in range(by, by + h):
            for xx in range(bx, bx + w):
                c = CAN_L if yy == by else (CAN_D if yy >= by + 3 else CAN_M)
                put_px(fr, xx, yy, c)
                body.append((xx, yy))
        handle_pts = [(bx + w, by + 1), (bx + w, by + 2), (bx + 3, by - 1), (bx + 4, by - 1), (bx + 5, by - 1)]
        for xx, yy in handle_pts:
            put_px(fr, xx, yy, STEEL_L)
            body.append((xx, yy))
        spout_pts = [(bx - 1, by + 2), (bx - 2, by + 1), (bx - 3, by + 1)]
        for idx, (xx, yy) in enumerate(spout_pts):
            put_px(fr, xx, yy, WOOD_L if idx == 2 else CAN_L)
            body.append((xx, yy))
        outline_points(fr, body, OL)
        sx = bx - 3
        sy = by + 2 + (pour_tick % 2)
        for i, (wx, wy) in enumerate(
            [(sx, sy), (sx - 1, sy + 1), (sx - 1, sy + 3), (sx, sy + 2), (sx - 2, sy + 2 + (pour_tick % 2)), (sx - 2, sy + 4)]
        ):
            put_px(fr, wx, wy, WATER_L if i % 2 == 0 else WATER_D)
        return

    # Down or Right
    w = 6 if facing_dir == "right" else 5
    h = 5
    for yy in range(by, by + h):
        for xx in range(bx, bx + w):
            c = CAN_L if yy == by else (CAN_D if yy >= by + 3 else CAN_M)
            put_px(fr, xx, yy, c)
            body.append((xx, yy))
    handle_pts = [(bx - 1, by + 1), (bx - 1, by + 2), (bx, by - 1), (bx + 1, by - 1), (bx + 2, by - 1)]
    for xx, yy in handle_pts:
        put_px(fr, xx, yy, STEEL_L)
        body.append((xx, yy))
    spout_pts = [(bx + w, by + 2), (bx + w + 1, by + 1), (bx + w + 2, by + 1)]
    for idx, (xx, yy) in enumerate(spout_pts):
        put_px(fr, xx, yy, WOOD_L if idx == 2 else CAN_L)
        body.append((xx, yy))
    outline_points(fr, body, OL)
    sx = bx + w + 2
    sy = by + 2 + (pour_tick % 2)
    for i, (wx, wy) in enumerate(
        [(sx, sy), (sx + 1, sy + 1), (sx + 1, sy + 3), (sx, sy + 2), (sx + 2, sy + 2 + (pour_tick % 2)), (sx + 2, sy + 4)]
    ):
        put_px(fr, wx, wy, WATER_L if i % 2 == 0 else WATER_D)


def draw_seed_bag(fr: Frame, x: int, y: int) -> None:
    pts: List[Tuple[int, int]] = []
    for yy in range(y, y + 5):
        for xx in range(x, x + 5):
            col = BAG_L if yy == y else (BAG_D if yy >= y + 3 else BAG_M)
            put_px(fr, xx, yy, col)
            pts.append((xx, yy))
    put_px(fr, x + 1, y - 1, BAG_L)
    put_px(fr, x + 3, y - 1, BAG_D)
    pts.extend([(x + 1, y - 1), (x + 3, y - 1)])
    put_px(fr, x + 2, y + 2, LEAF_L)
    put_px(fr, x + 2, y + 3, LEAF_D)
    put_px(fr, x + 3, y + 1, LEAF_L)
    outline_points(fr, pts, OL)


def draw_bamboo_rod(fr: Frame, pts: List[Tuple[int, int]], tip_pt: Tuple[int, int], grip_pt: Tuple[int, int]) -> None:
    for i, (rx, ry) in enumerate(pts):
        put_px(fr, rx, ry, ROD_L if i % 3 == 0 else (ROD_M if i % 3 == 1 else ROD_D))
    put_px(fr, grip_pt[0], grip_pt[1], REEL_L)
    put_px(fr, tip_pt[0], tip_pt[1], TIP_RED)
    outline_points(fr, pts + [tip_pt], OL)
    for i, (rx, ry) in enumerate(pts):
        put_px(fr, rx, ry, ROD_L if i % 2 == 0 else ROD_M)
    put_px(fr, grip_pt[0], grip_pt[1], REEL_L)
    put_px(fr, tip_pt[0], tip_pt[1], TIP_RED)


def build_row_down_actions(idle: Frame) -> List[Frame]:
    # 4: Hoe Raise
    f4 = shift_frame(idle, 0, -1)
    for y in range(29, 31):
        f4[y] = idle[y][:]
    clear_down_arms(f4, clear_left=True, clear_right=True)
    draw_arm_reach(f4, 10, 18, 16, 17, "silver")
    draw_arm_reach(f4, 20, 17, 23, 12, "bandage")
    draw_hoe(
        f4,
        15, 19, 25, 9,
        [(23, 7), (24, 7), (25, 7), (26, 8), (27, 9)],
        [(26, 7), (27, 8)],
    )

    # 5: Hoe Strike
    f5 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f5, clear_left=True, clear_right=True)
    draw_arm_reach(f5, 10, 19, 17, 23, "silver")
    draw_arm_reach(f5, 20, 19, 19, 23, "bandage")
    draw_hoe(
        f5,
        17, 21, 21, 29,
        [(18, 29), (19, 28), (20, 29), (22, 29), (23, 28)],
        [(19, 29), (22, 28)],
    )
    put_px(f5, 24, 29, DIRT_D); put_px(f5, 25, 28, DIRT_L); put_px(f5, 17, 30, DIRT_D)

    # 6 & 7: Water Pour 1 & 2
    water_frames: List[Frame] = []
    for tick in (0, 1):
        fw = make_crouch_frame(idle, dip=1 + tick % 2)
        clear_down_arms(fw, clear_left=False, clear_right=True)
        draw_arm_reach(fw, 20, 18 + tick, 16, 19 + tick, "bandage")
        draw_watering_can(fw, 14, 20 + tick, pour_tick=tick, facing_dir="down")
        water_frames.append(fw)

    # 8 & 9: Plant Stoop & Scatter Seeds
    f8 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f8, clear_left=True, clear_right=True)
    draw_arm_reach(f8, 10, 20, 11, 22, "silver")
    draw_seed_bag(f8, 8, 21)
    draw_arm_reach(f8, 20, 20, 15, 23, "bandage")

    f9 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f9, clear_left=True, clear_right=True)
    draw_arm_reach(f9, 10, 20, 11, 22, "silver")
    draw_seed_bag(f9, 8, 21)
    draw_arm_reach(f9, 20, 20, 21, 24, "bandage")
    for sx, sy, c in ((22, 25, BAG_L), (20, 27, LEAF_L), (23, 28, BAG_L), (19, 29, BAG_M), (24, 29, LEAF_L)):
        put_px(f9, sx, sy, c)

    # 10..13: Fishing Cast -> Wait1 -> Wait2 -> Pull
    f10 = shift_frame(idle, 0, -1)
    for y in range(29, 31):
        f10[y] = idle[y][:]
    clear_down_arms(f10, clear_left=False, clear_right=True)
    draw_arm_reach(f10, 20, 18, 23, 12, "bandage")
    rod10 = paint_line(f10, 18, 19, 26, 6, ROD_M)
    draw_bamboo_rod(f10, rod10, (26, 6), (20, 16))

    f11 = clone_frame(idle)
    clear_down_arms(f11, clear_left=True, clear_right=True)
    draw_arm_reach(f11, 10, 19, 17, 21, "silver")
    draw_arm_reach(f11, 20, 19, 20, 22, "bandage")
    rod11 = paint_line(f11, 18, 20, 26, 28, ROD_M)
    draw_bamboo_rod(f11, rod11, (26, 28), (19, 21))

    f12 = make_crouch_frame(idle, dip=1)
    clear_down_arms(f12, clear_left=True, clear_right=True)
    draw_arm_reach(f12, 10, 20, 17, 22, "silver")
    draw_arm_reach(f12, 20, 20, 20, 23, "bandage")
    rod12 = paint_line(f12, 18, 21, 26, 29, ROD_M)
    draw_bamboo_rod(f12, rod12, (26, 29), (19, 22))

    f13 = shift_frame(idle, 0, -1)
    for y in range(29, 31):
        f13[y] = idle[y][:]
    clear_down_arms(f13, clear_left=True, clear_right=True)
    draw_arm_reach(f13, 10, 18, 16, 19, "silver")
    draw_arm_reach(f13, 20, 18, 21, 15, "bandage")
    rod13 = paint_line(f13, 17, 19, 23, 10, ROD_M) + paint_line(f13, 23, 10, 27, 7, ROD_M)
    draw_bamboo_rod(f13, rod13, (27, 7), (19, 17))
    put_px(f13, 25, 5, WATER_L); put_px(f13, 28, 9, WATER_L)

    return [f4, f5, water_frames[0], water_frames[1], f8, f9, f10, f11, f12, f13]


def build_row_up_actions(idle: Frame) -> List[Frame]:
    # 4: Hoe Raise (silver right shoulder lifting hoe overhead)
    f4 = shift_frame(idle, 0, -1)
    for y in range(29, 31):
        f4[y] = idle[y][:]
    clear_down_arms(f4, clear_left=False, clear_right=True)
    draw_arm_reach(f4, 20, 17, 24, 11, "silver")
    draw_hoe(
        f4,
        21, 16, 26, 5,
        [(21, 4), (22, 4), (23, 4), (24, 4), (25, 4), (27, 5)],
        [(22, 3), (23, 3), (24, 3)],
    )

    # 5: Hoe Strike
    f5 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f5, clear_left=False, clear_right=True)
    draw_arm_reach(f5, 20, 18, 24, 15, "silver")
    draw_hoe(
        f5,
        22, 18, 25, 11,
        [(23, 10), (24, 9), (25, 9), (26, 10), (27, 11)],
        [(24, 10), (25, 10)],
    )
    put_px(f5, 25, 8, DIRT_L); put_px(f5, 27, 9, DIRT_D)

    # 6 & 7: Water Pour
    water_frames: List[Frame] = []
    for tick in (0, 1):
        fw = make_crouch_frame(idle, dip=1 + tick % 2)
        clear_down_arms(fw, clear_left=False, clear_right=True)
        draw_arm_reach(fw, 20, 18 + tick, 22, 15 + tick, "silver")
        draw_watering_can(fw, 21, 13 + tick, pour_tick=tick, facing_dir="up")
        water_frames.append(fw)

    # 8 & 9: Plant Stoop & Scatter Seeds
    f8 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f8, clear_left=True, clear_right=False)
    draw_arm_reach(f8, 10, 19, 8, 20, "bandage")
    draw_seed_bag(f8, 5, 19)

    f9 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f9, clear_left=True, clear_right=True)
    draw_arm_reach(f9, 10, 19, 8, 20, "bandage")
    draw_seed_bag(f9, 5, 19)
    draw_arm_reach(f9, 20, 18, 23, 13, "silver")
    for sx, sy, c in ((23, 11, BAG_L), (25, 10, LEAF_L), (24, 9, BAG_L), (22, 10, BAG_M)):
        put_px(f9, sx, sy, c)

    # 10..13: Fishing
    f10 = clone_frame(idle)
    clear_down_arms(f10, clear_left=False, clear_right=True)
    draw_arm_reach(f10, 20, 18, 24, 21, "silver")
    rod10 = paint_line(f10, 22, 22, 28, 14, ROD_M)
    draw_bamboo_rod(f10, rod10, (28, 14), (24, 20))

    f11 = clone_frame(idle)
    clear_down_arms(f11, clear_left=False, clear_right=True)
    draw_arm_reach(f11, 20, 18, 22, 14, "silver")
    rod11 = paint_line(f11, 21, 17, 23, 3, ROD_M)
    draw_bamboo_rod(f11, rod11, (23, 3), (22, 14))

    f12 = make_crouch_frame(idle, dip=1)
    clear_down_arms(f12, clear_left=False, clear_right=True)
    draw_arm_reach(f12, 20, 19, 22, 15, "silver")
    rod12 = paint_line(f12, 21, 18, 23, 4, ROD_M)
    draw_bamboo_rod(f12, rod12, (23, 4), (22, 15))

    f13 = make_crouch_frame(idle, dip=2)
    clear_down_arms(f13, clear_left=False, clear_right=True)
    draw_arm_reach(f13, 20, 19, 23, 15, "silver")
    rod13 = paint_line(f13, 21, 18, 25, 10, ROD_M) + paint_line(f13, 25, 10, 28, 6, ROD_M)
    draw_bamboo_rod(f13, rod13, (28, 6), (22, 16))
    put_px(f13, 26, 4, WATER_L); put_px(f13, 29, 7, WATER_L)

    return [f4, f5, water_frames[0], water_frames[1], f8, f9, f10, f11, f12, f13]


def build_row_left_actions(idle: Frame, stride_s1: Frame) -> List[Frame]:
    """Build Left-facing actions preserving the Hero's silver right-shoulder pauldron & silver vambrace."""
    # 4: Hoe Raise behind head (top-right side behind black hair)
    f4 = shift_frame(idle, 0, -1)
    for y in range(29, 31):
        f4[y] = idle[y][:]
    clear_left_hanging_arm(f4)
    draw_arm_reach(f4, 15, 16, 18, 12, "silver")
    draw_hoe(
        f4,
        16, 16, 22, 5,
        [(18, 5), (19, 4), (20, 4), (21, 4), (23, 5)],
        [(19, 3), (20, 3)],
    )

    # 5: Hoe Strike forward LEFT into earth
    f5 = make_crouch_frame(idle, dip=2, dx=-1)
    for y in range(26, 31):
        f5[y] = stride_s1[y][:]
    clear_left_hanging_arm(f5)
    draw_arm_reach(f5, 13, 19, 7, 21, "silver")
    draw_hoe(
        f5,
        11, 18, 2, 29,
        [(1, 29), (2, 28), (3, 28), (4, 29), (5, 29)],
        [(3, 29), (4, 29)],
    )
    put_px(f5, 0, 28, DIRT_L); put_px(f5, 1, 27, DIRT_D); put_px(f5, 6, 30, DIRT_D)

    # 6 & 7: Watering Can tilted forward LEFT pouring water
    water_frames: List[Frame] = []
    for tick in (0, 1):
        fw = make_crouch_frame(idle, dip=1 + tick % 2, dx=-1)
        clear_left_hanging_arm(fw)
        draw_arm_reach(fw, 14, 18 + tick, 8, 18 + tick, "silver")
        draw_watering_can(fw, 3, 19 + tick, pour_tick=tick, facing_dir="left")
        water_frames.append(fw)

    # 8 & 9: Plant Seed Pouch & Toss LEFT
    f8 = make_crouch_frame(idle, dip=2, dx=-1)
    for y in range(26, 31):
        f8[y] = stride_s1[y][:]
    clear_left_hanging_arm(f8)
    draw_arm_reach(f8, 13, 20, 10, 22, "silver")
    draw_seed_bag(f8, 6, 21)

    f9 = make_crouch_frame(idle, dip=2, dx=-1)
    for y in range(26, 31):
        f9[y] = stride_s1[y][:]
    clear_left_hanging_arm(f9)
    draw_seed_bag(f9, 7, 21)
    draw_arm_reach(f9, 13, 19, 6, 21, "silver")
    for sx, sy, c in (
        (5, 22, BAG_L),
        (3, 23, LEAF_L),
        (4, 25, BAG_L),
        (1, 25, BAG_M),
        (2, 28, LEAF_L),
        (0, 28, BAG_L),
    ):
        put_px(f9, sx, sy, c)

    # 10..13: Fishing Cast -> Wait1 -> Wait2 -> Pull LEFT (mirrored tips x = 30 - rx)
    f10 = shift_frame(idle, 1, -1)
    for y in range(29, 31):
        f10[y] = idle[y][:]
    clear_left_hanging_arm(f10)
    draw_arm_reach(f10, 15, 16, 17, 12, "silver")
    rod10 = paint_line(f10, 14, 17, 23, 5, ROD_M)
    draw_bamboo_rod(f10, rod10, (23, 5), (16, 14))

    f11 = clone_frame(idle)
    clear_left_hanging_arm(f11)
    draw_arm_reach(f11, 14, 18, 9, 19, "silver")
    rod11 = paint_line(f11, 12, 20, 0, 10, ROD_M)
    draw_bamboo_rod(f11, rod11, (0, 10), (10, 19))

    f12 = make_crouch_frame(idle, dip=1)
    clear_left_hanging_arm(f12)
    draw_arm_reach(f12, 14, 19, 9, 20, "silver")
    rod12 = paint_line(f12, 12, 21, 0, 11, ROD_M)
    draw_bamboo_rod(f12, rod12, (0, 11), (10, 20))

    f13 = shift_frame(stride_s1, 1, 0)
    for y in range(29, 31):
        f13[y] = stride_s1[y][:]
    clear_left_hanging_arm(f13)
    draw_arm_reach(f13, 16, 18, 12, 17, "silver")
    rod13 = paint_line(f13, 14, 19, 8, 11, ROD_M) + paint_line(f13, 8, 11, 3, 9, ROD_M) + [(2, 10)]
    draw_bamboo_rod(f13, rod13, (2, 10), (12, 17))
    put_px(f13, 3, 6, WATER_L); put_px(f13, 1, 8, WATER_L)

    return [f4, f5, water_frames[0], water_frames[1], f8, f9, f10, f11, f12, f13]


def build_row_right_actions(idle: Frame, stride_s1: Frame) -> List[Frame]:
    """Build Right-facing actions preserving the Hero's cobalt jacket sleeve, red armband & white wrist wraps."""
    # 4: Hoe Raise
    f4 = shift_frame(idle, 0, -1)
    for y in range(29, 31):
        f4[y] = idle[y][:]
    clear_right_hanging_arm(f4)
    draw_arm_reach(f4, 15, 16, 12, 12, "bandage")
    draw_hoe(
        f4,
        14, 16, 8, 5,
        [(9, 4), (10, 4), (11, 4), (12, 5), (7, 5)],
        [(10, 3), (11, 3)],
    )

    # 5: Hoe Strike
    f5 = make_crouch_frame(idle, dip=2, dx=1)
    for y in range(26, 31):
        f5[y] = stride_s1[y][:]
    clear_right_hanging_arm(f5)
    draw_arm_reach(f5, 17, 19, 23, 21, "bandage")
    draw_hoe(
        f5,
        19, 18, 28, 29,
        [(25, 29), (26, 28), (27, 28), (28, 29), (29, 29)],
        [(26, 29), (27, 29)],
    )
    put_px(f5, 30, 28, DIRT_L); put_px(f5, 29, 27, DIRT_D); put_px(f5, 24, 30, DIRT_D)

    # 6 & 7: Water Pour
    water_frames: List[Frame] = []
    for tick in (0, 1):
        fw = make_crouch_frame(idle, dip=1 + tick % 2, dx=1)
        clear_right_hanging_arm(fw)
        draw_arm_reach(fw, 17, 18 + tick, 22, 18 + tick, "bandage")
        draw_watering_can(fw, 21, 19 + tick, pour_tick=tick, facing_dir="right")
        water_frames.append(fw)

    # 8 & 9: Plant Stoop & Scatter Seeds
    f8 = make_crouch_frame(idle, dip=2, dx=1)
    for y in range(26, 31):
        f8[y] = stride_s1[y][:]
    clear_right_hanging_arm(f8)
    draw_arm_reach(f8, 17, 20, 20, 22, "bandage")
    draw_seed_bag(f8, 19, 21)

    f9 = make_crouch_frame(idle, dip=2, dx=1)
    for y in range(26, 31):
        f9[y] = stride_s1[y][:]
    clear_right_hanging_arm(f9)
    draw_seed_bag(f9, 18, 21)
    draw_arm_reach(f9, 18, 19, 24, 21, "bandage")
    for sx, sy, c in (
        (25, 22, BAG_L),
        (27, 23, LEAF_L),
        (26, 25, BAG_L),
        (29, 25, BAG_M),
        (28, 28, LEAF_L),
        (30, 28, BAG_L),
    ):
        put_px(f9, sx, sy, c)

    # 10..13: Fishing
    f10 = shift_frame(idle, -1, -1)
    for y in range(29, 31):
        f10[y] = idle[y][:]
    clear_right_hanging_arm(f10)
    draw_arm_reach(f10, 15, 16, 13, 12, "bandage")
    rod10 = paint_line(f10, 16, 17, 7, 5, ROD_M)
    draw_bamboo_rod(f10, rod10, (7, 5), (14, 14))

    f11 = clone_frame(idle)
    clear_right_hanging_arm(f11)
    draw_arm_reach(f11, 16, 18, 21, 19, "bandage")
    rod11 = paint_line(f11, 18, 20, 30, 10, ROD_M)
    draw_bamboo_rod(f11, rod11, (30, 10), (20, 19))

    f12 = make_crouch_frame(idle, dip=1)
    clear_right_hanging_arm(f12)
    draw_arm_reach(f12, 16, 19, 21, 20, "bandage")
    rod12 = paint_line(f12, 18, 21, 30, 11, ROD_M)
    draw_bamboo_rod(f12, rod12, (30, 11), (20, 20))

    f13 = shift_frame(stride_s1, -1, 0)
    for y in range(29, 31):
        f13[y] = stride_s1[y][:]
    clear_right_hanging_arm(f13)
    draw_arm_reach(f13, 14, 18, 18, 17, "bandage")
    rod13 = paint_line(f13, 16, 19, 22, 11, ROD_M) + paint_line(f13, 22, 11, 27, 9, ROD_M) + [(28, 10)]
    draw_bamboo_rod(f13, rod13, (28, 10), (18, 17))
    put_px(f13, 27, 6, WATER_L); put_px(f13, 29, 8, WATER_L)

    return [f4, f5, water_frames[0], water_frames[1], f8, f9, f10, f11, f12, f13]


def extend_player_sheet() -> None:
    orig = read_sheet_frames(OUT_PNG)
    base_rows = [[orig[r][c] for c in range(4)] for r in range(4)]

    down_act = build_row_down_actions(base_rows[0][0])
    up_act = build_row_up_actions(base_rows[1][0])
    left_act = build_row_left_actions(base_rows[2][0], base_rows[2][1])
    right_act = build_row_right_actions(base_rows[3][0], base_rows[3][1])

    full: List[List[Frame]] = [
        base_rows[0] + down_act,
        base_rows[1] + up_act,
        base_rows[2] + left_act,
        base_rows[3] + right_act,
    ]

    cols = len(full[0])  # 14 cols
    rows = 4
    w, h = cols * 32, rows * 32
    buf = bytearray(w * h * 4)
    for r in range(rows):
        for c in range(cols):
            fr = full[r][c]
            for y in range(32):
                for x in range(32):
                    idx = ((r * 32 + y) * w + (c * 32 + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(OUT_PNG, w, h, buf)

    scale = 4
    pw, ph = w * scale, h * scale
    pbuf = bytearray(pw * ph * 4)
    for py in range(ph):
        sy = py // scale
        for px in range(pw):
            sx = px // scale
            idx_s = (sy * w + sx) * 4
            r_s, g_s, b_s, a_s = buf[idx_s : idx_s + 4]
            if a_s == 0:
                chk = ((px // 16 + py // 16) % 2) * 18 + 34
                rgba = bytes((chk, chk + 5, chk + 10, 255))
            else:
                rgba = bytes((r_s, g_s, b_s, 255))
            idx_p = (py * pw + px) * 4
            pbuf[idx_p : idx_p + 4] = rgba
    write_png(PREVIEW_PNG, pw, ph, pbuf)
    print(f"Extended {OUT_PNG} to {w}x{h} ({cols} cols x {rows} rows) & saved {PREVIEW_PNG}")


if __name__ == "__main__":
    extend_player_sheet()
