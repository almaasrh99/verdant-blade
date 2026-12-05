"""Build smooth anti-aliased 128x128 HD item icon atlas (1536x896, 12 cols x 7 rows = 84 unique icons)
from the 5 uploaded 4x4 JRPG icon sheets, with:
  - Smooth alpha unpremultiplication for both dark outlines and translucent outer magic glows
  - Targeted hollow-pocket clearing (watering can handles, bow/rod loops, necklace/ribbon/pot handles, bramble vines)
  - Auto-badged 5 unique HD seed packets (stamping mini HD crop emblems onto the blank seed pouch label)

Output:
  - public/assets/sprites/icons_hd.png (1536x896, 12 cols x 7 rows of 128x128)
"""
from __future__ import annotations

import os
from collections import deque
from typing import Dict, List, Set, Tuple

from scripts.build_npc_hd_256 import clean_cell_bg_smooth, unpremultiply_white_fringe
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8, clone_fr, find_row_split_x
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, read_bmp, write_png
from scripts.hd_character_rig import EMP

ICON_SIZE = 128
GRID_COLS = 12
GRID_ROWS = 7
OUT_ICONS_HD = os.path.join("public", "assets", "sprites", "icons_hd.png")

SHEET_BMPS: Dict[str, str] = {
    "s1": os.path.join(SCRATCH_DIR, "hd_icons_sheet1_gear.bmp"),
    "s2": os.path.join(SCRATCH_DIR, "hd_icons_sheet2_farm.bmp"),
    "s3": os.path.join(SCRATCH_DIR, "hd_icons_sheet3_food.bmp"),
    "s4": os.path.join(SCRATCH_DIR, "hd_icons_sheet4_fish_hunt.bmp"),
    "s5": os.path.join(SCRATCH_DIR, "hd_icons_sheet5_mats.bmp"),
}

# Icons that genuinely contain enclosed hollow background loops/handles (safe to clear enclosed #FFFFFF)
HOLLOW_POCKET_ICONS: Set[Tuple[str, int, int]] = {
    ("s1", 1, 2),  # hunter_bow (bowstring & arrow gaps)
    ("s1", 2, 1),  # verdant_charm (necklace cord loop)
    ("s1", 2, 2),  # wolf_fang_charm (ribbon bow loops)
    ("s2", 0, 3),  # fishing_rod (line & rod gap)
    ("s2", 1, 0),  # cheap_watering_can (top & side handles + spout)
    ("s2", 1, 1),  # sturdy_watering_can (top & side handles + spout)
    ("s2", 1, 2),  # seasoned_watering_can (top & side handles + spout)
    ("s3", 2, 0),  # cheese_fondue (skillet handle)
    ("s3", 2, 1),  # mountain_stew (left & right iron pot handles)
    ("s5", 0, 3),  # scrap_metal (cutout/bolt gaps)
    ("s5", 1, 2),  # bramble_core (thorny vine loops around heart)
}

# Icons with soft outer glowing auras / steam wisps fading into #FFFFFF (convert white-blend to real translucent alpha!)
GLOW_AURA_ICONS: Set[Tuple[str, int, int]] = {
    ("s1", 2, 1),  # verdant_charm (green leaf glow)
    ("s2", 2, 2),  # moonblossom (pastel cyan sparkles & glow)
    ("s2", 3, 0),  # fire_pepper (warm orange-gold glow & sparkles)
    ("s3", 0, 1),  # moon_elixir (lavender-cyan outer glow)
    ("s3", 1, 0),  # turnip_soup (soft white steam wisps)
    ("s3", 1, 1),  # pumpkin_stew (soft white steam wisps)
    ("s3", 2, 0),  # cheese_fondue (soft steam)
    ("s5", 2, 2),  # poison_powder (violet glowing spores)
    ("s5", 2, 3),  # wind_feather (soft cyan wind aura & swirls)
    ("s5", 3, 1),  # bonus gold coins (sparkle glow)
    ("s5", 3, 3),  # bonus rune crystal (cyan glow)
}


def clear_hollow_pockets(cell: Frame) -> None:
    """Clear enclosed near-white #FFFFFF background holes inside handles, bows, necklaces, and vine loops."""
    ch, cw = len(cell), len(cell[0])
    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx]:
                continue
            r, g, b, a = cell[sy][sx]
            if not (a > 0 and r >= 232 and g >= 232 and b >= 232 and (max(r, g, b) - min(r, g, b)) <= 18):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                rr, gg, bb, _ = cell[y][x]
                if rr >= 245 and gg >= 245 and bb >= 245 and (max(rr, gg, bb) - min(rr, gg, bb)) <= 8:
                    pure_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx]:
                        nr, ng, nb, na = cell[ny][nx]
                        if na > 0 and nr >= 232 and ng >= 232 and nb >= 232 and (max(nr, ng, nb) - min(nr, ng, nb)) <= 18:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) >= 12 and (pure_cnt / len(comp)) >= 0.25:
                for x, y in comp:
                    cell[y][x] = EMP


def unpremultiply_outer_glow(cell: Frame) -> None:
    """Convert soft colored outer glow halos and steam wisps (which faded into #FFFFFF) into true
    translucent RGBA so they radiate smoothly over dark RPG UI panels without any white pastel halo."""
    ch, cw = len(cell), len(cell[0])
    vis = [[False] * cw for _ in range(ch)]
    q: deque[Tuple[int, int]] = deque()

    def is_glow_candidate(px: RGBA) -> bool:
        r, g, b, a = px
        if a == 0:
            return False
        mx, mn = max(r, g, b), min(r, g, b)
        # Soft pastel halo or delicate steam blended with white background (stops strictly at dark outlines mx<=160 or rich solid cores mn<145)
        return mx >= 205 and mn >= 145

    # Seed ONLY from pixels touching transparent outer background (so internal bright gems/highlights are 100% protected!)
    for y in range(ch):
        for x in range(cw):
            if cell[y][x][3] == 0 or not is_glow_candidate(cell[y][x]):
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < cw and 0 <= ny < ch and cell[ny][nx][3] == 0:
                    vis[y][x] = True
                    q.append((x, y))
                    break

    glow_pts: List[Tuple[int, int]] = []
    while q:
        x, y = q.popleft()
        glow_pts.append((x, y))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx] and is_glow_candidate(cell[ny][nx]):
                vis[ny][nx] = True
                q.append((nx, ny))

    for x, y in glow_pts:
        r, g, b, a = cell[y][x]
        # Distance from pure white (255,255,255) = true foreground glow opacity
        dist_w = max(255 - r, 255 - g, 255 - b) / 255.0
        # Slight lift so subtle colored glows & steam read crisply on dark wood UI
        na = min(1.0, dist_w * 1.65)
        if na < 0.04:
            cell[y][x] = EMP
        else:
            denom = max(na, 0.20)
            nr = _clamp8((r - 255.0 * (1.0 - na)) / denom)
            ng = _clamp8((g - 255.0 * (1.0 - na)) / denom)
            nb = _clamp8((b - 255.0 * (1.0 - na)) / denom)
            cell[y][x] = (nr, ng, nb, _clamp8(na * a))


def fit_icon_128(cell: Frame, pad_px: int = 6) -> Frame:
    """High-quality supersampled area-average downscale onto 128x128 centered with crisp margins."""
    ch, cw = len(cell), len(cell[0])
    # Compute tight bbox using alpha >= 48 (so faint outer glow doesn't shrink the main icon, while still preserving glow!)
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 48]
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 48]
    out: Frame = [[EMP] * ICON_SIZE for _ in range(ICON_SIZE)]
    if not pts_x:
        return out

    # Include any faint glow up to 10px beyond solid bbox
    all_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 8]
    all_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 8]
    x0 = max(0, max(min(all_x), min(pts_x) - 10))
    x1 = min(cw - 1, min(max(all_x), max(pts_x) + 10))
    y0 = max(0, max(min(all_y), min(pts_y) - 10))
    y1 = min(ch - 1, min(max(all_y), max(pts_y) + 10))
    bw = x1 - x0 + 1
    bh = y1 - y0 + 1

    avail = ICON_SIZE - pad_px * 2
    scale = min(avail / bw, avail / bh)
    dw = max(1, round(bw * scale))
    dh = max(1, round(bh * scale))
    ox = (ICON_SIZE - dw) // 2
    oy = (ICON_SIZE - dh) // 2

    # 2x2 supersampled bilinear area filter for ultra-clean 256->128 downscale
    inv_s = 1.0 / scale
    sub_offsets = (0.25, 0.75)
    for dy in range(dh):
        ty = oy + dy
        for dx in range(dw):
            tx = ox + dx
            a_acc = r_acc = g_acc = b_acc = 0.0
            for sy_off in sub_offsets:
                sy = y0 + (dy + sy_off) * inv_s - 0.5
                iy0 = max(0, min(ch - 1, int(sy)))
                iy1 = min(ch - 1, iy0 + 1)
                fy = max(0.0, min(1.0, sy - iy0))
                row0, row1 = cell[iy0], cell[iy1]
                wy0, wy1 = 1.0 - fy, fy
                for sx_off in sub_offsets:
                    sx = x0 + (dx + sx_off) * inv_s - 0.5
                    ix0 = max(0, min(cw - 1, int(sx)))
                    ix1 = min(cw - 1, ix0 + 1)
                    fx = max(0.0, min(1.0, sx - ix0))
                    wx0, wx1 = 1.0 - fx, fx
                    p00, p10 = row0[ix0], row0[ix1]
                    p01, p11 = row1[ix0], row1[ix1]
                    w00, w10, w01, w11 = wx0 * wy0, wx1 * wy0, wx0 * wy1, wx1 * wy1
                    a_s = p00[3] * w00 + p10[3] * w10 + p01[3] * w01 + p11[3] * w11
                    if a_s <= 0.0:
                        continue
                    a_acc += a_s
                    r_acc += p00[0] * p00[3] * w00 + p10[0] * p10[3] * w10 + p01[0] * p01[3] * w01 + p11[0] * p11[3] * w11
                    g_acc += p00[1] * p00[3] * w00 + p10[1] * p10[3] * w10 + p01[1] * p01[3] * w01 + p11[1] * p11[3] * w11
                    b_acc += p00[2] * p00[3] * w00 + p10[2] * p10[3] * w10 + p01[2] * p01[3] * w01 + p11[2] * p11[3] * w11
            a_avg = a_acc * 0.25
            if a_avg < 4.0:
                continue
            out[ty][tx] = (
                _clamp8(r_acc / a_acc),
                _clamp8(g_acc / a_acc),
                _clamp8(b_acc / a_acc),
                _clamp8(a_avg),
            )
    return out


def compose_seed_pouch_128(base_pouch: Frame, crop_icon: Frame) -> Frame:
    """Stamp a crisp mini HD crop emblem directly onto the blank tan front label of the Base Seed Pouch."""
    out = clone_fr(base_pouch)
    # Find tight solid bbox of crop_icon (alpha >= 96)
    pts_x = [x for y in range(ICON_SIZE) for x in range(ICON_SIZE) if crop_icon[y][x][3] >= 96]
    pts_y = [y for y in range(ICON_SIZE) for x in range(ICON_SIZE) if crop_icon[y][x][3] >= 96]
    if not pts_x:
        return out
    cx0, cx1 = min(pts_x), max(pts_x)
    cy0, cy1 = min(pts_y), max(pts_y)
    bw, bh = cx1 - cx0 + 1, cy1 - cy0 + 1

    # Blank tan label patch sits nicely centered at (54, 86) with usable space ~38x34px
    max_w, max_h = 38.0, 34.0
    sc = min(max_w / bw, max_h / bh)
    dw, dh = max(1, round(bw * sc)), max(1, round(bh * sc))
    ox = round(54 - dw * 0.5)
    oy = round(87 - dh * 0.5)

    inv_s = 1.0 / sc
    for dy in range(dh):
        ty = oy + dy
        if not (0 <= ty < ICON_SIZE):
            continue
        sy = cy0 + (dy + 0.5) * inv_s - 0.5
        iy0 = max(0, min(ICON_SIZE - 1, int(sy)))
        iy1 = min(ICON_SIZE - 1, iy0 + 1)
        fy = max(0.0, min(1.0, sy - iy0))
        row0, row1 = crop_icon[iy0], crop_icon[iy1]
        wy0, wy1 = 1.0 - fy, fy
        for dx in range(dw):
            tx = ox + dx
            if not (0 <= tx < ICON_SIZE):
                continue
            sx = cx0 + (dx + 0.5) * inv_s - 0.5
            ix0 = max(0, min(ICON_SIZE - 1, int(sx)))
            ix1 = min(ICON_SIZE - 1, ix0 + 1)
            fx = max(0.0, min(1.0, sx - ix0))
            wx0, wx1 = 1.0 - fx, fx
            p00, p10 = row0[ix0], row0[ix1]
            p01, p11 = row1[ix0], row1[ix1]
            w00, w10, w01, w11 = wx0 * wy0, wx1 * wy0, wx0 * wy1, wx1 * wy1
            a_s = p00[3] * w00 + p10[3] * w10 + p01[3] * w01 + p11[3] * w11
            if a_s < 16.0:
                continue
            sr = (p00[0] * p00[3] * w00 + p10[0] * p10[3] * w10 + p01[0] * p01[3] * w01 + p11[0] * p11[3] * w11) / a_s
            sg = (p00[1] * p00[3] * w00 + p10[1] * p10[3] * w10 + p01[1] * p01[3] * w01 + p11[1] * p11[3] * w11) / a_s
            sb = (p00[2] * p00[3] * w00 + p10[2] * p10[3] * w10 + p01[2] * p01[3] * w01 + p11[2] * p11[3] * w11) / a_s
            af = min(1.0, a_s / 255.0)
            dr, dg, db, da = out[ty][tx]
            out[ty][tx] = (
                _clamp8(sr * af + dr * (1.0 - af)),
                _clamp8(sg * af + dg * (1.0 - af)),
                _clamp8(sb * af + db * (1.0 - af)),
                max(da, _clamp8(a_s)),
            )
    return out


def load_4x4_icon_sheet(sheet_key: str) -> List[List[Frame]]:
    w, h, grid = read_bmp(SHEET_BMPS[sheet_key])
    ys = [
        0,
        find_split_y(grid, w, h, h // 4),
        find_split_y(grid, w, h, h // 2),
        find_split_y(grid, w, h, (3 * h) // 4),
        h,
    ]
    out_4x4: List[List[Frame]] = []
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
            if (sheet_key, r, c) in HOLLOW_POCKET_ICONS:
                clear_hollow_pockets(cell)
            if (sheet_key, r, c) in GLOW_AURA_ICONS:
                unpremultiply_outer_glow(cell)
            unpremultiply_white_fringe(cell, passes=3)
            row_list.append(fit_icon_128(cell, pad_px=6))
        out_4x4.append(row_list)
    print(f"Processed icon sheet {sheet_key} (16 smooth 128x128 icons)")
    return out_4x4


def build_icons_hd() -> None:
    sheets = {k: load_4x4_icon_sheet(k) for k in ("s1", "s2", "s3", "s4", "s5")}

    def get(sk: str, r: int, c: int) -> Frame:
        return sheets[sk][r][c]

    # Auto-badge 5 unique seed packets from Base Seed Pouch (s2 3,1) + 5 HD Crops!
    base_seed = get("s2", 3, 1)
    seed_turnip = compose_seed_pouch_128(base_seed, get("s2", 2, 0))
    seed_strawberry = compose_seed_pouch_128(base_seed, get("s2", 2, 1))
    seed_moonblossom = compose_seed_pouch_128(base_seed, get("s2", 2, 2))
    seed_pumpkin = compose_seed_pouch_128(base_seed, get("s2", 2, 3))
    seed_fire_pepper = compose_seed_pouch_128(base_seed, get("s2", 3, 0))

    # Exact 12x7 atlas mapping (preserving all 65 legacy slots 0,0..5,4 + adding 16 newly-unique items + 3 bonus UI icons = 84/84!)
    atlas: List[List[Frame]] = [
        # Row 0 (cols 0..11)
        [
            get("s1", 0, 0),  # (0, 0) broad_short_sword
            get("s1", 0, 2),  # (0, 1) claymore_long_sword
            get("s1", 0, 1),  # (0, 2) iron_spear
            get("s1", 0, 3),  # (0, 3) twin_fangs_dual
            get("s1", 1, 0),  # (0, 4) rune_staff
            get("s1", 1, 3),  # (0, 5) wooden_shield
            get("s2", 0, 0),  # (0, 6) cheap_hoe
            get("s2", 1, 0),  # (0, 7) cheap_watering_can
            get("s2", 1, 3),  # (0, 8) fertilizer
            seed_turnip,      # (0, 9) turnip_seed (badged!)
            get("s2", 2, 0),  # (0,10) turnip
            get("s2", 2, 1),  # (0,11) strawberry
        ],
        # Row 1 (cols 0..11)
        [
            get("s2", 2, 2),  # (1, 0) moonblossom
            get("s2", 2, 3),  # (1, 1) pumpkin
            get("s2", 3, 0),  # (1, 2) fire_pepper
            get("s5", 0, 0),  # (1, 3) iron_ore
            get("s5", 1, 0),  # (1, 4) fire_crystal
            get("s5", 2, 2),  # (1, 5) poison_powder
            get("s5", 2, 3),  # (1, 6) wind_feather
            get("s5", 1, 3),  # (1, 7) water_dew
            get("s5", 3, 0),  # (1, 8) monster_fang
            get("s5", 2, 0),  # (1, 9) wood
            get("s5", 1, 2),  # (1,10) bramble_core
            get("s5", 0, 3),  # (1,11) scrap_metal
        ],
        # Row 2 (cols 0..11)
        [
            get("s3", 1, 0),  # (2, 0) turnip_soup
            get("s3", 1, 3),  # (2, 1) berry_tart
            get("s3", 0, 0),  # (2, 2) herb_potion
            get("s1", 2, 1),  # (2, 3) verdant_charm
            get("s1", 2, 3),  # (2, 4) scroll_dash_slash
            get("s1", 3, 0),  # (2, 5) scroll_whirlwind
            get("s1", 3, 1),  # (2, 6) scroll_fireball
            get("s1", 3, 2),  # (2, 7) scroll_heal
            get("s2", 3, 2),  # (2, 8) fresh_milk
            get("s2", 3, 3),  # (2, 9) farm_egg
            get("s3", 3, 2),  # (2,10) soft_wool
            get("s3", 3, 3),  # (2,11) animal_feed
        ],
        # Row 3 (cols 0..11)
        [
            get("s5", 0, 1),  # (3, 0) cobalt_ore
            get("s5", 1, 1),  # (3, 1) ancient_amber
            get("s4", 3, 1),  # (3, 2) wolf_pelt
            get("s4", 3, 3),  # (3, 3) spore_cap
            get("s4", 3, 2),  # (3, 4) alpha_fang_relic
            get("s5", 2, 1),  # (3, 5) pine_resin
            get("s1", 1, 1),  # (3, 6) cobalt_blade
            get("s1", 2, 2),  # (3, 7) wolf_fang_charm
            get("s3", 2, 1),  # (3, 8) mountain_stew
            get("s3", 0, 2),  # (3, 9) forest_tonic
            get("s2", 0, 3),  # (3,10) fishing_rod
            get("s1", 1, 2),  # (3,11) hunter_bow
        ],
        # Row 4 (cols 0..11)
        [
            get("s4", 0, 0),  # (4, 0) river_carp
            get("s4", 0, 1),  # (4, 1) silver_minnow
            get("s4", 0, 2),  # (4, 2) emerald_perch
            get("s4", 0, 3),  # (4, 3) golden_koi
            get("s4", 1, 0),  # (4, 4) moss_catfish
            get("s4", 1, 1),  # (4, 5) shadow_eel
            get("s4", 1, 2),  # (4, 6) alpine_trout
            get("s4", 1, 3),  # (4, 7) glacier_salmon
            get("s4", 2, 0),  # (4, 8) wild_meat
            get("s4", 2, 1),  # (4, 9) boar_cut
            get("s4", 2, 2),  # (4,10) stag_antler
            get("s4", 2, 3),  # (4,11) alpine_horn
        ],
        # Row 5 (cols 0..11)
        [
            get("s4", 3, 0),  # (5, 0) boar_tusk
            get("s3", 2, 2),  # (5, 1) grilled_fish
            get("s3", 2, 3),  # (5, 2) koi_sashimi
            get("s3", 3, 0),  # (5, 3) venison_skewer
            get("s3", 3, 1),  # (5, 4) glacier_steak
            get("s1", 2, 0),  # (5, 5) iron_shield (NEW UNIQUE!)
            get("s2", 0, 1),  # (5, 6) sturdy_hoe (NEW UNIQUE!)
            get("s2", 0, 2),  # (5, 7) seasoned_hoe (NEW UNIQUE!)
            get("s2", 1, 1),  # (5, 8) sturdy_watering_can (NEW UNIQUE!)
            get("s2", 1, 2),  # (5, 9) seasoned_watering_can (NEW UNIQUE!)
            seed_strawberry,  # (5,10) strawberry_seed (NEW UNIQUE!)
            seed_moonblossom, # (5,11) moonblossom_seed (NEW UNIQUE!)
        ],
        # Row 6 (cols 0..11) — Brand-new row completing 81 unique items + 3 bonus UI icons!
        [
            seed_pumpkin,     # (6, 0) pumpkin_seed (NEW UNIQUE!)
            seed_fire_pepper, # (6, 1) fire_pepper_seed (NEW UNIQUE!)
            get("s5", 0, 2),  # (6, 2) stone / Rune Stone (NEW UNIQUE!)
            get("s3", 0, 3),  # (6, 3) failed_dish (NEW UNIQUE!)
            get("s3", 1, 1),  # (6, 4) pumpkin_stew (NEW UNIQUE!)
            get("s3", 1, 2),  # (6, 5) pepper_roast (NEW UNIQUE!)
            get("s3", 2, 0),  # (6, 6) cheese_fondue (NEW UNIQUE!)
            get("s3", 0, 1),  # (6, 7) moon_elixir (NEW UNIQUE!)
            get("s1", 3, 3),  # (6, 8) scroll_earth_spike (NEW UNIQUE!)
            get("s5", 3, 1),  # (6, 9) bonus Gold Coins
            get("s5", 3, 2),  # (6,10) bonus Heart Crystal
            get("s5", 3, 3),  # (6,11) bonus Rune Crystal
        ],
    ]

    # Save 1536x896 icons_hd.png
    W, H = GRID_COLS * ICON_SIZE, GRID_ROWS * ICON_SIZE
    buf = bytearray(W * H * 4)
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            fr = atlas[r][c]
            for y in range(ICON_SIZE):
                row_off = ((r * ICON_SIZE + y) * W + c * ICON_SIZE) * 4
                row_fr = fr[y]
                for x in range(ICON_SIZE):
                    px = row_fr[x]
                    i = row_off + x * 4
                    buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = px[0], px[1], px[2], px[3]
    write_png(OUT_ICONS_HD, W, H, bytes(buf))
    print(f"Wrote smooth HD {OUT_ICONS_HD} ({W}x{H}, {GRID_COLS}x{GRID_ROWS} = {GRID_COLS * GRID_ROWS} icons of {ICON_SIZE}x{ICON_SIZE})")

    # Render dark RPG inventory-slot diagnostic preview (64x64 per slot -> 768x448) so any white halo/pocket jumps out!
    slot_bg = (36, 25, 19)
    slot_border = (96, 68, 46)
    sz = 64
    dw, dh = GRID_COLS * sz, GRID_ROWS * sz
    dbuf = bytearray(dw * dh * 4)
    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            fr = atlas[r][c]
            for y in range(sz):
                ro = (r * sz + y) * dw * 4 + c * sz * 4
                for x in range(sz):
                    is_b = x == 0 or y == 0 or x == sz - 1 or y == sz - 1
                    br, bg_, bb = slot_border if is_b else slot_bg
                    rv, gv, bv, av = fr[y * 2][x * 2]
                    af = av / 255.0
                    i = ro + x * 4
                    dbuf[i] = int(rv * af + br * (1.0 - af))
                    dbuf[i + 1] = int(gv * af + bg_ * (1.0 - af))
                    dbuf[i + 2] = int(bv * af + bb * (1.0 - af))
                    dbuf[i + 3] = 255
    write_png(os.path.join(SCRATCH_DIR, "diag_icons_hd_84_darkbg.png"), dw, dh, bytes(dbuf))
    print("Saved diag_icons_hd_84_darkbg.png")


if __name__ == "__main__":
    build_icons_hd()
