"""Generate eye-catching 16-bit Lakeside Boathouse, Wooden Rowboat, and Pier/Water Props."""
from __future__ import annotations

from scripts.generate_assets import Canvas, OL, WHT, hex_c


def draw_ellipse(c: Canvas, cx: int, cy: int, rx: int, ry: int, col) -> None:
    if rx <= 0 or ry <= 0:
        return
    for yy in range(cy - ry, cy + ry + 1):
        for xx in range(cx - rx, cx + rx + 1):
            if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                c.put(xx, yy, col)


def build_fisherman_dock() -> None:
    """Create 96x72 native 16-bit Lakeside Boathouse & Bait Pavilion matching town buildings."""
    W, H = 96, 72
    c = Canvas(W, H)

    wood_dark = hex_c("#5c330c")
    wood_mid = hex_c("#8c5832")
    wood_hi = hex_c("#b7791f")
    wood_pale = hex_c("#d69e2e")
    roof_dark = hex_c("#1d4044")
    roof_mid = hex_c("#285e61")
    roof_light = hex_c("#319795")
    roof_hi = hex_c("#4fd1c5")
    stripe_teal = hex_c("#2c7a7b")
    stripe_cream = hex_c("#fef6e4")

    # Ground shadow under timber deck
    draw_ellipse(c, 48, 66, 43, 5, hex_c("#000000", 85))

    # Timber foundation platform & posts
    c.rect(6, 56, 84, 10, OL)
    c.rect(7, 57, 82, 8, wood_mid)
    for px in range(9, 86, 8):
        c.rect(px, 57, 1, 8, wood_dark)
    c.rect(7, 63, 82, 2, wood_dark)

    # Back wall & counter pillars
    c.rect(12, 25, 72, 33, OL)
    c.rect(13, 26, 70, 31, wood_mid)
    for px in range(15, 81, 6):
        c.rect(px, 27, 1, 29, wood_dark)
    # Cozy warm wood window on left stall wall
    c.rect(18, 28, 12, 10, OL)
    c.rect(19, 29, 10, 8, hex_c("#2d3748"))
    c.rect(20, 30, 8, 6, hex_c("#fbd38d"))
    c.rect(23, 29, 2, 8, wood_dark)

    # Front timber serving counter
    c.rect(16, 44, 58, 13, OL)
    c.rect(17, 45, 56, 3, wood_hi)
    c.rect(17, 48, 56, 8, wood_mid)
    for px in range(21, 71, 6):
        c.rect(px, 48, 1, 8, wood_dark)
    c.rect(16, 26, 4, 31, wood_dark)
    c.rect(71, 26, 4, 31, wood_dark)

    # Props on counter & side deck: leaning rods, creel basket, silver fish, coiled rope
    # Left side barrel + leaning bamboo rods
    c.rect(7, 45, 10, 13, OL)
    c.rect(8, 46, 8, 11, wood_mid)
    c.rect(8, 48, 8, 1, hex_c("#718096"))
    c.rect(8, 53, 8, 1, hex_c("#718096"))
    for k in range(12):
        c.put(9 + k // 2, 46 - k, hex_c("#ecc94b"))
        c.put(12 + k // 2, 46 - k, wood_pale)

    # Countertop tackle box & glass bait jars & silver catch plate
    c.rect(22, 40, 10, 6, OL)
    c.rect(23, 41, 8, 4, hex_c("#2b6cb0"))
    c.rect(25, 42, 4, 2, hex_c("#90cdf4"))
    c.rect(36, 41, 4, 5, OL)
    c.rect(37, 42, 2, 3, hex_c("#81e6d9"))
    # Tray with silver & golden fish
    draw_ellipse(c, 50, 44, 6, 3, hex_c("#cbd5e0"))
    c.rect(46, 43, 5, 2, hex_c("#63b3ed"))
    c.rect(50, 44, 5, 2, hex_c("#f6ad55"))

    # Right corner woven rope coil + hanging fish drying rack
    c.rect(76, 44, 12, 13, OL)
    c.rect(77, 45, 10, 11, hex_c("#382311"))
    c.rect(77, 45, 10, 2, wood_hi)
    # 2 hanging dried fish on right rack
    for fx in (79, 83):
        c.rect(fx, 47, 2, 5, hex_c("#cbd5e0"))
        c.put(fx, 51, hex_c("#718096"))
        c.put(fx + 1, 48, hex_c("#2d3748"))
    # Coiled nautical rope beside stairs
    draw_ellipse(c, 79, 59, 4, 2, OL)
    draw_ellipse(c, 79, 59, 3, 1, wood_pale)

    # Teal & Cream Striped Coastal Awning over Counter
    for y in range(25, 34):
        for x in range(12, 84):
            band = ((x - 12) // 6) % 2
            col = stripe_teal if band == 0 else stripe_cream
            if y == 25 or y == 33:
                col = OL
            elif y >= 31:
                col = roof_dark if band == 0 else hex_c("#e2d9c5")
            c.put(x, y, col)
    c.rect(12, 25, 1, 9, OL)
    c.rect(83, 25, 1, 9, OL)

    # Pitched Sea-Slate Gabled Roof
    for row in range(20):
        inset = max(0, (19 - row) * 1)
        x0 = 6 + inset
        x1 = W - 6 - inset
        y = 6 + row
        c.rect(x0 - 1, y, x1 - x0 + 2, 1, OL)
        for x in range(x0, x1):
            shingle = ((x // 4) + (row // 3)) % 3
            col = roof_light if shingle == 0 else (roof_mid if shingle == 1 else roof_dark)
            if row <= 2:
                col = roof_hi
            elif row >= 17:
                col = roof_dark
            c.put(x, y, col)

    # Oak roof ridge beam & gables
    c.rect(24, 5, 48, 3, OL)
    c.rect(25, 6, 46, 1, wood_hi)

    # Golden Fish Emblem Signboard centered cleanly on Gable
    c.rect(36, 13, 24, 11, OL)
    c.rect(37, 14, 22, 9, wood_dark)
    c.rect(38, 15, 20, 7, hex_c("#3a2312"))
    # Carved fish emblem
    draw_ellipse(c, 49, 18, 5, 2, hex_c("#f6ad55"))
    c.rect(42, 17, 2, 3, hex_c("#dd6b20"))
    c.rect(47, 17, 4, 1, hex_c("#fef08a"))
    c.put(52, 18, OL)

    # Warm Harbor Lantern hanging from right roof corner
    c.rect(84, 25, 3, 2, hex_c("#2d3748"))
    c.rect(84, 27, 5, 6, OL)
    c.rect(85, 28, 3, 4, hex_c("#f6ad55"))
    c.put(86, 29, hex_c("#fefcbf"))

    # Cozy Wooden Lifebuoy hung on left pillar
    draw_ellipse(c, 18, 49, 4, 4, OL)
    draw_ellipse(c, 18, 49, 3, 3, hex_c("#e53e3e"))
    draw_ellipse(c, 18, 49, 1, 1, WHT)

    c.save("fisherman_dock.png")


def build_dock_boat() -> None:
    """Create 44x26 curved 16-bit wooden rowboat moored on Danau Selatan."""
    W, H = 44, 26
    c = Canvas(W, H)

    # Water ripples & shadow beneath hull
    draw_ellipse(c, 22, 19, 19, 5, hex_c("#082032", 95))
    c.rect(4, 21, 12, 1, hex_c("#90cdf4", 180))
    c.rect(26, 22, 14, 1, hex_c("#bee3f8", 180))

    # Sleek cedar rowboat hull facing RIGHT
    for yy in range(6, 21):
        dy = yy - 13
        half_len = int(18 - (dy * dy) * 0.24)
        x0 = 21 - half_len
        x1 = 23 + half_len
        c.rect(x0 - 1, yy, x1 - x0 + 2, 1, OL)
        for xx in range(x0, x1):
            if yy <= 8 or yy >= 18:
                col = hex_c("#b7791f")
            elif xx < 12 or xx > 33:
                col = hex_c("#975a16")
            else:
                col = hex_c("#5c330c")
            c.put(xx, yy, col)

    # Gunwale bright timber highlight
    c.rect(7, 8, 30, 1, hex_c("#ecc94b"))
    c.rect(7, 17, 30, 1, hex_c("#d69e2e"))

    # Two seating benches & teal angler cushion
    c.rect(14, 9, 4, 8, OL)
    c.rect(15, 10, 2, 6, hex_c("#b7791f"))
    c.rect(25, 9, 4, 8, OL)
    c.rect(26, 10, 2, 6, hex_c("#319795"))
    c.put(26, 12, hex_c("#81e6d9"))

    # Crossed wooden oars resting inside boat
    for k in range(11):
        c.put(16 + k, 11 + k // 3, hex_c("#d69e2e"))
        c.put(17 + k, 15 - k // 3, hex_c("#b7791f"))
    c.rect(15, 10, 3, 2, hex_c("#ecc94b"))

    # Bow brass mooring ring & coiled rope
    c.put(37, 13, hex_c("#fef08a"))
    c.put(7, 13, hex_c("#f56565"))

    c.save("dock_boat.png")


def build_dock_details() -> None:
    """Create 64x32 (4x2 tiles of 16x16) pier bollards, pier lanterns, barrels, lotus pads & reeds."""
    c = Canvas(64, 32)
    T = 16

    def box(col: int, row: int):
        return col * T, row * T

    # (0,0): Mooring Bollard with coiled hemp rope
    ox, oy = box(0, 0)
    draw_ellipse(c, ox + 8, oy + 13, 4, 2, hex_c("#000000", 85))
    c.rect(ox + 5, oy + 4, 6, 10, OL)
    c.rect(ox + 6, oy + 5, 4, 8, hex_c("#8c5832"))
    c.rect(ox + 6, oy + 4, 4, 2, hex_c("#b7791f"))
    c.rect(ox + 5, oy + 9, 6, 2, hex_c("#ecc94b"))
    c.rect(ox + 5, oy + 11, 7, 2, hex_c("#d69e2e"))

    # (1,0): Harbor Timber Pier Lantern Post
    ox, oy = box(1, 0)
    draw_ellipse(c, ox + 8, oy + 14, 3, 2, hex_c("#000000", 80))
    c.rect(ox + 6, oy + 5, 4, 10, OL)
    c.rect(ox + 7, oy + 6, 2, 8, hex_c("#5c330c"))
    c.rect(ox + 4, oy + 1, 8, 6, OL)
    c.rect(ox + 5, oy + 2, 6, 4, hex_c("#f6ad55"))
    c.rect(ox + 6, oy + 3, 4, 2, hex_c("#fefcbf"))
    c.rect(ox + 5, oy + 1, 6, 1, hex_c("#285e61"))

    # (2,0): Fish Barrel with sticking Bamboo Rod & Silver Fish tail
    ox, oy = box(2, 0)
    draw_ellipse(c, ox + 8, oy + 13, 5, 2, hex_c("#000000", 85))
    c.rect(ox + 4, oy + 5, 8, 9, OL)
    c.rect(ox + 5, oy + 6, 6, 7, hex_c("#8c5832"))
    c.rect(ox + 5, oy + 7, 6, 1, hex_c("#4a5568"))
    c.rect(ox + 5, oy + 11, 6, 1, hex_c("#4a5568"))
    c.rect(ox + 6, oy + 3, 2, 3, hex_c("#cbd5e0"))
    for k in range(5):
        c.put(ox + 9 + k // 2, oy + 5 - k, hex_c("#ecc94b"))

    # (3,0): Angler Pier Signboard
    ox, oy = box(3, 0)
    c.rect(ox + 7, oy + 8, 2, 6, OL)
    c.rect(ox + 3, oy + 3, 10, 6, OL)
    c.rect(ox + 4, oy + 4, 8, 4, hex_c("#8c5832"))
    c.rect(ox + 6, oy + 5, 4, 2, hex_c("#f6ad55"))

    # (0,1): Pink Lotus & Lilypad
    ox, oy = box(0, 1)
    draw_ellipse(c, ox + 8, oy + 9, 5, 4, hex_c("#1c4a38"))
    draw_ellipse(c, ox + 8, oy + 9, 4, 3, hex_c("#38a169"))
    c.put(ox + 10, oy + 10, hex_c("#1a4d78"))  # leaf notch
    c.rect(ox + 6, oy + 6, 4, 3, hex_c("#f687b3"))
    c.rect(ox + 7, oy + 5, 2, 2, hex_c("#fef08a"))

    # (1,1): Twin Lilypads
    ox, oy = box(1, 1)
    draw_ellipse(c, ox + 6, oy + 8, 4, 3, hex_c("#2f855a"))
    draw_ellipse(c, ox + 11, oy + 11, 3, 2, hex_c("#48bb78"))
    c.put(ox + 7, oy + 7, hex_c("#9ae6b4"))

    # (2,1): Lakeside Cattail Reeds A
    ox, oy = box(2, 1)
    for rx, h, top_col in ((4, 9, "#744210"), (7, 11, "#975a16"), (11, 8, "#38a169")):
        c.rect(ox + rx, oy + 14 - h, 1, h, hex_c("#2f855a"))
        c.rect(ox + rx - 1, oy + 13 - h, 3, 2, hex_c(top_col))

    # (3,1): Lakeside Cattail Reeds B
    ox, oy = box(3, 1)
    for rx, h, top_col in ((5, 10, "#975a16"), (9, 8, "#2f855a"), (12, 11, "#744210")):
        c.rect(ox + rx, oy + 14 - h, 1, h, hex_c("#38a169"))
        if rx != 9:
            c.rect(ox + rx - 1, oy + 13 - h, 3, 3, hex_c(top_col))

    c.save("dock_details.png")


if __name__ == "__main__":
    build_fisherman_dock()
    build_dock_boat()
    build_dock_details()
    print("Generated fisherman_dock.png, dock_boat.png, and dock_details.png")
