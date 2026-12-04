"""Canonical 96x96 2D HD Pixel-Cel Character Rig, Palette, and Rendering Primitives.

Designed as the reusable standard for Project Verdant Blade HD characters:
- Frame size: 96x96 (rendered at 32/96 scale in world units, 1:1 native canvas pixels at camera zoom 3x).
- Unified proportions (~2.6-head stylized anime RPG silhouette, foot baseline y=91):
    * Head (crown y=10..chin y=39, hair tuft y=6..9): ~30-34px tall, 32-36px wide
    * Neck & Collar (y=39..43): seamless chin -> shaded neck -> open lapel V-collar
    * Torso & Arms (y=43..62): ~20px torso height, athletic taper (shoulders ~30px -> waist ~22px), hands at y=63
    * Legs & Boots (y=62..91): ~30px leg height with clear inner leg gap, sculpted greaves, grounded boots
- Unified color temperature & crisp 1px #181522 outer ink outline (zero pure black blobs or alpha-halo fringes).
"""
from __future__ import annotations

import math
import os
import struct
import zlib
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

RGBA = Tuple[int, int, int, int]
Frame = List[List[RGBA]]

HD_FRAME_SIZE = 96
HD_FOOT_BASE_Y = 91
HD_CENTER_X = 47.5

EMP: RGBA = (0, 0, 0, 0)


@dataclass(frozen=True)
class RigMetrics:
    """Canonical vertical and horizontal landmarks inside a 96x96 HD character frame."""

    frame_size: int = HD_FRAME_SIZE
    cx: float = HD_CENTER_X
    foot_base_y: int = HD_FOOT_BASE_Y

    # Head landmarks
    spike_top_y: int = 6
    crown_y: int = 10
    brow_y: int = 23
    eye_top_y: int = 24
    eye_bot_y: int = 28
    nose_y: int = 31
    mouth_y: int = 35
    chin_y: int = 39

    # Upper body landmarks
    neck_top_y: int = 39
    shoulder_y: int = 43
    chest_mid_y: int = 50
    elbow_y: int = 53
    waist_top_y: int = 58
    waist_bot_y: int = 61
    hand_rest_y: int = 63

    # Lower body landmarks
    hip_y: int = 62
    crotch_y: int = 65
    knee_y: int = 74
    ankle_y: int = 85
    sole_y: int = 91


DEFAULT_RIG = RigMetrics()


@dataclass(frozen=True)
class CharacterPalette:
    """Harmonized 3-4 value cel-pixel color ramps anchored to avatar_player.jpg tone & temperature."""

    # Outlines (warm deep indigo ink; soft ink for subtle inner folds)
    ol: RGBA = (24, 21, 34, 255)
    ol_soft: RGBA = (44, 39, 58, 255)

    # Skin (warm golden-peach with rosy-terracotta shading)
    skin_hi: RGBA = (255, 218, 180, 255)
    skin_m: RGBA = (246, 189, 142, 255)
    skin_sh: RGBA = (218, 146, 102, 255)
    skin_ds: RGBA = (172, 102, 74, 255)

    # Hair (warm dark charcoal-slate)
    hair_hi: RGBA = (82, 84, 104, 255)
    hair_m: RGBA = (52, 53, 68, 255)
    hair_sh: RGBA = (36, 36, 48, 255)
    hair_ds: RGBA = (26, 25, 36, 255)

    # Eyes (amber-gold)
    eye_lash: RGBA = (24, 21, 34, 255)
    eye_sclera: RGBA = (248, 250, 255, 255)
    eye_sclera_sh: RGBA = (202, 212, 228, 255)
    eye_pupil: RGBA = (54, 28, 16, 255)
    eye_iris_d: RGBA = (158, 86, 20, 255)
    eye_iris_m: RGBA = (220, 144, 34, 255)
    eye_iris_l: RGBA = (248, 204, 84, 255)
    eye_shine: RGBA = (255, 255, 255, 255)

    # Primary outfit (cobalt-royal blue jacket)
    primary_hi: RGBA = (76, 136, 218, 255)
    primary_m: RGBA = (44, 94, 174, 255)
    primary_sh: RGBA = (28, 62, 128, 255)
    primary_ds: RGBA = (19, 42, 92, 255)

    # White trim / collar / cloth wraps
    white_hi: RGBA = (246, 249, 255, 255)
    white_m: RGBA = (214, 222, 236, 255)
    white_sh: RGBA = (156, 170, 194, 255)

    # Dark inner shirt / trousers
    dark_hi: RGBA = (62, 65, 82, 255)
    dark_m: RGBA = (42, 44, 56, 255)
    dark_sh: RGBA = (28, 29, 40, 255)

    # Silver steel armor (pauldron, vambrace, tassets, greaves, boots, buckle)
    metal_spec: RGBA = (250, 253, 255, 255)
    metal_hi: RGBA = (214, 224, 240, 255)
    metal_m: RGBA = (156, 170, 194, 255)
    metal_sh: RGBA = (102, 114, 138, 255)
    metal_ds: RGBA = (68, 76, 96, 255)

    # Crimson accent (ribbon & armband)
    accent_hi: RGBA = (234, 86, 90, 255)
    accent_m: RGBA = (192, 46, 56, 255)
    accent_sh: RGBA = (132, 26, 38, 255)

    # Leather (belt & chest cross-strap)
    leather_hi: RGBA = (166, 98, 52, 255)
    leather_m: RGBA = (122, 68, 34, 255)
    leather_sh: RGBA = (78, 42, 22, 255)

    sole: RGBA = (42, 46, 58, 255)


HERO_PALETTE = CharacterPalette()


def write_png(path: str, width: int, height: int, pixels: bytearray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride : (y + 1) * stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def save_sheet_and_preview(
    rows: List[List[Frame]],
    out_path: str,
    preview_path: Optional[str] = None,
    preview_scale: int = 3,
) -> None:
    """Pack a 2D list of 96x96 frames into a single PNG spritesheet and optional zoomed checker preview."""
    n_rows = len(rows)
    n_cols = len(rows[0])
    w = n_cols * HD_FRAME_SIZE
    h = n_rows * HD_FRAME_SIZE
    buf = bytearray(w * h * 4)
    for r in range(n_rows):
        for c in range(n_cols):
            fr = rows[r][c]
            for y in range(HD_FRAME_SIZE):
                row_px = fr[y]
                base_idx = ((r * HD_FRAME_SIZE + y) * w + c * HD_FRAME_SIZE) * 4
                for x in range(HD_FRAME_SIZE):
                    px = row_px[x]
                    idx = base_idx + x * 4
                    buf[idx : idx + 4] = bytes(px)
    write_png(out_path, w, h, buf)

    if preview_path:
        pw = w * preview_scale
        ph = h * preview_scale
        pbuf = bytearray(pw * ph * 4)
        for py in range(ph):
            sy = py // preview_scale
            for px_x in range(pw):
                sx = px_x // preview_scale
                sidx = (sy * w + sx) * 4
                sr, sg, sb, sa = buf[sidx : sidx + 4]
                chk = ((px_x // 16 + py // 16) % 2) * 18 + 44
                if sa == 255:
                    rgba = (sr, sg, sb, 255)
                elif sa == 0:
                    rgba = (chk, chk + 4, chk + 8, 255)
                else:
                    af = sa / 255.0
                    rgba = (
                        int(sr * af + chk * (1.0 - af)),
                        int(sg * af + (chk + 4) * (1.0 - af)),
                        int(sb * af + (chk + 8) * (1.0 - af)),
                        255,
                    )
                pidx = (py * pw + px_x) * 4
                pbuf[pidx : pidx + 4] = bytes(rgba)
        write_png(preview_path, pw, ph, pbuf)


class CelCanvas:
    """Pixel-exact 96x96 layered sprite rasterizer with semantic tags and crisp 1px auto-contouring."""

    def __init__(self, size: int = HD_FRAME_SIZE) -> None:
        self.size = size
        self.px: List[List[RGBA]] = [[EMP] * size for _ in range(size)]
        self.tag: List[List[str]] = [[""] * size for _ in range(size)]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def set_px(self, x: int, y: int, col: RGBA, tag: str = "body") -> None:
        if self.in_bounds(x, y):
            if col[3] == 0:
                self.px[y][x] = EMP
                self.tag[y][x] = ""
            elif col[3] >= 255:
                self.px[y][x] = col
                self.tag[y][x] = tag
            else:
                self.blend_px(x, y, col, tag)

    def blend_px(self, x: int, y: int, col: RGBA, tag: str = "fx") -> None:
        if not self.in_bounds(x, y) or col[3] == 0:
            return
        sa = col[3] / 255.0
        cur = self.px[y][x]
        if cur[3] == 0 or sa >= 0.99:
            self.px[y][x] = col
            self.tag[y][x] = tag
            return
        da = cur[3] / 255.0
        inv = 1.0 - sa
        out_a = sa + da * inv
        if out_a <= 0:
            return
        r = int(round((col[0] * sa + cur[0] * da * inv) / out_a))
        g = int(round((col[1] * sa + cur[1] * da * inv) / out_a))
        b = int(round((col[2] * sa + cur[2] * da * inv) / out_a))
        self.px[y][x] = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), min(255, int(round(out_a * 255))))
        if sa >= 0.5:
            self.tag[y][x] = tag

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, col: RGBA, tag: str = "body") -> None:
        for y in range(max(0, y0), min(self.size, y1 + 1)):
            for x in range(max(0, x0), min(self.size, x1 + 1)):
                self.set_px(x, y, col, tag)

    def fill_poly(self, pts: Sequence[Tuple[float, float]], col: RGBA, tag: str = "body") -> None:
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        xs = [p[0] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.size - 1, int(math.ceil(max(ys))))
        x0 = max(0, int(math.floor(min(xs))))
        x1 = min(self.size - 1, int(math.ceil(max(xs))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            py = y + 0.5
            for x in range(x0, x1 + 1):
                px_c = x + 0.5
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if ((yi > py) != (yj > py)) and (px_c < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi):
                        inside = not inside
                    j = i
                if inside:
                    self.set_px(x, y, col, tag)

    def draw_shaded_poly(
        self,
        pts: Sequence[Tuple[float, float]],
        c_hi: RGBA,
        c_mid: RGBA,
        c_sh: RGBA,
        tag: str,
        light_dir: Tuple[float, float] = (-0.65, -0.76),
    ) -> None:
        """Rasterize a polygon with crisp 3-tone directional planar cel shading."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        xs = [p[0] for p in pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        cx = 0.5 * (min_x + max_x)
        cy = 0.5 * (min_y + max_y)
        rx = max(1.0, 0.5 * (max_x - min_x))
        ry = max(1.0, 0.5 * (max_y - min_y))

        y0 = max(0, int(math.floor(min_y)))
        y1 = min(self.size - 1, int(math.ceil(max_y)))
        x0 = max(0, int(math.floor(min_x)))
        x1 = min(self.size - 1, int(math.ceil(max_x)))
        n = len(pts)

        for y in range(y0, y1 + 1):
            py = y + 0.5
            for x in range(x0, x1 + 1):
                px_c = x + 0.5
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if ((yi > py) != (yj > py)) and (px_c < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi):
                        inside = not inside
                    j = i
                if inside:
                    nx = (px_c - cx) / rx
                    ny = (py - cy) / ry
                    lit = nx * light_dir[0] + ny * light_dir[1]
                    col = c_hi if lit >= 0.28 else (c_mid if lit >= -0.22 else c_sh)
                    self.set_px(x, y, col, tag)

    def draw_shaded_taper(
        self,
        p0: Tuple[float, float],
        p1: Tuple[float, float],
        r0: float,
        r1: float,
        c_hi: RGBA,
        c_mid: RGBA,
        c_sh: RGBA,
        tag: str,
        light_dir: Tuple[float, float] = (-0.65, -0.76),
        c_spec: Optional[RGBA] = None,
    ) -> None:
        """Rasterize a sculpted tapered limb/segment with planar directional cel shading (not round blobs)."""
        x0, y0 = p0
        x1, y1 = p1
        dx = x1 - x0
        dy = y1 - y0
        len2 = dx * dx + dy * dy
        length = math.sqrt(len2) if len2 > 1e-6 else 1.0
        ux, uy = dx / length, dy / length
        px_n, py_n = -uy, ux  # perpendicular normal

        max_r = max(r0, r1) + 1.5
        bx0 = max(0, int(math.floor(min(x0, x1) - max_r)))
        bx1 = min(self.size - 1, int(math.ceil(max(x0, x1) + max_r)))
        by0 = max(0, int(math.floor(min(y0, y1) - max_r)))
        by1 = min(self.size - 1, int(math.ceil(max(y0, y1) + max_r)))

        for y in range(by0, by1 + 1):
            cy = y + 0.5
            for x in range(bx0, bx1 + 1):
                cx = x + 0.5
                vx, vy = cx - x0, cy - y0
                t = max(0.0, min(1.0, (vx * dx + vy * dy) / max(1e-6, len2)))
                proj_x = x0 + dx * t
                proj_y = y0 + dy * t
                dist = math.hypot(cx - proj_x, cy - proj_y)
                rad = r0 + (r1 - r0) * t
                if dist <= rad:
                    # Signed offset along normal for directional cel shading
                    signed_n = (cx - proj_x) * px_n + (cy - proj_y) * py_n
                    n_ratio = signed_n / max(0.5, rad)
                    dot = n_ratio * (px_n * light_dir[0] + py_n * light_dir[1]) + (0.25 - 0.5 * t) * (
                        ux * light_dir[0] + uy * light_dir[1]
                    )
                    if c_spec and dot >= 0.58 and 0.15 <= t <= 0.8:
                        col = c_spec
                    elif dot >= 0.18:
                        col = c_hi
                    elif dot >= -0.28:
                        col = c_mid
                    else:
                        col = c_sh
                    self.set_px(x, y, col, tag)

    def draw_ellipse_shaded(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        c_hi: RGBA,
        c_mid: RGBA,
        c_sh: RGBA,
        tag: str,
        light_dir: Tuple[float, float] = (-0.65, -0.76),
    ) -> None:
        x0 = max(0, int(math.floor(cx - rx - 1)))
        x1 = min(self.size - 1, int(math.ceil(cx + rx + 1)))
        y0 = max(0, int(math.floor(cy - ry - 1)))
        y1 = min(self.size - 1, int(math.ceil(cy + ry + 1)))
        for y in range(y0, y1 + 1):
            ny = ((y + 0.5) - cy) / max(0.5, ry)
            for x in range(x0, x1 + 1):
                nx = ((x + 0.5) - cx) / max(0.5, rx)
                if nx * nx + ny * ny <= 1.0:
                    lit = nx * light_dir[0] + ny * light_dir[1]
                    col = c_hi if lit >= 0.25 else (c_mid if lit >= -0.25 else c_sh)
                    self.set_px(x, y, col, tag)

    def draw_line(self, x0: float, y0: float, x1: float, y1: float, col: RGBA, tag: str = "detail", thick: float = 0.65) -> None:
        steps = max(2, int(math.ceil(math.hypot(x1 - x0, y1 - y0) * 2.5)))
        for i in range(steps + 1):
            t = i / steps
            px_f = x0 + (x1 - x0) * t
            py_f = y0 + (y1 - y0) * t
            if thick <= 0.7:
                self.set_px(int(round(px_f)), int(round(py_f)), col, tag)
            else:
                r = thick
                for yy in range(int(math.floor(py_f - r)), int(math.ceil(py_f + r)) + 1):
                    for xx in range(int(math.floor(px_f - r)), int(math.ceil(px_f + r)) + 1):
                        if (xx - px_f) ** 2 + (yy - py_f) ** 2 <= r * r:
                            self.set_px(xx, yy, col, tag)

    def stamp_grid(
        self,
        ox: int,
        oy: int,
        rows: Sequence[str],
        legend: Dict[str, RGBA],
        tag_map: Optional[Dict[str, str]] = None,
        default_tag: str = "head",
        flip_h: bool = False,
    ) -> None:
        """Stamp an ASCII pixel-art matrix cleanly onto the canvas."""
        for dy, row_str in enumerate(rows):
            line = row_str[::-1] if flip_h else row_str
            for dx, ch in enumerate(line):
                if ch in (" ", "."):
                    continue
                col = legend.get(ch)
                if col is not None and col[3] > 0:
                    tg = tag_map.get(ch, default_tag) if tag_map else default_tag
                    self.set_px(ox + dx, oy + dy, col, tg)

    def composite_canvas(self, src: "CelCanvas", dx: int = 0, dy: int = 0, override_tag: Optional[str] = None) -> None:
        for y in range(src.size):
            ny = y + dy
            if not (0 <= ny < self.size):
                continue
            for x in range(src.size):
                nx = x + dx
                if not (0 <= nx < self.size):
                    continue
                col = src.px[y][x]
                if col[3] > 0:
                    tg = override_tag if override_tag else src.tag[y][x]
                    if col[3] >= 255:
                        self.px[ny][nx] = col
                        self.tag[ny][nx] = tg
                    else:
                        self.blend_px(nx, ny, col, tg)

    def outline_silhouette(
        self,
        ol_col: RGBA,
        skip_tags: Iterable[str] = ("fx", "slash_fx"),
        border_pairs: Optional[Sequence[Tuple[str, str, RGBA]]] = None,
    ) -> None:
        """Apply crisp 1px outer silhouette ink (4-connected) + optional subtle interior material seams."""
        skip_set = set(skip_tags)
        orig_px = [row[:] for row in self.px]
        orig_tag = [row[:] for row in self.tag]

        # 1. Interior seam borders between distinct tags (drawn onto target side before outer pass)
        if border_pairs:
            pair_lookup: Dict[Tuple[str, str], RGBA] = {}
            for a, b, c in border_pairs:
                pair_lookup[(a, b)] = c
            for y in range(self.size):
                for x in range(self.size):
                    tg = orig_tag[y][x]
                    if not tg or tg in skip_set or orig_px[y][x][3] < 240:
                        continue
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if self.in_bounds(nx, ny):
                            ntg = orig_tag[ny][nx]
                            col = pair_lookup.get((tg, ntg))
                            if col is not None:
                                self.px[y][x] = col
                                break

        # 2. Clean 1px 4-connected exterior ink outline on empty neighbors of opaque pixels
        for y in range(self.size):
            for x in range(self.size):
                if orig_px[y][x][3] > 0:
                    continue
                touches_solid = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if self.in_bounds(nx, ny) and orig_px[ny][nx][3] >= 200 and orig_tag[ny][nx] not in skip_set:
                        touches_solid = True
                        break
                if touches_solid:
                    self.px[y][x] = ol_col
                    self.tag[y][x] = "outline"
