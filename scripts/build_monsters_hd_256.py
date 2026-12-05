"""Build smooth anti-aliased 256x256 HD regular dungeon monster spritesheet (6 cols x 8 rows = 1536x2048).

Columns per monster (all facing LEFT so flipX handles chasing right):
  0: Idle
  1: Move Stride A
  2: Move Stride B
  3: Telegraph / Attack Windup
  4: Unique Attack Strike / Cast
  5: Hurt Flash

Rows (matching src/data/monsters.ts spriteRow 0..7):
  0: emerald_slime
  1: goblin_raider
  2: ember_wisp
  3: gale_bat
  4: thorn_wolf
  5: spore_shroom
  6: moss_treant
  7: luna_moth
"""
from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Tuple

from scripts.build_animals_hd_256 import (
    fit_animal_cell_256,
    harmonize_animal_ink_256,
    make_hit_flash_256,
    shift_body_bob_256,
    strip_detached_faint_dust,
)
from scripts.build_icons_hd import unpremultiply_outer_glow
from scripts.build_npc_hd_256 import (
    HD_SIZE,
    clean_cell_bg_smooth,
    save_sheet_256,
    unpremultiply_white_fringe,
)
from scripts.build_user_asset_hd import SCRATCH_DIR, _clamp8, clone_fr, find_row_split_x
from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import read_bmp, write_png
from scripts.hd_character_rig import EMP

OUT_MONSTERS_PNG = os.path.join("public", "assets", "sprites", "monsters_hd.png")
MONSTER_FOOT_Y = 236


@dataclass(frozen=True)
class MonsterHdSpec:
    monster_id: str
    bmp_path: str
    target_w: int
    target_h: int
    world_size_px: float
    # Flip flags for raw 2x2 cells: (0,0), (0,1), (1,0), (1,1) -> so ALL poses face LEFT!
    flip_00: bool = False
    flip_01: bool = False
    flip_10: bool = False
    flip_11: bool = False
    # True for floating/flying monsters (ember_wisp, gale_bat, luna_moth)
    is_flying: bool = False
    # True if (1,0) is a dedicated Attack Windup frame (ember_wisp gold fireball charge)
    use_10_as_windup: bool = False
    # True if (0,1) is a dedicated Anticipation Squat frame (emerald_slime)
    use_01_as_windup: bool = False
    # True if monster has soft glowing FX/auras touching outer background
    has_outer_glow: bool = False
    # True if monster has dark legs/torso gaps that can trap pure #FFFFFF pockets
    clear_leg_pockets: bool = False


MONSTER_SPECS: List[MonsterHdSpec] = [
    MonsterHdSpec(
        monster_id="emerald_slime",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_0_emerald_slime.bmp"),
        target_w=192,
        target_h=176,
        world_size_px=24.0,
        flip_00=True,
        flip_01=True,
        flip_10=True,
        flip_11=True,
        use_01_as_windup=True,
    ),
    MonsterHdSpec(
        monster_id="goblin_raider",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_1_goblin_raider.bmp"),
        target_w=204,
        target_h=214,
        world_size_px=30.0,
        flip_00=True,
        flip_01=True,
        flip_10=False,
        flip_11=True,
        clear_leg_pockets=True,
    ),
    MonsterHdSpec(
        monster_id="ember_wisp",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_2_ember_wisp.bmp"),
        target_w=204,
        target_h=204,
        world_size_px=26.0,
        is_flying=True,
        use_10_as_windup=True,
        has_outer_glow=True,
    ),
    MonsterHdSpec(
        monster_id="gale_bat",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_3_gale_bat.bmp"),
        target_w=222,
        target_h=194,
        world_size_px=28.0,
        flip_00=True,
        is_flying=True,
        has_outer_glow=True,
    ),
    MonsterHdSpec(
        monster_id="thorn_wolf",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_4_thorn_wolf.bmp"),
        target_w=222,
        target_h=196,
        world_size_px=34.0,
        has_outer_glow=True,
        clear_leg_pockets=True,
    ),
    MonsterHdSpec(
        monster_id="spore_shroom",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_5_spore_shroom.bmp"),
        target_w=204,
        target_h=204,
        world_size_px=28.0,
        has_outer_glow=True,
        clear_leg_pockets=True,
    ),
    MonsterHdSpec(
        monster_id="moss_treant",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_6_moss_treant.bmp"),
        target_w=216,
        target_h=224,
        world_size_px=42.0,
        flip_00=True,
        flip_01=True,
        flip_10=False,
        flip_11=False,
        clear_leg_pockets=True,
    ),
    MonsterHdSpec(
        monster_id="luna_moth",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_mon_7_luna_moth.bmp"),
        target_w=216,
        target_h=210,
        world_size_px=32.0,
        is_flying=True,
        has_outer_glow=False,  # Keep luna_moth's bright pastel lunar orb & crescent markings vivid!
    ),
]


def clean_monster_pockets(cell: Frame, spec: MonsterHdSpec) -> None:
    """Clear trapped pure-white #FFFFFF background pockets between monster legs/arms without harming eyes or fur highlights."""
    if not spec.clear_leg_pockets:
        return
    ch, cw = len(cell), len(cell[0])
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] >= 128]
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] >= 128]
    if not pts_y:
        return
    min_x, max_x = min(pts_x), max(pts_x)
    min_y, max_y = min(pts_y), max(pts_y)
    bw = max(1, max_x - min_x + 1)
    bh = max(1, max_y - min_y + 1)

    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx]:
                continue
            r, g, b, a = cell[sy][sx]
            if not (a > 0 and r >= 238 and g >= 238 and b >= 238 and (max(r, g, b) - min(r, g, b)) <= 12):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            pure_cnt = 0
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                r0, g0, b0, _ = cell[y][x]
                if r0 >= 246 and g0 >= 246 and b0 >= 246 and (max(r0, g0, b0) - min(r0, g0, b0)) <= 7:
                    pure_cnt += 1
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx]:
                        nr, ng, nb, na = cell[ny][nx]
                        if na > 0 and nr >= 238 and ng >= 238 and nb >= 238 and (max(nr, ng, nb) - min(nr, ng, nb)) <= 12:
                            vis[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) < 20:
                continue
            cx_avg = sum(p[0] for p in comp) / len(comp)
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_x = (cx_avg - min_x) / bw
            rel_y = (cy_avg - min_y) / bh
            # Clear enclosed pure-white leg/arm gaps (protecting upper eyes/teeth & mushroom cream stem)
            is_gap = (
                (rel_y >= 0.72 and 0.22 <= rel_x <= 0.86 and (pure_cnt / len(comp)) >= 0.35)
                or (spec.monster_id == "thorn_wolf" and rel_y >= 0.54 and 0.30 <= rel_x <= 0.70 and (pure_cnt / len(comp)) >= 0.30)
                or (spec.monster_id in ("goblin_raider", "moss_treant") and rel_y >= 0.45 and len(comp) >= 65 and (pure_cnt / len(comp)) >= 0.50)
            )
            if is_gap:
                for x, y in comp:
                    cell[y][x] = EMP


def make_telegraph_tint_256(fr: Frame) -> Frame:
    """Create a fierce golden-amber anticipation glow tint for Telegraph/Windup."""
    out = clone_fr(fr)
    for y in range(HD_SIZE):
        row = out[y]
        for x in range(HD_SIZE):
            r, g, b, a = row[x]
            if a == 0:
                continue
            mx = max(r, g, b)
            if mx <= 36:
                continue
            row[x] = (
                _clamp8(r + (255.0 - r) * 0.24),
                _clamp8(g + (210.0 - g) * 0.16),
                _clamp8(b * 0.85),
                a,
            )
    return out


def build_monsters_256() -> List[List[Frame]]:
    sheet_8x6: List[List[Frame]] = []
    for spec in MONSTER_SPECS:
        w, h, grid = read_bmp(spec.bmp_path)
        mid_y = find_split_y(grid, w, h, h // 2)
        ys = [0, mid_y, h]
        raw_2x2: List[List[Frame]] = []
        for r in range(2):
            y0, y1 = ys[r], ys[r + 1]
            mid_x = find_row_split_x(grid, y0, y1, w // 2)
            xs = [0, mid_x, w]
            row_c: List[Frame] = []
            for c in range(2):
                cell = clean_cell_bg_smooth(grid, xs[c], y0, xs[c + 1] - xs[c], y1 - y0)
                clean_monster_pockets(cell, spec)
                if spec.has_outer_glow:
                    unpremultiply_outer_glow(cell)
                unpremultiply_white_fringe(cell, passes=3)
                row_c.append(cell)
            raw_2x2.append(row_c)

        ref = raw_2x2[0][0]
        ref_xs = [x for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
        ref_w = max(1, max(ref_xs) - min(ref_xs) + 1)
        ref_h = max(1, max(ref_ys) - min(ref_ys) + 1)
        scale = min(spec.target_w / ref_w, spec.target_h / ref_h)

        def mk(r: int, c: int, flip: bool, foot_y: int = MONSTER_FOOT_Y) -> Frame:
            fr = fit_animal_cell_256(
                raw_2x2[r][c],
                scale,
                flip_h=flip,
                foot_y=foot_y,
                center_vertical=spec.is_flying,
            )
            if not spec.has_outer_glow:
                fr = strip_detached_faint_dust(fr)
            return harmonize_animal_ink_256(fr)

        f0 = mk(0, 0, spec.flip_00)
        f1 = mk(0, 1, spec.flip_01)
        f2 = mk(1, 0, spec.flip_10)
        f3_atk = mk(1, 1, spec.flip_11)

        if spec.use_10_as_windup:
            # Ember Wisp: (0,0)=Idle, (0,1)=FloatA, FloatB=bob(0,1), Windup=(1,0) gold charge, Attack=(1,1) fireball!
            col_idle = f0
            col_move_a = f1
            col_move_b = shift_body_bob_256(f1, bob_y=-7, leg_shift_x=0, split_y=210)
            col_windup = f2
            col_attack = f3_atk
        elif spec.use_01_as_windup:
            # Emerald Slime: (0,0)=Idle, (0,1)=SquashA, (1,0)=LeapB, Windup=(0,1) fierce amber squash, Attack=(1,1) lunge!
            col_idle = f0
            col_move_a = f1
            col_move_b = f2
            col_windup = make_telegraph_tint_256(f1)
            col_attack = f3_atk
        else:
            col_idle = f0
            col_move_a = f1
            col_move_b = f2
            # Telegraph anticipation crouch from Idle with amber charge glow
            col_windup = make_telegraph_tint_256(shift_body_bob_256(f0, bob_y=4, leg_shift_x=0, split_y=185))
            col_attack = f3_atk

        col_hurt = make_hit_flash_256(col_idle)
        sheet_8x6.append([col_idle, col_move_a, col_move_b, col_windup, col_attack, col_hurt])
        print(f"Built HD monster '{spec.monster_id:14s}': scale={scale:.4f} (src={ref_w}x{ref_h})")

    save_sheet_256(sheet_8x6, OUT_MONSTERS_PNG)
    print(f"Wrote smooth HD {OUT_MONSTERS_PNG} (1536x2048, 6 cols x 8 rows of 256x256)")
    return sheet_8x6


def render_monster_diagnostics(sheet_8x6: List[List[Frame]]) -> None:
    bg = (24, 18, 34)
    sz = 128
    cw, ch = 6 * sz, 8 * sz
    buf = bytearray(cw * ch * 4)
    for r in range(8):
        for c in range(6):
            fr = sheet_8x6[r][c]
            for y in range(sz):
                ro = (r * sz + y) * cw * 4 + c * sz * 4
                for x in range(sz):
                    rv, gv, bv, av = fr[y * 2][x * 2]
                    af = av / 255.0
                    i = ro + x * 4
                    buf[i] = int(rv * af + bg[0] * (1.0 - af))
                    buf[i + 1] = int(gv * af + bg[1] * (1.0 - af))
                    buf[i + 2] = int(bv * af + bg[2] * (1.0 - af))
                    buf[i + 3] = 255
    write_png(os.path.join(SCRATCH_DIR, "diag_monsters_hd_48frames.png"), cw, ch, bytes(buf))

    _, _, pg = read_rgba_png(os.path.join("public", "assets", "sprites", "player_hd.png"))
    p_idle = [pg[y][0:256] for y in range(256)]
    lineup: List[Tuple[Frame, float]] = [(p_idle, 32.0)] + [
        (sheet_8x6[i][0], MONSTER_SPECS[i].world_size_px) for i in range(8)
    ]
    zoom = 5.0
    lw, lh, ground_y = 1480, 250, 224
    lbuf = bytearray(lw * lh * 4)
    for y in range(lh):
        for x in range(lw):
            i = (y * lw + x) * 4
            lbuf[i], lbuf[i + 1], lbuf[i + 2], lbuf[i + 3] = 68, 76, 88, 255

    cx = 80
    for fr, world_px in lineup:
        disp = int(round(world_px * zoom))
        fys = [y for y in range(256) for x in range(256) if fr[y][x][3] >= 128]
        foot_256 = max(fys) if fys else 236
        foot_disp = int(round((foot_256 / 256.0) * disp))
        oy = ground_y - foot_disp
        ox = cx - disp // 2
        for dy in range(disp):
            ty = oy + dy
            if not (0 <= ty < lh):
                continue
            sy = min(255, int(dy * 256 / disp))
            for dx in range(disp):
                tx = ox + dx
                if not (0 <= tx < lw):
                    continue
                sx = min(255, int(dx * 256 / disp))
                rv, gv, bv, av = fr[sy][sx]
                if av == 0:
                    continue
                af = av / 255.0
                i = (ty * lw + tx) * 4
                lbuf[i] = int(rv * af + lbuf[i] * (1.0 - af))
                lbuf[i + 1] = int(gv * af + lbuf[i + 1] * (1.0 - af))
                lbuf[i + 2] = int(bv * af + lbuf[i + 2] * (1.0 - af))
        cx += max(125, int(disp * 0.92))

    write_png(os.path.join(SCRATCH_DIR, "diag_monsters_scale_vs_player.png"), lw, lh, bytes(lbuf))
    print("Saved monster diagnostics.")


if __name__ == "__main__":
    render_monster_diagnostics(build_monsters_256())
