"""Generate high-craft organic 16-bit tileset, multi-tile buildings, lush trees, and 32x32 monsters."""
from __future__ import annotations

import math
import os
import random
import struct
import zlib
from typing import Dict, List, Tuple

Color = Tuple[int, int, int, int]
OUT_DIR = os.path.join("public", "assets", "sprites")


def hex_c(h: str, a: int = 255) -> Color:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


OL = hex_c("#181425")
WHT = hex_c("#fffdf5")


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


class Canvas:
    def __init__(self, w: int, h: int) -> None:
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 4)

    def put(self, x: int, y: int, c: Color) -> None:
        if x < 0 or y < 0 or x >= self.w or y >= self.h or c[3] == 0:
            return
        idx = (y * self.w + x) * 4
        if c[3] == 255:
            self.buf[idx : idx + 4] = bytes(c)
        else:
            a = c[3] / 255.0
            inv = 1.0 - a
            self.buf[idx] = int(c[0] * a + self.buf[idx] * inv)
            self.buf[idx + 1] = int(c[1] * a + self.buf[idx + 1] * inv)
            self.buf[idx + 2] = int(c[2] * a + self.buf[idx + 2] * inv)
            self.buf[idx + 3] = min(255, self.buf[idx + 3] + c[3])

    def rect(self, x: int, y: int, w: int, h: int, c: Color) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, c)

    def circle(self, cx: int, cy: int, r: int, c: Color) -> None:
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, c)

    def ellipse(self, cx: int, cy: int, rx: int, ry: int, c: Color) -> None:
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / max(1, rx)) ** 2 + ((yy - cy) / max(1, ry)) ** 2 <= 1.0:
                    self.put(xx, yy, c)

    def save(self, filename: str) -> None:
        write_png(os.path.join(OUT_DIR, filename), self.w, self.h, self.buf)


def build_organic_tileset() -> None:
    # 16x16 tiles, 16 cols x 4 rows = 256x64
    c = Canvas(256, 64)
    T = 16
    rng = random.Random(101)

    def tile(col: int, row: int, base: Color) -> Tuple[int, int]:
        ox, oy = col * T, row * T
        c.rect(ox, oy, T, T, base)
        return ox, oy

    def scatter_grass(ox: int, oy: int, tufts: int) -> None:
        g_hi = hex_c("#74bf5a")
        g_mid = hex_c("#58a34c")
        g_lo = hex_c("#3b7338")
        for _ in range(18):
            c.put(ox + rng.randint(0, 15), oy + rng.randint(0, 15), g_mid if rng.random() < 0.6 else g_lo)
        for _ in range(tufts):
            px, py = rng.randint(1, 13), rng.randint(2, 14)
            c.put(ox + px, oy + py, g_lo)
            c.put(ox + px, oy + py - 1, g_hi)
            c.put(ox + px + 1, oy + py - 1, g_mid)
            c.put(ox + px - 1, oy + py - 2, g_hi)

    # 0: Grass A (warm lush meadow)
    ox, oy = tile(0, 0, hex_c("#4a8f45"))
    scatter_grass(ox, oy, 3)

    # 1: Grass B (clover & blades)
    ox, oy = tile(1, 0, hex_c("#4a8f45"))
    scatter_grass(ox, oy, 5)
    c.put(ox + 5, oy + 10, hex_c("#86d466"))
    c.put(ox + 11, oy + 4, hex_c("#86d466"))

    # 2: Grass Flowers (daisies & buttercups)
    ox, oy = tile(2, 0, hex_c("#4a8f45"))
    scatter_grass(ox, oy, 3)
    for fx, fy, fc in [(4, 5, hex_c("#fef08a")), (11, 11, hex_c("#fbb6ce")), (12, 4, hex_c("#fffbeb"))]:
        c.put(ox + fx, oy + fy + 1, hex_c("#2f6130"))
        c.put(ox + fx - 1, oy + fy, WHT)
        c.put(ox + fx + 1, oy + fy, WHT)
        c.put(ox + fx, oy + fy - 1, WHT)
        c.put(ox + fx, oy + fy, fc)

    # 3: Organic Dirt / Cobble Path
    ox, oy = tile(3, 0, hex_c("#b88958"))
    for _ in range(22):
        px, py = rng.randint(0, 15), rng.randint(0, 15)
        c.put(ox + px, oy + py, hex_c("#cc9f6e") if rng.random() < 0.5 else hex_c("#996c3f"))
    # Embedded stepping pebbles
    for px, py, r in [(4, 5, 2), (11, 11, 2), (11, 4, 1)]:
        c.circle(ox + px, oy + py, r, hex_c("#8a684b"))
        c.put(ox + px - 1, oy + py - 1, hex_c("#d4b48f"))

    # 4: Untilled Farm Loam (soft textured soil)
    ox, oy = tile(4, 0, hex_c("#9c6d42"))
    for _ in range(20):
        px, py = rng.randint(1, 14), rng.randint(1, 14)
        c.put(ox + px, oy + py, hex_c("#b58152") if rng.random() < 0.5 else hex_c("#82562f"))
    c.put(ox + 4, oy + 4, hex_c("#c79363"))
    c.put(ox + 12, oy + 11, hex_c("#734926"))

    # 5: Tilled Soil (sculpted rounded mounds)
    ox, oy = tile(5, 0, hex_c("#754927"))
    for y in [2, 7, 12]:
        c.rect(ox + 2, oy + y, 12, 3, hex_c("#593317"))
        c.rect(ox + 2, oy + y, 12, 1, hex_c("#966138"))
        c.put(ox + 1, oy + y + 1, hex_c("#593317"))
        c.put(ox + 14, oy + y + 1, hex_c("#593317"))
        for x in [4, 9, 12]:
            c.put(ox + x, oy + y, hex_c("#ad7447"))

    # 6: Watered Soil (rich dark moist mounds with sheen)
    ox, oy = tile(6, 0, hex_c("#3d2212"))
    for y in [2, 7, 12]:
        c.rect(ox + 2, oy + y, 12, 3, hex_c("#261308"))
        c.rect(ox + 2, oy + y, 12, 1, hex_c("#543320"))
        c.put(ox + 1, oy + y + 1, hex_c("#261308"))
        c.put(ox + 14, oy + y + 1, hex_c("#261308"))
    c.put(ox + 5, oy + 3, hex_c("#7cb4db"))
    c.put(ox + 11, oy + 8, hex_c("#7cb4db"))
    c.put(ox + 7, oy + 13, hex_c("#9fd3f5"))

    # 7: Water Frame 0 (sparkling river)
    def draw_water(col_i: int, row_i: int, shift: int) -> None:
        wx, wy = tile(col_i, row_i, hex_c("#2566a8"))
        c.rect(wx, wy, 16, 2, hex_c("#3a7c45"))  # mossy upper edge hint
        c.rect(wx, wy + 2, 16, 1, hex_c("#479ad9"))
        for rx, ry, rw in [((2 + shift) % 12, 5, 5), ((9 - shift) % 11, 10, 5), ((4 + shift) % 10, 13, 4)]:
            c.rect(wx + rx, wy + ry, rw, 1, hex_c("#7dd3fc"))
            c.put(wx + rx + 1, wy + ry, hex_c("#e0f2fe"))
        c.rect(wx + (6 + shift) % 12, wy + 8, 3, 1, hex_c("#1d4f85"))

    draw_water(7, 0, 0)

    # 8: House Wood Floor (warm oak planks with knots)
    ox, oy = tile(8, 0, hex_c("#946037"))
    for y in [0, 4, 8, 12]:
        c.rect(ox, oy + y, 16, 1, hex_c("#5e391b"))
        c.rect(ox, oy + y + 1, 16, 1, hex_c("#aa7144"))
    c.rect(ox + 7, oy + 1, 1, 3, hex_c("#5e391b"))
    c.rect(ox + 13, oy + 9, 1, 3, hex_c("#5e391b"))
    c.put(ox + 4, oy + 6, hex_c("#754824"))

    # 9: Stone Wall (house/plaza border)
    ox, oy = tile(9, 0, hex_c("#4f5669"))
    c.rect(ox, oy, 16, 5, hex_c("#788199"))
    c.rect(ox + 1, oy + 1, 14, 2, hex_c("#949eb8"))
    c.rect(ox, oy + 5, 16, 1, hex_c("#2e3240"))
    c.rect(ox, oy + 10, 16, 1, hex_c("#2e3240"))
    c.rect(ox + 7, oy + 6, 1, 4, hex_c("#2e3240"))
    c.rect(ox + 12, oy + 11, 1, 5, hex_c("#2e3240"))

    # 10: Dungeon Stone Floor A
    ox, oy = tile(10, 0, hex_c("#333847"))
    c.rect(ox, oy, 16, 1, hex_c("#232733"))
    c.rect(ox, oy, 1, 16, hex_c("#232733"))
    c.rect(ox + 1, oy + 8, 15, 1, hex_c("#232733"))
    c.rect(ox + 8, oy + 8, 1, 8, hex_c("#232733"))
    c.rect(ox + 2, oy + 2, 5, 1, hex_c("#464d61"))
    c.rect(ox + 10, oy + 10, 4, 1, hex_c("#464d61"))

    # 11: Dungeon Mossy Floor B
    ox, oy = tile(11, 0, hex_c("#333847"))
    c.rect(ox, oy, 16, 1, hex_c("#232733"))
    c.rect(ox + 1, oy + 8, 15, 1, hex_c("#232733"))
    for px, py in [(2, 2), (3, 2), (2, 3), (4, 3), (11, 11), (12, 11), (12, 12), (10, 12)]:
        c.put(ox + px, oy + py, hex_c("#3d7a53"))
    for px, py in [(3, 3), (11, 12)]:
        c.put(ox + px, oy + py, hex_c("#5ab574"))

    # 12: Dungeon Wall Dark (with cyan rune glint)
    ox, oy = tile(12, 0, hex_c("#1f2230"))
    c.rect(ox, oy, 16, 5, hex_c("#3d4359"))
    c.rect(ox + 1, oy + 1, 14, 2, hex_c("#545c78"))
    c.rect(ox, oy + 5, 16, 1, hex_c("#12131c"))
    c.rect(ox + 3, oy + 8, 10, 5, hex_c("#2a2e3d"))
    c.put(ox + 7, oy + 10, hex_c("#38b2ac"))
    c.put(ox + 8, oy + 11, hex_c("#81e6d9"))

    # 13: Boss Arena Floor (Rune Slate)
    ox, oy = tile(13, 0, hex_c("#282136"))
    c.rect(ox + 1, oy + 1, 14, 14, hex_c("#332a45"))
    c.rect(ox + 6, oy + 7, 4, 2, hex_c("#4c3c69"))
    c.put(ox + 7, oy + 7, hex_c("#4fd1c5"))
    c.put(ox + 8, oy + 8, hex_c("#4fd1c5"))

    # 14: Wooden Fence on meadow
    ox, oy = tile(14, 0, hex_c("#4a8f45"))
    scatter_grass(ox, oy, 2)
    c.rect(ox + 2, oy + 2, 3, 12, hex_c("#5c391e"))
    c.rect(ox + 3, oy + 2, 2, 11, hex_c("#8c5832"))
    c.rect(ox + 11, oy + 2, 3, 12, hex_c("#5c391e"))
    c.rect(ox + 12, oy + 2, 2, 11, hex_c("#8c5832"))
    c.rect(ox, oy + 5, 16, 2, hex_c("#a66e42"))
    c.rect(ox, oy + 10, 16, 2, hex_c("#a66e42"))

    # 15: Portal / Warp Pad
    ox, oy = tile(15, 0, hex_c("#333847"))
    c.circle(ox + 8, oy + 8, 7, hex_c("#234e52"))
    c.circle(ox + 8, oy + 8, 5, hex_c("#38b2ac"))
    c.circle(ox + 8, oy + 8, 3, hex_c("#81e6d9"))
    c.circle(ox + 8, oy + 8, 1, WHT)

    # Row 1:
    # 16 (0,1): Cozy Ornate Carpet
    ox, oy = tile(0, 1, hex_c("#822731"))
    c.rect(ox + 1, oy + 1, 14, 14, hex_c("#a83240"))
    c.rect(ox + 2, oy + 2, 12, 12, hex_c("#d4a373"))
    c.rect(ox + 4, oy + 4, 8, 8, hex_c("#9b2c2c"))
    c.put(ox + 7, oy + 7, hex_c("#f6e05e"))
    c.put(ox + 8, oy + 8, hex_c("#f6e05e"))

    # 17 (1,1): Village Plaza Cobblestones
    ox, oy = tile(1, 1, hex_c("#8c8476"))
    for (sx, sy, sw, sh) in [(1, 1, 6, 6), (8, 1, 7, 5), (1, 8, 5, 7), (7, 7, 8, 8)]:
        c.rect(ox + sx, oy + sy, sw, sh, hex_c("#aba294"))
        c.rect(ox + sx, oy + sy, sw, 1, hex_c("#c7bfb0"))
        c.rect(ox + sx, oy + sy + sh - 1, sw, 1, hex_c("#756d60"))

    # 18 (2,1): Lush Cliff Hedge Border
    ox, oy = tile(2, 1, hex_c("#274e2d"))
    c.circle(ox + 8, oy + 8, 7, hex_c("#2f6136"))
    c.circle(ox + 7, oy + 6, 5, hex_c("#428246"))
    c.circle(ox + 10, oy + 7, 4, hex_c("#549c54"))
    c.put(ox + 5, oy + 5, hex_c("#72bf65"))

    # 19 (3,1): Locked Energy Barrier
    ox, oy = tile(3, 1, hex_c("#333847"))
    c.rect(ox + 1, oy + 2, 14, 12, hex_c("#4a2545"))
    c.rect(ox + 3, oy + 4, 10, 8, hex_c("#d53f8c"))
    c.rect(ox + 6, oy + 6, 4, 4, hex_c("#fed7e2"))

    # 20 (4,1): Water Frame 1
    draw_water(4, 1, 3)
    # 21 (5,1): Water Frame 2
    draw_water(5, 1, 6)

    # 22 (6,1): Wooden Bridge Plank over Water
    draw_water(6, 1, 0)
    c.rect(6 * 16 + 1, 16 + 1, 14, 14, hex_c("#744210"))
    for py in range(2, 15, 3):
        c.rect(6 * 16 + 2, 16 + py, 12, 2, hex_c("#a66e42"))
        c.put(6 * 16 + 3, 16 + py, hex_c("#c98f5b"))

    # 23 (7,1): Farm Garden Timber Border
    ox, oy = tile(7, 1, hex_c("#4a8f45"))
    scatter_grass(ox, oy, 2)
    c.rect(ox + 1, oy + 10, 14, 5, hex_c("#6b4423"))
    c.rect(ox + 2, oy + 11, 12, 3, hex_c("#946037"))

    c.save("tileset.png")


def build_farmhouse_ext() -> None:
    # 112x96 native 16-bit cottage matching title_bg.jpg
    W, H = 112, 96
    c = Canvas(W, H)

    # Soft ground shadow
    c.ellipse(56, 89, 50, 7, hex_c("#000000", 85))

    # Stone chimney on right roof
    c.rect(78, 6, 13, 28, OL)
    c.rect(79, 7, 11, 26, hex_c("#718096"))
    c.rect(80, 8, 9, 4, hex_c("#a0aec0"))
    c.rect(77, 5, 15, 3, OL)
    c.rect(78, 6, 13, 2, hex_c("#a0aec0"))

    # Cream plaster walls + stone foundation (y: 44..88, x: 14..98)
    c.rect(14, 44, 84, 44, OL)
    c.rect(15, 45, 82, 36, hex_c("#f2e4c9"))
    c.rect(15, 79, 82, 8, hex_c("#687082"))
    for sx in range(17, 94, 8):
        c.rect(sx, 80, 6, 3, hex_c("#8891a6"))
    # Timber framing beams
    for bx in [15, 39, 72, 94]:
        c.rect(bx, 45, 3, 35, hex_c("#6e4321"))
    c.rect(15, 45, 82, 3, hex_c("#593418"))
    c.rect(15, 62, 82, 2, hex_c("#7a4b26"))

    # Glowing lattice windows + flower boxes
    for wx in [22, 77]:
        c.rect(wx, 50, 14, 14, OL)
        c.rect(wx + 1, 51, 12, 12, hex_c("#f6ad55"))
        c.rect(wx + 2, 52, 10, 10, hex_c("#fef08a"))
        c.rect(wx + 6, 51, 2, 12, hex_c("#6e4321"))
        c.rect(wx + 1, 56, 12, 2, hex_c("#6e4321"))
        # Flower box
        c.rect(wx - 1, 64, 16, 5, OL)
        c.rect(wx, 65, 14, 3, hex_c("#8c5832"))
        for fx, fc in [(wx + 2, hex_c("#f56565")), (wx + 6, hex_c("#fef08a")), (wx + 10, hex_c("#ed64a6"))]:
            c.rect(fx, 62, 3, 3, hex_c("#38a169"))
            c.put(fx + 1, 62, fc)

    # Thick oak front door + warm porch lantern
    c.rect(48, 56, 16, 30, OL)
    c.rect(49, 57, 14, 28, hex_c("#744210"))
    c.rect(51, 59, 10, 24, hex_c("#975a16"))
    c.rect(55, 59, 2, 24, hex_c("#5c330c"))
    c.rect(59, 70, 2, 3, hex_c("#f6e05e"))
    c.rect(46, 85, 20, 4, hex_c("#a0aec0"))  # stone step
    # Warm lantern beside door
    c.rect(42, 60, 4, 6, OL)
    c.rect(43, 61, 2, 4, hex_c("#fef08a"))

    # Firewood stack on left side
    for row_i in range(2):
        for lx in range(6, 15, 4):
            c.circle(lx, 80 + row_i * 4, 2, hex_c("#8c5832"))
            c.put(lx, 80 + row_i * 4, hex_c("#d4a373"))

    # Terracotta red pitched shingled roof (y: 12..47)
    for ry in range(12, 48):
        half_w = 12 + int((ry - 12) * 1.15)
        x0 = max(8, 56 - half_w)
        x1 = min(104, 56 + half_w)
        shingle_shade = (
            hex_c("#9b2c2c") if ry % 5 == 0 else (hex_c("#e53e3e") if ry % 5 == 1 else hex_c("#c53030"))
        )
        c.put(x0, ry, OL)
        c.put(x1, ry, OL)
        for rx in range(x0 + 1, x1):
            if ry % 5 == 0 and (rx + (ry // 5) * 3) % 6 == 0:
                c.put(rx, ry, hex_c("#742a2a"))
            else:
                c.put(rx, ry, shingle_shade)
    # Roof top ridge & eaves
    c.rect(42, 11, 28, 3, OL)
    c.rect(43, 12, 26, 2, hex_c("#e53e3e"))
    c.rect(9, 46, 94, 3, OL)
    c.rect(10, 47, 92, 1, hex_c("#742a2a"))

    # Attic dormer window
    c.rect(49, 25, 14, 13, OL)
    c.rect(50, 26, 12, 11, hex_c("#f2e4c9"))
    c.rect(53, 29, 6, 6, hex_c("#fef08a"))
    c.rect(48, 22, 16, 4, hex_c("#9b2c2c"))

    c.save("farmhouse_ext.png")


def build_shop_stall() -> None:
    # 80x64 native 16-bit Mira market stall matching bg_market.jpg
    W, H = 80, 64
    c = Canvas(W, H)
    c.ellipse(40, 58, 35, 5, hex_c("#000000", 80))

    # Wooden counter & support posts
    c.rect(10, 24, 60, 32, OL)
    c.rect(11, 25, 58, 30, hex_c("#8c5832"))
    c.rect(11, 25, 4, 30, hex_c("#5c330c"))
    c.rect(65, 25, 4, 30, hex_c("#5c330c"))
    c.rect(11, 37, 58, 4, hex_c("#b7791f"))
    for px in range(16, 64, 6):
        c.rect(px, 41, 1, 14, hex_c("#5c330c"))

    # Baskets of strawberries, turnips, pumpkins on counter
    # Left basket: strawberries
    c.ellipse(22, 37, 6, 4, hex_c("#975a16"))
    for bx, by in [(19, 35), (22, 34), (25, 35), (21, 36)]:
        c.circle(bx, by, 2, hex_c("#e53e3e"))
        c.put(bx, by - 1, hex_c("#feb2b2"))
    # Center basket: turnips
    c.ellipse(40, 37, 6, 4, hex_c("#975a16"))
    for tx in [37, 42]:
        c.circle(tx, 35, 2, hex_c("#f7fafc"))
        c.rect(tx - 1, 32, 2, 2, hex_c("#48bb78"))
    # Right: pumpkins & seed pouches
    c.circle(56, 36, 4, hex_c("#dd6b20"))
    c.rect(55, 31, 2, 2, hex_c("#38a169"))

    # Striped rose-pink cloth awning
    for ay in range(8, 28):
        x0 = max(4, 10 - (ay - 8) // 3)
        x1 = min(76, 70 + (ay - 8) // 3)
        c.put(x0, ay, OL)
        c.put(x1, ay, OL)
        for ax in range(x0 + 1, x1):
            stripe = ((ax - 4) // 7) % 2 == 0
            col = hex_c("#ed64a6") if stripe else hex_c("#fff5f7")
            if ay >= 24:
                col = hex_c("#b83280") if stripe else hex_c("#fed7e2")
            c.put(ax, ay, col)
    c.rect(6, 7, 68, 2, OL)
    # Scalloped bottom trim
    for sx in range(8, 72, 6):
        c.circle(sx, 28, 3, hex_c("#b83280"))
        c.circle(sx, 27, 2, hex_c("#ed64a6"))

    c.save("shop_stall.png")


def build_trees_sheet() -> None:
    # 48x56 per variant, 3 variants = 144x56
    W, H = 48, 56
    c = Canvas(W * 3, H)

    def draw_tree(col: int, blossom: bool = False) -> None:
        ox = col * W
        # Ground shadow
        c.ellipse(ox + 24, 50, 17, 4, hex_c("#000000", 85))
        # Gnarled bark trunk & roots
        c.rect(ox + 19, 32, 10, 19, OL)
        c.rect(ox + 20, 32, 8, 18, hex_c("#6b4423"))
        c.rect(ox + 21, 32, 3, 18, hex_c("#8c5a32"))
        c.rect(ox + 16, 48, 5, 3, hex_c("#5c381a"))
        c.rect(ox + 27, 48, 5, 3, hex_c("#5c381a"))
        # Moss on root
        c.rect(ox + 20, 46, 3, 3, hex_c("#38a169"))

        # Multi-clustered foliage crown (1px outline around exact cluster shapes)
        clusters = [
            (24, 24, 13), (15, 26, 9), (33, 26, 9),
            (18, 17, 10), (30, 17, 10), (24, 13, 11),
        ]
        for cx, cy, r in clusters:
            c.circle(ox + cx, cy, r + 1, OL)
        for cx, cy, r in clusters:
            c.circle(ox + cx, cy, r, hex_c("#22543d"))
        for cx, cy, r in [(18, 17, 9), (30, 17, 9), (24, 13, 10), (24, 22, 11), (16, 25, 8), (32, 25, 8)]:
            c.circle(ox + cx, cy, r, hex_c("#2f855a"))
        for cx, cy, r in [(18, 15, 7), (28, 14, 7), (23, 11, 7), (15, 23, 5)]:
            c.circle(ox + cx, cy, r, hex_c("#48bb78"))
        for cx, cy in [(20, 9), (26, 10), (15, 14), (29, 13), (23, 18), (19, 20)]:
            c.circle(ox + cx, cy, 2, hex_c("#7ae576"))
            c.put(ox + cx, cy - 1, hex_c("#a7f3a0"))

        if blossom:
            for bx, by in [(14, 18), (22, 11), (30, 15), (18, 25), (32, 24), (25, 20), (12, 26)]:
                c.circle(ox + bx, by, 2, hex_c("#f687b3"))
                c.put(ox + bx, by, hex_c("#fff5f7"))

    draw_tree(0, False)
    draw_tree(1, True)

    # Variant 2: Lush Flowering Garden Bush
    ox = 2 * W
    c.ellipse(ox + 24, 50, 14, 3, hex_c("#000000", 75))
    for cx, cy, r in [(16, 42, 8), (32, 42, 8), (24, 38, 10)]:
        c.circle(ox + cx, cy, r + 1, OL)
        c.circle(ox + cx, cy, r, hex_c("#2f855a"))
    c.circle(ox + 22, 35, 7, hex_c("#48bb78"))
    for bx, by, fc in [(17, 39, hex_c("#fef08a")), (25, 34, hex_c("#f687b3")), (31, 40, hex_c("#63b3ed"))]:
        c.circle(ox + bx, by, 2, fc)
        c.put(ox + bx, by, WHT)

    c.save("trees_sheet.png")


def build_dungeon_arch() -> None:
    # 64x64 mossy ancient rune archway
    c = Canvas(64, 64)
    c.ellipse(32, 57, 26, 5, hex_c("#000000", 100))
    # Pillars & arch
    c.rect(10, 14, 44, 44, OL)
    c.rect(11, 15, 42, 42, hex_c("#4a5568"))
    c.rect(13, 17, 38, 6, hex_c("#718096"))
    c.circle(32, 18, 18, OL)
    c.circle(32, 18, 17, hex_c("#4a5568"))
    c.circle(32, 18, 14, hex_c("#718096"))
    # Inner dark portal
    c.rect(20, 26, 24, 32, hex_c("#0f172a"))
    c.circle(32, 26, 12, hex_c("#0f172a"))
    c.ellipse(32, 40, 9, 14, hex_c("#2c7a7b"))
    c.ellipse(32, 40, 6, 10, hex_c("#4fd1c5"))
    c.ellipse(32, 40, 3, 5, hex_c("#e6fffa"))
    # Moss vines & glowing cyan carved runes
    for mx, my in [(13, 18), (15, 22), (44, 16), (48, 22), (24, 8), (38, 10)]:
        c.circle(mx, my, 3, hex_c("#2f855a"))
        c.put(mx, my - 1, hex_c("#48bb78"))
    for rx, ry in [(15, 32), (15, 42), (48, 32), (48, 42), (32, 10)]:
        c.rect(rx, ry, 2, 4, hex_c("#4fd1c5"))
        c.put(rx, ry + 1, WHT)

    c.save("dungeon_arch.png")


def build_monsters_32() -> None:
    # 32x32 per frame, 4 frames x 4 monsters = 128x128
    F = 32
    c = Canvas(F * 4, F * 4)

    for col in range(4):
        ox = col * F
        # Row 0: Emerald Slime (glossy jelly)
        oy = 0
        sq = 2 if col == 1 else (3 if col == 2 else 0)
        body = hex_c("#f6ad55") if col == 2 else (WHT if col == 3 else hex_c("#38a169"))
        mid = hex_c("#fbd38d") if col == 2 else (WHT if col == 3 else hex_c("#48bb78"))
        hi = hex_c("#fefcbf") if col == 2 else hex_c("#c6f6d5")
        c.ellipse(ox + 16, oy + 26, 10, 3, hex_c("#000000", 85))
        c.ellipse(ox + 16, oy + 17 + sq, 10, 9 - sq // 2, OL)
        c.ellipse(ox + 16, oy + 17 + sq, 9, 8 - sq // 2, body)
        c.ellipse(ox + 15, oy + 15 + sq, 7, 5, mid)
        c.circle(ox + 12, oy + 13 + sq, 2, hi)
        c.rect(ox + 11, oy + 17 + sq, 2, 3, OL)
        c.rect(ox + 19, oy + 17 + sq, 2, 3, OL)

        # Row 1: Goblin Raider (organic rounded silhouette, pointed ears, shoulder armor, dagger)
        oy = F
        c.ellipse(ox + 16, oy + 27, 8, 2, hex_c("#000000", 85))
        skin = hex_c("#fc8181") if col == 2 else (WHT if col == 3 else hex_c("#689f38"))
        skin_hi = hex_c("#feb2b2") if col == 2 else (WHT if col == 3 else hex_c("#8bc34a"))
        bob = 1 if col == 1 else 0
        # Pointed ears
        for ex, ey in [(8, 10), (23, 10), (7, 9), (24, 9)]:
            c.circle(ox + ex, oy + ey + bob, 2, OL)
            c.put(ox + ex, oy + ey + bob, skin)
        # Rounded head + brow
        c.ellipse(ox + 16, oy + 11 + bob, 7, 5, OL)
        c.ellipse(ox + 16, oy + 11 + bob, 6, 4, skin)
        c.ellipse(ox + 15, oy + 9 + bob, 4, 2, skin_hi)
        c.rect(ox + 12, oy + 11 + bob, 2, 2, hex_c("#fef08a"))
        c.rect(ox + 18, oy + 11 + bob, 2, 2, hex_c("#fef08a"))
        c.put(ox + 13, oy + 11 + bob, hex_c("#e53e3e"))
        c.put(ox + 18, oy + 11 + bob, hex_c("#e53e3e"))
        # Leather tunic + belt + boots
        c.ellipse(ox + 16, oy + 20 + bob, 7, 5, OL)
        c.ellipse(ox + 16, oy + 20 + bob, 6, 4, hex_c("#8c5832"))
        c.rect(ox + 11, oy + 20 + bob, 10, 1, hex_c("#4a2c0a"))
        c.circle(ox + 12, oy + 25, 2, hex_c("#4a2c0a"))
        c.circle(ox + 20, oy + 25, 2, hex_c("#4a2c0a"))
        # Curved dagger
        dy_off = -3 if col == 2 else 0
        c.rect(ox + 23, oy + 15 + dy_off, 2, 6, hex_c("#e2e8f0"))
        c.put(ox + 24, oy + 14 + dy_off, WHT)

        # Row 2: Ember Wisp
        oy = F * 2
        bob = -2 if col == 1 else (2 if col == 2 else 0)
        core = WHT if col == 3 else (hex_c("#fef08a") if col == 2 else hex_c("#f97316"))
        c.ellipse(ox + 16, oy + 27, 7, 2, hex_c("#000000", 75))
        c.circle(ox + 16, oy + 16 + bob, 9, OL)
        c.circle(ox + 16, oy + 16 + bob, 8, hex_c("#dc2626"))
        c.circle(ox + 16, oy + 15 + bob, 5, core)
        c.circle(ox + 16, oy + 8 + bob, 4, hex_c("#f97316"))
        c.circle(ox + 16, oy + 6 + bob, 2, hex_c("#fde047"))
        c.rect(ox + 12, oy + 15 + bob, 2, 3, OL)
        c.rect(ox + 18, oy + 15 + bob, 2, 3, OL)

        # Row 3: Gale Bat (curved bat wings & ears)
        oy = F * 3
        wy = 12 if col % 2 == 0 else 17
        bat_c = hex_c("#38bdf8") if col == 2 else (WHT if col == 3 else hex_c("#6b46c1"))
        wing_c = hex_c("#805ad5") if col != 3 else hex_c("#e2e8f0")
        c.ellipse(ox + 16, oy + 27, 7, 2, hex_c("#000000", 70))
        # Curved wings
        for wx_off in range(9):
            arch = int(math.sin(wx_off / 8.0 * math.pi) * (3 if col % 2 == 0 else -3))
            c.rect(ox + 12 - wx_off, oy + wy - arch, 2, 5 - wx_off // 3, OL)
            c.rect(ox + 12 - wx_off, oy + wy + 1 - arch, 1, 3 - wx_off // 3, wing_c)
            c.rect(ox + 19 + wx_off, oy + wy - arch, 2, 5 - wx_off // 3, OL)
            c.rect(ox + 19 + wx_off, oy + wy + 1 - arch, 1, 3 - wx_off // 3, wing_c)
        # Bat ears & body
        c.rect(ox + 12, oy + 9, 2, 4, OL)
        c.rect(ox + 18, oy + 9, 2, 4, OL)
        c.circle(ox + 16, oy + 16, 6, OL)
        c.circle(ox + 16, oy + 16, 5, bat_c)
        c.put(ox + 14, oy + 15, hex_c("#fde047"))
        c.put(ox + 18, oy + 15, hex_c("#fde047"))

    c.save("monsters.png")


def main() -> None:
    build_organic_tileset()
    build_farmhouse_ext()
    build_shop_stall()
    build_trees_sheet()
    build_dungeon_arch()
    build_monsters_32()
    print("Generated living world tileset, buildings, trees, and 32x32 monsters!")


if __name__ == "__main__":
    main()
