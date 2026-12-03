"""Generate expanded town assets: 4 new NPCs (sprites + portraits), 4 shops/buildings, livestock, town props, and icons."""
from __future__ import annotations

import os
import struct
import zlib
from typing import List, Tuple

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


def read_png_rgba(path: str) -> Tuple[int, int, bytearray]:
    """Minimal pure-Python RGBA PNG reader supporting all PNG scanline filters (0..4)."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    w = h = 0
    idat_chunks: List[bytes] = []
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        tag = data[pos + 4 : pos + 8]
        chunk_data = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            w, h, bd, ct, _c, _f, _i = struct.unpack(">IIBBBBB", chunk_data)
            assert bd == 8 and ct == 6
        elif tag == b"IDAT":
            idat_chunks.append(chunk_data)
        elif tag == b"IEND":
            break

    raw = zlib.decompress(b"".join(idat_chunks))
    bpp = 4
    stride = w * bpp
    out = bytearray(w * h * bpp)

    def paeth(a: int, b: int, c: int) -> int:
        p = a + b - c
        pa = abs(p - a)
        pb = abs(p - b)
        pc = abs(p - c)
        if pa <= pb and pa <= pc:
            return a
        return b if pb <= pc else c

    for y in range(h):
        ftype = raw[y * (stride + 1)]
        row_in = raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)]
        row_out = y * stride
        for x in range(stride):
            a = out[row_out + x - bpp] if x >= bpp else 0
            b = out[row_out - stride + x] if y > 0 else 0
            c = out[row_out - stride + x - bpp] if (y > 0 and x >= bpp) else 0
            val = row_in[x]
            if ftype == 1:
                val = (val + a) & 0xFF
            elif ftype == 2:
                val = (val + b) & 0xFF
            elif ftype == 3:
                val = (val + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                val = (val + paeth(a, b, c)) & 0xFF
            out[row_out + x] = val
    return w, h, out


class Canvas:
    def __init__(self, w: int, h: int, initial: bytearray | None = None) -> None:
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 4)
        if initial is not None:
            copy_len = min(len(self.buf), len(initial))
            self.buf[:copy_len] = initial[:copy_len]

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


def build_expanded_npcs() -> None:
    """32x32 per frame, 4 poses x 4 new specialist NPCs (Bram, Sera, Hana, Rowan) = 128x128."""
    F = 32
    c = Canvas(F * 4, F * 4)
    skin = hex_c("#f2c49b")
    skin_s = hex_c("#d49b6a")

    def draw_npc(
        col: int,
        row: int,
        hair: Color,
        hair_hi: Color,
        shirt: Color,
        apron: Color,
        hat: Color | None = None,
        hat_ribbon: Color | None = None,
        beard: Color | None = None,
        long_hair: bool = False,
        facing_side: int = 0,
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
        c.rect(ox + 12, oy + 25, 2, 3 + l_step, hex_c("#4a2f1d"))
        c.rect(ox + 18, oy + 25, 2, 3 + r_step, hex_c("#4a2f1d"))

        # Torso & Apron
        c.ellipse(ox + 16, oy + 20 + bob, 7, 5, OL)
        c.ellipse(ox + 16, oy + 20 + bob, 6, 4, shirt)
        c.rect(ox + 12, oy + 18 + bob, 8, 6, apron)
        c.rect(ox + 11, oy + 23 + bob, 10, 1, OL)

        # Arms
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

        if long_hair:
            c.rect(ox + 10, oy + 10 + bob, 12, 9, hair)

        # Head
        c.ellipse(ox + 16, oy + 10 + bob, 7, 6, OL)
        c.ellipse(ox + 16, oy + 10 + bob, 6, 5, hair)
        c.ellipse(ox + 15, oy + 8 + bob, 4, 2, hair_hi)
        if facing_side == 0:
            c.ellipse(ox + 16, oy + 12 + bob, 5, 4, skin)
            c.put(ox + 14, oy + 11 + bob, OL)
            c.put(ox + 18, oy + 11 + bob, OL)
            c.rect(ox + 15, oy + 14 + bob, 2, 1, skin_s)
            c.rect(ox + 11, oy + 7 + bob, 4, 2, hair)
            c.rect(ox + 17, oy + 7 + bob, 4, 2, hair)
        elif facing_side < 0:
            c.ellipse(ox + 13, oy + 12 + bob, 3, 4, skin)
            c.put(ox + 12, oy + 11 + bob, OL)
        else:
            c.ellipse(ox + 19, oy + 12 + bob, 3, 4, skin)
            c.put(ox + 20, oy + 11 + bob, OL)

        if beard:
            c.ellipse(ox + 16, oy + 15 + bob, 5, 3, beard)
            c.rect(ox + 15, oy + 14 + bob, 2, 1, skin_s)

        if hat:
            c.ellipse(ox + 16, oy + 6 + bob, 9, 3, OL)
            c.ellipse(ox + 16, oy + 6 + bob, 8, 2, hat)
            c.rect(ox + 12, oy + 3 + bob, 8, 3, hat)
            if hat_ribbon:
                c.rect(ox + 12, oy + 5 + bob, 8, 1, hat_ribbon)

    # Row 0: Bram (Material & Grocery Merchant — emerald coat, canvas vest, warm merchant cap)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_npc(
            col, 0,
            hair=hex_c("#694127"), hair_hi=hex_c("#965e38"),
            shirt=hex_c("#2f6e49"), apron=hex_c("#c89b62"),
            hat=hex_c("#8c5832"), hat_ribbon=hex_c("#f6ad55"),
            beard=hex_c("#694127"), facing_side=fs, pose=ps
        )
        if col in (0, 1):
            # Ingredient crate/satchel by hip
            c.rect(col * F + 22, 19, 4, 4, OL)
            c.rect(col * F + 23, 20, 2, 2, hex_c("#ecc94b"))

    # Row 1: Sera (Innkeeper & Tavern Cook — honey-blonde hair, maroon tunic, cream apron)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_npc(
            col, 1,
            hair=hex_c("#d69e2e"), hair_hi=hex_c("#faf089"),
            shirt=hex_c("#9b2c2c"), apron=hex_c("#fff5e6"),
            long_hair=True, facing_side=fs, pose=ps
        )
        # Coral ribbon & warm mug/tray when waving
        c.rect(col * F + 14, F + 4, 4, 2, hex_c("#f687b3"))
        if col in (0, 1):
            c.rect(col * F + 22, F + 15 - (3 if col == 1 else 0), 4, 3, OL)
            c.rect(col * F + 23, F + 16 - (3 if col == 1 else 0), 2, 1, hex_c("#f6ad55"))

    # Row 2: Hana (Ranch Keeper — dark brown braided hair, denim overalls, straw ranch hat w/ sky ribbon)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_npc(
            col, 2,
            hair=hex_c("#5c3824"), hair_hi=hex_c("#8c5832"),
            shirt=hex_c("#d69e2e"), apron=hex_c("#2b6cb0"),
            hat=hex_c("#f6e05e"), hat_ribbon=hex_c("#4299e1"),
            long_hair=True, facing_side=fs, pose=ps
        )

    # Row 3: Elder Rowan (Town Elder & Historian — silver beard, forest cloak, glowing rune staff)
    for col, (fs, ps) in enumerate([(0, 0), (0, 1), (-1, 2), (1, 3)]):
        draw_npc(
            col, 3,
            hair=hex_c("#cbd5e1"), hair_hi=hex_c("#f7fafc"),
            shirt=hex_c("#22543d"), apron=hex_c("#b7791f"),
            beard=hex_c("#e2e8f0"), facing_side=fs, pose=ps
        )
        # Elder's wooden rune staff
        sx = col * F + (24 if fs <= 0 else 7)
        c.rect(sx, 3 * F + 11, 2, 16, OL)
        c.rect(sx, 3 * F + 12, 1, 14, hex_c("#8c5832"))
        c.circle(sx, 3 * F + 10, 2, hex_c("#4fd1c5"))

    c.save(OUT_DIR, "npcs_expanded.png")


def build_expanded_portraits() -> None:
    bg = hex_c("#1e1510")
    specs = [
        ("avatar_bram.png", hex_c("#694127"), hex_c("#965e38"), hex_c("#2f6e49"), hex_c("#c89b62"), True, hex_c("#8c5832"), hex_c("#f6ad55"), False),
        ("avatar_sera.png", hex_c("#d69e2e"), hex_c("#faf089"), hex_c("#9b2c2c"), hex_c("#fff5e6"), False, None, None, True),
        ("avatar_hana.png", hex_c("#5c3824"), hex_c("#8c5832"), hex_c("#d69e2e"), hex_c("#2b6cb0"), False, hex_c("#f6e05e"), hex_c("#4299e1"), True),
        ("avatar_rowan.png", hex_c("#cbd5e1"), hex_c("#f7fafc"), hex_c("#22543d"), hex_c("#b7791f"), True, None, None, False),
    ]
    for fname, hair, hair_hi, shirt, trim, has_beard, hat, hat_rib, long_hair in specs:
        c = Canvas(64, 64)
        c.rect(0, 0, 64, 64, bg)
        c.ellipse(32, 60, 22, 16, OL)
        c.ellipse(32, 60, 20, 14, shirt)
        c.rect(22, 48, 20, 16, trim)
        c.rect(28, 38, 8, 8, hex_c("#d49b6a"))
        if long_hair:
            c.rect(17, 24, 30, 22, hair)
        c.ellipse(32, 27, 15, 14, OL)
        c.ellipse(32, 25, 14, 12, hair)
        c.ellipse(32, 20, 10, 5, hair_hi)
        c.ellipse(32, 29, 11, 10, hex_c("#f2c49b"))
        c.rect(26, 28, 3, 3, OL)
        c.rect(35, 28, 3, 3, OL)
        c.put(27, 28, WHT)
        c.put(36, 28, WHT)
        c.rect(29, 34, 6, 1, hex_c("#b86b4b"))
        if has_beard:
            c.ellipse(32, 37, 11, 7, hair)
            c.rect(29, 34, 6, 1, hex_c("#e2b38c"))
        if hat:
            c.ellipse(32, 17, 21, 5, OL)
            c.ellipse(32, 17, 19, 4, hat)
            c.rect(21, 10, 22, 7, hat)
            if hat_rib:
                c.rect(21, 15, 22, 2, hat_rib)
        c.save(ART_DIR, fname)


def build_material_shop() -> None:
    """96x76 General Material & Provisions Shop."""
    W, H = 96, 76
    c = Canvas(W, H)
    c.ellipse(48, 70, 42, 6, hex_c("#000000", 85))

    # Timber & stone base walls (y: 34..68, x: 12..84)
    c.rect(12, 34, 72, 34, OL)
    c.rect(13, 35, 70, 26, hex_c("#ebd9bc"))
    c.rect(13, 60, 70, 7, hex_c("#6b7280"))
    for bx in [13, 36, 58, 80]:
        c.rect(bx, 35, 3, 26, hex_c("#6e4321"))

    # Moss-green shingle roof (y: 12..36)
    for row_i in range(25):
        y = 12 + row_i
        inset = max(0, 20 - row_i)
        c.rect(6 + inset // 2, y, W - 12 - inset, 1, OL)
        col_r = hex_c("#2f6e49") if row_i % 4 != 0 else hex_c("#438d62")
        c.rect(7 + inset // 2, y, W - 14 - inset, 1, col_r)
    c.rect(6, 35, W - 12, 3, OL)
    c.rect(7, 35, W - 14, 2, hex_c("#5b3a1d"))

    # Cream/Green Awning over shop window
    for x in range(16, 56, 4):
        c.rect(x, 38, 4, 8, hex_c("#2f855a") if (x // 4) % 2 == 0 else hex_c("#fefcbf"))
    c.rect(15, 37, 42, 2, OL)

    # Display window & goods crates + door
    c.rect(20, 47, 30, 12, OL)
    c.rect(21, 48, 28, 10, hex_c("#744210"))
    c.rect(23, 50, 5, 6, hex_c("#68d391"))  # herbs
    c.rect(31, 50, 5, 6, hex_c("#90cdf4"))  # jars
    c.rect(39, 50, 8, 6, hex_c("#f6ad55"))  # grain sack

    c.rect(60, 44, 15, 22, OL)
    c.rect(61, 45, 13, 20, hex_c("#8c5832"))
    c.put(64, 55, hex_c("#f6e05e"))

    # Front outdoor wood & ore crate
    c.rect(14, 59, 13, 9, OL)
    c.rect(15, 60, 11, 7, hex_c("#a66e42"))
    c.rect(17, 58, 7, 2, hex_c("#cbd5e1"))

    c.save(OUT_DIR, "material_shop.png")


def build_gear_smith() -> None:
    """104x80 Blacksmith & Equipment Shop (Stone masonry + Forge chimney + Sword/Shield sign)."""
    W, H = 104, 80
    c = Canvas(W, H)
    c.ellipse(52, 74, 46, 6, hex_c("#000000", 85))

    # Tall stone chimney on left roof
    c.rect(18, 5, 14, 30, OL)
    c.rect(19, 6, 12, 28, hex_c("#5a6275"))
    c.rect(17, 4, 16, 3, OL)
    c.rect(18, 5, 14, 2, hex_c("#8891a6"))

    # Heavy cobblestone walls (y: 36..72, x: 12..92)
    c.rect(12, 36, 80, 36, OL)
    c.rect(13, 37, 78, 34, hex_c("#6b7280"))
    for sy in range(40, 70, 6):
        c.rect(13, sy, 78, 1, hex_c("#474d5c"))

    # Terracotta slate roof (y: 14..38)
    for row_i in range(25):
        y = 14 + row_i
        inset = max(0, 22 - row_i)
        c.rect(6 + inset // 2, y, W - 12 - inset, 1, OL)
        col_r = hex_c("#9b372c") if row_i % 4 != 0 else hex_c("#b84b3e")
        c.rect(7 + inset // 2, y, W - 14 - inset, 1, col_r)
    c.rect(6, 37, W - 12, 3, OL)
    c.rect(7, 37, W - 14, 2, hex_c("#4a2d1b"))

    # Warm glowing forge hearth window + weapon display sign
    c.rect(19, 46, 20, 18, OL)
    c.rect(20, 47, 18, 16, hex_c("#2d3748"))
    c.rect(22, 52, 14, 9, hex_c("#ed8936"))
    c.rect(25, 54, 8, 7, hex_c("#fef08a"))

    # Door
    c.rect(46, 46, 16, 24, OL)
    c.rect(47, 47, 14, 22, hex_c("#6e4321"))
    c.rect(49, 49, 10, 8, hex_c("#4a2d1b"))

    # Shield & Sword Display Rack on right wall
    c.rect(68, 43, 20, 18, OL)
    c.rect(69, 44, 18, 16, hex_c("#3d2817"))
    c.circle(75, 52, 5, hex_c("#4299e1"))
    c.circle(75, 52, 3, hex_c("#cbd5e1"))
    c.rect(82, 46, 2, 12, hex_c("#e2e8f0"))
    c.rect(80, 54, 6, 2, hex_c("#f6ad55"))

    # Outdoor anvil beside door
    c.rect(68, 63, 14, 8, OL)
    c.rect(69, 64, 12, 6, hex_c("#4a5568"))
    c.rect(67, 61, 16, 3, hex_c("#a0aec0"))

    c.save(OUT_DIR, "gear_smith.png")


def build_inn_tavern() -> None:
    """112x88 Warm Two-Story Verdant Inn & Tavern."""
    W, H = 112, 88
    c = Canvas(W, H)
    c.ellipse(56, 82, 50, 6, hex_c("#000000", 85))

    # Main 2-story timbered cream walls (x: 10..102, y: 34..80)
    c.rect(10, 34, 92, 46, OL)
    c.rect(11, 35, 90, 38, hex_c("#f5e6cc"))
    c.rect(11, 72, 90, 7, hex_c("#646c7d"))
    for bx in [11, 37, 73, 98]:
        c.rect(bx, 35, 3, 38, hex_c("#5c381e"))
    c.rect(11, 54, 90, 2, hex_c("#5c381e"))

    # Steep amber-chestnut pitched roof (y: 6..36)
    for row_i in range(30):
        y = 6 + row_i
        inset = max(0, 26 - row_i)
        c.rect(5 + inset // 2, y, W - 10 - inset, 1, OL)
        col_r = hex_c("#7c3f1c") if row_i % 5 != 0 else hex_c("#9c5228")
        c.rect(6 + inset // 2, y, W - 12 - inset, 1, col_r)
    c.rect(5, 35, W - 10, 3, OL)
    c.rect(6, 35, W - 12, 2, hex_c("#3d2210"))

    # Center dormer window in roof
    c.rect(48, 16, 16, 16, OL)
    c.rect(49, 17, 14, 14, hex_c("#f5e6cc"))
    c.rect(51, 20, 10, 9, hex_c("#fef08a"))

    # Glowing Inn Windows (2nd & 1st floor)
    for wx, wy in [(19, 40), (80, 40), (19, 59)]:
        c.rect(wx, wy, 13, 11, OL)
        c.rect(wx + 1, wy + 1, 11, 9, hex_c("#f6ad55"))
        c.rect(wx + 2, wy + 2, 9, 7, hex_c("#fef08a"))
        c.rect(wx + 6, wy + 1, 1, 9, hex_c("#5c381e"))

    # Hanging Gold Cup / Inn Sign on right wall
    c.rect(82, 56, 16, 2, hex_c("#2d3748"))
    c.rect(83, 58, 12, 11, OL)
    c.rect(84, 59, 10, 9, hex_c("#b7791f"))
    c.rect(86, 61, 6, 5, hex_c("#fefcbf"))

    # Arched Grand Tavern Door + Porch Step
    c.rect(47, 57, 18, 22, OL)
    c.rect(48, 58, 16, 20, hex_c("#744210"))
    c.rect(55, 58, 2, 20, hex_c("#4a290b"))
    c.put(52, 68, hex_c("#f6e05e"))
    c.put(59, 68, hex_c("#f6e05e"))
    c.rect(44, 79, 24, 4, hex_c("#a0aec0"))

    c.save(OUT_DIR, "inn_tavern.png")


def build_ranch_barn() -> None:
    """112x88 Classic Timber & Red Barn for Verdant Ranch."""
    W, H = 112, 88
    c = Canvas(W, H)
    c.ellipse(56, 82, 50, 6, hex_c("#000000", 85))

    # Red Barn walls with white trim (x: 12..100, y: 36..80)
    c.rect(12, 36, 88, 44, OL)
    c.rect(13, 37, 86, 42, hex_c("#a83232"))
    for vx in range(18, 96, 8):
        c.rect(vx, 37, 1, 42, hex_c("#7c2020"))
    c.rect(13, 37, 86, 3, hex_c("#f7fafc"))
    c.rect(13, 75, 86, 4, hex_c("#687082"))

    # Gambrel Barn Roof (y: 8..38)
    for row_i in range(30):
        y = 8 + row_i
        inset = max(0, (24 - row_i) * 2 if row_i < 12 else (28 - row_i))
        c.rect(8 + inset // 2, y, W - 16 - inset, 1, OL)
        c.rect(9 + inset // 2, y, W - 18 - inset, 1, hex_c("#4a5568") if row_i % 4 else hex_c("#718096"))
    c.rect(6, 36, W - 12, 3, OL)
    c.rect(7, 36, W - 14, 2, hex_c("#e2e8f0"))

    # Hayloft window
    c.rect(49, 20, 14, 13, OL)
    c.rect(50, 21, 12, 11, hex_c("#4a2d1b"))
    c.rect(51, 27, 10, 5, hex_c("#ecc94b"))

    # Big White X Barn Doors
    c.rect(42, 48, 28, 30, OL)
    c.rect(43, 49, 26, 28, hex_c("#8c2323"))
    c.rect(43, 49, 26, 2, WHT)
    c.rect(43, 75, 26, 2, WHT)
    c.rect(55, 49, 2, 28, OL)
    for d in range(11):
        c.put(44 + d, 51 + d * 2, WHT)
        c.put(54 - d, 51 + d * 2, WHT)
        c.put(58 + d, 51 + d * 2, WHT)
        c.put(67 - d, 51 + d * 2, WHT)

    # Hay bale next to barn entrance
    c.rect(80, 66, 16, 12, OL)
    c.rect(81, 67, 14, 10, hex_c("#ecc94b"))
    c.rect(81, 70, 14, 2, hex_c("#b7791f"))

    c.save(OUT_DIR, "ranch_barn.png")


def extend_animals() -> None:
    """Extend 96x96 animals.png to 96x144 (add Cow row 4 & Sheep row 5)."""
    w, h, existing = read_png_rgba(os.path.join(OUT_DIR, "animals.png"))
    assert w == 96 and h >= 96
    F = 24
    c = Canvas(96, F * 6, existing[: w * 96 * 4])

    for col in range(4):
        ox = col * F
        # Row 4: Dairy Cow (white coat, dark spots, pink nose, gold bell)
        oy = 4 * F
        bob = 1 if col in (2, 3) else 0
        c.ellipse(ox + 12, oy + 21, 7, 2, hex_c("#000000", 75))
        step = 1 if col == 2 else (-1 if col == 3 else 0)
        for lx in (8, 10, 14, 16):
            c.rect(ox + lx + (step if lx % 4 == 0 else 0), oy + 17, 2, 4, OL)
        c.ellipse(ox + 12, oy + 15 - bob, 7, 5, OL)
        c.ellipse(ox + 12, oy + 15 - bob, 6, 4, WHT)
        c.ellipse(ox + 14, oy + 14 - bob, 2, 2, hex_c("#2d3748"))
        c.ellipse(ox + 9, oy + 16 - bob, 2, 1, hex_c("#2d3748"))
        # Head + Horns + Snout
        head_y = oy + (11 if col == 1 else 10) - bob
        c.rect(ox + 4, head_y - 4, 2, 3, hex_c("#ecc94b"))
        c.rect(ox + 10, head_y - 4, 2, 3, hex_c("#ecc94b"))
        c.ellipse(ox + 8, head_y, 4, 4, OL)
        c.ellipse(ox + 8, head_y, 3, 3, WHT)
        c.rect(ox + 5, head_y + 1, 5, 3, hex_c("#fbb6ce"))
        c.put(ox + 6, head_y - 1, OL)
        c.put(ox + 9, head_y - 1, OL)
        c.put(ox + 9, head_y + 4, hex_c("#f6e05e"))

        # Row 5: Fluffy Sheep (cream wool body, cute dark face)
        oy = 5 * F
        bob = 1 if col in (2, 3) else 0
        c.ellipse(ox + 12, oy + 20, 6, 2, hex_c("#000000", 70))
        c.rect(ox + 8, oy + 17, 2, 3, hex_c("#2d3748"))
        c.rect(ox + 14, oy + 17, 2, 3, hex_c("#2d3748"))
        c.ellipse(ox + 12, oy + 14 - bob, 6, 5, OL)
        c.ellipse(ox + 12, oy + 14 - bob, 5, 4, hex_c("#fffbeb"))
        c.circle(ox + 10, oy + 12 - bob, 3, hex_c("#fffbeb"))
        c.circle(ox + 14, oy + 12 - bob, 3, hex_c("#fffbeb"))
        head_y = oy + (13 if col == 1 else 11) - bob
        c.ellipse(ox + 7, head_y, 3, 3, OL)
        c.ellipse(ox + 7, head_y, 2, 2, hex_c("#4a5568"))
        c.put(ox + 6, head_y - 1, WHT)
        c.circle(ox + 8, head_y - 2, 2, hex_c("#fffbeb"))

    c.save(OUT_DIR, "animals.png")


def extend_town_props() -> None:
    """Extend 192x96 town_props.png to 192x144 (add frames 8..11 in Row 2)."""
    w, h, existing = read_png_rgba(os.path.join(OUT_DIR, "town_props.png"))
    assert w == 192 and h >= 96
    S = 48
    c = Canvas(192, S * 3, existing[: w * 96 * 4])

    # Frame 8 (0, 2): Elara Herb & Tea Stand
    ox, oy = 0, 2 * S
    c.ellipse(ox + 24, oy + 40, 16, 4, hex_c("#000000", 75))
    c.rect(ox + 10, oy + 24, 28, 15, OL)
    c.rect(ox + 11, oy + 25, 26, 13, hex_c("#8c5832"))
    for x in range(10, 38, 4):
        c.rect(ox + x, oy + 11, 4, 6, hex_c("#319795") if (x // 4) % 2 == 0 else hex_c("#e6fffa"))
    c.rect(ox + 9, oy + 9, 30, 3, OL)
    c.rect(ox + 14, oy + 21, 5, 6, hex_c("#68d391"))
    c.rect(ox + 22, oy + 21, 4, 6, hex_c("#9f7aea"))
    c.rect(ox + 29, oy + 22, 5, 5, hex_c("#f6e05e"))

    # Frame 9 (1, 2): Market Crates & Wood Barrels
    ox, oy = S, 2 * S
    c.ellipse(ox + 24, oy + 40, 16, 4, hex_c("#000000", 75))
    c.rect(ox + 9, oy + 22, 13, 17, OL)
    c.rect(ox + 10, oy + 23, 11, 15, hex_c("#744210"))
    c.rect(ox + 10, oy + 26, 11, 2, hex_c("#a0aec0"))
    c.rect(ox + 23, oy + 26, 16, 13, OL)
    c.rect(ox + 24, oy + 27, 14, 11, hex_c("#a66e42"))
    for ax, ac in [(26, hex_c("#f56565")), (30, hex_c("#68d391")), (34, hex_c("#fef08a"))]:
        c.circle(ox + ax, oy + 27, 2, ac)

    # Frame 10 (2, 2): Ranch Hay Bale & Water Trough
    ox, oy = 2 * S, 2 * S
    c.ellipse(ox + 24, oy + 40, 17, 4, hex_c("#000000", 75))
    c.rect(ox + 8, oy + 24, 16, 13, OL)
    c.rect(ox + 9, oy + 25, 14, 11, hex_c("#ecc94b"))
    c.rect(ox + 9, oy + 29, 14, 2, hex_c("#b7791f"))
    c.rect(ox + 25, oy + 28, 15, 10, OL)
    c.rect(ox + 26, oy + 29, 13, 8, hex_c("#744210"))
    c.rect(ox + 27, oy + 30, 11, 4, hex_c("#4299e1"))

    # Frame 11 (3, 2): Cozy Riverside Campfire Ring
    ox, oy = 3 * S, 2 * S
    c.ellipse(ox + 24, oy + 37, 14, 5, hex_c("#000000", 70))
    for rx, ry in [(15, 34), (20, 37), (27, 37), (32, 34), (17, 30), (30, 30)]:
        c.circle(ox + rx, oy + ry, 3, hex_c("#718096"))
    c.rect(ox + 19, oy + 31, 10, 4, hex_c("#5c381e"))
    c.ellipse(ox + 24, oy + 26, 4, 6, hex_c("#ed8936"))
    c.ellipse(ox + 24, oy + 27, 2, 4, hex_c("#fef08a"))

    c.save(OUT_DIR, "town_props.png")


def extend_icons() -> None:
    """Populate unused cols 8..11 in Row 2 of existing 192x48 icons.png."""
    w, h, existing = read_png_rgba(os.path.join(OUT_DIR, "icons.png"))
    assert w == 192 and h == 48
    c = Canvas(w, h, existing)

    def box(col: int, row: int) -> Tuple[int, int]:
        return col * 16, row * 16

    # (8, 2): Fresh Milk Bottle
    ox, oy = box(8, 2)
    c.rect(ox + 5, oy + 5, 6, 9, OL)
    c.rect(ox + 6, oy + 6, 4, 7, WHT)
    c.rect(ox + 6, oy + 3, 4, 2, hex_c("#e53e3e"))
    c.rect(ox + 7, oy + 8, 2, 2, hex_c("#90cdf4"))

    # (9, 2): Farm Egg / Omelet
    ox, oy = box(9, 2)
    c.ellipse(ox + 8, oy + 9, 4, 5, OL)
    c.ellipse(ox + 8, oy + 9, 3, 4, hex_c("#fff5e6"))
    c.put(ox + 7, oy + 7, hex_c("#fbd38d"))

    # (10, 2): Soft Wool
    ox, oy = box(10, 2)
    c.circle(ox + 6, oy + 8, 4, OL)
    c.circle(ox + 10, oy + 8, 4, OL)
    c.circle(ox + 8, oy + 7, 4, hex_c("#fffbeb"))
    c.circle(ox + 6, oy + 9, 3, hex_c("#e2e8f0"))
    c.circle(ox + 10, oy + 9, 3, hex_c("#fffbeb"))
    c.rect(ox + 6, oy + 10, 4, 2, hex_c("#4299e1"))

    # (11, 2): Animal Feed / Golden Fondue
    ox, oy = box(11, 2)
    c.rect(ox + 3, oy + 6, 10, 7, OL)
    c.rect(ox + 4, oy + 7, 8, 5, hex_c("#ecc94b"))
    c.rect(ox + 4, oy + 9, 8, 1, hex_c("#b7791f"))

    c.save(OUT_DIR, "icons.png")


def main() -> None:
    build_expanded_npcs()
    build_expanded_portraits()
    build_material_shop()
    build_gear_smith()
    build_inn_tavern()
    build_ranch_barn()
    extend_animals()
    extend_town_props()
    extend_icons()
    print("Generated all expanded town NPCs, portraits, buildings, livestock, props, and icons!")


if __name__ == "__main__":
    main()
