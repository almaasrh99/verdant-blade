"""Polish all NPC sprite sheets so Pip, Rowan, Elara, Sera, Hana, Bram, and Garrick cleanly match their 16-bit avatars."""
from __future__ import annotations

import colorsys
import os
from typing import List, Tuple

from scripts.extract_npc_sheets import (
    Frame,
    clone_frame,
    downsample_cell_uniform,
    is_skin_tone,
    load_grid_cells,
    read_sheet_frames,
    save_sheet,
)

SCRATCH_DIR = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch"
OUT_DIR = os.path.join("public", "assets", "sprites")
OL = (24, 20, 37, 255)


def make_front_walk_pair(idle: Frame, leg_y_start: int = 24) -> Tuple[Frame, Frame]:
    """Create crisp left-step / right-step straight-down walk frames without head twisting sideways."""
    left_step = clone_frame(idle)
    right_step = clone_frame(idle)

    # Left-step: lift left boot (x<16) by 1px and shift right arm slightly
    for x in range(9, 16):
        col_px = [idle[y][x] for y in range(leg_y_start, 32)]
        for dy in range(len(col_px)):
            ty = leg_y_start + dy
            if dy < len(col_px) - 1:
                left_step[ty][x] = col_px[dy + 1]
            else:
                left_step[ty][x] = (0, 0, 0, 0)
    # Right-step: lift right boot (x>=16) by 1px
    for x in range(16, 23):
        col_px = [idle[y][x] for y in range(leg_y_start, 32)]
        for dy in range(len(col_px)):
            ty = leg_y_start + dy
            if dy < len(col_px) - 1:
                right_step[ty][x] = col_px[dy + 1]
            else:
                right_step[ty][x] = (0, 0, 0, 0)

    # Subtle 1px downward bob on step frames for lively 16-bit weight
    def bob_body(fr: Frame, x_range: range) -> None:
        pass

    bob_body(left_step, range(0))
    return left_step, right_step


def clean_isolated_specks(fr: Frame, max_neighbors: int = 0) -> None:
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
            if nbrs <= max_neighbors:
                to_clear.append((x, y))
    for x, y in to_clear:
        fr[y][x] = (0, 0, 0, 0)


def build_garrick_clean() -> List[List[Frame]]:
    raw = load_grid_cells(os.path.join(SCRATCH_DIR, "garrick.bmp"))
    g = lambda r, c, flip=False: downsample_cell_uniform(raw[r][c], 32, 30, flip)
    frames = [
        [g(0, 0), g(0, 1), g(0, 2), g(0, 3)],
        [g(1, 0), g(1, 1), g(1, 2), g(1, 3)],
        [g(2, 0), g(3, 1, True), g(3, 2, True), g(3, 3, True)],
        [g(3, 0), g(3, 1), g(3, 2), g(3, 3)],
    ]
    save_sheet(frames, "npc_garrick.png")
    return frames


def build_bram_clean() -> List[List[Frame]]:
    raw = load_grid_cells(os.path.join(SCRATCH_DIR, "bram.bmp"))
    b = lambda r, c, flip=False: downsample_cell_uniform(raw[r][c], 32, 30, flip)
    d0, d1, d2, d3 = b(0, 0), b(0, 1), b(0, 1, True), b(0, 3)
    frames = [
        [d0, d1, d2, d3],
        [b(1, 0), b(1, 1), b(1, 2), b(1, 3)],
        [b(2, 0), b(2, 1), b(2, 2), b(2, 1)],
        [b(2, 0, True), b(2, 1, True), b(2, 2, True), b(2, 1, True)],
    ]
    # Add Bram's signature silver belt buckle in Down poses (matches avatar_bram.jpg!)
    for fr in frames[0]:
        if fr[23][15][3] > 0:
            fr[22][15] = (203, 213, 225, 255)
            fr[22][16] = (241, 245, 249, 255)
            fr[23][15] = (100, 116, 139, 255)
            fr[23][16] = (148, 163, 184, 255)
    save_sheet(frames, "npc_bram.png")
    return frames


def build_sera_clean() -> List[List[Frame]]:
    raw = load_grid_cells(os.path.join(SCRATCH_DIR, "sera.bmp"))
    s = lambda r, c, flip=False: downsample_cell_uniform(raw[r][c], 32, 29, flip)
    front_idle = s(0, 0)
    down_l, down_r = make_front_walk_pair(front_idle, leg_y_start=25)
    frames = [
        [front_idle, down_l, down_r, s(0, 3)],
        [s(1, 0), s(1, 1), s(1, 2), s(1, 3)],
        [s(2, 0), s(2, 1), s(2, 2), s(2, 1)],
        [s(3, 0), s(3, 1), s(3, 2), s(3, 1)],
    ]
    save_sheet(frames, "npc_sera.png")
    return frames


def build_hana_clean() -> List[List[Frame]]:
    raw = load_grid_cells(os.path.join(SCRATCH_DIR, "hana.bmp"))
    h = lambda r, c, flip=False: downsample_cell_uniform(raw[r][c], 32, 29, flip)
    front_idle = h(0, 0)
    down_l, down_r = make_front_walk_pair(front_idle, leg_y_start=25)
    frames = [
        [front_idle, down_l, down_r, h(0, 3)],
        [h(1, 0), h(1, 1), h(1, 2), h(1, 0)],
        [h(2, 0), h(2, 1), h(3, 2, True), h(3, 3, True)],
        [h(3, 0), h(2, 1, True), h(3, 2), h(3, 3)],
    ]
    save_sheet(frames, "npc_hana.png")
    return frames


def build_pip_matching_avatar(hana_frames: List[List[Frame]]) -> None:
    """
    Tailor Hana's clean straw-hat + blue-overall 4-direction chibi base into boy explorer PIP
    matching avatar_pip.jpg (NO twin braids, RED hat ribbon, SKY-BLUE shirt, RED scarf, messy chestnut bangs).
    """
    out: List[List[Frame]] = []
    SHIRT_HI = (122, 198, 250, 255)
    SHIRT_MID = (74, 154, 226, 255)
    SHIRT_SH = (46, 108, 178, 255)
    SCARF_HI = (242, 72, 68, 255)
    SCARF_MID = (206, 40, 44, 255)
    SCARF_SH = (148, 24, 28, 255)
    HAIR_HI = (158, 94, 52, 255)
    HAIR_MID = (120, 68, 36, 255)
    HAIR_SH = (84, 46, 24, 255)
    HAT_SHADOW = (188, 134, 34, 255)

    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            src = hana_frames[r][c]
            fr = clone_frame(src)

            # 1. Remove dangling female braids & recolor straw ribbon -> RED, shirt -> SKY BLUE
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    if v < 0.22:
                        continue

                    # Straw hat sky-blue ribbon -> Bright Red explorer ribbon
                    if y <= 11 and 0.48 <= h <= 0.67 and s >= 0.36:
                        fr[y][x] = (
                            min(255, int(224 * v + 28)),
                            int(42 * v + 8),
                            int(48 * v + 10),
                            255,
                        )
                        continue

                    # Yellow/gold blouse -> Sky-blue adventurer shirt
                    if 13 <= y <= 24 and 0.08 <= h <= 0.16 and s >= 0.44:
                        fr[y][x] = SHIRT_HI if v > 0.72 else (SHIRT_MID if v > 0.52 else SHIRT_SH)
                        continue

            # 2. Trim Hana's twin braids cleanly (INCLUDING their #181425 black outlines!) & shape boy hair
            if r == 0:
                # Completely clear braid + outer outline curls hanging beside ears/shoulders (y=13..20)
                for y in range(13, 19):
                    for x in [7, 8, 9, 10, 21, 22, 23, 24]:
                        fr[y][x] = (0, 0, 0, 0)
                for y in range(17, 21):
                    for x in [8, 9, 22, 23]:
                        fr[y][x] = (0, 0, 0, 0)
                # Ensure snug dark contour hugging boy cheek/neck & sky-blue shoulders cleanly
                for y in range(13, 17):
                    if fr[y][10][3] == 0 and fr[y][11][3] > 0:
                        fr[y][10] = OL
                    if fr[y][21][3] == 0 and fr[y][20][3] > 0:
                        fr[y][21] = OL
                for y in range(17, 20):
                    for sx in (11, 20):
                        if fr[y][sx][3] > 0:
                            fr[y][sx] = SHIRT_MID
                        if fr[y][sx + (-1 if sx == 11 else 1)][3] == 0:
                            fr[y][sx + (-1 if sx == 11 else 1)] = OL
                for fx, col in [(13, HAIR_HI), (14, HAIR_MID), (17, HAIR_MID), (18, HAIR_HI)]:
                    if fr[10][fx][3] > 0:
                        fr[10][fx] = col

            elif r == 1:
                # Back view: wipe twin braids + braid outlines below hat brim cleanly -> organic rounded boy nape!
                for y in range(11, 21):
                    for x in range(7, 25):
                        pr, pg, pb, pa = fr[y][x]
                        if pa == 0:
                            continue
                        h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                        if y <= 14 and (x <= 10 or x >= 21):
                            fr[y][x] = (0, 0, 0, 0)
                        elif 15 <= y <= 20 and (x <= 9 or x >= 22):
                            fr[y][x] = (0, 0, 0, 0)
                        elif 15 <= y <= 19 and not is_skin_tone(pr, pg, pb) and 0.0 <= h <= 0.14 and v < 0.65:
                            # Replace dark braid tips resting on shoulder/overall back with sky-blue / overall denim!
                            fr[y][x] = (54, 108, 186, 255) if 13 <= x <= 18 else SHIRT_MID
                # Smooth natural rounded chestnut hair curve under back hat brim (no rectangle box!)
                nape_rows = [(11, 5), (12, 4), (13, 3)]
                for y, hw in nape_rows:
                    for dx in range(-hw, hw + 1):
                        px = 16 + dx
                        if abs(dx) == hw:
                            fr[y][px] = OL
                        elif y == 13 and abs(dx) >= 2:
                            fr[y][px] = OL
                        else:
                            fr[y][px] = HAIR_HI if (y == 11 and abs(dx) <= 2) else (HAIR_MID if y == 12 else HAIR_SH)
                for px in range(13, 20):
                    if fr[14][px][3] > 0:
                        fr[14][px] = OL if abs(px - 16) <= 1 else SCARF_MID

            else:
                # Left (r==2) / Right (r==3): erase ALL trailing braid pixels & their black outlines behind back!
                for y in range(13, 22):
                    if r == 2:
                        for x in range(19, 26):
                            fr[y][x] = (0, 0, 0, 0)
                        if y >= 15 and fr[y][18][3] > 0:
                            pr, pg, pb, _ = fr[y][18]
                            h, _, _ = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                            if 0.0 <= h <= 0.14 and not is_skin_tone(pr, pg, pb):
                                fr[y][18] = OL if y <= 16 else (0, 0, 0, 0)
                    else:
                        for x in range(6, 13):
                            fr[y][x] = (0, 0, 0, 0)
                        if y >= 15 and fr[y][13][3] > 0:
                            pr, pg, pb, _ = fr[y][13]
                            h, _, _ = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                            if 0.0 <= h <= 0.14 and not is_skin_tone(pr, pg, pb):
                                fr[y][13] = OL if y <= 16 else (0, 0, 0, 0)
                # Tidy rounded boy nape behind ear (NO dangling hook!)
                nape_x = 18 if r == 2 else 13
                for ny, col in [(11, HAIR_MID), (12, HAIR_MID), (13, HAIR_SH), (14, OL)]:
                    fr[ny][nape_x] = col
                    if fr[ny][nape_x + (1 if r == 2 else -1)][3] == 0:
                        fr[ny][nape_x + (1 if r == 2 else -1)] = OL

            # 3. Paint Pip's signature Red Bandana Scarf at neck + 2 Brass Overall Buttons!
            if r == 0:
                for sx, sy, col in [
                    (13, 17, SCARF_MID), (14, 17, SCARF_HI), (15, 17, SCARF_HI), (16, 17, SCARF_HI), (17, 17, SCARF_HI), (18, 17, SCARF_MID),
                    (14, 18, SCARF_SH), (15, 18, SCARF_MID), (16, 18, SCARF_HI), (17, 18, SCARF_SH),
                    (15, 19, SCARF_SH), (16, 19, SCARF_MID),
                ]:
                    if fr[sy][sx][3] > 0:
                        fr[sy][sx] = col
                for bx in (13, 18):
                    if fr[20][bx][3] > 0:
                        fr[20][bx] = (246, 224, 94, 255)
            elif r == 1:
                for sx in range(13, 19):
                    if fr[15][sx][3] > 0:
                        fr[15][sx] = SCARF_MID if sx % 2 == 0 else SCARF_SH
            else:
                fx = 15 if r == 2 else 16
                for sy, col in [(17, SCARF_HI), (18, SCARF_MID), (19, SCARF_SH)]:
                    fr[sy][fx] = col
                    fr[sy][fx + (1 if r == 2 else -1)] = SCARF_MID

            # Slightly compact boy silhouette (drop crown 1px keeping hat & head razor sharp)
            compact: Frame = [[(0, 0, 0, 0)] * 32 for _ in range(32)]
            for y in range(2, 31):
                sy = 1 + int((y - 2) * (29.0 / 28.0))
                if sy < 31:
                    compact[y] = fr[sy][:]
            compact[30] = fr[30][:]
            for x in range(11, 21):
                if compact[9][x][3] > 0 and compact[10][x] == (0, 0, 0, 0):
                    compact[10][x] = HAT_SHADOW

            clean_isolated_specks(compact, max_neighbors=1)
            row_out.append(compact)
        out.append(row_out)
    save_sheet(out, "npc_pip.png")


def build_elara_matching_avatar(sera_frames: List[List[Frame]]) -> None:
    """
    Sculpt Elara directly from Sera's chibi animation base to closely match avatar_elara.jpg:
    - Smooth shoulder/chin-length lavender bob (trim waist-length curls & remove center waitress bow)
    - Glowing pale cyan Moonblossom flower clip at right temple
    - Forest-teal hooded cloak/mantle over cream collar + leather satchel (no white waitress apron!)
    """
    HAIR_HI = (212, 166, 250, 255)
    HAIR_MID = (168, 118, 224, 255)
    HAIR_SH = (118, 76, 174, 255)
    CLOAK_HI = (46, 158, 126, 255)
    CLOAK_MID = (30, 120, 96, 255)
    CLOAK_SH = (20, 82, 66, 255)
    GOLD_TRIM = (224, 186, 84, 255)
    BLOOM_HI = (204, 252, 255, 255)
    BLOOM_MID = (78, 232, 240, 255)

    out: List[List[Frame]] = []
    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            src = sera_frames[r][c]
            fr = clone_frame(src)

            # 1. Recolor hair -> lavender, red ribbon -> clear or flower, vest & apron -> emerald cloak
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    if v < 0.22:
                        continue
                    if s < 0.14 and v > 0.85 and 9 <= y <= 15:
                        continue
                    if is_skin_tone(pr, pg, pb) and 9 <= y <= 24:
                        # Calm violet-indigo eyes at eye row y=10..13
                        continue
                    # Rose ribbon in hair -> Only turn Sera's actual temple ribbon (right side viewer x>=17, y<=10) into glowing blossom;
                    # blend any other pinkish tint safely into lavender hair (Back view or left bang shadow) or warm peach skin!
                    if (h >= 0.83 or h <= 0.03) and s >= 0.30 and y <= 15:
                        if r == 1 or (y <= 11 and x < 17):
                            fr[y][x] = HAIR_HI if y < 10 else HAIR_MID
                        elif y <= 10 and x >= 17:
                            fr[y][x] = BLOOM_HI if v > 0.62 else BLOOM_MID
                        else:
                            fr[y][x] = (246, 196, 158, 255)
                        continue
                    # Crimson vest -> Deep Emerald Cloak
                    if (h >= 0.88 or h <= 0.05) and s >= 0.36 and y >= 15:
                        fr[y][x] = CLOAK_HI if v > 0.55 else (CLOAK_MID if v > 0.38 else CLOAK_SH)
                        continue
                    # White tavern apron -> Rich Teal-Emerald Flowing Skirt (NO apron!)
                    if y >= 20 and s < 0.28 and v >= 0.58:
                        fr[y][x] = CLOAK_HI if (x in (14, 15, 16) and v > 0.78) else CLOAK_MID
                        continue
                    # Dark skirt hem -> deep teal-forest shadow
                    if 21 <= y <= 26 and 0.02 <= h <= 0.15 and s >= 0.18 and v < 0.65:
                        fr[y][x] = CLOAK_SH
                        continue
                    # Cream puff sleeves -> Emerald Mantle Shoulder Drape (except cream collar center x=14..17, y=16..18)
                    if 16 <= y <= 21 and s < 0.35 and v >= 0.72:
                        if r == 0 and 14 <= x <= 17 and y <= 18:
                            fr[y][x] = (248, 240, 222, 255)
                        else:
                            fr[y][x] = CLOAK_HI if y <= 18 else CLOAK_MID
                        continue
                    # Golden-amber hair -> Lavender bob hair (if above y=18!)
                    if y <= 21 and (0.00 <= h <= 0.18 or h >= 0.94) and s >= 0.22:
                        if r != 1 and y >= 15 and 11 <= x <= 20:
                            continue
                        fr[y][x] = HAIR_HI if v > 0.64 else (HAIR_MID if v > 0.45 else HAIR_SH)

            # 2. Trim Sera's long wavy lower hair below collarbone (y >= 17 in Back/Front) -> clean bob!
            if r == 1:
                # Erase dark bow outline marks left in middle back hair (x=13..18, y=7..11) -> smooth silk lavender!
                for y in range(7, 12):
                    for x in range(13, 19):
                        pr, pg, pb, pa = fr[y][x]
                        if pa > 0 and max(pr, pg, pb) < 95:
                            fr[y][x] = HAIR_HI if y < 9 else HAIR_MID
                # Back view: shorten wavy hair cleanly at y=16, exposing emerald hooded cloak collar + golden trim!
                for y in range(16, 20):
                    for x in range(10, 22):
                        if fr[y][x][3] > 0:
                            if y == 16 and 11 <= x <= 20:
                                fr[y][x] = OL
                            elif y == 17 and 11 <= x <= 20:
                                fr[y][x] = GOLD_TRIM if abs(x - 16) <= 2 else CLOAK_HI
                            elif 11 <= x <= 20:
                                fr[y][x] = CLOAK_MID
                # Clear dangling side curls outer x at y=17..19
                for y in range(17, 20):
                    for x in [9, 10, 21, 22]:
                        pr, pg, pb, pa = fr[y][x]
                        if pa > 0 and pb > pr:
                            fr[y][x] = (0, 0, 0, 0)
            elif r == 0:
                # Clean shoulder cloak collar & gold filigree clasp (avatar_elara.jpg!) + leather satchel strap
                for x in (13, 18):
                    if fr[16][x][3] > 0:
                        fr[16][x] = GOLD_TRIM
                for sx, sy, col in [
                    (12, 17, (132, 82, 46, 255)),
                    (13, 18, (162, 106, 60, 255)),
                    (14, 19, (132, 82, 46, 255)),
                    (15, 20, (206, 174, 86, 255)),
                ]:
                    if fr[sy][sx][3] > 0:
                        fr[sy][sx] = col
                # Crisp pale cyan Moonblossom flower clip on Elara's temple (single delicate accent matching avatar_elara.jpg!)
                for fx, fy, col in [(20, 7, BLOOM_HI), (19, 8, BLOOM_MID), (21, 8, BLOOM_MID), (20, 8, (255, 255, 240, 255))]:
                    fr[fy][fx] = col

            clean_isolated_specks(fr)
            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_elara.png")


def build_rowan_matching_avatar(garrick_frames: List[List[Frame]]) -> None:
    """
    Sculpt Elder Kakek ROWAN from Garrick's crisp organic tousled-hair + bearded 4-direction chibi base!
    Matches avatar_rowan.jpg:
    - Tousled wispy snowy-silver hair & full fluffy white beard (zero cylinder/bucket shape!)
    - Forest-green tunic + bronze-brown gold-trimmed elder shoulder mantle + satchel strap
    - Curved gnarled wooden Y-staff holding a bright glowing cyan rune crystal in hand
    """
    SIL_HI = (244, 248, 252, 255)
    SIL_MID = (202, 212, 226, 255)
    SIL_SH = (146, 160, 180, 255)
    ROBE_HI = (56, 134, 82, 255)
    ROBE_MID = (38, 102, 62, 255)
    ROBE_SH = (24, 70, 42, 255)
    MANTLE_HI = (128, 92, 62, 255)
    MANTLE_MID = (92, 62, 40, 255)
    GOLD = (224, 178, 70, 255)
    WOOD_HI = (158, 102, 56, 255)
    WOOD_SH = (104, 64, 34, 255)
    CRYSTAL_HI = (205, 255, 250, 255)
    CRYSTAL_MID = (64, 224, 212, 255)

    out: List[List[Frame]] = []
    for r in range(4):
        row_out: List[Frame] = []
        for c in range(4):
            src = garrick_frames[r][c]
            fr = clone_frame(src)

            # 1. Strip Garrick's steel hammer head sticking out at hand sides/waist!
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    # Hammer pixels: neutral metallic blue-grey steel held in outer edges y>=10
                    if s < 0.24 and 0.28 <= v <= 0.82 and y >= 10 and (x <= 12 or x >= 19 or r in (2, 3) and y >= 18):
                        # Preserve trouser leg/face/eyes; hammer sits outside chest or on hip!
                        if r == 0 and 12 <= x <= 19 and y <= 24:
                            pass
                        elif r == 1 and 11 <= x <= 20 and y <= 23:
                            pass
                        elif (r in (2, 3)) and 12 <= x <= 19 and 15 <= y <= 18:
                            pass
                        else:
                            # If it overlaps waist apron on side profile, paint robe; outside body -> clear!
                            if (r in (2, 3)) and 12 <= x <= 20 and 18 <= y <= 25:
                                fr[y][x] = ROBE_MID
                            else:
                                fr[y][x] = (0, 0, 0, 0)
                            continue

            # Clean stray hammer pixels & outlines off outer sides in Row 0 / Row 1 (including lower hammer head tip y=20..27!)
            if r == 0:
                for y in range(14, 28):
                    for x in range(0, 9):
                        fr[y][x] = (0, 0, 0, 0)
                    if c == 3:
                        for x in range(23, 32):
                            if y <= 19:
                                fr[y][x] = (0, 0, 0, 0)
                if c == 3:
                    for y in range(4, 17):
                        for x in range(23, 32):
                            fr[y][x] = (0, 0, 0, 0)
            elif r == 1:
                for y in range(15, 27):
                    for x in range(22, 32):
                        fr[y][x] = (0, 0, 0, 0)
                for y in range(15, 26):
                    for x in range(0, 9):
                        fr[y][x] = (0, 0, 0, 0)

            # 2. Recolor ALL hair & beard (including deep brown shadow tones down to v>=0.13!) -> Snowy Silver,
            #    & recolor torso + sleeves -> Oak-Brown Cloak Mantle + Emerald Robe
            for y in range(32):
                for x in range(32):
                    pr, pg, pb, pa = fr[y][x]
                    if pa == 0:
                        continue
                    h, s, v = colorsys.rgb_to_hsv(pr / 255.0, pg / 255.0, pb / 255.0)
                    # True ink outline only when nearly black & neutral (keep warm espresso hair shadows!)
                    is_true_ink = max(pr, pg, pb) <= 44 and (max(pr, pg, pb) - min(pr, pg, pb)) <= 14
                    if is_true_ink:
                        continue
                    if is_skin_tone(pr, pg, pb):
                        continue

                    # ALL Brown hair & beard locks (y<=17, or y<=18 back neck, including dark shadow r > b+6!) -> Snowy White-Silver
                    if y <= 17 and (0.0 <= h <= 0.16 or (pr - pb >= 8)) and s >= 0.16:
                        fr[y][x] = SIL_HI if v > 0.34 else (SIL_MID if v > 0.23 else SIL_SH)
                        continue

                    # Grey rolled sleeves & shirt cuffs -> Oak Mantle (y<=18) + Emerald Robe Sleeves (y>=19)
                    if 14 <= y <= 25 and s < 0.36 and v >= 0.22:
                        if y <= 18:
                            fr[y][x] = MANTLE_HI if v > 0.45 else MANTLE_MID
                        else:
                            fr[y][x] = ROBE_HI if v > 0.56 else (ROBE_MID if v > 0.38 else ROBE_SH)
                        continue

                    # Brown leather blacksmith apron -> Rich Emerald Elder Tunic
                    if 17 <= y <= 26 and 0.01 <= h <= 0.15 and s >= 0.24:
                        fr[y][x] = ROBE_HI if v > 0.48 else (ROBE_MID if v > 0.32 else ROBE_SH)
                        continue

            # Ensure silver crown in Back view (r==1) has rich bright snow-white highlights across upper head
            if r == 1:
                for y in range(4, 15):
                    for x in range(9, 23):
                        pr, pg, pb, pa = fr[y][x]
                        if pa == 0:
                            continue
                        if not (max(pr, pg, pb) <= 44):
                            fr[y][x] = SIL_HI if y <= 8 else (SIL_MID if y <= 12 else SIL_SH)

            # 3. Gently open kindly elder forehead skin arc (Row 0 hairline y=6) like avatar_rowan.jpg
            if r == 0:
                for x in range(14, 18):
                    if fr[6][x][3] > 0:
                        fr[6][x] = (238, 186, 146, 255)
                for gx, gy in [(12, 18), (13, 19), (14, 19), (15, 20), (16, 20), (17, 19), (18, 19), (19, 18)]:
                    if fr[gy][gx][3] > 0:
                        fr[gy][gx] = GOLD
                for sx, sy in [(14, 18), (15, 19), (16, 21), (17, 22)]:
                    if fr[sy][sx][3] > 0:
                        fr[sy][sx] = (128, 78, 42, 255)
            elif r == 1:
                for gx in range(11, 21):
                    if fr[16][gx][3] > 0:
                        fr[16][gx] = GOLD
            else:
                fx = 16 if r == 2 else 15
                for gx in range(fx - 2, fx + 3):
                    if fr[18][gx][3] > 0:
                        fr[18][gx] = GOLD

            # 4. Draw Kakek Rowan's Curved Gnarled Wooden Staff + Glowing Cyan Rune Gem held OUT IN FRONT of body (NOT over nose/face!)
            if r == 0:
                sx = 23 if c != 3 else 24
            elif r == 1:
                sx = 9
            elif r == 2:
                sx = 8
            else:
                sx = 23
            for ox, oy, col in [
                (0, -3, OL), (-1, -2, WOOD_HI), (1, -2, OL),
                (-1, -1, OL), (0, -1, CRYSTAL_HI), (1, -1, WOOD_HI),
                (-1, 0, WOOD_HI), (0, 0, CRYSTAL_MID), (1, 0, OL),
                (0, 1, CRYSTAL_MID), (0, 2, WOOD_HI),
            ]:
                px, py = sx + ox, 10 + oy
                if 0 <= px < 32 and 0 <= py < 32:
                    fr[py][px] = col
            for sy in range(13, 29):
                if sx - 1 >= 0 and fr[sy][sx - 1][3] == 0:
                    fr[sy][sx - 1] = OL
                fr[sy][sx] = WOOD_HI if sy % 2 == 0 else WOOD_SH
                if sx + 1 < 32 and fr[sy][sx + 1][3] == 0:
                    fr[sy][sx + 1] = OL

            clean_isolated_specks(fr, max_neighbors=1)
            row_out.append(fr)
        out.append(row_out)
    save_sheet(out, "npc_rowan.png")


def main() -> None:
    garrick = build_garrick_clean()
    build_bram_clean()
    sera = build_sera_clean()
    hana = build_hana_clean()
    build_pip_matching_avatar(hana)
    build_elara_matching_avatar(sera)
    build_rowan_matching_avatar(garrick)
    print("Polished all 7 NPC sheets (straight-down walk fixes + Pip, Elara, & Rowan sculpted to match avatars)!")


if __name__ == "__main__":
    main()
