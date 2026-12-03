"""Extract and polish AI-generated sprite sheets into clean, crisp 1:1 pixel PNGs."""
from __future__ import annotations

import os
import struct
import zlib
from collections import Counter, deque
from typing import List, Tuple

SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"
OUT_DIR = os.path.join("public", "assets", "sprites")

RGBA = Tuple[int, int, int, int]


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


def read_bmp(path: str) -> Tuple[int, int, List[List[RGBA]]]:
    with open(path, "rb") as f:
        data = f.read()
    offset = struct.unpack_from("<I", data, 10)[0]
    w, h = struct.unpack_from("<ii", data, 18)
    bpp = struct.unpack_from("<H", data, 28)[0]
    top_down = h < 0
    h = abs(h)
    bytes_pp = bpp // 8
    row_stride = ((w * bytes_pp + 3) // 4) * 4

    grid: List[List[RGBA]] = [[(0, 0, 0, 255)] * w for _ in range(h)]
    for y in range(h):
        src_y = y if top_down else (h - 1 - y)
        row_start = offset + src_y * row_stride
        row = grid[y]
        for x in range(w):
            p = row_start + x * bytes_pp
            b, g, r = data[p], data[p + 1], data[p + 2]
            row[x] = (r, g, b, 255)
    return w, h, grid


def is_bg_white(px: RGBA, thresh: int = 228) -> bool:
    r, g, b, _ = px
    return r >= thresh and g >= thresh and b >= thresh and (max(r, g, b) - min(r, g, b)) <= 26


def clean_cell_bg(grid: List[List[RGBA]], cx: int, cy: int, cw: int, ch: int) -> List[List[RGBA]]:
    cell = [grid[cy + y][cx : cx + cw] for y in range(ch)]
    bg = [[False] * cw for _ in range(ch)]
    q: deque[Tuple[int, int]] = deque()

    for x in range(cw):
        for y in (0, ch - 1):
            if is_bg_white(cell[y][x]):
                bg[y][x] = True
                q.append((x, y))
    for y in range(ch):
        for x in (0, cw - 1):
            if not bg[y][x] and is_bg_white(cell[y][x]):
                bg[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < cw and 0 <= ny < ch and not bg[ny][nx] and is_bg_white(cell[ny][nx]):
                bg[ny][nx] = True
                q.append((nx, ny))

    for y in range(ch):
        for x in range(cw):
            if bg[y][x]:
                cell[y][x] = (0, 0, 0, 0)

    # 2-pass anti-halo cleanup around transparent border
    for _ in range(2):
        to_clear: List[Tuple[int, int]] = []
        for y in range(1, ch - 1):
            for x in range(1, cw - 1):
                r, g, b, a = cell[y][x]
                if a == 0:
                    continue
                if r > 195 and g > 195 and b > 195 and (max(r, g, b) - min(r, g, b)) < 22:
                    if any(cell[y + dy][x + dx][3] == 0 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                        to_clear.append((x, y))
        for x, y in to_clear:
            cell[y][x] = (0, 0, 0, 0)

    return cell


def downsample_cell(
    cell: List[List[RGBA]],
    target_size: int,
    pad: int = 1,
    flip_h: bool = False,
) -> List[List[RGBA]]:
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

    out: List[List[RGBA]] = [[(0, 0, 0, 0)] * target_size for _ in range(target_size)]
    if max_x < min_x:
        return out

    bw = max_x - min_x + 1
    bh = max_y - min_y + 1
    avail = target_size - pad * 2
    scale = min(avail / bw, avail / bh)
    dw = max(1, round(bw * scale))
    dh = max(1, round(bh * scale))
    ox = (target_size - dw) // 2
    oy = target_size - pad - dh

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
            # Require meaningful coverage so faint edge slivers don't create jagged spikes
            if not opaque or len(opaque) * 3 < total:
                continue

            # Pick dominant quantized color cluster to avoid noise speckles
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

    # Remove isolated 1px orphan noise pixels (0 cardinal neighbors)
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


def extract_cell(
    grid: List[List[RGBA]],
    cx: int,
    cy: int,
    cw: int,
    ch: int,
    target_size: int,
    pad: int = 1,
    flip_h: bool = False,
) -> List[List[RGBA]]:
    cell = clean_cell_bg(grid, cx, cy, cw, ch)
    return downsample_cell(cell, target_size, pad=pad, flip_h=flip_h)


def assemble_sheet(frames: List[List[List[List[RGBA]]]], frame_size: int, filename: str) -> None:
    rows = len(frames)
    cols = len(frames[0])
    W, H = cols * frame_size, rows * frame_size
    buf = bytearray(W * H * 4)
    for r in range(rows):
        for c in range(cols):
            fr = frames[r][c]
            for y in range(frame_size):
                for x in range(frame_size):
                    idx = ((r * frame_size + y) * W + (c * frame_size + x)) * 4
                    buf[idx : idx + 4] = bytes(fr[y][x])
    write_png(os.path.join(OUT_DIR, filename), W, H, buf)


def find_split_x(grid: List[List[RGBA]], w: int, h: int, approx_x: int, search_rad: int = 70) -> int:
    best_x = approx_x
    best_score = 10**9
    for x in range(max(10, approx_x - search_rad), min(w - 10, approx_x + search_rad)):
        non_bg = sum(1 for y in range(h) if not is_bg_white(grid[y][x]))
        if non_bg < best_score:
            best_score = non_bg
            best_x = x
            if non_bg == 0:
                return x
    return best_x


def main() -> None:
    # 1. Hero (4x4 -> 32x32 frames)
    hw, hh, hgrid = read_bmp(os.path.join(SCRATCH_DIR, "hero.bmp"))
    hcw, hch = hw // 4, hh // 4

    def hcell(r: int, c: int, flip: bool = False) -> List[List[RGBA]]:
        return extract_cell(hgrid, c * hcw, r * hch, hcw, hch, 32, pad=1, flip_h=flip)

    hero_frames = [
        [hcell(0, 1), hcell(0, 1), hcell(0, 2), hcell(0, 3)],
        [hcell(1, 0), hcell(1, 1), hcell(1, 2), hcell(1, 3)],
        [hcell(3, 0, True), hcell(3, 1, True), hcell(3, 2, True), hcell(2, 3, True)],
        [hcell(3, 0), hcell(3, 1), hcell(3, 2), hcell(2, 3)],
    ]
    assemble_sheet(hero_frames, 32, "player.png")

    # 2. NPC Mira (4x2 -> 32x32 frames)
    mw, mh, mgrid = read_bmp(os.path.join(SCRATCH_DIR, "mira.bmp"))
    mcw, mch = mw // 4, mh // 2
    mira_frames = [
        [extract_cell(mgrid, c * mcw, r * mch, mcw, mch, 32, pad=1) for c in range(4)]
        for r in range(2)
    ]
    assemble_sheet(mira_frames, 32, "npc_mira.png")

    # 3. Boss Elder Bramble Warden (4x1 -> 64x64 frames)
    bw, bh, bgrid = read_bmp(os.path.join(SCRATCH_DIR, "boss.bmp"))
    splits = [
        0,
        find_split_x(bgrid, bw, bh, bw // 4),
        find_split_x(bgrid, bw, bh, bw // 2),
        find_split_x(bgrid, bw, bh, (bw * 3) // 4),
        bw,
    ]
    boss_frames = [
        [extract_cell(bgrid, splits[c], 0, splits[c + 1] - splits[c], bh, 64, pad=2) for c in range(4)]
    ]
    assemble_sheet(boss_frames, 64, "boss.png")

    print("Polished player.png, npc_mira.png, and boss.png cleanly!")


if __name__ == "__main__":
    main()
