"""Generate smooth, cohesive 8-frame articulated 96x96 HD walk cycle spritesheet (player_hd_walk.png)."""
from __future__ import annotations

import math
import os
from typing import List, Tuple

from scripts.extend_hero_hd_actions import (
    ARMOR_D,
    ARMOR_L,
    ARMOR_M,
    BLUE_D,
    BLUE_M,
    OL,
    RED_BAND,
    SKIN_L,
    SKIN_M,
    WRAP_D,
    WRAP_L,
    clear_resting_near_arm,
    draw_capsule,
    draw_disc,
    read_rgba_png,
)
from scripts.extract_npc_sheets import Frame
from scripts.extract_sprites import RGBA, write_png
from scripts.generate_hero_hd import CORE_HD_PNG, FRAME_SIZE, blend_pixel, strip_tiny_floating_specks

OUT_WALK_PNG = os.path.join("public", "assets", "sprites", "player_hd_walk.png")
PREVIEW_WALK_PNG = r"C:\Users\crmui\.gemini\antigravity\brain\263b91ab-07e6-4dd2-b75f-86395e36dfed\scratch\player_hd_walk_preview.png"

EMP: RGBA = (0, 0, 0, 0)
ARMOR_DARK_D: RGBA = (68, 76, 92, 255)
ARMOR_DARK_M: RGBA = (114, 126, 146, 255)
ARMOR_DARK_L: RGBA = (158, 170, 190, 255)
PANTS_D: RGBA = (22, 22, 30, 255)
PANTS_M: RGBA = (36, 38, 48, 255)
BELT_M: RGBA = (118, 68, 32, 255)
SOLE_D: RGBA = (52, 56, 68, 255)

# Smooth sinusoidal 8-phase walk cycle (2 complete steps per cycle):
# 0: Contact L | 1: Cushion L | 2: Passing A | 3: Push-off A
# 4: Contact R | 5: Cushion R | 6: Passing B | 7: Push-off B
BOB_CURVE = [1, 2, 0, -1, 1, 2, 0, -1]
SWAY_CURVE = [1, 1, 0, -1, -1, -1, 0, 1]


def clone_frame(fr: Frame) -> Frame:
    return [row[:] for row in fr]


def composite_layer(dst: Frame, src: Frame, dx: int = 0, dy: int = 0) -> None:
    for y in range(FRAME_SIZE):
        ny = y + dy
        if not (0 <= ny < FRAME_SIZE):
            continue
        for x in range(FRAME_SIZE):
            nx = x + dx
            if 0 <= nx < FRAME_SIZE and src[y][x][3] > 0:
                blend_pixel(dst, nx, ny, src[y][x])


def prepare_armless_legless_upper(idle_fr: Frame, row: int) -> Frame:
    """Create unified cohesive upper body (head+neck+torso+belt) cleanly stripped of resting arms & lower legs."""
    out = clone_frame(idle_fr)
    # Remove lower legs cleanly below waist/hip tassets (y >= 69)
    for y in range(69, FRAME_SIZE):
        for x in range(FRAME_SIZE):
            out[y][x] = EMP

    # Clean static crimson ribbon tail outside neck so articulated traveling-wave ribbon animates cleanly
    def wipe_red_tail(x0: int, y0: int, x1: int, y1: int) -> None:
        is_red = [[False] * FRAME_SIZE for _ in range(FRAME_SIZE)]
        for y in range(max(0, y0), min(FRAME_SIZE, y1)):
            for x in range(max(0, x0), min(FRAME_SIZE, x1)):
                p = out[y][x]
                if p[3] > 0 and p[0] > p[2] + 30 and p[0] > p[1] + 20:
                    is_red[y][x] = True
        for y in range(max(0, y0), min(FRAME_SIZE, y1)):
            for x in range(max(0, x0), min(FRAME_SIZE, x1)):
                if is_red[y][x]:
                    out[y][x] = EMP
                elif out[y][x][3] > 0 and max(out[y][x][:3]) < 95:
                    if any(0 <= y + oy < FRAME_SIZE and 0 <= x + ox < FRAME_SIZE and is_red[y + oy][x + ox]
                           for oy in range(-2, 3) for ox in range(-2, 3)):
                        out[y][x] = EMP

    if row in (0, 2):
        wipe_red_tail(56, 35, 78, 52)
    else:
        wipe_red_tail(20, 35, 42, 52)

    if row == 0:
        # Remove hanging left & right forearms below shoulder caps
        for y in range(52, 72):
            for x in range(20, 32):
                out[y][x] = EMP
            for x in range(63, 76):
                out[y][x] = EMP
        # Keep hip tassets clean at y=63..68, trim tiny dangling cuff fringe at x=25..29 / 66..71
        for y in range(65, 69):
            for x in range(22, 29):
                out[y][x] = EMP
            for x in range(66, 74):
                out[y][x] = EMP
    elif row == 1:
        for y in range(52, 72):
            for x in range(20, 32):
                out[y][x] = EMP
            for x in range(63, 76):
                out[y][x] = EMP
    elif row in (2, 3):
        clear_resting_near_arm(out, row)
        # Also remove silver shoulder overhang slightly so rotating articulated silver pauldron moves naturally
        if row == 2:
            for y in range(47, 52):
                for x in range(51, 61):
                    if out[y][x][3] > 0 and max(out[y][x][:3]) > 95:
                        out[y][x] = BLUE_D if x < 55 else EMP

    # Clean any tiny disconnected hairline/waist residue specks left over from arm/ribbon strip
    return strip_tiny_floating_specks(out, max_pixels=10)


def draw_traveling_ribbon(fr: Frame, row: int, phase_idx: int, bob: int) -> None:
    """Draw smooth 8-frame harmonic sine-wave crimson ribbon behind neck collar."""
    theta = 2.0 * math.pi * phase_idx / 8.0
    R_DARK: RGBA = (118, 24, 30, 255)
    R_MID: RGBA = (196, 44, 50, 255)
    R_LIGHT: RGBA = (234, 76, 76, 255)

    def stroke_tail(ax: float, ay: float, direction: int, length: float, amp: float, phase_shift: float) -> None:
        pts: List[Tuple[float, float]] = []
        segs = 14
        for i in range(segs + 1):
            s = i / segs
            px = ax + direction * length * s
            # Progressive amplitude from pinned collar outward + smooth traveling wave
            py = ay + s * 1.4 + amp * (0.25 + 0.75 * s) * math.sin(theta - s * 2.1 + phase_shift)
            pts.append((px, py))
        # Ink outline pass
        for i in range(len(pts) - 1):
            draw_capsule(fr, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 1.15, R_DARK, outline=1.0)
        # Highlighted crimson fill pass
        for i in range(len(pts) - 1):
            col = R_LIGHT if i < len(pts) * 0.55 else R_MID
            draw_capsule(fr, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 1.0, col, outline=0.0)

    if row == 0:
        stroke_tail(55.0, 40.5 + bob, +1, 18.0, 2.2, 0.0)
        stroke_tail(57.0, 42.5 + bob, +1, 15.0, 1.9, 0.85)
    elif row == 1:
        stroke_tail(38.0, 41.0 + bob, -1, 16.5, 2.2, 0.0)
        stroke_tail(36.0, 43.0 + bob, -1, 13.5, 1.9, 0.85)
    elif row == 2:
        stroke_tail(56.5, 40.5 + bob, +1, 17.5, 2.3, 0.0)
        stroke_tail(58.0, 42.5 + bob, +1, 14.5, 2.0, 0.9)
    else:
        stroke_tail(39.0, 40.5 + bob, -1, 17.5, 2.3, 0.0)
        stroke_tail(37.5, 42.5 + bob, -1, 14.5, 2.0, 0.9)


def solve_profile_leg_pose(phase_rad: float, facing_sign: int, bob: int) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], float]:
    """Compute natural 2-bone (hip -> knee -> ankle -> toe) profile walk kinematics for one leg."""
    s = math.sin(phase_rad)
    c = math.cos(phase_rad)
    foot_dx = facing_sign * (8.8 * s)
    swing_lift = max(0.0, -c)
    ankle_y = 87.5 - 4.6 * (swing_lift ** 1.1)
    hip_x = 47.0
    hip_y = 64.5 + bob
    ankle_x = hip_x + foot_dx
    mid_x = (hip_x + ankle_x) * 0.5
    mid_y = (hip_y + ankle_y) * 0.5
    knee_bend = 2.6 + 2.8 * swing_lift + 1.2 * max(0.0, s)
    knee_x = mid_x + facing_sign * knee_bend
    knee_y = mid_y - 0.8 * swing_lift
    toe_dy = -1.2 * max(0.0, s) + 2.0 * max(0.0, -s) * swing_lift
    return (hip_x, hip_y), (knee_x, knee_y), (ankle_x, ankle_y), toe_dy


def draw_profile_leg(
    fr: Frame,
    hip: Tuple[float, float],
    knee: Tuple[float, float],
    ankle: Tuple[float, float],
    toe_dy: float,
    facing_sign: int,
    near: bool,
) -> None:
    a_d = ARMOR_D if near else ARMOR_DARK_D
    a_m = ARMOR_M if near else ARMOR_DARK_M
    a_l = ARMOR_L if near else ARMOR_DARK_L
    p_col = PANTS_M if near else PANTS_D

    # Upper thigh (trousers) cleanly tucked under belt/hip tasset
    draw_capsule(fr, hip[0], hip[1], knee[0], knee[1], 3.7, p_col, outline=1.2)
    # Lower shin greave (ornate silver armor)
    draw_capsule(fr, knee[0], knee[1], ankle[0], ankle[1], 3.1, a_m, outline=1.2, highlight_col=a_l)
    draw_disc(fr, knee[0] + facing_sign * 0.6, knee[1], 3.5, OL)
    draw_disc(fr, knee[0] + facing_sign * 0.6, knee[1], 2.4, a_l if near else a_m)
    heel_x = ankle[0] - facing_sign * 1.6
    toe_x = ankle[0] + facing_sign * 5.2
    foot_y = min(91.0, ankle[1] + 2.2)
    draw_capsule(fr, heel_x, foot_y, toe_x, min(91.5, foot_y + toe_dy), 2.5, a_m, outline=1.2, highlight_col=a_l)
    draw_capsule(fr, heel_x, min(92.0, foot_y + 1.5), toe_x, min(92.0, foot_y + 1.5 + toe_dy), 0.9, SOLE_D, outline=0.0)


def draw_profile_arm(
    fr: Frame,
    sx: float,
    sy: float,
    swing: float,
    facing_sign: int,
    style: str,
    near: bool,
) -> None:
    """Draw smooth 2-segment articulated arm with natural elbow bend."""
    # Swing pendulum: +1 forward reach, -1 backward swing
    elbow_x = sx + facing_sign * (swing * 4.5 - 0.8)
    elbow_y = sy + 9.2 - abs(swing) * 1.1
    hand_x = elbow_x + facing_sign * (swing * 5.2 + 2.4)
    hand_y = elbow_y + 7.4 - max(0.0, swing) * 2.8

    if style == "silver":
        a_m = ARMOR_M if near else ARMOR_DARK_M
        a_l = ARMOR_L if near else ARMOR_DARK_L
        draw_capsule(fr, sx, sy, elbow_x, elbow_y, 3.6, a_m, outline=1.2, highlight_col=a_l)
        draw_capsule(fr, elbow_x, elbow_y, hand_x, hand_y, 2.9, a_m, outline=1.2, highlight_col=a_l)
        # Shoulder pauldron cap sitting over socket
        if near:
            draw_disc(fr, sx, sy + 0.5, 5.2, OL)
            draw_disc(fr, sx, sy + 0.5, 4.1, ARMOR_M)
            draw_disc(fr, sx - facing_sign * 0.8, sy - 0.6, 2.3, ARMOR_L)
    else:
        b_col = BLUE_M if near else BLUE_D
        w_col = WRAP_L if near else ARMOR_DARK_L
        draw_capsule(fr, sx, sy, elbow_x, elbow_y, 3.3, b_col, outline=1.2, highlight_col=(72, 136, 214, 255) if near else None)
        if near:
            bx = sx + (elbow_x - sx) * 0.52
            by = sy + (elbow_y - sy) * 0.52
            draw_capsule(fr, bx - 1.6, by, bx + 1.6, by + 0.8, 2.4, RED_BAND, outline=0.6)
        draw_capsule(fr, elbow_x, elbow_y, hand_x, hand_y, 2.8, w_col, outline=1.2, highlight_col=(252, 252, 255, 255) if near else None)

    draw_disc(fr, hand_x, hand_y, 3.2, OL)
    draw_disc(fr, hand_x, hand_y, 2.2, SKIN_L if near else SKIN_M)


def draw_front_back_leg(
    fr: Frame,
    hip_x: float,
    hip_y: float,
    stride: float,
    swing_lift: float,
    facing_down: bool,
) -> None:
    """Draw smooth perspective-foreshortened Down or Up leg across stride (-1 back .. +1 forward)."""
    is_forward = stride >= 0.0
    # When stepping forward in Down view, foot appears lower (closer) & slightly larger; back foot lifts behind
    if facing_down:
        boot_y = 90.0 - max(0.0, -stride) * 3.8 - swing_lift * 2.5
        knee_y = hip_y + (boot_y - hip_y) * 0.45
        boot_r = 3.2 + max(0.0, stride) * 0.45
        a_m = ARMOR_M if is_forward else ARMOR_DARK_M
        a_l = ARMOR_L if is_forward else ARMOR_DARK_L
    else:
        # Up (away) view: back leg extends away (slightly higher sole peek), pushing leg planted lower
        boot_y = 90.0 - max(0.0, stride) * 3.8 - swing_lift * 2.6
        knee_y = hip_y + (boot_y - hip_y) * 0.45
        boot_r = 3.2
        a_m = ARMOR_DARK_M if is_forward else ARMOR_M
        a_l = ARMOR_DARK_L if is_forward else ARMOR_L

    draw_capsule(fr, hip_x, hip_y - 1.5, hip_x, knee_y, 3.6, PANTS_M if is_forward else PANTS_D, outline=1.2)
    draw_capsule(fr, hip_x, knee_y, hip_x, boot_y - 2.0, 3.3, a_m, outline=1.2, highlight_col=a_l)
    draw_disc(fr, hip_x, knee_y, 3.4, OL)
    draw_disc(fr, hip_x, knee_y, 2.2, a_l)
    # Crisp flat-soled silver armored boot (not circular blob)
    draw_capsule(fr, hip_x - 2.6, boot_y - 0.6, hip_x + 2.6, boot_y - 0.6, boot_r * 0.85, a_m, outline=1.2, highlight_col=a_l)
    draw_capsule(fr, hip_x - 2.4, boot_y + 1.4, hip_x + 2.4, boot_y + 1.4, 0.9, SOLE_D, outline=0.0)


def draw_front_back_arm(
    fr: Frame,
    sx: float,
    sy: float,
    swing: float,
    side_sign: int,
    style: str,
    facing_down: bool,
) -> None:
    """Draw smooth perspective-swinging arm on Down (-1..+1 -> front/back depth) and Up views."""
    # Positive swing = arm swings forward toward camera (Down) / away ahead of chest (Up)
    forward_vis = swing if facing_down else -swing
    elbow_x = sx + side_sign * (1.2 + abs(swing) * 0.9)
    elbow_y = sy + 8.5 - max(0.0, -forward_vis) * 1.6 + max(0.0, forward_vis) * 0.8
    hand_x = elbow_x + side_sign * (0.4 - forward_vis * 1.4)
    hand_y = elbow_y + 8.2 + forward_vis * 2.8
    r_arm = 3.2 + forward_vis * 0.35

    if style == "silver":
        a_m = ARMOR_M if forward_vis >= -0.2 else ARMOR_DARK_M
        a_l = ARMOR_L if forward_vis >= -0.2 else ARMOR_DARK_L
        draw_capsule(fr, sx, sy, elbow_x, elbow_y, r_arm, a_m, outline=1.2, highlight_col=a_l)
        draw_capsule(fr, elbow_x, elbow_y, hand_x, hand_y, r_arm - 0.3, a_m, outline=1.2, highlight_col=a_l)
    else:
        b_col = BLUE_M if forward_vis >= -0.2 else BLUE_D
        w_col = WRAP_L if forward_vis >= -0.2 else ARMOR_DARK_L
        draw_capsule(fr, sx, sy, elbow_x, elbow_y, r_arm - 0.1, b_col, outline=1.2, highlight_col=(72, 136, 214, 255))
        bx = sx + (elbow_x - sx) * 0.55
        by = sy + (elbow_y - sy) * 0.55
        draw_capsule(fr, bx - 1.5, by, bx + 1.5, by + 0.6, 2.2, RED_BAND, outline=0.6)
        draw_capsule(fr, elbow_x, elbow_y, hand_x, hand_y, r_arm - 0.4, w_col, outline=1.2, highlight_col=(252, 252, 255, 255))

    draw_disc(fr, hand_x, hand_y, 3.0, OL)
    draw_disc(fr, hand_x, hand_y, 2.0, SKIN_L if forward_vis >= 0 else SKIN_M)


def build_walk_hd_sheet() -> None:
    cw, ch, grid = read_rgba_png(CORE_HD_PNG)
    assert cw == 4 * FRAME_SIZE and ch == 4 * FRAME_SIZE

    walk_rows: List[List[Frame]] = []
    for r in range(4):
        idle_master = [grid[r * FRAME_SIZE + y][0:FRAME_SIZE] for y in range(FRAME_SIZE)]
        upper_master = prepare_armless_legless_upper(idle_master, r)
        row_frames: List[Frame] = []

        for f in range(8):
            theta = 2.0 * math.pi * f / 8.0
            bob = BOB_CURVE[f]
            sway = SWAY_CURVE[f]
            canvas: Frame = [[EMP] * FRAME_SIZE for _ in range(FRAME_SIZE)]

            if r in (0, 1):
                facing_down = r == 0
                l_stride = math.sin(theta)
                r_stride = math.sin(theta + math.pi)
                l_lift = max(0.0, -math.cos(theta))
                r_lift = max(0.0, -math.cos(theta + math.pi))

                # Draw backward arm(s) behind body first when tucked behind torso
                l_arm_swing = -l_stride  # Right arm opposes Left leg -> Left arm moves with Left leg? NO: Left Arm opposes Left Leg!
                # Correct cross-gait: Left leg (+1 forward) -> Right arm (+1 forward), Left arm (-1 backward)
                right_arm_s = l_stride
                left_arm_s = r_stride

                dx_body = sway if facing_down else -sway
                # Far-side arms behind torso drawn first
                if r == 0:
                    if right_arm_s < 0:
                        draw_front_back_arm(canvas, 31 + dx_body, 50 + bob, right_arm_s, -1, "silver", True)
                    if left_arm_s < 0:
                        draw_front_back_arm(canvas, 64 + dx_body, 50 + bob, left_arm_s, +1, "bandage", True)
                else:
                    if left_arm_s > 0:
                        draw_front_back_arm(canvas, 29 + dx_body, 50 + bob, left_arm_s, -1, "bandage", False)
                    if right_arm_s > 0:
                        draw_front_back_arm(canvas, 66 + dx_body, 50 + bob, right_arm_s, +1, "silver", False)

                # Legs drawn beneath belt tassets
                if r == 0:
                    draw_front_back_leg(canvas, 40.5 + dx_body, 66.5 + bob, l_stride, l_lift, True)
                    draw_front_back_leg(canvas, 53.5 + dx_body, 66.5 + bob, r_stride, r_lift, True)
                else:
                    draw_front_back_leg(canvas, 41.5 + dx_body, 66.5 + bob, r_stride, r_lift, False)
                    draw_front_back_leg(canvas, 54.5 + dx_body, 66.5 + bob, l_stride, l_lift, False)

                # Ribbon flows cleanly BEHIND shoulder/collar in Down view (in front in Up view below)
                if r == 0:
                    draw_traveling_ribbon(canvas, r, f, bob)

                # Cohesive head + neck + jacket + belt upper body
                composite_layer(canvas, upper_master, dx=dx_body, dy=bob)

                if r == 1:
                    draw_traveling_ribbon(canvas, r, f, bob)

                # Forward-swinging arms drawn cleanly over edge of jacket/hip, keeping silver pauldron cap anchored
                if r == 0:
                    if right_arm_s >= 0:
                        draw_front_back_arm(canvas, 31 + dx_body, 50 + bob, right_arm_s, -1, "silver", True)
                    draw_disc(canvas, 30.5 + dx_body, 49.0 + bob, 4.4, OL)
                    draw_disc(canvas, 30.5 + dx_body, 49.0 + bob, 3.3, ARMOR_M)
                    draw_disc(canvas, 29.8 + dx_body, 48.2 + bob, 1.8, ARMOR_L)
                    if left_arm_s >= 0:
                        draw_front_back_arm(canvas, 64 + dx_body, 50 + bob, left_arm_s, +1, "bandage", True)
                else:
                    if left_arm_s <= 0:
                        draw_front_back_arm(canvas, 29 + dx_body, 50 + bob, left_arm_s, -1, "bandage", False)
                    if right_arm_s <= 0:
                        draw_front_back_arm(canvas, 66 + dx_body, 50 + bob, right_arm_s, +1, "silver", False)
                    draw_disc(canvas, 66.0 + dx_body, 49.0 + bob, 4.4, OL)
                    draw_disc(canvas, 66.0 + dx_body, 49.0 + bob, 3.3, ARMOR_M)
                    draw_disc(canvas, 65.5 + dx_body, 48.2 + bob, 1.8, ARMOR_L)

            else:
                facing_left = r == 2
                sign = -1 if facing_left else 1
                # Subtle cohesive 1px forward lean during stride push-off phases
                lean_dx = sign if f in (2, 3, 6, 7) else 0

                near_leg_theta = theta
                far_leg_theta = theta + math.pi
                near_arm_s = math.sin(far_leg_theta)  # Opposite near leg!
                far_arm_s = math.sin(near_leg_theta)

                far_style = "bandage" if facing_left else "silver"
                near_style = "silver" if facing_left else "bandage"
                near_sx = (50.0 if facing_left else 45.5) + lean_dx
                far_sx = (46.0 if facing_left else 49.5) + lean_dx

                # 1. Far arm BEHIND body
                draw_profile_arm(canvas, far_sx, 50.0 + bob, far_arm_s, sign, far_style, near=False)

                # 2. Far leg BEHIND hip & near leg
                f_hip, f_knee, f_ank, f_toe = solve_profile_leg_pose(far_leg_theta, sign, bob)
                f_hip = (f_hip[0] + lean_dx, f_hip[1])
                f_knee = (f_knee[0] + lean_dx, f_knee[1])
                f_ank = (f_ank[0] + lean_dx, f_ank[1])
                draw_profile_leg(canvas, f_hip, f_knee, f_ank, f_toe, sign, near=False)

                # 3. Near leg
                n_hip, n_knee, n_ank, n_toe = solve_profile_leg_pose(near_leg_theta, sign, bob)
                n_hip = (n_hip[0] + lean_dx, n_hip[1])
                n_knee = (n_knee[0] + lean_dx, n_knee[1])
                n_ank = (n_ank[0] + lean_dx, n_ank[1])
                draw_profile_leg(canvas, n_hip, n_knee, n_ank, n_toe, sign, near=True)

                # 4. Cohesive unified Head + Neck + Jacket + Belt upper body
                composite_layer(canvas, upper_master, dx=lean_dx, dy=bob)

                # 5. Traveling crimson ribbon trailing smoothly behind collar
                draw_traveling_ribbon(canvas, r, f, bob)

                # 6. Near arm swinging crisply in front of torso/belt
                draw_profile_arm(canvas, near_sx, 50.0 + bob, near_arm_s, sign, near_style, near=True)

            row_frames.append(canvas)
        walk_rows.append(row_frames)

    out_w, out_h = 8 * FRAME_SIZE, 4 * FRAME_SIZE
    buf = bytearray(out_w * out_h * 4)
    pbuf = bytearray(out_w * out_h * 4)
    for r in range(4):
        for c in range(8):
            fr = walk_rows[r][c]
            for y in range(FRAME_SIZE):
                for x in range(FRAME_SIZE):
                    px_x, px_y = c * FRAME_SIZE + x, r * FRAME_SIZE + y
                    idx = (px_y * out_w + px_x) * 4
                    sr, sg, sb, sa = fr[y][x]
                    buf[idx : idx + 4] = bytes((sr, sg, sb, sa))
                    chk = ((px_x // 16 + px_y // 16) % 2) * 18 + 36
                    if sa == 255:
                        pbuf[idx : idx + 4] = bytes((sr, sg, sb, 255))
                    elif sa == 0:
                        pbuf[idx : idx + 4] = bytes((chk, chk + 5, chk + 10, 255))
                    else:
                        af = sa / 255.0
                        pbuf[idx : idx + 4] = bytes((
                            int(sr * af + chk * (1 - af)),
                            int(sg * af + (chk + 5) * (1 - af)),
                            int(sb * af + (chk + 10) * (1 - af)),
                            255,
                        ))
    write_png(OUT_WALK_PNG, out_w, out_h, buf)
    write_png(PREVIEW_WALK_PNG, out_w, out_h, pbuf)
    print(f"Wrote {OUT_WALK_PNG} ({out_w}x{out_h}) & {PREVIEW_WALK_PNG}")


if __name__ == "__main__":
    build_walk_hd_sheet()
