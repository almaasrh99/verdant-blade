"""Extract and polish uniform 16-bit 32x32 (4x4) NPC sprite sheets matching player.png."""
from __future__ import annotations

import colorsys
import os
from collections import Counter
from typing import Callable, List, Tuple

from scripts.extract_sprites import RGBA, clean_cell_bg, find_split_x, is_bg_white, read_bmp, write_png
from scripts.generate_expanded_town import read_png_rgba

SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"
OUT_DIR = os.path.join("public", "assets", "sprites")

Frame = List[List[RGBA]]


def find_split_y(grid: List[List[RGBA]], w: int, h: int, approx_y: int, search_rad: int = 70) -> int:
    best_y = approx_y
    best_score = 10**9
    for y in range(max(10, approx_y - search_rad), min(h - 10, approx_y + search_rad)):
        non_bg = sum(1 for x in range(w) if not is_bg_white(grid[y][x]))
        if non_bg < best_score:
            best_score = non_bg
            best_y = y
            if non_bg == 0:
                return y
    return best_y


def downsample_cell_uniform(
    cell: Frame,
    target_size: int = 32,
    target_height: int = 29,
    flip_h: bool = False,
) -> Frame:
    ch = len(cell)
    cw = len(cell[0])

    min_x, max_x = cw, -1
    min_y, max_y = ch, -1
    for y in range(ch):
        for x in range(cw):
            if cell[y][x][3] > 0:
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)

    out: Frame = [[(0, 0, 0, 0)] * target_size for _ in range(target_size)]
    if max_x < min_x:
        return out

    bw = max_x - min_x + 1
    bh = max_y - min_y + 1
    scale = min((target_size - 1) / bw, target_height / bh)
    dw = max(1, round(bw * scale))
    dh = max(1, round(bh * scale))
    ox = (target_size - dw) // 2
    oy = target_size - 1 - dh

    for dy in range(dh):
        sy0 = min_y + int(dy / scale)
        sy1 = min(max_y + 1, max(sy0 + 1, min_y + int((dy + 1) / scale)))
        for dx in range(dw):
            sx0 = min_x + int(dx / scale)
            sx1 = min(max_x + 1, max(sx0 + 1, min_x + int((dx + 1) / scale)))
            total = (sy1 - sy0) * (sx1 - sx0)
            opaque: List[RGBA] = []
            for sy in range(sy0, sy1):
                for sx in range(sx0, sx1):
                    px = cell[sy][sx]
                    if px[3] > 0:
                        opaque.append(px)
            if not opaque or len(opaque) * 3 < total:
                continue

            buckets = Counter((p[0] // 24, p[1] // 24, p[2] // 24) for p in opaque)
            top_bucket = buckets.most_common(1)[0][0]
            cluster = [p for p in opaque if (p[0] // 24, p[1] // 24, p[2] // 24) == top_bucket]
            r = sum(p[0] for p in cluster) // len(cluster)
            g = sum(p[1] for p in cluster) // len(cluster)
            b = sum(p[2] for p in cluster) // len(cluster)

            tx = ox + (dw - 1 - dx if flip_h else dx)
            ty = oy + dy
            if 0 <= tx < target_size and 0 <= ty < target_size:
                out[ty][tx] = (r, g, b, 255)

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


def load_grid_cells(bmp_path: str) -> List[List[Frame]]:
    w, h, grid = read_bmp(bmp_path)
    xs = [0, find_split_x(grid, w, h, w // 4), find_split_x(grid, w, h, w // 2), find_split_x(grid, w, h, (w * 3) // 4), w]
    ys = [0, find_split_y(grid, w, h, h // 4), find_split_y(grid, w, h, h // 2), find_split_y(grid, w, h, (h * 3) // 4), h]
    cleaned: List[List[Frame]] = []
    for r in range(4):
        row_list: List[Frame] = []
        for c in range(4):
            cx, cy = xs[c], ys[r]
            cw, ch = xs[c + 1] - xs[c], ys[r + 1] - ys[r]
            row_list.append(clean_cell_bg(grid, cx, cy, cw, ch))
        cleaned.append(row_list)
    return cleaned


def save_sheet(frames: List[List[Frame]], filename: str) -> None:
    rows = len(frames)
    cols = len(frames[0])
    size = 32
    W, H = cols * size, rows * size
    buf = bytearray(W * H * 4)
    for r in range(rows):
        for c in range(cols):
            fr = frames[r][c]
            for y in range(size):
                for x in range(size):
                    idx = ((r * size + y) * W + (c * size + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(os.path.join(OUT_DIR, filename), W, H, buf)


def clone_frame(fr: Frame) -> Frame:
    return [row[:] for row in fr]


def build_ai_npcs() -> dict[str, List[List[Frame]]]:
    g_raw = load_grid_cells(os.path.join(SCRATCH_DIR, "garrick.bmp"))
    g = lambda r, c, flip=False: downsample_cell_uniform(g_raw[r][c], 32, 30, flip)
    garrick_frames = [
        [g(0, 0), g(0, 1), g(0, 2), g(0, 3)],
        [g(1, 0), g(1, 1), g(1, 2), g(1, 3)],
        [g(2, 0), g(3, 1, True), g(3, 2, True), g(3, 3, True)],
        [g(3, 0), g(3, 1), g(3, 2), g(3, 3)],
    ]
    save_sheet(garrick_frames, "npc_garrick.png")

    b_raw = load_grid_cells(os.path.join(SCRATCH_DIR, "bram.bmp"))
    b = lambda r, c, flip=False: downsample_cell_uniform(b_raw[r][c], 32, 30, flip)
    bram_frames = [
        [b(0, 0), b(0, 1), b(0, 1, True), b(0, 3)],
        [b(1, 0), b(1, 1), b(1, 2), b(1, 3)],
        [b(2, 0), b(2, 1), b(2, 2), b(3, 2, True)],
        [b(2, 0, True), b(2, 1, True), b(2, 2, True), b(3, 3)],
    ]
    save_sheet(bram_frames, "npc_bram.png")

    s_raw = load_grid_cells(os.path.join(SCRATCH_DIR, "sera.bmp"))
    s = lambda r, c, flip=False: downsample_cell_uniform(s_raw[r][c], 32, 29, flip)
    sera_frames = [
        [s(0, 0), s(0, 1), s(0, 1, True), s(0, 3)],
        [s(1, 0), s(1, 1), s(1, 2), s(1, 3)],
        [s(2, 0), s(2, 1), s(2, 2), s(3, 1, True)],
        [s(3, 0), s(3, 1), s(3, 2), s(3, 3)],
    ]
    save_sheet(sera_frames, "npc_sera.png")

    h_raw = load_grid_cells(os.path.join(SCRATCH_DIR, "hana.bmp"))
    h = lambda r, c, flip=False: downsample_cell_uniform(h_raw[r][c], 32, 29, flip)
    hana_frames = [
        [h(0, 0), h(0, 1), h(0, 2), h(0, 3)],
        [h(1, 0), h(1, 1), h(1, 2), h(1, 0)],
        [h(2, 0), h(2, 1), h(3, 2, True), h(3, 3, True)],
        [h(3, 0), h(2, 1, True), h(3, 2), h(3, 3)],
    ]
    save_sheet(hana_frames, "npc_hana.png")

    return {
        "garrick": garrick_frames,
        "bram": bram_frames,
        "sera": sera_frames,
        "hana": hana_frames,
    }


def is_skin_tone(r: int, g: int, b: int) -> bool:
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    # Peach skin hue ~ 0.04..0.11, medium/low sat, medium-high value
    return 0.025 <= h <= 0.115 and 0.14 <= s <= 0.62 and v >= 0.62 and (r - b) >= 24


def read_sheet_frames(path: str) -> List[List[Frame]]:
    w, h, buf = read_png_rgba(path)
    cols, rows = w // 32, h // 32
    frames: List[List[Frame]] = []
    for r in range(rows):
        row_list: List[Frame] = []
        for c in range(cols):
            fr: Frame = []
            for y in range(32):
                line: List[RGBA] = []
                for x in range(32):
                    idx = ((r * 32 + y) * w + (c * 32 + x)) * 4
                    line.append((buf[idx], buf[idx + 1], buf[idx + 2], buf[idx + 3]))
                fr.append(line)
            row_list.append(fr)
        frames.append(row_list)
    return frames


def build_elara_from_sera(sera_frames: List[List[Frame]]) -> None:
    """Recolor Sera's crisp 16-bit chibi walk cycle -> Elara (lavender hair, cyan flower, emerald herbal cloak)."""
    out: List[List[Frame]] = []
    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            src = sera_frames[r][c]
            fr = clone_frame(src)
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    # Keep dark ink outlines & white eye sclera only in upper face
                    if v < 0.22:
                        continue
                    if s < 0.14 and v > 0.85 and 9 <= y <= 15:
                        continue
                    # Protect skin pixels inside face/hands/arms/neck
                    if is_skin_tone(pr, pg, pb) and 9 <= y <= 24:
                        continue
                    # Rose-pink ribbon bow on hair -> Glowing Moonblossom cyan hairpin
                    if (h >= 0.83 or h <= 0.03) and s >= 0.30 and y <= 16:
                        nv = max(0.55, v)
                        fr[y][x] = (int(95 * nv), int(240 * nv), int(248 * nv), 255)
                        continue
                    # Crimson vest -> Rich emerald-teal healer cloak
                    if (h >= 0.88 or h <= 0.05) and s >= 0.36 and y >= 15:
                        fr[y][x] = (int(30 * v + 12), int(152 * v + 22), int(122 * v + 18), 255)
                        continue
                    # White tavern apron -> Sage-emerald draped overskirt (distinct silhouette from Sera!)
                    if y >= 21 and s < 0.26 and v >= 0.62:
                        fr[y][x] = (int(42 * v + 14), int(136 * v + 22), int(106 * v + 16), 255)
                        continue
                    # Brown skirt -> Deep forest-teal robe hem (leave boots y>=27)
                    if 21 <= y <= 26 and 0.02 <= h <= 0.14 and s >= 0.20 and v < 0.65:
                        fr[y][x] = (int(26 * v + 10), int(104 * v + 18), int(86 * v + 14), 255)
                        continue
                    # Golden-amber hair (all warm amber/chestnut shades above shoulders/back!) -> Lavender-violet
                    if y <= 21 and (0.00 <= h <= 0.18 or h >= 0.94) and s >= 0.22:
                        if r != 1 and y >= 15 and 11 <= x <= 20:
                            continue
                        fr[y][x] = (
                            min(255, int(172 * v + 44)),
                            min(255, int(118 * v + 30)),
                            min(255, int(230 * v + 50)),
                            255,
                        )
            # Herbal satchel strap in front view
            if r == 0:
                for sx, sy, col in [
                    (12, 17, (132, 82, 46, 255)),
                    (13, 18, (158, 102, 58, 255)),
                    (14, 19, (132, 82, 46, 255)),
                    (15, 20, (214, 172, 78, 255)),
                ]:
                    if fr[sy][sx][3] > 0:
                        fr[sy][sx] = col
            # Strip orphaned 1-2px leftover black sword/scabbard/headband dots floating outside Pip's silhouette
            for _ in range(2):
                to_clear = []
                for y in range(32):
                    for x in range(32):
                        if fr[y][x][3] == 0:
                            continue
                        nbrs = sum(
                            1
                            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                            if 0 <= x + dx < 32 and 0 <= y + dy < 32 and fr[y + dy][x + dx][3] > 0
                        )
                        if nbrs <= 1 and (x <= 10 or x >= 21) and y >= 9:
                            to_clear.append((x, y))
                for x, y in to_clear:
                    fr[y][x] = (0, 0, 0, 0)
            # Clear stray teal headband tie behind ear on back/side poses
            for y in range(10, 17):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa > 0:
                        h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                        if 0.36 <= h <= 0.56 and s >= 0.30 and (x <= 11 or x >= 20):
                            fr[y][x] = (0, 0, 0, 0)

            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_elara.png")


def build_pip_from_player_and_hana(hana_frames: List[List[Frame]]) -> None:
    """Build crisp boy explorer Pip (zero braids) using player.png's compact boy body + Hana's straw hat crown."""
    player_frames = read_sheet_frames(os.path.join(OUT_DIR, "player.png"))
    OL = (24, 20, 37, 255)
    out: List[List[Frame]] = []

    # Copy top hat band (rows 0..9) from clean standing pose per direction in hana_frames
    hat_rows = {0: 0, 1: 1, 2: 2, 3: 3}

    for r in range(4):
        row_out: List[Frame] = []
        hat_src = hana_frames[hat_rows[r]][0]
        for c in range(4):
            # Use walk/idle cols 0,1,2,1 (avoiding sword slash col 3!)
            src = player_frames[r][c if c < 3 else 1]
            # Scale vertically slightly (~1px lower crown/compact feel, keeping feet grounded at y=30)
            fr: Frame = [[(0, 0, 0, 0)] * 32 for _ in range(32)]
            for y in range(2, 31):
                sy = 2 + int(((y - 2) / 28.0) * 28.0)
                if sy < 32:
                    fr[y] = src[sy][:]

            # Clear hero's top teal hair crown & fluttering headband knot BEFORE stamping clean straw hat
            for y in range(0, 12):
                for x in range(32):
                    if y <= 8 or (y <= 11 and (x <= 10 or x >= 21)):
                        if r in (2, 3) and y >= 9 and ((r == 2 and 10 <= x <= 18) or (r == 3 and 13 <= x <= 21)):
                            continue
                        fr[y][x] = (0, 0, 0, 0)

            # Remove hero's sword scabbard sticking off right/back shoulder & recolor outfit + hair
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    # Strip cyan glowing hero sword / hilt / back scabbard / fluttering headband tails
                    if 0.24 <= h <= 0.56 and s >= 0.32 and (x <= 9 or x >= 22):
                        fr[y][x] = (0, 0, 0, 0)
                        continue
                    if v < 0.22:
                        continue
                    # Cyan/teal hair -> Chestnut boy hair
                    if 0.45 <= h <= 0.62 and s >= 0.35 and y <= 16:
                        fr[y][x] = (min(255, int(162 * v + 18)), int(96 * v + 10), int(58 * v + 8), 255)
                        continue
                    # Green tunic & green bandana -> Sky-blue shirt (upper) + Blue denim overalls (lower)
                    if 0.24 <= h <= 0.44 and s >= 0.35:
                        if y >= 19:
                            fr[y][x] = (int(52 * v + 16), int(104 * v + 22), min(255, int(196 * v + 32)), 255)
                        else:
                            fr[y][x] = (int(82 * v + 26), int(168 * v + 36), min(255, int(238 * v + 36)), 255)
                        continue
                    # Dark blue trousers -> Blue denim overalls
                    if 0.55 <= h <= 0.72 and s >= 0.32 and y >= 21:
                        fr[y][x] = (int(50 * v + 16), int(102 * v + 22), min(255, int(192 * v + 34)), 255)

            # Stamp crisp yellow straw sun hat + RED ribbon cleanly centered from Hana's hat
            for y in range(0, 10):
                for x in range(32):
                    pr, pg, pb, pa = hat_src[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    if is_skin_tone(pr, pg, pb):
                        continue
                    ny = min(31, y + 1)
                    if 0.50 <= h <= 0.66 and s >= 0.40:
                        fr[ny][x] = (min(255, int(222 * v + 28)), int(44 * v + 8), int(50 * v + 10), 255)
                    else:
                        fr[ny][x] = (pr, pg, pb, 255)

            # Add vibrant Red Bandana Scarf at collar (y=17..19)
            if r != 1:
                cx = 16 if r == 0 else (15 if r == 2 else 17)
                for sx, sy, col in [
                    (cx - 2, 17, (195, 34, 38, 255)),
                    (cx - 1, 17, (235, 58, 56, 255)),
                    (cx, 17, (235, 58, 56, 255)),
                    (cx + 1, 17, (195, 34, 38, 255)),
                    (cx - 1, 18, (175, 28, 32, 255)),
                    (cx, 18, (220, 44, 44, 255)),
                ]:
                    if 0 <= sx < 32 and fr[sy][sx][3] > 0:
                        fr[sy][sx] = col

            # Light friendly outline safety check around hat top
            if any(fr[1][x][3] > 0 for x in range(10, 22)):
                for x in range(10, 22):
                    if fr[1][x][3] > 0 and fr[0][x][3] == 0:
                        fr[0][x] = OL

            # Strip orphaned 1-2px leftover black sword/scabbard/headband dots floating outside Pip's silhouette
            for _ in range(2):
                to_clear = []
                for y in range(32):
                    for x in range(32):
                        if fr[y][x][3] == 0:
                            continue
                        nbrs = sum(
                            1
                            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                            if 0 <= x + dx < 32 and 0 <= y + dy < 32 and fr[y + dy][x + dx][3] > 0
                        )
                        if nbrs <= 1 and (x <= 10 or x >= 21) and y >= 9:
                            to_clear.append((x, y))
                for x, y in to_clear:
                    fr[y][x] = (0, 0, 0, 0)
            # Clear stray teal headband tie behind ear on back/side poses
            for y in range(10, 17):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa > 0:
                        h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                        if 0.36 <= h <= 0.56 and s >= 0.30 and (x <= 11 or x >= 20):
                            fr[y][x] = (0, 0, 0, 0)

            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_pip.png")


def build_rowan_from_bram(bram_frames: List[List[Frame]]) -> None:
    """Adapt Bram's bearded elder frame -> Wise Silver-Bearded Elder Kakek Rowan keeping face & eyes crisp."""
    OL = (24, 20, 37, 255)
    SKIN_HI = (244, 198, 158, 255)
    SILVER_HI = (245, 248, 252, 255)
    SILVER_MID = (202, 212, 226, 255)
    SILVER_SH = (146, 160, 180, 255)
    GOLD = (226, 182, 74, 255)
    ROBE_HI = (56, 134, 82, 255)
    ROBE_MID = (40, 102, 62, 255)
    ROBE_SH = (26, 72, 44, 255)

    out: List[List[Frame]] = []
    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            src = bram_frames[r][c]
            fr = clone_frame(src)

            # 1. Remove Bram's cowboy hat crown & wide outer brim while preserving face/eyes at y>=9!
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)

                    # Hat removal completely above face/eyes & strip flat brim ridges
                    if y <= 8 or (y == 9 and (x < 10 or x > 21 or r == 1)) or (y <= 11 and (x < 10 or x > 21)) or (r == 1 and y <= 14):
                        fr[y][x] = (0, 0, 0, 0)
                        continue
                    if r in (2, 3) and y in (9, 10) and ((r == 2 and x >= 19) or (r == 3 and x <= 12)):
                        fr[y][x] = (0, 0, 0, 0)
                        continue

                    if v < 0.22:
                        continue

                    # Keep skin pixels intact (eyes/nose/cheeks)
                    if is_skin_tone(pr, pg, pb) and y <= 16:
                        continue

                    # Chestnut beard & back hair -> Snow-Silver hair/beard
                    if 0.01 <= h <= 0.15 and s >= 0.30 and v < 0.75 and y <= 20:
                        fr[y][x] = SILVER_HI if v > 0.46 else (SILVER_MID if v > 0.34 else SILVER_SH)
                        continue

                    # ALL Tan/Cream merchant apron pixels on chest/belly -> Rich Forest-Green Elder Cloak
                    if 16 <= y <= 25 and 0.02 <= h <= 0.16 and s >= 0.12:
                        fr[y][x] = ROBE_HI if v > 0.64 else (ROBE_MID if v > 0.44 else ROBE_SH)

            # 2. Paint silver elder hair crown (natural smooth dome + full rounded silver back head when r==1)
            head_cx = 16 if r in (0, 1) else (15 if r == 2 else 17)
            hair_end_y = 14 if r == 1 else 9
            for y in range(3, hair_end_y):
                hw = 5 if 5 <= y <= 11 else (4 if y in (4, 12) else 3)
                for dx in range(-hw, hw + 1):
                    px = head_cx + dx
                    is_edge = y == 3 or (r == 1 and y == 13) or abs(dx) == hw
                    if is_edge:
                        fr[y][px] = OL
                    elif r == 1:
                        fr[y][px] = SILVER_HI if y < 8 else (SILVER_MID if y < 12 else SILVER_SH)
                    elif r == 0 and abs(dx) <= 2 and y >= 6:
                        fr[y][px] = SKIN_HI
                    else:
                        fr[y][px] = SILVER_HI if abs(dx) <= 2 else SILVER_MID
            if r == 1:
                for gx in range(head_cx - 4, head_cx + 5):
                    fr[14][gx] = GOLD if abs(gx - head_cx) <= 1 else ROBE_MID

            # Clean gold elder clasp/trim down front robe
            if r == 0:
                for gx in [14, 15, 16, 17]:
                    if fr[19][gx][3] > 0:
                        fr[19][gx] = GOLD
                for gy in range(20, 25):
                    if fr[gy][15][3] > 0:
                        fr[gy][15] = GOLD

            # 3. Paint gnarled wooden Rune Staff + glowing cyan crystal clutched right beside his hand
            sx = head_cx + (6 if r in (0, 3) else -6)
            sx = max(2, min(29, sx))
            for ox, oy, col in [
                (0, -1, OL), (-1, 0, OL), (1, 0, OL), (0, 1, OL),
                (0, 0, (165, 252, 244, 255)), (0, 1, (56, 178, 172, 255)),
            ]:
                fr[12 + oy][sx + ox] = col
            for sy in range(14, 29):
                if sx - 1 >= 0:
                    fr[sy][sx - 1] = OL
                fr[sy][sx] = (145, 92, 52, 255) if sy % 2 == 0 else (112, 68, 36, 255)
                if sx + 1 < 32:
                    fr[sy][sx + 1] = OL

            # Strip orphaned 1-2px leftover black sword/scabbard/headband dots floating outside Pip's silhouette
            for _ in range(2):
                to_clear = []
                for y in range(32):
                    for x in range(32):
                        if fr[y][x][3] == 0:
                            continue
                        nbrs = sum(
                            1
                            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                            if 0 <= x + dx < 32 and 0 <= y + dy < 32 and fr[y + dy][x + dx][3] > 0
                        )
                        if nbrs <= 1 and (x <= 10 or x >= 21) and y >= 9:
                            to_clear.append((x, y))
                for x, y in to_clear:
                    fr[y][x] = (0, 0, 0, 0)
            # Clear stray teal headband tie behind ear on back/side poses
            for y in range(10, 17):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa > 0:
                        h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                        if 0.36 <= h <= 0.56 and s >= 0.30 and (x <= 11 or x >= 20):
                            fr[y][x] = (0, 0, 0, 0)

            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_rowan.png")


def main() -> None:
    sheets = build_ai_npcs()
    build_elara_from_sera(sheets["sera"])
    build_pip_from_player_and_hana(sheets["hana"])
    build_rowan_from_bram(sheets["bram"])
    print("Generated uniform 16-bit 4x4 NPC sprite sheets for all 7 remaining town NPCs!")


if __name__ == "__main__":
    main()
