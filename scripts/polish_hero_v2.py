"""Extract and polish the uploaded anime swordsman 4x4 spritesheet into 128x128 player.png core."""
from __future__ import annotations

import os
from collections import deque
from typing import List, Tuple

from scripts.extract_npc_sheets import Frame, clean_cell_bg, find_split_y
from scripts.extract_sprites import RGBA, find_split_x, read_bmp, write_png
from scripts.polish_player import align_character_center_and_feet, downsample_at_scale, is_neutral_bright

SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"
BMP_PATH = os.path.join(SCRATCH_DIR, "hero_new.bmp")
OUT_PNG = os.path.join("public", "assets", "sprites", "player.png")
CORE_PREVIEW_PNG = os.path.join(SCRATCH_DIR, "hero_core_4x.png")


def clean_hero_pockets(cell: List[List[RGBA]], r: int, c: int) -> None:
    """Clear pure-white enclosed gaps between greaves or inside cobalt katana slash arcs."""
    ch = len(cell)
    cw = len(cell[0])
    ys_non_empty = [y for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    if not ys_non_empty:
        return
    min_y, max_y = min(ys_non_empty), max(ys_non_empty)
    body_h = max(1, max_y - min_y + 1)

    visited = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if visited[sy][sx] or not is_neutral_bright(cell[sy][sx], thresh=234, max_diff=18):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            visited[sy][sx] = True
            touches_slash_blue = False
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cw and 0 <= ny < ch):
                        continue
                    nr, ng, nb, na = cell[ny][nx]
                    if na > 0 and nb > 160 and nr < 140:
                        touches_slash_blue = True
                    if not visited[ny][nx] and is_neutral_bright((nr, ng, nb, na), thresh=234, max_diff=18):
                        visited[ny][nx] = True
                        q.append((nx, ny))

            cy_avg = sum(p[1] for p in comp) / len(comp)
            in_legs_zone = cy_avg >= min_y + body_h * 0.72 and len(comp) >= 6
            is_slash_gap = (c == 3) and touches_slash_blue and len(comp) >= 12
            if in_legs_zone or is_slash_gap:
                for x, y in comp:
                    cell[y][x] = (0, 0, 0, 0)


def clean_downsampled_slash_pockets(fr: Frame) -> None:
    """Clear trapped white gaps in 32x32 downsampled katana slash arcs."""
    visited = [[False] * 32 for _ in range(32)]
    for sy in range(32):
        for sx in range(32):
            r, g, b, a = fr[sy][sx]
            if visited[sy][sx] or a == 0 or not (r >= 220 and g >= 225 and b >= 230):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            visited[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < 32 and 0 <= ny < 32 and not visited[ny][nx]:
                        nr, ng, nb, na = fr[ny][nx]
                        if na > 0 and nr >= 220 and ng >= 225 and nb >= 230:
                            visited[ny][nx] = True
                            q.append((nx, ny))
            # Protect tiny 1-3px white hilt/wrap/plaster specks; only clear genuine trapped slash pools
            if len(comp) >= 5 and any(y >= 16 or x <= 8 or x >= 23 for x, y in comp):
                for x, y in comp:
                    fr[y][x] = (0, 0, 0, 0)


def dip_upper_torso(fr: Frame, dip: int = 1, waist_y: int = 24) -> Frame:
    """Apply subtle natural 1px weight bounce on walking contact steps while keeping boots grounded."""
    if dip == 0:
        return [row[:] for row in fr]
    out: Frame = [[(0, 0, 0, 0)] * 32 for _ in range(32)]
    for y in range(waist_y + 1, 32):
        out[y] = fr[y][:]
    for y in range(waist_y + 1):
        ny = y + dip
        if 0 <= ny <= waist_y + 1:
            for x in range(32):
                if fr[y][x][3] > 0:
                    out[ny][x] = fr[y][x]
    return out


def is_red_ribbon_px(px: RGBA) -> bool:
    r, g, b, a = px
    return a > 0 and r >= 110 and g <= 75 and b <= 85 and (r - g) >= 45


def draw_ribbon_wave(fr: Frame, pts: List[Tuple[int, int]], tip_pts: List[Tuple[int, int]]) -> None:
    RIB_D: RGBA = (128, 24, 34, 255)
    RIB_M: RGBA = (178, 42, 54, 255)
    RIB_L: RGBA = (224, 72, 82, 255)
    OL: RGBA = (10, 8, 12, 255)
    all_pts = pts + tip_pts
    pt_set = set(all_pts)
    for x, y in all_pts:
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + ox, y + oy
            if 0 <= nx < 32 and 0 <= ny < 32 and (nx, ny) not in pt_set and fr[ny][nx][3] == 0:
                fr[ny][nx] = OL
    for idx, (x, y) in enumerate(pts):
        if 0 <= x < 32 and 0 <= y < 32:
            fr[y][x] = RIB_L if idx % 2 == 0 else RIB_M
    for x, y in tip_pts:
        if 0 <= x < 32 and 0 <= y < 32:
            fr[y][x] = RIB_D


def paint_px(fr: Frame, x: int, y: int, col: RGBA) -> None:
    if 0 <= x < 32 and 0 <= y < 32:
        fr[y][x] = col


def draw_arm_chunk(
    fr: Frame,
    pts: List[Tuple[int, int]],
    style: str,
) -> None:
    """Draw a chunky 2px-thick 16-bit forearm with crisp outline so swinging arms never look 1px thin."""
    OL: RGBA = (8, 8, 12, 255)
    BLUE_M: RGBA = (36, 94, 174, 255)
    RED_BAND: RGBA = (182, 36, 46, 255)
    ARMOR_M: RGBA = (166, 176, 194, 255)
    ARMOR_L: RGBA = (224, 232, 244, 255)
    WRAP_D: RGBA = (176, 182, 194, 255)
    WRAP_L: RGBA = (238, 242, 248, 255)
    SKIN: RGBA = (242, 192, 146, 255)

    # Expand 1px path into chunky 2px-wide arm silhouette (self + right neighbor)
    thick: List[Tuple[int, int, int]] = []
    n = len(pts)
    for idx, (x, y) in enumerate(pts):
        thick.append((x, y, idx))
        if idx < n - 1:
            thick.append((x + 1, y, idx))

    pt_set = {(x, y) for x, y, _ in thick}
    for x, y, _ in thick:
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + ox, y + oy
            if 0 <= nx < 32 and 0 <= ny < 32 and (nx, ny) not in pt_set:
                fr[ny][nx] = OL
    for x, y, i in thick:
        if style == "silver":
            col = ARMOR_L if i == 0 else (WRAP_L if i >= n - 2 else ARMOR_M)
        else:
            col = BLUE_M if i == 0 else (RED_BAND if i == 1 and n >= 4 else (SKIN if i == n - 1 else (WRAP_L if i % 2 == 0 else WRAP_D)))
        paint_px(fr, x, y, col)


def shift_forearm_patch(
    src: Frame,
    dst: Frame,
    x0: int,
    x1: int,
    y0: int,
    y1: int,
    dx: int,
    dy: int,
) -> None:
    """Shift an existing chunky forearm block cleanly by (dx, dy) without hollowing its pixels."""
    for y in range(y0, y1):
        for x in range(x0, x1):
            if src[y][x][3] > 0:
                nx, ny = x + dx, y + dy
                if 0 <= nx < 32 and 0 <= ny < 32:
                    dst[ny][nx] = src[y][x]


def animate_walk_arms_and_ribbon(row_idx: int, step_idx: int, fr: Frame) -> Frame:
    """Give step_idx (1 or 2) chunky opposing arm swings, 1px bounce, and billowing red ribbon."""
    BLUE_D: RGBA = (22, 56, 118, 255)
    BLUE_M: RGBA = (36, 94, 174, 255)
    OL: RGBA = (8, 8, 12, 255)
    BELT_D: RGBA = (92, 52, 24, 255)

    out = dip_upper_torso(fr, dip=1, waist_y=24)
    ref = [row[:] for row in out]

    if row_idx == 0:
        # Seamless billowing ribbon anchored at x=19
        for y in range(12, 19):
            for x in range(19, 27):
                if is_red_ribbon_px(out[y][x]) or (out[y][x] == OL and x >= 21):
                    out[y][x] = (0, 0, 0, 0)
        if step_idx == 1:
            draw_ribbon_wave(out, [(19, 14), (20, 14), (21, 13), (22, 13), (23, 14)], [(24, 13), (24, 15)])
        else:
            draw_ribbon_wave(out, [(19, 15), (20, 15), (21, 15), (22, 16), (23, 16)], [(24, 15), (24, 17)])

        # Clear outer forearms y=19..26 & paste solid opposing arm chunks (-1/+1 vertical & slight swing)
        for y in range(19, 26):
            for x in range(6, 10):
                out[y][x] = (0, 0, 0, 0)
            for x in range(21, 25):
                out[y][x] = (0, 0, 0, 0)
        if step_idx == 1:
            # Left arm back/up (-1y, 0x), Right arm forward/down (+1y, 0x)
            shift_forearm_patch(ref, out, 7, 10, 20, 26, 0, -1)
            shift_forearm_patch(ref, out, 21, 24, 20, 25, 0, 1)
        else:
            shift_forearm_patch(ref, out, 7, 10, 20, 25, 0, 1)
            shift_forearm_patch(ref, out, 21, 24, 20, 26, 0, -1)

    elif row_idx == 1:
        for y in range(12, 19):
            for x in range(5, 12):
                if is_red_ribbon_px(out[y][x]) or (out[y][x] == OL and x <= 10):
                    out[y][x] = (0, 0, 0, 0)
        if step_idx == 1:
            draw_ribbon_wave(out, [(11, 14), (10, 14), (9, 13), (8, 13), (7, 14)], [(6, 13), (6, 15)])
        else:
            draw_ribbon_wave(out, [(11, 15), (10, 15), (9, 15), (8, 16), (7, 16)], [(6, 15), (6, 17)])

        for y in range(19, 26):
            for x in range(7, 11):
                out[y][x] = (0, 0, 0, 0)
            for x in range(21, 25):
                out[y][x] = (0, 0, 0, 0)
        if step_idx == 1:
            shift_forearm_patch(ref, out, 8, 11, 20, 26, 0, -1)
            shift_forearm_patch(ref, out, 21, 24, 20, 25, 0, 1)
        else:
            shift_forearm_patch(ref, out, 8, 11, 20, 25, 0, 1)
            shift_forearm_patch(ref, out, 21, 24, 20, 26, 0, -1)

    elif row_idx == 2:
        for y in range(12, 19):
            for x in range(18, 26):
                if is_red_ribbon_px(out[y][x]) or (out[y][x] == OL and x >= 19):
                    out[y][x] = (0, 0, 0, 0)
        if step_idx == 1:
            draw_ribbon_wave(out, [(18, 14), (19, 14), (20, 13), (21, 13), (23, 14)], [(24, 13), (24, 15)])
        else:
            draw_ribbon_wave(out, [(18, 15), (19, 15), (20, 15), (21, 16), (23, 16)], [(24, 15), (24, 17)])

        for y in range(19, 26):
            for x in range(15, 22):
                if out[y][x][3] == 0:
                    continue
                if x >= 19:
                    out[y][x] = OL if x == 19 else (0, 0, 0, 0)
                elif y >= 24:
                    out[y][x] = BELT_D if y == 24 else OL
                else:
                    out[y][x] = BLUE_M if x <= 17 else BLUE_D
        if step_idx == 1:
            # Bold silver armored arm swinging FORWARD Left + far hand peek behind waist
            draw_arm_chunk(out, [(16, 19), (15, 20), (13, 21), (11, 22)], "silver")
            draw_arm_chunk(out, [(19, 22), (20, 23)], "bandage")
        else:
            # Bold silver armored arm swinging BACKWARD Right + far hand forward Left
            draw_arm_chunk(out, [(16, 19), (17, 20), (18, 22), (20, 23)], "silver")
            draw_arm_chunk(out, [(12, 22), (11, 23)], "bandage")

    else:
        for y in range(12, 19):
            for x in range(5, 13):
                if is_red_ribbon_px(out[y][x]) or (out[y][x] == OL and x <= 11):
                    out[y][x] = (0, 0, 0, 0)
        if step_idx == 1:
            draw_ribbon_wave(out, [(13, 14), (12, 14), (11, 13), (10, 13), (8, 14)], [(7, 13), (7, 15)])
        else:
            draw_ribbon_wave(out, [(13, 15), (12, 15), (11, 15), (10, 16), (8, 16)], [(7, 15), (7, 17)])

        for y in range(19, 26):
            for x in range(9, 15):
                if out[y][x][3] == 0:
                    continue
                if x <= 10:
                    out[y][x] = OL if x == 10 else (0, 0, 0, 0)
                elif y >= 24:
                    out[y][x] = BELT_D if y == 24 else OL
                else:
                    out[y][x] = BLUE_M if x >= 12 else BLUE_D
        if step_idx == 1:
            # Bold bandaged left arm swinging BACKWARD Left + far gauntlet peeks Right
            draw_arm_chunk(out, [(12, 19), (11, 20), (10, 22), (8, 23)], "bandage")
            draw_arm_chunk(out, [(18, 22), (19, 23)], "silver")
        else:
            # Bold bandaged left arm swinging FORWARD Right + far gauntlet behind Left
            draw_arm_chunk(out, [(13, 19), (14, 20), (16, 22), (18, 22)], "bandage")
            draw_arm_chunk(out, [(10, 22), (9, 23)], "silver")

    return out


def lock_upper_and_mirror_legs(
    row_idx: int,
    idle_fr: Frame,
    stride_fr: Frame,
    waist_y: int = 23,
) -> Tuple[Frame, Frame]:
    """Lock idle head seam while animating opposing legs, swinging arms, bounce, & flowing ribbon."""
    step1 = [row[:] for row in idle_fr]
    step2 = [row[:] for row in idle_fr]
    torso_pts = [x for y in range(14, waist_y + 1) for x in range(32) if idle_fr[y][x][3] > 0]
    mirror_sum = round(min(torso_pts) + max(torso_pts)) if torso_pts else 30

    for y in range(waist_y + 1, 31):
        for x in range(32):
            px = stride_fr[y][x]
            step1[y][x] = px if px[3] > 0 else (0, 0, 0, 0)
            mx = mirror_sum - x
            if 0 <= mx < 32:
                step2[y][mx] = px if px[3] > 0 else (0, 0, 0, 0)
    return (
        animate_walk_arms_and_ribbon(row_idx, 1, step1),
        animate_walk_arms_and_ribbon(row_idx, 2, step2),
    )


def save_preview(buf: bytearray, w: int, h: int, path: str, scale: int = 4) -> None:
    pw, ph = w * scale, h * scale
    pbuf = bytearray(pw * ph * 4)
    for py in range(ph):
        sy = py // scale
        for px in range(pw):
            sx = px // scale
            idx_s = (sy * w + sx) * 4
            rs, gs, bs, as_ = buf[idx_s : idx_s + 4]
            if as_ == 0:
                chk = ((px // 16 + py // 16) % 2) * 18 + 34
                rgba = bytes((chk, chk + 5, chk + 10, 255))
            else:
                rgba = bytes((rs, gs, bs, 255))
            idx_p = (py * pw + px) * 4
            pbuf[idx_p : idx_p + 4] = rgba
    write_png(path, pw, ph, pbuf)


def build_core_hero_sheet() -> None:
    w, h, grid = read_bmp(BMP_PATH)
    xs = [
        0,
        find_split_x(grid, w, h, w // 4),
        find_split_x(grid, w, h, w // 2),
        find_split_x(grid, w, h, (w * 3) // 4),
        w,
    ]
    ys = [
        0,
        find_split_y(grid, w, h, h // 4),
        find_split_y(grid, w, h, h // 2),
        find_split_y(grid, w, h, (h * 3) // 4),
        h,
    ]

    cleaned: List[List[List[List[RGBA]]]] = []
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
    uniform_scale = 29.0 / avg_idle_h

    def ds(r_idx: int, c_idx: int) -> Frame:
        raw = downsample_at_scale(cleaned[r_idx][c_idx], uniform_scale, 32, flip_h=False)
        return align_character_center_and_feet(raw, 30)

    def align_stride_horizontally(idle_fr: Frame, stride_fr: Frame) -> Frame:
        """Align stride frame's head horizontally onto idle frame's head so mirrored walk legs center cleanly."""
        idle_hx = [x for y in range(4, 15) for x in range(32) if idle_fr[y][x][3] > 0]
        str_hx = [x for y in range(4, 15) for x in range(32) if stride_fr[y][x][3] > 0]
        if not idle_hx or not str_hx:
            return stride_fr
        dx = round((min(idle_hx) + max(idle_hx)) / 2 - (min(str_hx) + max(str_hx)) / 2)
        if dx == 0:
            return stride_fr
        shifted: Frame = [[(0, 0, 0, 0)] * 32 for _ in range(32)]
        for y in range(32):
            for x in range(32):
                nx = x + dx
                if 0 <= nx < 32:
                    shifted[y][nx] = stride_fr[y][x]
        return shifted

    down_idle = ds(0, 0)
    down_s1, down_s2 = lock_upper_and_mirror_legs(0, down_idle, align_stride_horizontally(down_idle, ds(0, 1)), waist_y=24)

    up_idle = ds(1, 0)
    up_s1, up_s2 = lock_upper_and_mirror_legs(1, up_idle, align_stride_horizontally(up_idle, ds(1, 1)), waist_y=24)

    # Row 2 (Left): asymmetric silver pauldron stays locked on Col 0 upper torso, stride alternates cleanly
    left_idle = ds(2, 0)
    left_s1, left_s2 = lock_upper_and_mirror_legs(2, left_idle, align_stride_horizontally(left_idle, ds(2, 1)), waist_y=24)

    # Row 3 (Right): asymmetric red armband & white wrist wraps stay locked on Col 0 upper torso
    right_idle = ds(3, 0)
    right_s1, right_s2 = lock_upper_and_mirror_legs(3, right_idle, align_stride_horizontally(right_idle, ds(3, 1)), waist_y=24)

    frames: List[List[Frame]] = [
        [down_idle, down_s1, down_s2, ds(0, 3)],
        [up_idle, up_s1, up_s2, ds(1, 3)],
        [left_idle, left_s1, left_s2, ds(2, 3)],
        [right_idle, right_s1, right_s2, ds(3, 3)],
    ]
    for r in range(4):
        clean_downsampled_slash_pockets(frames[r][3])

    buf = bytearray(128 * 128 * 4)
    for r in range(4):
        for c in range(4):
            fr = frames[r][c]
            for y in range(32):
                for x in range(32):
                    idx = ((r * 32 + y) * 128 + (c * 32 + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(OUT_PNG, 128, 128, buf)
    save_preview(buf, 128, 128, CORE_PREVIEW_PNG, scale=4)
    print(f"Wrote {OUT_PNG} (128x128) & {CORE_PREVIEW_PNG}, avg_idle_h={avg_idle_h:.1f}")


if __name__ == "__main__":
    build_core_hero_sheet()
