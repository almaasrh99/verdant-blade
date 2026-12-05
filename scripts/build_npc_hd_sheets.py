"""Build uniform 96x96 (384x384, 4x4) HD NPC sprite sheets matching player_hd.png art style & tone.

Outputs:
  - public/assets/sprites/npc_mira_hd.png
  - public/assets/sprites/npc_bram_hd.png
  - public/assets/sprites/npc_garrick_hd.png
"""
from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Tuple

from scripts.build_user_asset_hd import (
    FOOT_BASE_Y,
    OUTLINE_DARK,
    SCRATCH_DIR,
    _clamp8,
    align_frame_to_ref,
    clone_fr,
    downsample_cell_96,
    find_row_split_x,
    strip_tiny_dust,
    trim_white_fringe,
)
from scripts.extend_hero_hd_actions import read_rgba_png
from scripts.extract_npc_sheets import Frame, find_split_y
from scripts.extract_sprites import RGBA, clean_cell_bg, read_bmp, write_png
from scripts.hd_character_rig import EMP, HD_FRAME_SIZE, save_sheet_and_preview

OUT_DIR = os.path.join("public", "assets", "sprites")


@dataclass(frozen=True)
class NpcHdSpec:
    npc_id: str
    bmp_path: str
    target_h: int
    # 4 rows (Down, Up, Left, Right) x 4 cols (Idle, WalkA, WalkB, Wave/Emote): (src_r, src_c, flip_h)
    cell_map: List[List[Tuple[int, int, bool]]]
    # Material-aware skin tone alignment toward player_hd.png (hi_dr, hi_dg, hi_db) & (sh_dr, sh_dg, sh_db)
    skin_hi_delta: Tuple[float, float, float]
    skin_sh_delta: Tuple[float, float, float]
    skin_min_b: int = 66
    protect_cream_apron: bool = False


NPC_SPECS: List[NpcHdSpec] = [
    NpcHdSpec(
        npc_id="mira",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_mira.bmp"),
        target_h=82,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 1, True), (2, 2, True), (2, 3, True)],     # Left (100% consistent stride & braid)
            [(3, 0, False), (2, 1, False), (2, 2, False), (2, 3, False)],  # Right
        ],
        skin_hi_delta=(-2.0, 3.0, 28.0),
        skin_sh_delta=(-1.0, 3.0, 24.0),
        skin_min_b=70,
        protect_cream_apron=True,
    ),
    NpcHdSpec(
        npc_id="bram",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_bram.bmp"),
        target_h=85,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 1, True), (2, 2, True), (3, 0, False)],    # Left
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 3, False)],   # Right
        ],
        skin_hi_delta=(-1.0, -6.0, 25.0),
        skin_sh_delta=(0.0, -2.0, 18.0),
        skin_min_b=72,
    ),
    NpcHdSpec(
        npc_id="garrick",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_garrick.bmp"),
        target_h=86,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (3, 1, False), (2, 2, True), (3, 0, False)],   # Left
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 3, False)],   # Right
        ],
        skin_hi_delta=(7.0, 2.0, -8.0),
        skin_sh_delta=(6.0, -14.0, -24.0),
        skin_min_b=80,
    ),
    NpcHdSpec(
        npc_id="sera",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_sera.bmp"),
        target_h=83,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (3, 1, False), (2, 2, True), (2, 3, True)],    # Left
            [(3, 0, False), (2, 1, False), (2, 2, False), (2, 3, False)],  # Right
        ],
        skin_hi_delta=(3.0, 7.0, 31.0),
        skin_sh_delta=(-10.0, -4.0, 34.0),
        skin_min_b=62,
        protect_cream_apron=True,
    ),
    NpcHdSpec(
        npc_id="rowan",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_rowan.bmp"),
        target_h=85,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (3, 1, False), (2, 2, True), (2, 3, True)],    # Left
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 3, False)],   # Right
        ],
        skin_hi_delta=(5.0, -4.0, -13.0),
        skin_sh_delta=(-5.0, -13.0, -12.0),
        skin_min_b=92,
    ),
    NpcHdSpec(
        npc_id="pip",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_pip.bmp"),
        target_h=77,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (3, 1, False), (2, 2, True), (2, 3, True)],    # Left
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 3, False)],   # Right
        ],
        skin_hi_delta=(5.0, -1.0, 7.0),
        skin_sh_delta=(3.0, 5.0, 38.0),
        skin_min_b=56,
    ),
    NpcHdSpec(
        npc_id="kael",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_kael.bmp"),
        target_h=85,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 1, True), (2, 2, True), (2, 3, True)],     # Left (100% symmetric)
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 3, False)],   # Right
        ],
        skin_hi_delta=(-1.0, -4.0, -13.0),
        skin_sh_delta=(6.0, 2.0, -12.0),
        skin_min_b=96,
    ),
    NpcHdSpec(
        npc_id="elara",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_elara.bmp"),
        target_h=83,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 1, True), (2, 2, True), (2, 0, False)],    # Left (100% symmetric + cyan flower on every frame!)
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 0, True)],    # Right
        ],
        skin_hi_delta=(-1.0, -8.0, -14.0),
        skin_sh_delta=(4.0, -4.0, -14.0),
        skin_min_b=100,
        protect_cream_apron=True,
    ),
    NpcHdSpec(
        npc_id="finn",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_finn.bmp"),
        target_h=85,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 1, True), (2, 2, True), (2, 3, True)],     # Left (100% symmetric)
            [(2, 0, True), (2, 1, False), (2, 2, False), (2, 3, False)],   # Right
        ],
        skin_hi_delta=(4.0, 2.0, -10.0),
        skin_sh_delta=(6.0, 2.0, -10.0),
        skin_min_b=96,
    ),
    NpcHdSpec(
        npc_id="torin",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_torin.bmp"),
        target_h=81,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 2, True), (2, 3, True), (2, 0, False)],    # Left (100% symmetric)
            [(2, 0, True), (2, 2, False), (2, 3, False), (2, 0, True)],    # Right
        ],
        skin_hi_delta=(4.0, 10.0, -4.0),
        skin_sh_delta=(6.0, -2.0, -12.0),
        skin_min_b=108,
    ),
    NpcHdSpec(
        npc_id="hana",
        bmp_path=os.path.join(SCRATCH_DIR, "hd_npc_hana.bmp"),
        target_h=83,
        cell_map=[
            [(0, 0, False), (0, 1, False), (0, 2, False), (0, 3, False)],  # Down
            [(1, 0, False), (1, 1, False), (1, 2, False), (1, 3, False)],  # Up
            [(2, 0, False), (2, 1, False), (2, 2, False), (2, 3, False)],  # Left (100% symmetric)
            [(2, 0, True), (2, 1, True), (2, 2, True), (2, 3, True)],      # Right
        ],
        skin_hi_delta=(-1.0, -8.0, -12.0),
        skin_sh_delta=(4.0, 2.0, -8.0),
        skin_min_b=92,
    ),
]


def is_pure_white_pocket(px: RGBA) -> bool:
    r, g, b, a = px
    return a > 0 and r >= 238 and g >= 238 and b >= 238 and (max(r, g, b) - min(r, g, b)) <= 14


def clean_npc_pockets(cell: Frame, protect_cream_apron: bool = False) -> None:
    """Clear trapped pure-white background pockets under arms/elbows and between legs without harming collars/eyes."""
    ch, cw = len(cell), len(cell[0])
    pts_y = [y for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    if not pts_y:
        return
    pts_x = [x for y in range(ch) for x in range(cw) if cell[y][x][3] > 0]
    min_x, max_x = min(pts_x), max(pts_x)
    bw = max(1, max_x - min_x + 1)
    min_y, max_y = min(pts_y), max(pts_y)
    bh = max(1, max_y - min_y + 1)

    vis = [[False] * cw for _ in range(ch)]
    for sy in range(ch):
        for sx in range(cw):
            if vis[sy][sx] or not is_pure_white_pocket(cell[sy][sx]):
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(sx, sy)])
            vis[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cw and 0 <= ny < ch and not vis[ny][nx] and is_pure_white_pocket(cell[ny][nx]):
                        vis[ny][nx] = True
                        q.append((nx, ny))

            cx_avg = sum(p[0] for p in comp) / len(comp)
            cy_avg = sum(p[1] for p in comp) / len(comp)
            rel_x = (cx_avg - min_x) / bw
            rel_y = (cy_avg - min_y) / bh
            # Clear pockets between legs/boots (rel_y >= 0.74), enclosed elbow loops (rel_y >= 0.54),
            # or outer staff/arm gaps (rel_y >= 0.38 outside center face/beard)
            in_leg_gap = rel_y >= 0.74 and len(comp) >= 12
            in_arm_loop = (not protect_cream_apron) and 0.54 <= rel_y <= 0.78 and len(comp) >= 18
            in_staff_gap = (not protect_cream_apron) and rel_y >= 0.38 and len(comp) >= 60 and (rel_x < 0.32 or rel_x > 0.72)
            if in_leg_gap or in_arm_loop or in_staff_gap:
                for x, y in comp:
                    cell[y][x] = EMP


def harmonize_npc_tone_to_player(fr: Frame, spec: NpcHdSpec) -> Frame:
    """Harmonize NPC skin tone and crisp dark ink outlines to match player_hd.png 1:1."""
    out = clone_fr(fr)
    hi_dr, hi_dg, hi_db = spec.skin_hi_delta
    sh_dr, sh_dg, sh_db = spec.skin_sh_delta

    for y in range(HD_FRAME_SIZE):
        for x in range(HD_FRAME_SIZE):
            r, g, b, a = out[y][x]
            if a == 0:
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = mx - mn

            # 1. Harmonize dark ink outlines (deepen warm reddish/brownish outlines -> player's crisp #0e0b12 ink)
            if mx <= 48 and sat <= 26:
                nr = _clamp8(r * 0.58)
                ng = _clamp8(g * 0.78)
                nb = _clamp8(min(22, b * 0.85 + 4))
                out[y][x] = (nr, ng, nb, 255)
                continue

            # 2. Protect white/cream cloth (Mira's collar & apron), green/pink/grey outfits, dark hair/beards
            if spec.protect_cream_apron and y >= 50 and b >= 145 and (r - b) <= 60:
                continue

            # 3. Skin highlight & warm shadow alignment (only bright peach/tan skin hues, never golden hair or orange hatband)
            # Skin lives in upper face/neck (y<=50) and arms/hands (y=46..72) with high R, warm G, and B >= skin_min_b
            is_skin_zone = y <= 72
            if (
                is_skin_zone
                and r >= 184
                and g >= 114
                and b >= spec.skin_min_b
                and b < 176
                and (r - g) >= 16
                and (r - b) >= 34
                and (r - g) <= 95
            ):
                # Extra guard for Mira's golden hair & rosy blush cheeks
                if spec.npc_id == "mira" and (g < 142 or (r - g) > 84):
                    continue
                # Extra guard for Bram's amber hatband (y<=26) & darker tan apron (r<222 at torso), while still harmonizing bright skin hands!
                if spec.npc_id == "bram" and (y <= 26 or (y >= 52 and 36 <= x <= 60 and r < 222)):
                    continue
                t = max(0.0, min(1.0, (r - 205.0) / 38.0))
                dr = sh_dr * (1.0 - t) + hi_dr * t
                dg = sh_dg * (1.0 - t) + hi_dg * t
                db = sh_db * (1.0 - t) + hi_db * t
                out[y][x] = (_clamp8(r + dr), _clamp8(g + dg), _clamp8(b + db), 255)

    # 4. Strip outer bright-grey JPEG halo specks on boundary (preserving eyes & cream aprons)
    to_clear: List[Tuple[int, int]] = []
    for y in range(1, HD_FRAME_SIZE - 1):
        for x in range(1, HD_FRAME_SIZE - 1):
            r, g, b, a = out[y][x]
            if a == 0:
                continue
            if min(r, g, b) >= 188 and (max(r, g, b) - min(r, g, b)) <= 20:
                empty_n = sum(
                    1
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    if out[y + dy][x + dx][3] == 0
                )
                if empty_n >= 2:
                    to_clear.append((x, y))
    for x, y in to_clear:
        out[y][x] = EMP

    return out


def build_npc_sheet(spec: NpcHdSpec) -> List[List[Frame]]:
    """Load, clean, sort, downsample to 96x96, align feet, and harmonize tone for one 4x4 HD NPC."""
    w, h, grid = read_bmp(spec.bmp_path)
    ys = [
        0,
        find_split_y(grid, w, h, h // 4),
        find_split_y(grid, w, h, h // 2),
        find_split_y(grid, w, h, (3 * h) // 4),
        h,
    ]

    raw_cells: List[List[Frame]] = []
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
            cell = clean_cell_bg(grid, xs[c], y0, xs[c + 1] - xs[c], y1 - y0)
            clean_npc_pockets(cell, protect_cream_apron=spec.protect_cream_apron)
            trim_white_fringe(cell, passes=3)
            row_list.append(cell)
        raw_cells.append(row_list)

    # Compute uniform character scale from Row 0 Col 0 (standing Front Idle) so height never fluctuates across frames!
    ref = raw_cells[0][0]
    ref_ys = [y for y in range(len(ref)) for x in range(len(ref[0])) if ref[y][x][3] >= 128]
    char_scale = spec.target_h / max(1, (max(ref_ys) - min(ref_ys) + 1))

    sheet_4x4: List[List[Frame]] = []
    for r in range(4):
        out_row: List[Frame] = []
        for c in range(4):
            sr, sc, flip_h = spec.cell_map[r][c]
            ds = downsample_cell_96(
                raw_cells[sr][sc],
                char_scale,
                alpha_thresh=128,
                flip_h=flip_h,
                foot_y=FOOT_BASE_Y,
            )
            aligned = strip_tiny_dust(align_frame_to_ref(ds))
            harmonized = harmonize_npc_tone_to_player(aligned, spec)
            out_row.append(harmonized)
        sheet_4x4.append(out_row)

    out_png = os.path.join(OUT_DIR, f"npc_{spec.npc_id}_hd.png")
    preview_png = os.path.join(SCRATCH_DIR, f"npc_{spec.npc_id}_hd_preview.png")
    save_sheet_and_preview(sheet_4x4, out_png, preview_png, preview_scale=2)
    print(f"Wrote {out_png} (384x384, scale={char_scale:.4f}, target_h={spec.target_h})")
    return sheet_4x4


def render_diagnostics(built: Dict[str, List[List[Frame]]]) -> None:
    """Render 4x side-by-side comparison vs player_hd.png + full 4x4 sheets on brown dirt."""
    pw, ph, pg = read_rgba_png(os.path.join(OUT_DIR, "player_hd.png"))
    player_idles = [[pg[r * 96 + y][0:96] for y in range(96)] for r in range(4)]

    bg: RGBA = (152, 118, 84, 255)
    scale = 4

    # 1. 4-direction side-by-side: Player | Mira | Bram | Garrick (Down, Up, Left, Right)
    cols = [player_idles] + [[built[k][r][0] for r in range(4)] for k in ("mira", "bram", "garrick")]
    cw, ch = len(cols) * 96 * scale, 4 * 96 * scale
    buf = bytearray(cw * ch * 4)
    for r in range(4):
        for ci, col_rows in enumerate(cols):
            fr = col_rows[r]
            for y in range(96):
                for x in range(96):
                    px = fr[y][x] if fr[y][x][3] > 0 else bg
                    for dy in range(scale):
                        ro = ((r * 96 + y) * scale + dy) * cw * 4
                        for dx in range(scale):
                            i = ro + ((ci * 96 + x) * scale + dx) * 4
                            buf[i : i + 4] = bytes(px)
    write_png(os.path.join(SCRATCH_DIR, "diag_player_vs_3npcs_hd_4dir_4x.png"), cw, ch, bytes(buf))

    # 2. Full 4x4 sheets for each NPC on brown dirt at 3x zoom so every frame is verifiable
    scale3 = 3
    for k in ("mira", "bram", "garrick"):
        cw3, ch3 = 4 * 96 * scale3, 4 * 96 * scale3
        b3 = bytearray(cw3 * ch3 * 4)
        for r in range(4):
            for c in range(4):
                fr = built[k][r][c]
                for y in range(96):
                    for x in range(96):
                        px = fr[y][x] if fr[y][x][3] > 0 else bg
                        for dy in range(scale3):
                            ro = ((r * 96 + y) * scale3 + dy) * cw3 * 4
                            for dx in range(scale3):
                                i = ro + ((c * 96 + x) * scale3 + dx) * 4
                                b3[i : i + 4] = bytes(px)
        write_png(os.path.join(SCRATCH_DIR, f"diag_npc_{k}_full_3x.png"), cw3, ch3, bytes(b3))
    print("Saved 4-dir comparison & full 4x4 NPC dirt diagnostics.")


def main() -> None:
    built: Dict[str, List[List[Frame]]] = {}
    for spec in NPC_SPECS:
        built[spec.npc_id] = build_npc_sheet(spec)
    render_diagnostics(built)


if __name__ == "__main__":
    main()
