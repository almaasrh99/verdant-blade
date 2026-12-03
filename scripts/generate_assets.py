"""Generate crisp 16-bit style pixel-art PNG spritesheets for Project Verdant Blade."""
from __future__ import annotations

import math
import os
import struct
import zlib
from typing import Dict, List, Tuple

Color = Tuple[int, int, int, int]
OUT_DIR = os.path.join("public", "assets", "sprites")


def write_png(path: str, width: int, height: int, pixels: bytearray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(pixels[start : start + stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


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

    def stamp(self, ox: int, oy: int, rows: List[str], pal: Dict[str, Color]) -> None:
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in pal:
                    self.put(ox + dx, oy + dy, pal[ch])

    def save(self, filename: str) -> None:
        write_png(os.path.join(OUT_DIR, filename), self.w, self.h, self.buf)


def hex_c(h: str, a: int = 255) -> Color:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


OL = hex_c("#1a1626")
WHT = hex_c("#f7f4e8")


def build_tileset() -> None:
    # 16x16 tiles, 16 columns x 4 rows = 256x64
    c = Canvas(256, 64)
    T = 16

    def tile(col: int, row: int, base: Color) -> Tuple[int, int]:
        ox, oy = col * T, row * T
        c.rect(ox, oy, T, T, base)
        return ox, oy

    # 0: Grass A
    ox, oy = tile(0, 0, hex_c("#4c8c4a"))
    for px, py in [(2, 3), (3, 2), (10, 5), (11, 4), (6, 12), (7, 11), (13, 13)]:
        c.put(ox + px, oy + py, hex_c("#63ab57"))
    for px, py in [(5, 7), (14, 2), (1, 13)]:
        c.put(ox + px, oy + py, hex_c("#3a703c"))

    # 1: Grass B (clover/blades)
    ox, oy = tile(1, 0, hex_c("#4c8c4a"))
    for px, py in [(3, 5), (4, 4), (4, 6), (11, 10), (12, 9), (9, 3)]:
        c.put(ox + px, oy + py, hex_c("#74bd62"))
    c.put(ox + 7, oy + 8, hex_c("#386a3a"))

    # 2: Grass Flowers
    ox, oy = tile(2, 0, hex_c("#4c8c4a"))
    for px, py in [(4, 4), (11, 11)]:
        c.put(ox + px, oy + py, hex_c("#f4d35e"))
        c.put(ox + px - 1, oy + py, hex_c("#fff4d2"))
        c.put(ox + px + 1, oy + py, hex_c("#fff4d2"))
        c.put(ox + px, oy + py + 1, hex_c("#63ab57"))
    c.put(ox + 12, oy + 3, hex_c("#e97d9d"))

    # 3: Dirt Path
    ox, oy = tile(3, 0, hex_c("#b58856"))
    for px, py in [(2, 2), (7, 5), (13, 4), (4, 11), (11, 13)]:
        c.put(ox + px, oy + py, hex_c("#cca16d"))
    for px, py in [(5, 8), (12, 9), (1, 14)]:
        c.put(ox + px, oy + py, hex_c("#8c6239"))

    # 4: Untilled Farm Soil
    ox, oy = tile(4, 0, hex_c("#9a6c43"))
    c.rect(ox, oy, T, 1, hex_c("#7c5331"))
    c.rect(ox, oy, 1, T, hex_c("#7c5331"))
    for px, py in [(4, 5), (10, 4), (7, 11), (12, 12)]:
        c.put(ox + px, oy + py, hex_c("#b07f53"))

    # 5: Tilled Soil (dry furrows)
    ox, oy = tile(5, 0, hex_c("#7a4f2c"))
    for y in [2, 6, 10, 14]:
        c.rect(ox + 1, oy + y, 14, 2, hex_c("#5c381e"))
        c.rect(ox + 1, oy + y - 1, 14, 1, hex_c("#96643c"))

    # 6: Watered Soil (damp dark furrows)
    ox, oy = tile(6, 0, hex_c("#472a18"))
    for y in [2, 6, 10, 14]:
        c.rect(ox + 1, oy + y, 14, 2, hex_c("#2d190d"))
        c.rect(ox + 1, oy + y - 1, 14, 1, hex_c("#5b3b28"))
    c.put(ox + 4, oy + 4, hex_c("#7196b8"))
    c.put(ox + 11, oy + 12, hex_c("#7196b8"))

    # 7: Water Tile
    ox, oy = tile(7, 0, hex_c("#2b6cb0"))
    c.rect(ox + 2, oy + 4, 5, 1, hex_c("#63b3ed"))
    c.rect(ox + 8, oy + 11, 6, 1, hex_c("#63b3ed"))
    c.rect(ox + 4, oy + 9, 4, 1, hex_c("#1e4e8c"))

    # 8: Wood Floor (House)
    ox, oy = tile(8, 0, hex_c("#8c5a32"))
    for y in [0, 4, 8, 12]:
        c.rect(ox, oy + y, 16, 1, hex_c("#613b1e"))
    c.put(ox + 6, oy + 2, hex_c("#a87043"))
    c.put(ox + 13, oy + 6, hex_c("#a87043"))
    c.put(ox + 3, oy + 10, hex_c("#a87043"))

    # 9: Stone Wall (Border/House/Ruins)
    ox, oy = tile(9, 0, hex_c("#4a4e5e"))
    c.rect(ox, oy, 16, 4, hex_c("#6d748c"))
    c.rect(ox, oy + 4, 16, 1, hex_c("#2e313d"))
    c.rect(ox, oy + 10, 16, 1, hex_c("#2e313d"))
    c.rect(ox + 7, oy + 5, 1, 5, hex_c("#2e313d"))
    c.rect(ox + 12, oy + 11, 1, 5, hex_c("#2e313d"))
    c.rect(ox + 2, oy + 1, 3, 2, hex_c("#8a93ad"))

    # 10: Dungeon Stone Floor A
    ox, oy = tile(10, 0, hex_c("#353947"))
    c.rect(ox, oy, 16, 1, hex_c("#272a36"))
    c.rect(ox, oy, 1, 16, hex_c("#272a36"))
    c.rect(ox + 8, oy + 8, 1, 8, hex_c("#272a36"))
    c.rect(ox + 1, oy + 8, 15, 1, hex_c("#272a36"))
    c.put(ox + 3, oy + 3, hex_c("#4b5063"))
    c.put(ox + 12, oy + 12, hex_c("#4b5063"))

    # 11: Dungeon Mossy Floor B
    ox, oy = tile(11, 0, hex_c("#353947"))
    c.rect(ox, oy, 16, 1, hex_c("#272a36"))
    c.rect(ox + 1, oy + 8, 15, 1, hex_c("#272a36"))
    for px, py in [(2, 2), (3, 2), (2, 3), (11, 12), (12, 12), (12, 13)]:
        c.put(ox + px, oy + py, hex_c("#3f7856"))
    c.put(ox + 3, oy + 3, hex_c("#589c6e"))

    # 12: Dungeon Wall Dark
    ox, oy = tile(12, 0, hex_c("#232533"))
    c.rect(ox, oy, 16, 5, hex_c("#3f4459"))
    c.rect(ox + 1, oy + 1, 14, 2, hex_c("#535a75"))
    c.rect(ox, oy + 5, 16, 1, hex_c("#151621"))
    c.rect(ox + 4, oy + 8, 8, 4, hex_c("#2e3242"))

    # 13: Boss Arena Floor (Rune Slate)
    ox, oy = tile(13, 0, hex_c("#2c2538"))
    c.rect(ox + 1, oy + 1, 14, 14, hex_c("#362d45"))
    c.put(ox + 7, oy + 7, hex_c("#634c85"))
    c.put(ox + 8, oy + 8, hex_c("#634c85"))
    c.put(ox + 8, oy + 7, hex_c("#8d6cb8"))
    c.put(ox + 7, oy + 8, hex_c("#8d6cb8"))

    # 14: Wooden Fence / Hedge
    ox, oy = tile(14, 0, hex_c("#4c8c4a"))
    c.rect(ox + 2, oy + 2, 3, 12, hex_c("#7a4e2b"))
    c.rect(ox + 11, oy + 2, 3, 12, hex_c("#7a4e2b"))
    c.rect(ox, oy + 5, 16, 2, hex_c("#9c673b"))
    c.rect(ox, oy + 10, 16, 2, hex_c("#9c673b"))

    # 15: Portal / Warp Pad
    ox, oy = tile(15, 0, hex_c("#353947"))
    c.circle(ox + 8, oy + 8, 6, hex_c("#2c5e63"))
    c.circle(ox + 8, oy + 8, 4, hex_c("#4fd1c5"))
    c.circle(ox + 8, oy + 8, 2, hex_c("#b2f5ea"))

    # Row 1: Carpet & Village plaza accents
    ox, oy = tile(0, 1, hex_c("#8c2f39"))
    c.rect(ox + 1, oy + 1, 14, 14, hex_c("#b23a48"))
    c.rect(ox + 3, oy + 3, 10, 10, hex_c("#d4a373"))

    ox, oy = tile(1, 1, hex_c("#a39b8b"))
    for y in range(0, 16, 4):
        for x in range(0, 16, 4):
            c.rect(ox + x, oy + y, 3, 3, hex_c("#bcb4a4"))

    # 2,1: Cliff Hedge
    ox, oy = tile(2, 1, hex_c("#2d5a34"))
    c.circle(ox + 8, oy + 7, 7, hex_c("#38703f"))
    c.circle(ox + 7, oy + 5, 5, hex_c("#4d9152"))

    # 3,1: Locked Energy Barrier (Dungeon Door)
    ox, oy = tile(3, 1, hex_c("#353947"))
    c.rect(ox + 1, oy + 2, 14, 12, hex_c("#4a2545"))
    c.rect(ox + 3, oy + 4, 10, 8, hex_c("#b83280"))
    c.rect(ox + 6, oy + 6, 4, 4, hex_c("#fbb6ce"))

    c.save("tileset.png")


def build_player() -> None:
    # 24x24 frame, 4 cols (idle0, walk1, walk2, attack) x 4 rows (down, up, left, right) = 96x96
    F = 24
    c = Canvas(F * 4, F * 4)
    p = {
        ".": OL,
        "H": hex_c("#266073"),  # Teal-blue hair matching avatar_player
        "h": hex_c("#4095ad"),
        "B": hex_c("#2c7a4b"),  # Forest green bandana
        "S": hex_c("#f4c9a6"),  # Skin
        "s": hex_c("#d49e7a"),
        "E": hex_c("#1a1626"),  # Eye
        "T": hex_c("#2f855a"),  # Emerald tunic
        "t": hex_c("#48bb78"),
        "d": hex_c("#22543d"),
        "C": hex_c("#8c5832"),  # Leather strap & boots
        "G": hex_c("#f6e05e"),  # Gold buckle
        "W": hex_c("#4fd1c5"),  # Cyan rune blade highlight
    }

    down_base = [
        "........",
        ".hHHHHh.",
        ".HHHHHH.",
        ".HSSSSSH",
        ".HSEESH.",
        "..SSSS..",
        ".dTTTTd.",
        ".tTTTTt.",
        ".tTCCGt.",
        "..TTTT..",
        "..C..C..",
        "..C..C..",
    ]

    def draw_char(col: int, row: int, facing: str, pose: int) -> None:
        ox = col * F + 4
        oy = row * F + 3
        bob = 1 if pose in (1, 2) else 0
        # Shadow
        c.rect(ox + 3, oy + 16, 10, 2, hex_c("#000000", 85))
        # Head (12x10 roughly at x+2, y+1)
        hy = oy + 1 + bob
        c.rect(ox + 3, hy, 10, 9, p["H"])
        c.rect(ox + 4, hy + 1, 8, 2, p["h"])
        if facing == "down":
            c.rect(ox + 3, hy + 3, 10, 2, p["B"])
            c.rect(ox + 4, hy + 5, 8, 4, p["S"])
            c.put(ox + 5, hy + 6, p["E"])
            c.put(ox + 10, hy + 6, p["E"])
        elif facing == "up":
            c.rect(ox + 3, hy + 2, 10, 7, p["H"])
            c.rect(ox + 3, hy + 3, 10, 2, p["B"])
            c.rect(ox + 5, hy + 7, 6, 2, p["s"])
        elif facing == "left":
            c.rect(ox + 3, hy + 3, 10, 2, p["B"])
            c.rect(ox + 3, hy + 5, 6, 4, p["S"])
            c.put(ox + 5, hy + 6, p["E"])
        elif facing == "right":
            c.rect(ox + 3, hy + 3, 10, 2, p["B"])
            c.rect(ox + 7, hy + 5, 6, 4, p["S"])
            c.put(ox + 10, hy + 6, p["E"])
        # Outline around head top/sides
        c.rect(ox + 3, hy - 1, 10, 1, OL)
        c.rect(ox + 2, hy, 1, 9, OL)
        c.rect(ox + 13, hy, 1, 9, OL)

        # Torso
        ty = hy + 9
        c.rect(ox + 3, ty, 10, 5, p["T"])
        c.rect(ox + 4, ty, 8, 2, p["t"])
        c.rect(ox + 3, ty + 3, 10, 1, p["C"])
        c.rect(ox + 7, ty + 3, 2, 1, p["G"])
        c.rect(ox + 2, ty, 1, 5, OL)
        c.rect(ox + 13, ty, 1, 5, OL)

        # Arms
        arm_off = 1 if pose == 1 else (-1 if pose == 2 else 0)
        if pose == 3:
            # Action thrust/slash pose
            if facing == "down":
                c.rect(ox + 12, ty + 1, 3, 4, p["S"])
                c.rect(ox + 12, ty + 4, 2, 5, p["W"])
            elif facing == "up":
                c.rect(ox + 12, ty - 4, 3, 4, p["S"])
                c.rect(ox + 13, ty - 9, 2, 6, p["W"])
            elif facing == "left":
                c.rect(ox - 2, ty + 1, 5, 2, p["S"])
                c.rect(ox - 6, ty + 1, 5, 2, p["W"])
            else:
                c.rect(ox + 13, ty + 1, 5, 2, p["S"])
                c.rect(ox + 17, ty + 1, 5, 2, p["W"])
        else:
            c.rect(ox + 1, ty + 1 + arm_off, 2, 3, p["S"])
            c.rect(ox + 13, ty + 1 - arm_off, 2, 3, p["S"])

        # Legs
        ly = ty + 5
        l_off = 1 if pose == 1 else 0
        r_off = 1 if pose == 2 else 0
        c.rect(ox + 4, ly, 3, 3 + l_off, p["C"])
        c.rect(ox + 9, ly, 3, 3 + r_off, p["C"])

    for r_idx, facing in enumerate(["down", "up", "left", "right"]):
        for col_idx in range(4):
            draw_char(col_idx, r_idx, facing, col_idx)

    c.save("player.png")


def build_crops() -> None:
    # 16x24 per frame, 4 growth stages x 5 crops = 64x120
    W, H = 16, 24
    c = Canvas(W * 4, H * 5)

    def seeds(ox: int, oy: int) -> None:
        for px, py in [(4, 17), (8, 19), (11, 16), (6, 15)]:
            c.rect(ox + px, oy + py, 2, 2, hex_c("#d4b483"))
            c.put(ox + px, oy + py, hex_c("#f2dfb6"))

    def sprout(ox: int, oy: int) -> None:
        c.rect(ox + 7, oy + 14, 2, 5, hex_c("#489c4f"))
        c.rect(ox + 4, oy + 13, 3, 2, hex_c("#74cf6b"))
        c.rect(ox + 9, oy + 12, 3, 2, hex_c("#74cf6b"))

    def mid_bush(ox: int, oy: int, leaf_hi: Color, leaf_lo: Color) -> None:
        c.circle(ox + 8, oy + 14, 5, leaf_lo)
        c.circle(ox + 7, oy + 12, 4, leaf_hi)
        c.rect(ox + 7, oy + 17, 2, 3, hex_c("#3b733e"))

    crops_cfg = [
        # Turnip
        (hex_c("#63b85d"), hex_c("#387d43"), hex_c("#f5f3f7"), hex_c("#b589d6")),
        # Strawberry
        (hex_c("#52a856"), hex_c("#2d6e3a"), hex_c("#e53e3e"), hex_c("#feb2b2")),
        # Moonblossom
        (hex_c("#4fd1c5"), hex_c("#2c7a7b"), hex_c("#e6fffa"), hex_c("#81e6d9")),
        # Pumpkin
        (hex_c("#5da844"), hex_c("#3b6e28"), hex_c("#ed8936"), hex_c("#fbd38d")),
        # Fire Pepper
        (hex_c("#71a832"), hex_c("#487320"), hex_c("#f56565"), hex_c("#f6e05e")),
    ]

    for row, (lhi, llo, main_c, acc_c) in enumerate(crops_cfg):
        oy = row * H
        seeds(0 * W, oy)
        sprout(1 * W, oy)
        mid_bush(2 * W, oy, lhi, llo)
        ox = 3 * W
        mid_bush(ox, oy, lhi, llo)
        if row == 0:  # Turnip bulb peeking out
            c.circle(ox + 8, oy + 17, 4, main_c)
            c.rect(ox + 5, oy + 14, 6, 2, acc_c)
            c.rect(ox + 5, oy + 9, 6, 4, lhi)
        elif row == 1:  # Strawberry berries
            for bx, by in [(4, 15), (10, 14), (7, 17)]:
                c.circle(ox + bx, oy + by, 2, main_c)
                c.put(ox + bx, oy + by, acc_c)
        elif row == 2:  # Moonblossom glowing flower
            c.circle(ox + 8, oy + 9, 4, acc_c)
            c.circle(ox + 8, oy + 9, 2, main_c)
            c.put(ox + 8, oy + 9, hex_c("#ffffff"))
        elif row == 3:  # Pumpkin
            c.circle(ox + 8, oy + 16, 5, main_c)
            c.rect(ox + 7, oy + 12, 2, 8, acc_c)
            c.rect(ox + 7, oy + 9, 2, 3, hex_c("#487320"))
        elif row == 4:  # Fire Pepper
            for bx, by in [(5, 14), (10, 15), (7, 17)]:
                c.rect(ox + bx, oy + by, 2, 4, main_c)
                c.put(ox + bx, oy + by, acc_c)

    c.save("crops.png")


def build_monsters() -> None:
    # 24x24 per frame, 4 frames (idle, move, telegraph, hurt) x 4 monsters = 96x96
    F = 24
    c = Canvas(F * 4, F * 4)

    for col in range(4):
        ox = col * F
        # Row 0: Emerald Slime
        oy = 0
        squish = 2 if col == 1 else (3 if col == 2 else 0)
        body = hex_c("#f6ad55") if col == 2 else (WHT if col == 3 else hex_c("#48bb78"))
        hi = hex_c("#fefcbf") if col == 2 else hex_c("#9ae6b4")
        c.rect(ox + 5, oy + 19, 14, 2, hex_c("#000000", 80))
        c.circle(ox + 12, oy + 13 + squish, 7, OL)
        c.circle(ox + 12, oy + 13 + squish, 6, body)
        c.circle(ox + 10, oy + 10 + squish, 2, hi)
        c.rect(ox + 8, oy + 13 + squish, 2, 2, OL)
        c.rect(ox + 14, oy + 13 + squish, 2, 2, OL)

        # Row 1: Goblin Raider
        oy = F
        c.rect(ox + 6, oy + 20, 12, 2, hex_c("#000000", 80))
        skin = hex_c("#fc8181") if col == 2 else (WHT if col == 3 else hex_c("#689f38"))
        c.rect(ox + 7, oy + 5, 10, 7, skin)
        c.rect(ox + 4, oy + 7, 3, 2, skin)
        c.rect(ox + 17, oy + 7, 3, 2, skin)
        c.put(ox + 9, oy + 8, hex_c("#f56565"))
        c.put(ox + 14, oy + 8, hex_c("#f56565"))
        c.rect(ox + 7, oy + 12, 10, 7, hex_c("#744210"))
        c.rect(ox + 8, oy + 19, 3, 2, hex_c("#4a2c0a"))
        c.rect(ox + 13, oy + 19, 3, 2, hex_c("#4a2c0a"))
        # Dagger
        dx = ox + (18 if col != 2 else 19)
        c.rect(dx, oy + 12 - (2 if col == 2 else 0), 2, 5, hex_c("#cbd5e1"))

        # Row 2: Ember Wisp (Fire)
        oy = F * 2
        bob = -2 if col == 1 else (2 if col == 2 else 0)
        core = hex_c("#ffffff") if col == 3 else (hex_c("#fef08a") if col == 2 else hex_c("#f97316"))
        c.circle(ox + 12, oy + 12 + bob, 6, hex_c("#dc2626"))
        c.circle(ox + 12, oy + 11 + bob, 4, core)
        c.rect(ox + 10, oy + 5 + bob, 4, 3, hex_c("#fde047"))
        c.put(ox + 10, oy + 11 + bob, OL)
        c.put(ox + 14, oy + 11 + bob, OL)

        # Row 3: Gale Bat (Wind)
        oy = F * 3
        wing_y = 8 if col % 2 == 0 else 12
        bat_c = hex_c("#38bdf8") if col == 2 else (WHT if col == 3 else hex_c("#6b46c1"))
        c.circle(ox + 12, oy + 12, 4, bat_c)
        c.rect(ox + 3, oy + wing_y, 6, 4, hex_c("#805ad5"))
        c.rect(ox + 15, oy + wing_y, 6, 4, hex_c("#805ad5"))
        c.put(ox + 10, oy + 11, hex_c("#fde047"))
        c.put(ox + 14, oy + 11, hex_c("#fde047"))

    c.save("monsters.png")


def build_boss() -> None:
    # 48x48 per frame, 4 cols (phase1 idle, phase1 slam, phase2 rage, hurt) = 192x48
    F = 48
    c = Canvas(F * 4, F)
    for col in range(4):
        ox = col * F
        is_p2 = col == 2
        is_hurt = col == 3
        stone = WHT if is_hurt else (hex_c("#4a3b5c") if is_p2 else hex_c("#4a5568"))
        hi = hex_c("#9f7aea") if is_p2 else hex_c("#718096")
        moss = hex_c("#c53030") if is_p2 else hex_c("#38a169")
        core = hex_c("#f56565") if is_p2 else hex_c("#4fd1c5")

        c.rect(ox + 8, 42, 32, 4, hex_c("#000000", 100))
        # Massive body
        c.rect(ox + 11, 10, 26, 28, OL)
        c.rect(ox + 12, 11, 24, 26, stone)
        c.rect(ox + 14, 12, 20, 6, hi)
        # Crown / moss horns
        c.rect(ox + 10, 6, 6, 7, moss)
        c.rect(ox + 32, 6, 6, 7, moss)
        c.rect(ox + 16, 8, 16, 4, moss)
        # Glowing core + eyes
        c.circle(ox + 24, 24, 5, core)
        c.circle(ox + 24, 24, 2, WHT)
        c.rect(ox + 16, 15, 4, 3, core)
        c.rect(ox + 28, 15, 4, 3, core)
        # Arms (raised on slam col==1 or rage col==2)
        arm_y = 12 if col in (1, 2) else 20
        c.rect(ox + 3, arm_y, 8, 16, OL)
        c.rect(ox + 4, arm_y + 1, 6, 14, stone)
        c.rect(ox + 37, arm_y, 8, 16, OL)
        c.rect(ox + 38, arm_y + 1, 6, 14, stone)
        # Legs
        c.rect(ox + 13, 37, 8, 6, stone)
        c.rect(ox + 27, 37, 8, 6, stone)

    c.save("boss.png")


def build_objects() -> None:
    # 32x32 per object, 8 cols x 2 rows = 256x64
    S = 32
    c = Canvas(S * 8, S * 2)

    # (0,0) Tree
    ox, oy = 0, 0
    c.rect(ox + 13, oy + 20, 6, 10, hex_c("#6b4423"))
    c.circle(ox + 16, oy + 12, 11, hex_c("#22543d"))
    c.circle(ox + 15, oy + 10, 9, hex_c("#2f855a"))
    c.circle(ox + 13, oy + 8, 5, hex_c("#48bb78"))

    # (1,0) Iron Ore Rock
    ox, oy = S, 0
    c.circle(ox + 16, oy + 19, 10, OL)
    c.circle(ox + 16, oy + 19, 9, hex_c("#718096"))
    c.circle(ox + 14, oy + 16, 6, hex_c("#a0aec0"))
    c.rect(ox + 11, oy + 16, 4, 3, hex_c("#cbd5e1"))
    c.rect(ox + 18, oy + 19, 4, 3, hex_c("#e2e8f0"))

    # (2,0) Fire Crystal Node
    ox, oy = S * 2, 0
    c.circle(ox + 16, oy + 20, 9, hex_c("#4a5568"))
    c.rect(ox + 13, oy + 9, 6, 13, hex_c("#e53e3e"))
    c.rect(ox + 15, oy + 7, 3, 12, hex_c("#feb2b2"))
    c.rect(ox + 9, oy + 14, 4, 8, hex_c("#f56565"))

    # (3,0) Monster Gate (Active)
    ox, oy = S * 3, 0
    c.circle(ox + 16, oy + 16, 13, hex_c("#44337a"))
    c.circle(ox + 16, oy + 16, 10, hex_c("#805ad5"))
    c.circle(ox + 16, oy + 16, 6, hex_c("#d6bcfa"))
    c.circle(ox + 16, oy + 16, 3, WHT)

    # (4,0) Treasure Chest (Closed)
    ox, oy = S * 4, 0
    c.rect(ox + 6, oy + 11, 20, 14, OL)
    c.rect(ox + 7, oy + 12, 18, 12, hex_c("#975a16"))
    c.rect(ox + 7, oy + 12, 18, 5, hex_c("#b7791f"))
    c.rect(ox + 7, oy + 17, 18, 2, hex_c("#ecc94b"))
    c.rect(ox + 14, oy + 16, 4, 4, hex_c("#f6e05e"))

    # (5,0) Treasure Chest (Open)
    ox, oy = S * 5, 0
    c.rect(ox + 6, oy + 14, 20, 11, OL)
    c.rect(ox + 7, oy + 15, 18, 9, hex_c("#744210"))
    c.rect(ox + 7, oy + 8, 18, 6, hex_c("#b7791f"))
    c.rect(ox + 11, oy + 14, 10, 3, hex_c("#4fd1c5"))

    # (6,0) Shipping Bin
    ox, oy = S * 6, 0
    c.rect(ox + 5, oy + 10, 22, 16, OL)
    c.rect(ox + 6, oy + 11, 20, 14, hex_c("#8c5832"))
    c.rect(ox + 6, oy + 11, 20, 4, hex_c("#b7791f"))
    c.circle(ox + 16, oy + 19, 3, hex_c("#f6e05e"))

    # (7,0) Forge Anvil & Furnace
    ox, oy = S * 7, 0
    c.rect(ox + 5, oy + 6, 22, 20, hex_c("#4a5568"))
    c.rect(ox + 10, oy + 13, 12, 10, hex_c("#dd6b20"))
    c.rect(ox + 12, oy + 16, 8, 7, hex_c("#f6e05e"))
    c.rect(ox + 9, oy + 22, 14, 5, hex_c("#2d3748"))

    # Row 1:
    # (0,1) Cooking Kitchen
    ox, oy = 0, S
    c.rect(ox + 4, oy + 10, 24, 16, hex_c("#d4a373"))
    c.rect(ox + 6, oy + 12, 9, 8, hex_c("#4a5568"))
    c.circle(ox + 10, oy + 15, 3, hex_c("#cbd5e1"))
    c.rect(ox + 18, oy + 13, 8, 6, hex_c("#e53e3e"))

    # (1,1) Bed + Diary (Save/Sleep)
    ox, oy = S, S
    c.rect(ox + 6, oy + 6, 20, 22, OL)
    c.rect(ox + 7, oy + 7, 18, 6, hex_c("#744210"))
    c.rect(ox + 8, oy + 13, 16, 5, hex_c("#f7fafc"))
    c.rect(ox + 8, oy + 18, 16, 9, hex_c("#3182ce"))

    # (2,1) NPC Shopkeeper Mira with pink stall awning
    ox, oy = S * 2, S
    c.rect(ox + 4, oy + 4, 24, 6, hex_c("#ed64a6"))
    c.rect(ox + 4, oy + 9, 24, 2, hex_c("#b83280"))
    c.circle(ox + 16, oy + 14, 5, hex_c("#d69e2e"))
    c.rect(ox + 12, oy + 13, 8, 6, hex_c("#fbd38d"))
    c.put(ox + 14, oy + 15, OL)
    c.put(ox + 18, oy + 15, OL)
    c.rect(ox + 11, oy + 19, 10, 9, hex_c("#d53f8c"))
    c.rect(ox + 13, oy + 20, 6, 8, hex_c("#fff5f7"))

    # (3,1) Farmhouse Exterior (chimney, timber trim, glowing windows)
    ox, oy = S * 3, S
    c.rect(ox + 21, oy + 1, 4, 7, hex_c("#718096"))
    c.rect(ox + 2, oy + 12, 28, 18, hex_c("#ebd9b7"))
    c.rect(ox + 2, oy + 12, 2, 18, hex_c("#744210"))
    c.rect(ox + 28, oy + 12, 2, 18, hex_c("#744210"))
    c.rect(ox + 1, oy + 4, 30, 10, hex_c("#c53030"))
    c.rect(ox + 2, oy + 5, 28, 3, hex_c("#e53e3e"))
    c.rect(ox + 13, oy + 20, 6, 10, hex_c("#744210"))
    c.rect(ox + 5, oy + 16, 5, 5, hex_c("#fef08a"))
    c.rect(ox + 22, oy + 16, 5, 5, hex_c("#fef08a"))

    # (4,1) Dungeon Archway (mossy rune carvings + glowing cyan portal)
    ox, oy = S * 4, S
    c.rect(ox + 4, oy + 4, 24, 24, hex_c("#4a5568"))
    c.rect(ox + 6, oy + 6, 4, 4, hex_c("#38a169"))
    c.rect(ox + 22, oy + 6, 4, 4, hex_c("#38a169"))
    c.rect(ox + 9, oy + 10, 14, 18, hex_c("#1a202c"))
    c.circle(ox + 16, oy + 17, 5, hex_c("#38b2ac"))
    c.circle(ox + 16, oy + 17, 3, hex_c("#81e6d9"))
    c.put(ox + 6, oy + 14, hex_c("#4fd1c5"))
    c.put(ox + 25, oy + 14, hex_c("#4fd1c5"))

    # (5,1) Pickup Pouch / Drop Sparkle
    ox, oy = S * 5, S
    c.circle(ox + 16, oy + 18, 6, OL)
    c.circle(ox + 16, oy + 18, 5, hex_c("#ecc94b"))
    c.rect(ox + 14, oy + 11, 4, 3, hex_c("#b7791f"))

    c.save("objects.png")


def build_icons() -> None:
    # 16x16 icons, 12 cols x 3 rows = 192x48
    I = 16
    c = Canvas(I * 12, I * 3)

    def box(col: int, row: int) -> Tuple[int, int]:
        return col * I, row * I

    # Row 0: Weapons & Tools
    # 0: Short Sword
    ox, oy = box(0, 0)
    for k in range(8):
        c.rect(ox + 4 + k, oy + 11 - k, 2, 2, hex_c("#cbd5e1"))
    c.rect(ox + 3, oy + 10, 4, 2, hex_c("#d69e2e"))
    c.rect(ox + 2, oy + 12, 2, 2, hex_c("#744210"))

    # 1: Long Sword
    ox, oy = box(1, 0)
    for k in range(11):
        c.rect(ox + 3 + k, oy + 12 - k, 2, 2, hex_c("#90cdf4"))
    c.rect(ox + 2, oy + 11, 4, 2, hex_c("#ecc94b"))

    # 2: Spear
    ox, oy = box(2, 0)
    for k in range(11):
        c.put(ox + 2 + k, oy + 13 - k, hex_c("#975a16"))
    c.rect(ox + 11, oy + 2, 3, 3, hex_c("#e2e8f0"))

    # 3: Dual Blades
    ox, oy = box(3, 0)
    for k in range(7):
        c.put(ox + 2 + k, oy + 12 - k, hex_c("#e2e8f0"))
        c.put(ox + 6 + k, oy + 13 - k, hex_c("#a0aec0"))

    # 4: Staff / Rod
    ox, oy = box(4, 0)
    for k in range(10):
        c.rect(ox + 3 + k, oy + 13 - k, 2, 1, hex_c("#805ad5"))
    c.circle(ox + 12, oy + 4, 3, hex_c("#4fd1c5"))

    # 5: Shield
    ox, oy = box(5, 0)
    c.rect(ox + 4, oy + 3, 8, 9, hex_c("#718096"))
    c.rect(ox + 5, oy + 4, 6, 7, hex_c("#3182ce"))
    c.rect(ox + 7, oy + 5, 2, 5, hex_c("#ecc94b"))

    # 6: Hoe
    ox, oy = box(6, 0)
    for k in range(10):
        c.put(ox + 3 + k, oy + 13 - k, hex_c("#975a16"))
    c.rect(ox + 9, oy + 2, 5, 3, hex_c("#a0aec0"))

    # 7: Watering Can
    ox, oy = box(7, 0)
    c.rect(ox + 5, oy + 6, 7, 7, hex_c("#4299e1"))
    c.rect(ox + 3, oy + 5, 3, 2, hex_c("#63b3ed"))
    c.rect(ox + 11, oy + 5, 3, 4, hex_c("#2b6cb0"))

    # 8: Fertilizer
    ox, oy = box(8, 0)
    c.rect(ox + 4, oy + 4, 8, 9, hex_c("#68d391"))
    c.rect(ox + 6, oy + 6, 4, 4, hex_c("#ecc94b"))

    # 9: Seed Packet
    ox, oy = box(9, 0)
    c.rect(ox + 4, oy + 3, 8, 10, hex_c("#ed8936"))
    c.circle(ox + 8, oy + 8, 2, hex_c("#fefcbf"))

    # 10: Turnip
    ox, oy = box(10, 0)
    c.circle(ox + 8, oy + 10, 4, hex_c("#f7fafc"))
    c.rect(ox + 6, oy + 4, 4, 3, hex_c("#48bb78"))

    # 11: Strawberry
    ox, oy = box(11, 0)
    c.circle(ox + 8, oy + 9, 4, hex_c("#e53e3e"))
    c.rect(ox + 6, oy + 4, 4, 2, hex_c("#48bb78"))

    # Row 1: More Crops & Materials
    # 0: Moonblossom
    ox, oy = box(0, 1)
    c.circle(ox + 8, oy + 7, 4, hex_c("#4fd1c5"))
    c.circle(ox + 8, oy + 7, 2, hex_c("#ffffff"))
    c.rect(ox + 7, oy + 11, 2, 3, hex_c("#38a169"))

    # 1: Pumpkin
    ox, oy = box(1, 1)
    c.circle(ox + 8, oy + 9, 5, hex_c("#dd6b20"))
    c.rect(ox + 7, oy + 3, 2, 3, hex_c("#38a169"))

    # 2: Fire Pepper
    ox, oy = box(2, 1)
    c.rect(ox + 6, oy + 5, 4, 8, hex_c("#e53e3e"))
    c.rect(ox + 7, oy + 3, 2, 2, hex_c("#48bb78"))

    # 3: Iron Ore
    ox, oy = box(3, 1)
    c.circle(ox + 8, oy + 9, 5, hex_c("#718096"))
    c.rect(ox + 6, oy + 6, 3, 3, hex_c("#e2e8f0"))

    # 4: Fire Crystal
    ox, oy = box(4, 1)
    c.rect(ox + 6, oy + 3, 4, 10, hex_c("#e53e3e"))
    c.rect(ox + 7, oy + 4, 2, 7, hex_c("#feb2b2"))

    # 5: Poison Powder
    ox, oy = box(5, 1)
    c.circle(ox + 8, oy + 9, 4, hex_c("#805ad5"))
    c.rect(ox + 6, oy + 4, 4, 2, hex_c("#d6bcfa"))

    # 6: Wind Feather
    ox, oy = box(6, 1)
    for k in range(8):
        c.rect(ox + 4 + k, oy + 11 - k, 2, 2, hex_c("#63b3ed"))

    # 7: Water Dew / Slime Jelly
    ox, oy = box(7, 1)
    c.circle(ox + 8, oy + 9, 4, hex_c("#4299e1"))
    c.put(ox + 6, oy + 7, WHT)

    # 8: Monster Fang
    ox, oy = box(8, 1)
    c.rect(ox + 6, oy + 4, 4, 8, hex_c("#edf2f7"))
    c.rect(ox + 7, oy + 11, 2, 2, hex_c("#cbd5e1"))

    # 9: Wood / Stone
    ox, oy = box(9, 1)
    c.rect(ox + 4, oy + 5, 8, 6, hex_c("#975a16"))
    c.rect(ox + 5, oy + 6, 6, 4, hex_c("#b7791f"))

    # 10: Boss Core
    ox, oy = box(10, 1)
    c.circle(ox + 8, oy + 8, 5, hex_c("#d53f8c"))
    c.circle(ox + 8, oy + 8, 2, hex_c("#fefcbf"))

    # 11: Scrap Metal / Failed Dish
    ox, oy = box(11, 1)
    c.circle(ox + 8, oy + 8, 4, hex_c("#4a5568"))
    c.rect(ox + 5, oy + 9, 6, 2, hex_c("#2d3748"))

    # Row 2: Food & Skill Icons
    # 0: Turnip Soup / Food
    ox, oy = box(0, 2)
    c.rect(ox + 3, oy + 8, 10, 5, hex_c("#ecc94b"))
    c.rect(ox + 4, oy + 6, 8, 3, hex_c("#fefcbf"))

    # 1: Berry Tart
    ox, oy = box(1, 2)
    c.circle(ox + 8, oy + 9, 5, hex_c("#d69e2e"))
    c.circle(ox + 8, oy + 9, 3, hex_c("#e53e3e"))

    # 2: Elixir / Potion
    ox, oy = box(2, 2)
    c.circle(ox + 8, oy + 10, 4, hex_c("#4fd1c5"))
    c.rect(ox + 7, oy + 4, 2, 3, hex_c("#cbd5e1"))

    # 3: Rune Scroll / Accessory
    ox, oy = box(3, 2)
    c.rect(ox + 4, oy + 4, 8, 9, hex_c("#fefcbf"))
    c.rect(ox + 6, oy + 6, 4, 4, hex_c("#4fd1c5"))

    # 4-7: Active Skills (Dash Slash, Whirlwind, Fireball, Heal)
    for idx, sc in enumerate([hex_c("#63b3ed"), hex_c("#68d391"), hex_c("#f56565"), hex_c("#fef08a")]):
        ox, oy = box(4 + idx, 2)
        c.circle(ox + 8, oy + 8, 5, sc)
        c.circle(ox + 8, oy + 8, 2, WHT)

    c.save("icons.png")


def build_fx() -> None:
    # 24x24 fx frames, 4 cols x 2 rows = 96x48
    F = 24
    c = Canvas(F * 4, F * 2)
    # Row 0: Slash frames + Fireball
    for i in range(3):
        ox = i * F
        for a in range(-45, 50, 8):
            rad = math.radians(a)
            r = 7 + i
            px = ox + 12 + int(math.cos(rad) * r)
            py = 12 + int(math.sin(rad) * r)
            c.circle(px, py, 1, hex_c("#e2e8f0") if i < 2 else hex_c("#4fd1c5"))
    # Fireball
    ox = 3 * F
    c.circle(ox + 12, 12, 6, hex_c("#e53e3e"))
    c.circle(ox + 12, 12, 4, hex_c("#f6ad55"))
    c.circle(ox + 12, 12, 2, hex_c("#fefcbf"))

    # Row 1: Heal ring, Shockwave, Water splash, Hit spark
    c.circle(12, F + 12, 8, hex_c("#48bb78", 140))
    c.circle(12, F + 12, 5, hex_c("#9ae6b4", 180))
    c.circle(F + 12, F + 12, 10, hex_c("#ed8936", 150))
    c.circle(F * 2 + 12, F + 12, 6, hex_c("#63b3ed", 180))
    c.circle(F * 3 + 12, F + 12, 5, hex_c("#fef08a"))

    c.save("fx.png")


def main() -> None:
    build_tileset()
    build_player()
    build_crops()
    build_monsters()
    build_boss()
    build_objects()
    build_icons()
    build_fx()
    print(f"Generated pixel-art sprite sheets in {OUT_DIR}")


if __name__ == "__main__":
    main()
