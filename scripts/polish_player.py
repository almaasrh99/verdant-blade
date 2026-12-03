"""Extract and polish the new Rune-Factory-inspired 16-bit Hero sprite sheet into 128x128 player.png."""
from __future__ import annotations

import os
from collections import Counter, deque
from typing import List, Tuple

from scripts.extract_sprites import RGBA, find_split_x, read_bmp, write_png
from scripts.extract_npc_sheets import Frame, clean_cell_bg, find_split_y

SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"
BMP_PATH = os.path.join(SCRATCH_DIR, "player_new.bmp")
OUT_PNG = os.path.join("public", "assets", "sprites", "player.png")
PREVIEW_PNG = os.path.join(SCRATCH_DIR, "player_preview_4x.png")


def is_neutral_bright(px: RGBA, thresh: int = 236, max_diff: int = 16) -> bool:
    r, g, b, a = px
    return a > 0 and r >= thresh and g >= thresh and b >= thresh and (max(r, g, b) - min(r, g, b)) <= max_diff


def remove_leg_and_slash_pockets(cell: List[List[RGBA]], r: int, c: int) -> None:
    """Clear pure-white enclosed gaps between boots or inside sword slash arcs while keeping eyes/collar safe."""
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
            if visited[sy][sx] or not is_neutral_bright(cell[sy][sx]):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            visited[sy][sx] = True
            touches_cyan = False
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cw and 0 <= ny < ch):
                        continue
                    np = cell[ny][nx]
                    if np[3] > 0 and np[2] > 180 and np[1] > 165 and np[0] < 130:
                        touches_cyan = True
                    if not visited[ny][nx] and is_neutral_bright(np):
                        visited[ny][nx] = True
                        q.append((nx, ny))

            cy_avg = sum(p[1] for p in comp) / len(comp)
            in_legs_zone = cy_avg >= min_y + body_h * 0.68
            is_slash_gap = (c == 3) and touches_cyan and len(comp) >= 12
            if in_legs_zone or is_slash_gap:
                for x, y in comp:
                    cell[y][x] = (0, 0, 0, 0)


def downsample_at_scale(
    cell: List[List[RGBA]],
    scale: float,
    target_size: int = 32,
    flip_h: bool = False,
) -> Frame:
    ch = len(cell)
    cw = len(cell[0])
    pts = [(x, y) for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    out: Frame = [[(0, 0, 0, 0)] * target_size for _ in range(target_size)]
    if not pts:
        return out

    min_x = min(p[0] for p in pts)
    max_x = max(p[0] for p in pts)
    min_y = min(p[1] for p in pts)
    max_y = max(p[1] for p in pts)
    bw = max_x - min_x + 1
    bh = max_y - min_y + 1

    eff_scale = min(scale, (target_size - 1) / bw, (target_size - 1) / bh)
    dw = max(1, round(bw * eff_scale))
    dh = max(1, round(bh * eff_scale))
    ox = (target_size - dw) // 2
    oy = target_size - 1 - dh  # Anchor feet cleanly at y = 30

    for dy in range(dh):
        sy0 = min_y + int(dy / eff_scale)
        sy1 = min(max_y + 1, max(sy0 + 1, min_y + int((dy + 1) / eff_scale)))
        for dx in range(dw):
            sx0 = min_x + int(dx / eff_scale)
            sx1 = min(max_x + 1, max(sx0 + 1, min_x + int((dx + 1) / eff_scale)))
            total = (sy1 - sy0) * (sx1 - sx0)
            opaque = [cell[sy][sx] for sy in range(sy0, sy1) for sx in range(sx0, sx1) if cell[sy][sx][3] > 0]
            if not opaque or len(opaque) * 3 < total:
                continue

            buckets = Counter((p[0] // 22, p[1] // 22, p[2] // 22) for p in opaque)
            top_bucket = buckets.most_common(1)[0][0]
            cluster = [p for p in opaque if (p[0] // 22, p[1] // 22, p[2] // 22) == top_bucket]
            r = sum(p[0] for p in cluster) // len(cluster)
            g = sum(p[1] for p in cluster) // len(cluster)
            b = sum(p[2] for p in cluster) // len(cluster)

            tx = ox + (dw - 1 - dx if flip_h else dx)
            ty = oy + dy
            if 0 <= tx < target_size and 0 <= ty < target_size:
                out[ty][tx] = (r, g, b, 255)

    # Remove single isolated 1px noise specks
    for y in range(target_size):
        for x in range(target_size):
            if out[y][x][3] == 0:
                continue
            nbrs = sum(
                1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if 0 <= x + dx < target_size and 0 <= y + dy < target_size and out[y + dy][x + dx][3] > 0
            )
            if nbrs == 0:
                out[y][x] = (0, 0, 0, 0)

    return out


def align_character_center_and_feet(fr: Frame, target_foot_y: int = 30) -> Frame:
    """Ensure every frame's solid pixels sit cleanly centered horizontally and grounded at target_foot_y."""
    pts = [(x, y) for y in range(32) for x in range(32) if fr[y][x][3] > 0]
    if not pts:
        return fr
    max_y = max(p[1] for p in pts)
    dy = target_foot_y - max_y
    if dy == 0:
        return fr
    shifted: Frame = [[(0, 0, 0, 0)] * 32 for _ in range(32)]
    for y in range(32):
        ny = y + dy
        if 0 <= ny < 32:
            for x in range(32):
                if fr[y][x][3] > 0:
                    shifted[ny][x] = fr[y][x]
    return shifted


def clean_slash_white_pockets(fr: Frame) -> None:
    """Remove trapped bright white/icy background pools inside cyan sword slash loops on col 3."""
    visited = [[False] * 32 for _ in range(32)]
    for sy in range(32):
        for sx in range(32):
            r, g, b, a = fr[sy][sx]
            if visited[sy][sx] or a == 0 or not (r >= 220 and g >= 244 and b >= 244):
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
                        if na > 0 and nr >= 220 and ng >= 244 and nb >= 244:
                            visited[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) >= 4:
                for x, y in comp:
                    fr[y][x] = (0, 0, 0, 0)


def flip_frame_h(fr: Frame) -> Frame:
    return [row[::-1] for row in fr]


def make_side_right_idle(step1: Frame) -> Frame:
    """Create a rock-steady right-facing idle frame sharing exact head & upper armor of step1."""
    idle = [row[:] for row in step1]
    OL = (6, 2, 2, 255)
    SLV_DARK = (46, 54, 71, 255)
    TAUPE_D = (128, 112, 86, 255)
    TAUPE_L = (165, 152, 125, 255)
    SKIN = (246, 189, 142, 255)
    CRIM_D = (108, 36, 56, 255)
    CRIM_L = (148, 47, 70, 255)
    CREAM = (204, 188, 154, 255)
    PANT = (28, 35, 47, 255)
    BOOT_L = (166, 154, 124, 255)
    BOOT_D = (132, 110, 82, 255)
    VEST_D = (138, 84, 30, 255)
    VEST_L = (184, 124, 47, 255)

    # Clear lower arms/coattails/legs below shoulder trim (y=16..31) while keeping exact chest centerline x=15..18
    for y in range(16, 32):
        for x in range(32):
            if y <= 20 and 15 <= x <= 18:
                continue
            idle[y][x] = (0, 0, 0, 0)

    def put(x: int, y: int, c: RGBA) -> None:
        if 0 <= x < 32 and 0 <= y < 32:
            idle[y][x] = c

    # Re-anchor torso/chest outline smoothly at y=16..20 and resting side arm down at x=12..14
    rows_lower: List[Tuple[int, str]] = [
        (16, "           ###         "),
        (17, "          #SS          "),
        (18, "         ##GG#         "),
        (19, "         #GGGG         "),
        (20, "         #GGGG####     "),
        (21, "         #GGGG#C+#     "),
        (22, "         ##CC#CCC##    "),
        (23, "          #CCCCCCCC#   "),
        (24, "          #CCWWCCWW#   "),
        (25, "          ##########   "),
        (26, "           #PP##PP#    "),
        (27, "           #BB##BB#    "),
        (28, "           #BB##BBB#   "),
        (29, "           #dd##ddd#   "),
        (30, "           #########   "),
    ]
    # Overlay palette legend on top of intact chest x=15..18 (rows 16..20)
    cmap = {
        "#": OL,
        "S": SLV_DARK,
        "G": TAUPE_L,
        "+": TAUPE_D,
        "C": CRIM_L,
        "W": CREAM,
        "P": PANT,
        "B": BOOT_L,
        "d": BOOT_D,
    }
    for y, line in rows_lower:
        for idx, ch in enumerate(line):
            x = idx
            if ch != " " and ch in cmap:
                # Preserve exact chest vest shading x=15..18 on y=16..19
                if y <= 19 and 14 <= x <= 18 and idle[y][x][3] > 0:
                    continue
                put(x, y, cmap[ch])

    # Crisp vest, sleeve & belt shading across front chest/waist y=16..21
    put(14, 17, VEST_D); put(15, 17, VEST_L); put(16, 17, VEST_L); put(17, 17, VEST_L); put(18, 17, OL)
    put(14, 18, VEST_D); put(15, 18, VEST_L); put(16, 18, VEST_L); put(17, 18, VEST_L); put(18, 18, OL)
    put(14, 19, VEST_D); put(15, 19, VEST_L); put(16, 19, VEST_L); put(17, 19, VEST_D); put(18, 19, OL)
    put(14, 20, OL);     put(15, 20, OL);     put(16, 20, VEST_D); put(17, 20, OL);     put(18, 20, OL)
    put(13, 17, SLV_DARK)
    put(12, 16, SLV_DARK); put(13, 16, SLV_DARK); put(14, 16, SLV_DARK)
    put(11, 22, CRIM_D); put(14, 22, CRIM_L); put(15, 22, CRIM_L); put(16, 22, CRIM_L)
    put(15, 21, OL); put(16, 21, OL); put(17, 21, CRIM_D); put(18, 21, OL)
    return idle


def lock_head_and_mirror_stride(idle_fr: Frame, stride_fr: Frame, lock_y_end: int = 21) -> Tuple[Frame, Frame]:
    """Lock idle upper head/torso identically across both step frames and mirror lower legs cleanly around x=15."""
    step1 = [row[:] for row in idle_fr]
    step2 = [row[:] for row in idle_fr]
    for y in range(lock_y_end + 1, 31):
        src_y = y - 1
        for x in range(32):
            step1[y][x] = stride_fr[src_y][x] if stride_fr[src_y][x][3] > 0 else (0, 0, 0, 0)
            mx = 30 - x
            step2[y][mx if 0 <= mx < 32 else x] = step1[y][x]
    # Copy subtle swinging outer arms from stride without shifting locked head/torso
    for y in range(17, lock_y_end + 1):
        src_y = y - 1
        for x in list(range(0, 11)) + list(range(21, 32)):
            step1[y][x] = stride_fr[src_y][x]
            mx = 30 - x
            if 0 <= mx < 32:
                step2[y][mx] = stride_fr[src_y][x]
    return step1, step2


def build_player_sheet() -> None:
    w, h, grid = read_bmp(BMP_PATH)
    xs = [0, find_split_x(grid, w, h, w // 4), find_split_x(grid, w, h, w // 2), find_split_x(grid, w, h, (w * 3) // 4), w]
    ys = [0, find_split_y(grid, w, h, h // 4), find_split_y(grid, w, h, h // 2), find_split_y(grid, w, h, (h * 3) // 4), h]

    cleaned: List[List[List[List[RGBA]]]] = []
    idle_heights: List[int] = []
    for r in range(4):
        row_cells = []
        for c in range(4):
            cx, cy = xs[c], ys[r]
            cw, ch = xs[c + 1] - xs[c], ys[r + 1] - ys[r]
            cell = clean_cell_bg(grid, cx, cy, cw, ch)
            remove_leg_and_slash_pockets(cell, r, c)
            row_cells.append(cell)
            if c == 0:
                pts_y = [y for y in range(len(cell)) for x in range(len(cell[0])) if cell[y][x][3] > 0]
                if pts_y:
                    idle_heights.append(max(pts_y) - min(pts_y) + 1)
        cleaned.append(row_cells)

    avg_idle_h = sum(idle_heights) / max(1, len(idle_heights))
    uniform_scale = 29.0 / avg_idle_h

    ds = lambda r_idx, c_idx, flip=False: align_character_center_and_feet(
        downsample_at_scale(cleaned[r_idx][c_idx], uniform_scale, 32, flip_h=flip), 30
    )

    # Row 0 (Down) & Row 1 (Up): Lock head & upper torso onto idle and mirror clean stride legs
    down_idle = ds(0, 0)
    down_s1, down_s2 = lock_head_and_mirror_stride(down_idle, ds(0, 1), lock_y_end=21)

    up_idle = ds(1, 0)
    up_s1, up_s2 = lock_head_and_mirror_stride(up_idle, ds(1, 1), lock_y_end=21)

    # Row 3 (Right) & Row 2 (Left): Lock r3 c1's crisp side head onto r3 c2 & new r3 c0 idle, then mirror identically for Left!
    right_s1 = ds(3, 1)
    right_s2 = ds(3, 2)
    for y in range(1, 15):
        right_s2[y] = right_s1[y][:]
    right_idle = make_side_right_idle(right_s1)

    frames: List[List[Frame]] = [
        [down_idle, down_s1, down_s2, ds(0, 3)],
        [up_idle, up_s1, up_s2, ds(1, 3)],
        [flip_frame_h(right_idle), flip_frame_h(right_s1), flip_frame_h(right_s2), ds(2, 3)],
        [right_idle, right_s1, right_s2, ds(3, 3)],
    ]
    for r in range(4):
        clean_slash_white_pockets(frames[r][3])

    # Crisp sapphire-blue irises on attack frames (r0 c3, r2 c3, r3 c3) matching idle gaze
    frames[0][3][14][12] = (28, 94, 214, 255)
    frames[0][3][14][17] = (28, 94, 214, 255)
    frames[2][3][12][15] = (28, 94, 214, 255)
    frames[3][3][12][15] = (28, 94, 214, 255)

    # Save 128x128 game spritesheet
    buf = bytearray(128 * 128 * 4)
    for r in range(4):
        for c in range(4):
            fr = frames[r][c]
            for y in range(32):
                for x in range(32):
                    idx = ((r * 32 + y) * 128 + (c * 32 + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(OUT_PNG, 128, 128, buf)

    # Also save 4x nearest-neighbor checkerboard preview for crisp visual inspection
    scale_p = 4
    pw, ph = 128 * scale_p, 128 * scale_p
    pbuf = bytearray(pw * ph * 4)
    for py in range(ph):
        sy = py // scale_p
        for px in range(pw):
            sx = px // scale_p
            idx_s = (sy * 128 + sx) * 4
            r_s, g_s, b_s, a_s = buf[idx_s : idx_s + 4]
            if a_s == 0:
                chk = ((px // 16 + py // 16) % 2) * 18 + 34
                rgba = bytes((chk, chk + 4, chk + 10, 255))
            else:
                rgba = bytes((r_s, g_s, b_s, 255))
            idx_p = (py * pw + px) * 4
            pbuf[idx_p : idx_p + 4] = rgba
    write_png(PREVIEW_PNG, pw, ph, pbuf)
    print(f"Wrote {OUT_PNG} (128x128) and {PREVIEW_PNG} (512x512), avg_idle_h={avg_idle_h:.1f}")


if __name__ == "__main__":
    build_player_sheet()
