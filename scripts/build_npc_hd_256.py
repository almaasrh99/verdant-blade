"""Build smooth anti-aliased 256x256 (1024x1024, 4x4) HD 2D NPC sheets (non-pixelated Tahap 1).

Outputs:
  - public/assets/sprites/npc_mira_hd.png    (1024x1024)
  - public/assets/sprites/npc_bram_hd.png    (1024x1024)
  - public/assets/sprites/npc_garrick_hd.png (1024x1024)
"""
from __future__ import annotations

import os
from collections import deque
from typing import Dict, List, Tuple

from scripts.build_npc_hd_sheets import NPC_SPECS, NpcHdSpec, clean_npc_pockets
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8, find_row_split_x
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, read_bmp, write_png
from scripts.hd_character_rig import EMP

OUT_DIR = os.path.join("public", "assets", "sprites")
HD_SIZE = 256
FOOT_Y_256 = 244

TARGET_H_256: Dict[str, int] = {
    "mira": 220,
    "bram": 228,
    "garrick": 232,
    "sera": 222,
    "rowan": 228,
    "pip": 206,
    "kael": 228,
    "elara": 222,
    "finn": 228,
    "torin": 216,
    "hana": 222,
}


def clean_cell_bg_smooth(grid: List[List[RGBA]], x0: int, y0: int, cw: int, ch: int) -> Frame:
    """Flood-fill pure white outer background and compute smooth anti-aliased alpha edges (zero white halo)."""
    cell: Frame = [[grid[y0 + y][x0 + x] for x in range(cw)] for y in range(ch)]
    vis = [[False] * cw for _ in range(ch)]
    q: deque[Tuple[int, int]] = deque()

    def is_bg(px: RGBA) -> bool:
        r, g, b, _ = px
        return r >= 242 and g >= 242 and b >= 242 and (max(r, g, b) - min(r, g, b)) <= 16

    for x in range(cw):
        for y in (0, ch - 1):
            if not vis[y][x] and is_bg(cell[y][x]):
                vis[y][x] = True
                q.append((x, y))
    for y in range(ch):
        for x in (0, cw - 1):
            if not vis[y][x] and is_bg(cell[y][x]):
                vis[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        cell[y][x] = EMP
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx] and is_bg(cell[ny][nx]):
                vis[ny][nx] = True
                q.append((nx, ny))

    return cell


def unpremultiply_white_fringe(cell: Frame, passes: int = 2) -> None:
    """Convert outer white-blended anti-aliasing pixels into smooth semi-transparent foreground RGBA."""
    ch, cw = len(cell), len(cell[0])
    for _ in range(passes):
        updates: List[Tuple[int, int, RGBA]] = []
        for y in range(ch):
            for x in range(cw):
                r, g, b, a = cell[y][x]
                if a == 0:
                    continue
                touches_empty = False
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and cell[ny][nx][3] < 120:
                        touches_empty = True
                        break
                if not touches_empty:
                    continue
                lum = (r + g + b) / 3.0
                sat = max(r, g, b) - min(r, g, b)
                if lum >= 92 and sat <= 46:
                    na = max(0.0, min(1.0, (248.0 - lum) / 228.0))
                    if na < 0.06:
                        updates.append((x, y, EMP))
                    else:
                        # Un-premultiply foreground against white background
                        denom = max(na, 0.25)
                        nr = _clamp8((r - 255.0 * (1.0 - na)) / denom)
                        ng = _clamp8((g - 255.0 * (1.0 - na)) / denom)
                        nb = _clamp8((b - 255.0 * (1.0 - na)) / denom)
                        updates.append((x, y, (nr, ng, nb, _clamp8(na * a))))
        for x, y, col in updates:
            cell[y][x] = col


def scale_cell_smooth_256(
    cell: Frame,
    scale: float,
    flip_h: bool = False,
    foot_y: int = FOOT_Y_256,
) -> Frame:
    """Smooth premultiplied-alpha bilinear rescale onto 256x256 with head horizontally centered and feet grounded."""
    ch, cw = len(cell), len(cell[0])
    pts_x: List[int] = []
    pts_y: List[int] = []
    for y in range(ch):
        for x in range(cw):
            if cell[y][x][3] >= 128:
                pts_x.append(x)
                pts_y.append(y)
    out: Frame = [[EMP] * HD_SIZE for _ in range(HD_SIZE)]
    if not pts_x:
        return out

    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)
    # Include 2px smooth anti-aliasing pad around solid bbox
    pad_x0 = max(0, min_x - 2)
    pad_x1 = min(cw - 1, max_x + 2)
    pad_y0 = max(0, min_y - 2)
    pad_y1 = min(ch - 1, max_y + 2)
    bw = pad_x1 - pad_x0 + 1
    bh = pad_y1 - pad_y0 + 1

    eff = min(scale, (HD_SIZE - 4) / bw, (HD_SIZE - 4) / bh)
    dw = max(1, round(bw * eff))
    dh = max(1, round(bh * eff))

    # Align head horizontally using upper 42% of solid pixels
    head_max_y = min_y + int((max_y - min_y) * 0.42)
    h_xs = [x for y in range(min_y, head_max_y + 1) for x in range(min_x, max_x + 1) if cell[y][x][3] >= 128]
    if h_xs:
        h_xs.sort()
        head_cx_src = (h_xs[len(h_xs) // 8] + h_xs[(len(h_xs) * 7) // 8]) * 0.5
    else:
        head_cx_src = (min_x + max_x) * 0.5

    head_rel = (pad_x1 - head_cx_src) if flip_h else (head_cx_src - pad_x0)
    ox = round(HD_SIZE * 0.5 - head_rel * eff)
    ox = max(2, min(HD_SIZE - dw - 2, ox))
    foot_rel = (max_y - pad_y0) * eff
    oy = round(foot_y - foot_rel)
    oy = max(2, min(HD_SIZE - dh - 2, oy))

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


def harmonize_npc_smooth_256(fr: Frame, spec: NpcHdSpec) -> Frame:
    """Align skin tone & dark ink smoothly to player while preserving full anti-aliased alpha."""
    hi_dr, hi_dg, hi_db = spec.skin_hi_delta
    sh_dr, sh_dg, sh_db = spec.skin_sh_delta
    scale_y = HD_SIZE / 96.0
    out: Frame = [row[:] for row in fr]

    for y in range(HD_SIZE):
        y96 = y / scale_y
        for x in range(HD_SIZE):
            r, g, b, a = out[y][x]
            if a == 0:
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = mx - mn

            if mx <= 48 and sat <= 26:
                out[y][x] = (_clamp8(r * 0.58), _clamp8(g * 0.78), _clamp8(min(22, b * 0.85 + 4)), a)
                continue

            if spec.protect_cream_apron and y96 >= 50 and b >= 145 and (r - b) <= 60:
                continue

            x96 = x / scale_y
            if (
                y96 <= 72
                and r >= 184
                and g >= 114
                and b >= spec.skin_min_b
                and b < 176
                and (r - g) >= 16
                and (r - b) >= 34
                and (r - g) <= 95
            ):
                if spec.npc_id == "mira" and (g < 142 or (r - g) > 84):
                    continue
                if spec.npc_id == "sera" and (y96 <= 28 or (y96 >= 42 and x96 <= 38) or (y96 >= 42 and x96 >= 58)):
                    if r < 230:
                        continue
                if spec.npc_id == "pip" and y96 <= 32:
                    continue
                if spec.npc_id == "bram" and (y96 <= 26 or (y96 >= 52 and 36 <= x96 <= 60 and r < 222)):
                    continue
                if spec.npc_id in ("hana", "finn") and y96 <= 30:
                    continue
                if spec.npc_id == "torin" and (y96 <= 26 or y96 >= 52):
                    continue
                t = max(0.0, min(1.0, (r - 205.0) / 38.0))
                dr = sh_dr * (1.0 - t) + hi_dr * t
                dg = sh_dg * (1.0 - t) + hi_dg * t
                db = sh_db * (1.0 - t) + hi_db * t
                out[y][x] = (_clamp8(r + dr), _clamp8(g + dg), _clamp8(b + db), a)
    return out


def save_sheet_256(sheet: List[List[Frame]], out_path: str) -> None:
    rows, cols = len(sheet), len(sheet[0])
    W, H = cols * HD_SIZE, rows * HD_SIZE
    buf = bytearray(W * H * 4)
    for r in range(rows):
        for c in range(cols):
            fr = sheet[r][c]
            for y in range(HD_SIZE):
                row_off = ((r * HD_SIZE + y) * W + c * HD_SIZE) * 4
                row_fr = fr[y]
                for x in range(HD_SIZE):
                    px = row_fr[x]
                    i = row_off + x * 4
                    buf[i] = px[0]
                    buf[i + 1] = px[1]
                    buf[i + 2] = px[2]
                    buf[i + 3] = px[3]
    write_png(out_path, W, H, bytes(buf))


def build_one_npc_256(spec: NpcHdSpec) -> List[List[Frame]]:
    w, h, grid = read_bmp(spec.bmp_path)
    ys = [
        0,
        find_split_y(grid, w, h, h // 4),
        find_split_y(grid, w, h, h // 2),
        find_split_y(grid, w, h, (3 * h) // 4),
        h,
    ]
    raw_cells: List[List[Frame]] = []
    for r in range(4):
        y0, y1 = ys[r], ys[r + 1]
        xs = [
            0,
            find_row_split_x(grid, y0, y1, w // 4),
            find_row_split_x(grid, y0, y1, w // 2),
            find_row_split_x(grid, y0, y1, (3 * w) // 4),
            w,
        ]
        row_list: List[Frame] = []
        for c in range(4):
            cell = clean_cell_bg_smooth(grid, xs[c], y0, xs[c + 1] - xs[c], y1 - y0)
            clean_npc_pockets(cell, protect_cream_apron=spec.protect_cream_apron)
            unpremultiply_white_fringe(cell, passes=2)
            row_list.append(cell)
        raw_cells.append(row_list)

    ref = raw_cells[0][0]
    ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
    target_h = TARGET_H_256[spec.npc_id]
    char_scale = target_h / max(1, (max(ref_ys) - min(ref_ys) + 1))

    sheet_4x4: List[List[Frame]] = []
    for r in range(4):
        out_row: List[Frame] = []
        for c in range(4):
            sr, sc, flip_h = spec.cell_map[r][c]
            fr = scale_cell_smooth_256(raw_cells[sr][sc], char_scale, flip_h=flip_h)
            fr = harmonize_npc_smooth_256(fr, spec)
            out_row.append(fr)
        sheet_4x4.append(out_row)

    out_png = os.path.join(OUT_DIR, f"npc_{spec.npc_id}_hd.png")
    save_sheet_256(sheet_4x4, out_png)
    print(f"Wrote smooth HD {out_png} (1024x1024, scale={char_scale:.4f}, target_h={target_h})")
    return sheet_4x4


def main() -> None:
    for spec in NPC_SPECS:
        build_one_npc_256(spec)


if __name__ == "__main__":
    main()
