"""Generate town NPCs (32x32), animals (24x24), NPC portraits, and town decorations (48x48)."""
from __future__ import annotations

import os
import struct
import zlib
from typing import Tuple

Color = Tuple[int, int, int, int]
OUT_DIR = os.path.join("public", "assets", "sprites")
ART_DIR = os.path.join("public", "assets", "art")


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

    def save(self, folder: str, filename: str) -> None:
        write_png(os.path.join(folder, filename), self.w, self.h, self.buf)


def build_town_npcs() -> None:
    # 32x32 per frame, 4 poses (idle, wave/action, walk_left_flip, walk_right) x 3 NPCs = 128x96
    F = 32
    c = Canvas(F * 4, F * 3)
    skin = hex_c("#f2c49b")
    skin_s = hex_c("#d49b6a")

    def draw_human(
        col: int,
        row: int,
        hair: Color,
        hair_hi: Color,
        shirt: Color,
        apron_or_vest: Color,
        hat: Color | None = None,
        beard: Color | None = None,
        facing_side: int = 0,  # 0=front, -1=left, 1=right
        pose: int = 0,
    ) -> None:
        ox, oy = col * F, row * F
        bob = -1 if pose == 1 else 0
        c.ellipse(ox + 16, oy + 29, 7, 2, hex_c("#000000", 80))

        # Legs
        l_step = 1 if pose == 2 else 0
        r_step = 1 if pose == 3 else 0
        c.rect(ox + 11, oy + 24, 4, 4 + l_step, OL)
        c.rect(ox + 17, oy + 24, 4, 4 + r_step, OL)
        c.rect(ox + 12, oy + 25, 2, 3 + l_step, hex_c("#5c381e"))
        c.rect(ox + 18, oy + 25, 2, 3 + r_step, hex_c("#5c381e"))

        # Rounded chibi torso (tapered shoulders & shaded folds matching Mira/Hero style)
        c.ellipse(ox + 16, oy + 20 + bob, 7, 5, OL)
        c.ellipse(ox + 16, oy + 20 + bob, 6, 4, shirt)
        c.rect(ox + 12, oy + 18 + bob, 8, 6, apron_or_vest)
        c.rect(ox + 11, oy + 23 + bob, 10, 1, OL)

        # Curved arms
        if pose == 1 and facing_side == 0:
            c.ellipse(ox + 9, oy + 19 + bob, 2, 3, OL)
            c.ellipse(ox + 9, oy + 19 + bob, 1, 2, skin)
            c.rect(ox + 22, oy + 13 + bob, 3, 6, OL)
            c.rect(ox + 23, oy + 14 + bob, 1, 4, skin)
        else:
            c.ellipse(ox + 9, oy + 20 + bob, 2, 3, OL)
            c.ellipse(ox + 9, oy + 20 + bob, 1, 2, skin)
            c.ellipse(ox + 23, oy + 20 + bob, 2, 3, OL)
            c.ellipse(ox + 23, oy + 20 + bob, 1, 2, skin)

        # Rounded head with hair strands & shading
        c.ellipse(ox + 16, oy + 10 + bob, 7, 6, OL)
        c.ellipse(ox + 16, oy + 10 + bob, 6, 5, hair)
        c.ellipse(ox + 15, oy + 8 + bob, 4, 2, hair_hi)
        if facing_side == 0:
            c.ellipse(ox + 16, oy + 12 + bob, 5, 4, skin)
            c.put(ox + 14, oy + 11 + bob, OL)
            c.put(ox + 18, oy + 11 + bob, OL)
            c.rect(ox + 15, oy + 14 + bob, 2, 1, skin_s)
            # Fringe hair locks
            c.rect(ox + 11, oy + 7 + bob, 4, 2, hair)
            c.rect(ox + 17, oy + 7 + bob, 4, 2, hair)
        elif facing_side < 0:
            c.ellipse(ox + 13, oy + 12 + bob, 3, 4, skin)
            c.put(ox + 12, oy + 11 + bob, OL)
        else:
            c.ellipse(ox + 19, oy + 12 + bob, 3, 4, skin)
            c.put(ox + 20, oy + 11 + bob, OL)

        if beard:
            c.ellipse(ox + 16, oy + 15 + bob, 5, 2, beard)
            c.rect(ox + 15, oy + 14 + bob, 2, 1, skin_s)

        if hat:
            c.ellipse(ox + 16, oy + 6 + bob, 9, 3, OL)
            c.ellipse(ox + 16, oy + 6 + bob, 8, 2, hat)
            c.rect(ox + 12, oy + 3 + bob, 8, 3, hat)
            c.rect(ox + 12, oy + 5 + bob, 8, 1, hex_c("#e53e3e"))

    # Row 0: Garrick (Blacksmith)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_human(col, 0, hex_c("#5c3824"), hex_c("#8c5838"), hex_c("#cbd5e1"), hex_c("#744210"), beard=hex_c("#5c3824"), facing_side=fs, pose=ps)
        if col in (0, 1):
            c.rect(col * F + 23, 15 - (3 if col == 1 else 0), 2, 6, hex_c("#744210"))
            c.rect(col * F + 21, 13 - (3 if col == 1 else 0), 6, 3, hex_c("#94a3b8"))

    # Row 1: Elara (Herbalist & Rune Scholar)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_human(col, 1, hex_c("#9f7aea"), hex_c("#d6bcfa"), hex_c("#2c7a7b"), hex_c("#38b2ac"), facing_side=fs, pose=ps)
        # Green herb leaf pin on Elara's row (y = F + 6)
        c.put(col * F + 20, F + 6, hex_c("#68d391"))
        c.put(col * F + 21, F + 6, hex_c("#fef08a"))

    # Row 2: Pip (Village Boy in Straw Hat)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_human(col, 2, hex_c("#8c5832"), hex_c("#b7791f"), hex_c("#3182ce"), hex_c("#e53e3e"), hat=hex_c("#ecc94b"), facing_side=fs, pose=ps)

    c.save(OUT_DIR, "npcs_town.png")


def build_npc_portraits() -> None:
    # 64x64 bust portraits on #0f172a matching avatar_player & avatar_mira
    bg = hex_c("#0f172a")
    specs = [
        ("avatar_garrick.png", hex_c("#5c3824"), hex_c("#8c5838"), hex_c("#cbd5e1"), hex_c("#744210"), True, False),
        ("avatar_elara.png", hex_c("#805ad5"), hex_c("#d6bcfa"), hex_c("#2c7a7b"), hex_c("#4fd1c5"), False, False),
        ("avatar_pip.png", hex_c("#744210"), hex_c("#b7791f"), hex_c("#2b6cb0"), hex_c("#e53e3e"), False, True),
    ]
    for fname, hair, hair_hi, shirt, trim, has_beard, has_hat in specs:
        c = Canvas(64, 64)
        c.rect(0, 0, 64, 64, bg)
        # Shoulders / torso
        c.ellipse(32, 60, 22, 16, OL)
        c.ellipse(32, 60, 20, 14, shirt)
        c.rect(22, 48, 20, 16, trim)
        # Neck & Head
        c.rect(28, 38, 8, 8, hex_c("#d49b6a"))
        c.ellipse(32, 27, 15, 14, OL)
        c.ellipse(32, 25, 14, 12, hair)
        c.ellipse(32, 20, 10, 5, hair_hi)
        c.ellipse(32, 29, 11, 10, hex_c("#f2c49b"))
        # Eyes & Smile
        c.rect(26, 28, 3, 3, OL)
        c.rect(35, 28, 3, 3, OL)
        c.put(27, 28, WHT)
        c.put(36, 28, WHT)
        c.rect(29, 34, 6, 1, hex_c("#b86b4b"))
        if has_beard:
            c.ellipse(32, 37, 11, 6, hair)
            c.rect(29, 34, 6, 1, hex_c("#e2b38c"))
        if has_hat:
            c.ellipse(32, 17, 21, 5, OL)
            c.ellipse(32, 17, 19, 4, hex_c("#ecc94b"))
            c.rect(21, 10, 22, 7, hex_c("#d69e2e"))
            c.rect(21, 15, 22, 2, hex_c("#e53e3e"))
        c.save(ART_DIR, fname)


def build_animals() -> None:
    # 24x24 per frame, 4 frames x 4 animals = 96x96
    F = 24
    c = Canvas(F * 4, F * 4)

    for col in range(4):
        ox = col * F
        # Row 0: Orange Tabby Cat "Oren"
        oy = 0
        c.ellipse(ox + 12, oy + 20, 6, 2, hex_c("#000000", 70))
        cat_o = hex_c("#ed8936")
        cat_hi = hex_c("#fbd38d")
        cat_st = hex_c("#c05621")
        # Tail wag
        tx = ox + (18 if col % 2 == 0 else 16)
        c.rect(tx, oy + 12, 2, 6, OL)
        c.rect(tx, oy + 13, 1, 5, cat_o)
        # Body
        walk_off = 1 if col in (2, 3) else 0
        c.ellipse(ox + 12, oy + 16 - walk_off, 5, 4, OL)
        c.ellipse(ox + 12, oy + 16 - walk_off, 4, 3, cat_o)
        c.rect(ox + 10, oy + 16 - walk_off, 4, 3, cat_hi)
        # Head + Ears
        c.rect(ox + 8, oy + 6, 3, 3, OL)
        c.rect(ox + 13, oy + 6, 3, 3, OL)
        c.put(ox + 9, oy + 7, cat_o)
        c.put(ox + 14, oy + 7, cat_o)
        c.ellipse(ox + 12, oy + 10, 5, 4, OL)
        c.ellipse(ox + 12, oy + 10, 4, 3, cat_o)
        c.put(ox + 12, oy + 8, cat_st)
        c.put(ox + 10, oy + 10, OL)
        c.put(ox + 14, oy + 10, OL)
        c.put(ox + 12, oy + 11, hex_c("#f687b3"))

        # Rows 1 & 2: White Chicken & Brown Hen
        for r_idx, (body_c, shade_c) in [(1, (WHT, hex_c("#cbd5e1"))), (2, (hex_c("#c07840"), hex_c("#8c5226")))]:
            oy = r_idx * F
            peck = 2 if col == 1 else 0
            step = 1 if col == 2 else (-1 if col == 3 else 0)
            c.ellipse(ox + 12, oy + 20, 5, 2, hex_c("#000000", 65))
            c.rect(ox + 10 + step, oy + 18, 1, 3, hex_c("#ed8936"))
            c.rect(ox + 14 - step, oy + 18, 1, 3, hex_c("#ed8936"))
            c.ellipse(ox + 12, oy + 15 + peck // 2, 5, 4, OL)
            c.ellipse(ox + 12, oy + 15 + peck // 2, 4, 3, body_c)
            c.rect(ox + 11, oy + 16 + peck // 2, 4, 2, shade_c)
            # Head + Comb + Beak
            c.circle(ox + 9, oy + 11 + peck, 3, OL)
            c.circle(ox + 9, oy + 11 + peck, 2, body_c)
            c.rect(ox + 8, oy + 7 + peck, 3, 2, hex_c("#e53e3e"))
            c.rect(ox + 5, oy + 11 + peck, 2, 2, hex_c("#f6ad55"))
            c.put(ox + 9, oy + 10 + peck, OL)

        # Row 3: Songbird (Blue/Gold)
        oy = 3 * F
        fly = col in (2, 3)
        by = 12 if fly else (15 if col == 0 else 13)
        c.ellipse(ox + 12, oy + 20, 3, 1, hex_c("#000000", 50))
        c.ellipse(ox + 12, oy + by, 4, 3, OL)
        c.ellipse(ox + 12, oy + by, 3, 2, hex_c("#4299e1"))
        c.put(ox + 11, oy + by + 1, hex_c("#fef08a"))
        c.rect(ox + 8, oy + by, 2, 1, hex_c("#f6ad55"))
        if fly:
            wy = by - 3 if col == 2 else by + 2
            c.rect(ox + 12, oy + wy, 5, 3, hex_c("#63b3ed"))

    c.save(OUT_DIR, "animals.png")


def build_town_props() -> None:
    # 48x48 per prop, 4 cols x 2 rows = 192x96
    S = 48
    c = Canvas(S * 4, S * 2)

    # (0,0) & (1,0): Animated Stone Water Fountain
    for col in (0, 1):
        ox = col * S
        c.ellipse(ox + 24, 41, 20, 6, hex_c("#000000", 85))
        c.ellipse(ox + 24, 32, 19, 10, OL)
        c.ellipse(ox + 24, 32, 18, 9, hex_c("#718096"))
        c.ellipse(ox + 24, 30, 16, 7, hex_c("#a0aec0"))
        c.ellipse(ox + 24, 30, 13, 5, hex_c("#2b6cb0"))
        c.ellipse(ox + 24, 30, 10, 3, hex_c("#63b3ed"))
        # Center pedestal
        c.rect(ox + 21, 14, 6, 16, OL)
        c.rect(ox + 22, 15, 4, 14, hex_c("#a0aec0"))
        c.ellipse(ox + 24, 14, 7, 3, hex_c("#cbd5e1"))
        # Water splash arcs
        arc_h = 8 if col == 0 else 10
        for dx in (-5, 5):
            c.rect(ox + 24 + dx, 14 - arc_h // 2, 2, arc_h + 6, hex_c("#90cdf4"))
            c.put(ox + 24 + dx, 14 - arc_h // 2, WHT)
        c.circle(ox + 24, 11 - (1 if col == 1 else 0), 3, hex_c("#e0f2fe"))

    # (2,0): Street Lantern Post
    ox = 2 * S
    c.ellipse(ox + 24, 43, 6, 2, hex_c("#000000", 80))
    c.rect(ox + 22, 14, 4, 29, OL)
    c.rect(ox + 23, 15, 2, 27, hex_c("#4a5568"))
    c.rect(ox + 19, 8, 10, 9, OL)
    c.rect(ox + 20, 9, 8, 7, hex_c("#f6ad55"))
    c.rect(ox + 21, 10, 6, 5, hex_c("#fef08a"))
    c.rect(ox + 18, 6, 12, 3, hex_c("#2d3748"))

    # (3,0): Wooden Park Bench
    ox = 3 * S
    c.ellipse(ox + 24, 39, 16, 4, hex_c("#000000", 75))
    c.rect(ox + 8, 22, 32, 15, OL)
    c.rect(ox + 9, 23, 30, 5, hex_c("#a66e42"))
    c.rect(ox + 9, 29, 30, 5, hex_c("#8c5832"))
    c.rect(ox + 11, 34, 3, 5, hex_c("#5c381e"))
    c.rect(ox + 34, 34, 3, 5, hex_c("#5c381e"))

    # (0,1): Town Notice / Quest Board
    ox, oy = 0, S
    c.ellipse(ox + 24, oy + 42, 14, 4, hex_c("#000000", 75))
    c.rect(ox + 12, oy + 28, 4, 14, hex_c("#5c381e"))
    c.rect(ox + 32, oy + 28, 4, 14, hex_c("#5c381e"))
    c.rect(ox + 8, oy + 12, 32, 20, OL)
    c.rect(ox + 9, oy + 13, 30, 18, hex_c("#8c5832"))
    c.rect(ox + 7, oy + 9, 34, 5, hex_c("#744210"))
    # Pinned quest parchments
    c.rect(ox + 12, oy + 16, 8, 9, hex_c("#fefcbf"))
    c.put(ox + 15, oy + 17, hex_c("#e53e3e"))
    c.rect(ox + 23, oy + 17, 10, 10, hex_c("#f7fafc"))
    c.put(ox + 27, oy + 18, hex_c("#3182ce"))

    # (1,1): Stone Water Well
    ox, oy = S, S
    c.ellipse(ox + 24, oy + 41, 14, 4, hex_c("#000000", 80))
    c.ellipse(ox + 24, oy + 34, 12, 7, OL)
    c.ellipse(ox + 24, oy + 34, 11, 6, hex_c("#718096"))
    c.ellipse(ox + 24, oy + 32, 8, 4, hex_c("#2b6cb0"))
    c.rect(ox + 13, oy + 16, 3, 16, hex_c("#744210"))
    c.rect(ox + 32, oy + 16, 3, 16, hex_c("#744210"))
    c.rect(ox + 10, oy + 10, 28, 8, OL)
    c.rect(ox + 11, oy + 11, 26, 6, hex_c("#9b2c2c"))

    # (2,1): Garrick Outdoor Anvil & Weapon Rack
    ox, oy = 2 * S, S
    c.ellipse(ox + 24, oy + 40, 14, 4, hex_c("#000000", 80))
    c.rect(ox + 10, oy + 26, 16, 13, OL)
    c.rect(ox + 11, oy + 27, 14, 11, hex_c("#4a5568"))
    c.rect(ox + 9, oy + 23, 18, 4, hex_c("#a0aec0"))
    c.rect(ox + 28, oy + 16, 10, 22, hex_c("#744210"))
    c.rect(ox + 30, oy + 18, 2, 14, hex_c("#cbd5e1"))
    c.rect(ox + 34, oy + 18, 2, 14, hex_c("#4fd1c5"))

    # (3,1): Town Flower Planter Box
    ox, oy = 3 * S, S
    c.ellipse(ox + 24, oy + 39, 15, 4, hex_c("#000000", 70))
    c.rect(ox + 10, oy + 26, 28, 12, OL)
    c.rect(ox + 11, oy + 27, 26, 10, hex_c("#a0aec0"))
    c.rect(ox + 12, oy + 22, 24, 6, hex_c("#2f855a"))
    for fx, fc in [(15, hex_c("#f687b3")), (21, hex_c("#fef08a")), (27, hex_c("#63b3ed")), (33, hex_c("#f56565"))]:
        c.circle(ox + fx, oy + 22, 2, fc)
        c.put(ox + fx, oy + 22, WHT)

    c.save(OUT_DIR, "town_props.png")


def main() -> None:
    build_town_npcs()
    build_npc_portraits()
    build_animals()
    build_town_props()
    print("Generated town NPCs, portraits, animals, and town decorations!")


if __name__ == "__main__":
    main()
