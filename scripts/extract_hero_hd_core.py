"""Extract and unify the newly generated 4x4 HD pixel-art hero spritesheets into crisp 96x96 core frames."""
from __future__ import annotations

import os
from collections import Counter, deque
from typing import List, Tuple

from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, clean_cell_bg, find_split_x, read_bmp, write_png
from scripts.hd_character_rig import EMP, HD_FRAME_SIZE, save_sheet_and_preview

SCRATCH_DIR = r"C:\Users\AlmaasRH\.gemini\antigravity\brain\5ad42028-6c07-45f7-b313-1f5263361b9c\scratch"
V1_BMP = os.path.join(SCRATCH_DIR, "gen_v1.bmp")
V3_BMP = os.path.join(SCRATCH_DIR, "gen_v3.bmp")
CORE_PNG = os.path.join(SCRATCH_DIR, "hero_hd_core_4x4.png")
CORE_PREVIEW = os.path.join(SCRATCH_DIR, "hero_hd_core_zoom3x.png")
IDLE_6X = os.path.join(SCRATCH_DIR, "hero_hd_core_idle_6x.png")

TARGET_IDLE_H = 84
FOOT_BASE_Y = 91
OUTLINE_DARK: RGBA = (24, 20, 32, 255)


def is_bright_neutral(px: RGBA, thresh: int = 230, max_diff: int = 24) -> bool:
    r, g, b, a = px
    return a > 0 and r >= thresh and g >= thresh and b >= thresh and (max(r, g, b) - min(r, g, b)) <= max_diff


def clean_internal_white_pockets(cell: Frame, is_attack: bool) -> None:
    """Clear trapped white background pockets between legs, under arms/ribbon, and inside slash arcs."""
    ch = len(cell)
    cw = len(cell[0])
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    if not pts_y:
        return
    min_y, max_y = min(pts_y), max(pts_y)
    bh = max(1, max_y - min_y + 1)

    visited = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if visited[sy][sx] or not is_bright_neutral(cell[sy][sx], thresh=230, max_diff=26):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            visited[sy][sx] = True
            touches_cyan = False
            touches_skin = False
            touches_blue = False
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cw and 0 <= ny < ch):
                        continue
                    nr, ng, nb, na = cell[ny][nx]
                    if na > 0:
                        if nb > 175 and nr < 135:
                            touches_cyan = True
                        if nr > 190 and 120 <= ng <= 195 and nb < 155:
                            touches_skin = True
                        if nb > 130 and nr < 85 and ng < 135:
                            touches_blue = True
                    if not visited[ny][nx] and is_bright_neutral((nr, ng, nb, na), thresh=230, max_diff=26):
                        visited[ny][nx] = True
                        q.append((nx, ny))

            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_y = (cy_avg - min_y) / bh
            in_leg_gap = rel_y >= 0.72 and len(comp) >= 12
            in_arm_waist_gap = 0.50 <= rel_y <= 0.76 and len(comp) >= 40 and not touches_blue
            in_slash_arc = is_attack and touches_cyan and len(comp) >= 12
            # Never clear cheek plaster or collar inside upper head/face core
            in_ribbon_loop = rel_y <= 0.56 and len(comp) >= 55 and not touches_skin
            if in_leg_gap or in_arm_waist_gap or in_slash_arc or in_ribbon_loop:
                for x, y in comp:
                    cell[y][x] = EMP


def trim_white_halo_fringe(cell: Frame) -> None:
    """Remove 1-2px bright greyish/white anti-aliased fringe left along outer silhouettes."""
    ch = len(cell)
    cw = len(cell[0])
    for _ in range(3):
        to_clear: List[Tuple[int, int]] = []
        for y in range(ch):
            for x in range(cw):
                r, g, b, a = cell[y][x]
                if a == 0:
                    continue
                if r >= 182 and g >= 182 and b >= 182 and (max(r, g, b) - min(r, g, b)) <= 32:
                    adj_empty = any(
                        0 <= x + dx < cw and 0 <= y + dy < ch and cell[y + dy][x + dx][3] == 0
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    )
                    if adj_empty:
                        to_clear.append((x, y))
        if not to_clear:
            break
        for x, y in to_clear:
            cell[y][x] = EMP


def strip_outer_halo_96(fr: Frame, is_attack: bool = False) -> Frame:
    """Clean tiny disconnected specks & any bright edge pixels sitting outside dark outlines."""
    out = [row[:] for row in fr]
    # 1. Remove any bright neutral pixel directly bordering empty space (except white slash core)
    for _ in range(2):
        to_clear: List[Tuple[int, int]] = []
        for y in range(HD_FRAME_SIZE):
            for x in range(HD_FRAME_SIZE):
                r, g, b, a = out[y][x]
                if a == 0:
                    continue
                if is_attack and b > r + 25 and b > 170:
                    continue
                if r >= 170 and g >= 170 and b >= 170 and (max(r, g, b) - min(r, g, b)) <= 34:
                    adj_empty = any(
                        0 <= x + dx < HD_FRAME_SIZE and 0 <= y + dy < HD_FRAME_SIZE and out[y + dy][x + dx][3] == 0
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    )
                    if adj_empty:
                        to_clear.append((x, y))
        if not to_clear:
            break
        for x, y in to_clear:
            out[y][x] = EMP

    # 2. Remove tiny isolated floating specks <= 4px (e.g., stray ribbon edge dust)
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
            if len(comp) <= 4:
                for x, y in comp:
                    out[y][x] = EMP
    return out


def downsample_crisp_96(cell: Frame, scale: float, flip_h: bool = False) -> Frame:
    """Downsample high-res pixel-art cell onto 96x96 using dominant color-cluster mode."""
    ch = len(cell)
    cw = len(cell[0])
    pts = [(x, y) for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    if not pts:
        return out

    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    min_y, max_y = min(p[1] for p in pts), max(p[1] for p in pts)
    bw = max_x - min_x + 1
    bh = max_y - min_y + 1

    eff_scale = min(scale, (HD_FRAME_SIZE - 4) / bw, (HD_FRAME_SIZE - 4) / bh)
    dw = max(1, round(bw * eff_scale))
    dh = max(1, round(bh * eff_scale))
    ox = (HD_FRAME_SIZE - dw) // 2
    oy = FOOT_BASE_Y - dh + 1

    for dy in range(dh):
        sy0 = min_y + int(dy / eff_scale)
        sy1 = min(max_y + 1, max(sy0 + 1, min_y + int((dy + 1) / eff_scale)))
        for dx in range(dw):
            sx0 = min_x + int(dx / eff_scale)
            sx1 = min(max_x + 1, max(sx0 + 1, min_x + int((dx + 1) / eff_scale)))
            total = (sy1 - sy0) * (sx1 - sx0)
            opaque = [cell[sy][sx] for sy in range(sy0, sy1) for sx in range(sx0, sx1) if cell[sy][sx][3] > 0]
            if not opaque or len(opaque) * 2 < total:
                continue

            buckets = Counter((p[0] // 22, p[1] // 22, p[2] // 22) for p in opaque)
            top_bucket = buckets.most_common(1)[0][0]
            cluster = [p for p in opaque if (p[0] // 22, p[1] // 22, p[2] // 22) == top_bucket]
            r = sum(p[0] for p in cluster) // len(cluster)
            g = sum(p[1] for p in cluster) // len(cluster)
            b = sum(p[2] for p in cluster) // len(cluster)

            tx = ox + (dw - 1 - dx if flip_h else dx)
            ty = oy + dy
            if 0 <= tx < HD_FRAME_SIZE and 0 <= ty < HD_FRAME_SIZE:
                out[ty][tx] = (r, g, b, 255)
    return out


def align_center_by_head(fr: Frame, target_cx: float = 47.5, foot_y: int = FOOT_BASE_Y) -> Frame:
    pts = [(x, y) for y in range(HD_FRAME_SIZE) for x in range(HD_FRAME_SIZE) if fr[y][x][3] > 0]
    if not pts:
        return fr
    max_y = max(p[1] for p in pts)
    min_y = min(p[1] for p in pts)
    core_xs = [x for y in range(min_y + 4, min_y + int((max_y - min_y) * 0.55)) for x in range(HD_FRAME_SIZE) if fr[y][x][3] > 0]
    if core_xs:
        core_xs.sort()
        cx = (core_xs[len(core_xs) // 10] + core_xs[(len(core_xs) * 9) // 10]) * 0.5
        dx = round(target_cx - cx)
    else:
        dx = 0
    dy = foot_y - max_y
    if dx == 0 and dy == 0:
        return fr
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


def align_stride_to_idle(idle: Frame, target: Frame) -> Frame:
    def head_cx(fr: Frame) -> float:
        pts = [(x, y) for y in range(6, 40) for x in range(25, 72) if fr[y][x][3] > 0]
        if not pts:
            return 47.5
        xs = sorted(p[0] for p in pts)
        return (xs[len(xs) // 8] + xs[(len(xs) * 7) // 8]) * 0.5

    dx = round(head_cx(idle) - head_cx(target))
    if dx == 0:
        return target
    out: Frame = [[EMP] * HD_FRAME_SIZE for _ in range(HD_FRAME_SIZE)]
    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < HD_FRAME_SIZE and target[y][x][3] > 0:
                out[y][nx] = target[y][x]
    return out


def unify_up_boots_silver(fr: Frame) -> Frame:
    """Shift Row 1 (Up) brownish boots into matching steel-silver greaves & boots."""
    out = [row[:] for row in fr]
    for y in range(70, 92):
        for x in range(28, 68):
            r, g, b, a = out[y][x]
            if a == 0:
                continue
            # Preserve dark outline ink
            if r < 30 and g < 26 and b < 36:
                continue
            # Convert warm brown leather hues to cool silver steel
            if r >= b + 4:
                lum = int(0.30 * r + 0.55 * g + 0.15 * b)
                if y >= 87:
                    val = max(46, min(110, lum + 18))
                    out[y][x] = (val - 6, val - 2, min(255, val + 12), 255)
                else:
                    val = max(72, min(215, int(lum * 1.65) + 32))
                    out[y][x] = (val - 12, val - 4, min(255, val + 14), 255)
    return out


def copy_clean_face_down(idle: Frame, stride: Frame) -> Frame:
    """Keep crisp expressive eyes/brows/face from Row 0 idle onto Row 0 walk strides cleanly."""
    out = [row[:] for row in stride]
    # Copy clean inner face/eye patch (x=37..58, y=24..37) aligned vertically by eye top
    for y in range(24, 37):
        for x in range(37, 58):
            r, g, b, a = idle[y][x]
            if a > 0:
                # Only copy eye/brow/plaster/skin details cleanly inside face bounds
                sr, sg, sb, sa = out[y][x]
                if sa > 0 and not (max(sr, sg, sb) < 42 and y <= 26):
                    out[y][x] = idle[y][x]
    return out


def add_left_profile_details(fr: Frame, is_attack: bool = False) -> Frame:
    """Ensure flipped Left-facing frames from v3(3,2)/(3,3) have matching red armband & cheek bandage."""
    out = [row[:] for row in fr]
    arm_pts = [
        (x, y)
        for y in range(47, 57)
        for x in range(40, 64)
        if out[y][x][3] > 0 and out[y][x][2] > out[y][x][0] + 35 and out[y][x][2] > 105
    ]
    if arm_pts:
        cy = int(round(sum(p[1] for p in arm_pts) / len(arm_pts))) + 1
        for y in (cy - 1, cy, cy + 1):
            for x in range(40, 64):
                r, g, b, a = out[y][x]
                if a > 0 and b > r + 25 and b > 95:
                    out[y][x] = (214, 58, 66, 255) if y == cy - 1 else ((182, 38, 48, 255) if y == cy else (136, 26, 36, 255))

    skin_pts = [
        (x, y)
        for y in range(22, 42)
        for x in range(28, 56)
        if out[y][x][3] > 0 and out[y][x][0] > 195 and 115 <= out[y][x][1] <= 210 and out[y][x][2] < 165
    ]
    if skin_pts:
        bx = min(p[0] for p in skin_pts) + (6 if not is_attack else 7)
        by = min(p[1] for p in skin_pts) + 9
        for dy, cols in ((0, (0, 1)), (1, (-1, 0, 1)), (2, (-1, 0))):
            for dx in cols:
                tx, ty = bx + dx, by + dy
                if 0 <= tx < HD_FRAME_SIZE and 0 <= ty < HD_FRAME_SIZE and out[ty][tx][3] > 0:
                    out[ty][tx] = (242, 246, 252, 255) if dy < 2 else (196, 206, 224, 255)
    return out


def normalize_outline_tone(fr: Frame) -> Frame:
    out = [row[:] for row in fr]
    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            r, g, b, a = out[y][x]
            if a > 0 and r < 24 and g < 24 and b < 30:
                out[y][x] = OUTLINE_DARK
    return out


def polish_idle_quirks(core: List[List[Frame]]) -> None:
    """Surgical pixel fixes for tiny edge pockets observed on zoomed inspection."""
    # 1. Row 0 Col 0: clear trapped 1px white elbow gap & 2px light-grey calf fringe
    r0_0 = core[0][0]
    for tx, ty in ((36, 60), (51, 78), (52, 78), (52, 77)):
        if r0_0[ty][tx][3] > 0 and min(r0_0[ty][tx][:3]) >= 135:
            r0_0[ty][tx] = EMP if tx >= 50 else OUTLINE_DARK
    if r0_0[62][65][0] > 180 and r0_0[62][65][2] < 150:
        r0_0[62][65] = OUTLINE_DARK

    # 2. Row 2 Col 0 (Left Idle): fill any transparent plaster gap left by white-pocket detection
    r2_0 = core[2][0]
    for y in range(36, 41):
        for x in range(44, 48):
            if r2_0[y][x][3] == 0 and r2_0[y][x - 1][3] > 0 and r2_0[y - 1][x][3] > 0:
                r2_0[y][x] = (242, 246, 252, 255) if y < 39 else (206, 216, 232, 255)


def load_raw_cells(bmp_path: str) -> List[List[Frame]]:
    w, h, grid = read_bmp(bmp_path)
    xs = [0, find_split_x(grid, w, h, w // 4), find_split_x(grid, w, h, w // 2), find_split_x(grid, w, h, (w * 3) // 4), w]
    ys = [0, find_split_y(grid, w, h, h // 4), find_split_y(grid, w, h, h // 2), find_split_y(grid, w, h, (h * 3) // 4), h]
    rows: List[List[Frame]] = []
    for r in range(4):
        row_cells: List[Frame] = []
        for c in range(4):
            cx, cy = xs[c], ys[r]
            cw, ch = xs[c + 1] - xs[c], ys[r + 1] - ys[r]
            cell = clean_cell_bg(grid, cx, cy, cw, ch)
            clean_internal_white_pockets(cell, is_attack=(c == 3))
            trim_white_halo_fringe(cell)
            row_cells.append(cell)
        rows.append(row_cells)
    return rows


def cell_height(cell: Frame) -> int:
    ys = [y for y in range(len(cell)) for x in range(len(cell[0])) if cell[y][x][3] > 0]
    return (max(ys) - min(ys) + 1) if ys else 240


def build_core_4x4() -> List[List[Frame]]:
    v1 = load_raw_cells(V1_BMP)
    v3 = load_raw_cells(V3_BMP)

    # Per-row uniform scale anchored to each row's idle height -> exact 84px height in ALL 4 directions!
    scale_r0 = TARGET_IDLE_H / cell_height(v1[0][0])
    scale_r1 = TARGET_IDLE_H / cell_height(v1[1][0])
    scale_r2 = TARGET_IDLE_H / cell_height(v1[2][0])
    scale_r3 = TARGET_IDLE_H / cell_height(v3[2][0])

    def make(cell: Frame, row_scale: float, flip_h: bool = False, is_attack: bool = False) -> Frame:
        ds = downsample_crisp_96(cell, row_scale, flip_h=flip_h)
        cleaned = strip_outer_halo_96(ds, is_attack=is_attack)
        return normalize_outline_tone(align_center_by_head(cleaned))

    r0_0 = make(v1[0][0], scale_r0)
    r0_1 = copy_clean_face_down(r0_0, align_stride_to_idle(r0_0, make(v1[0][1], scale_r0)))
    r0_2 = copy_clean_face_down(r0_0, align_stride_to_idle(r0_0, make(v1[0][2], scale_r0)))
    r0_3 = make(v1[0][3], scale_r0, is_attack=True)

    r1_0 = unify_up_boots_silver(make(v1[1][0], scale_r1))
    r1_1 = unify_up_boots_silver(align_stride_to_idle(r1_0, make(v1[1][1], scale_r1)))
    r1_2 = unify_up_boots_silver(align_stride_to_idle(r1_0, make(v1[1][2], scale_r1)))
    r1_3 = unify_up_boots_silver(make(v1[1][3], scale_r1, is_attack=True))

    r2_0 = make(v1[2][0], scale_r2)
    r2_1 = align_stride_to_idle(r2_0, make(v1[2][1], scale_r2))
    r2_2 = add_left_profile_details(align_stride_to_idle(r2_0, make(v3[3][2], scale_r2, flip_h=True)), is_attack=False)
    r2_3 = add_left_profile_details(make(v3[3][3], scale_r2, flip_h=True, is_attack=True), is_attack=True)

    r3_0 = make(v3[2][0], scale_r3, flip_h=True)
    r3_1 = align_stride_to_idle(r3_0, make(v3[2][1], scale_r3, flip_h=True))
    r3_2 = align_stride_to_idle(r3_0, make(v1[2][2], scale_r3))
    r3_3 = make(v1[2][3], scale_r3, is_attack=True)

    core = [
        [r0_0, r0_1, r0_2, r0_3],
        [r1_0, r1_1, r1_2, r1_3],
        [r2_0, r2_1, r2_2, r2_3],
        [r3_0, r3_1, r3_2, r3_3],
    ]
    polish_idle_quirks(core)

    save_sheet_and_preview(core, CORE_PNG, CORE_PREVIEW, preview_scale=3)

    pw, ph = HD_FRAME_SIZE * 6, HD_FRAME_SIZE * 6
    pbuf = bytearray(pw * ph * 4)
    bg = (160, 122, 86)
    for py in range(ph):
        sy = py // 6
        for px in range(pw):
            sx = px // 6
            r, g, b, a = r0_0[sy][sx]
            rgba = (r, g, b, 255) if a == 255 else (bg[0], bg[1], bg[2], 255)
            idx = (py * pw + px) * 4
            pbuf[idx : idx + 4] = bytes(rgba)
    write_png(IDLE_6X, pw, ph, pbuf)
    print(f"Wrote {CORE_PNG} (scales: {scale_r0:.3f}, {scale_r1:.3f}, {scale_r2:.3f}, {scale_r3:.3f})")
    return core


if __name__ == "__main__":
    build_core_4x4()
