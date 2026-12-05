import { FacingDir } from './FishingSystem';

export const PLAYER_SHEET_COLS = 14;
export const PLAYER_SHEET_ROWS = 4;
export const PLAYER_FRAME_SIZE = 256;
export const PLAYER_RENDER_SCALE = 32 / PLAYER_FRAME_SIZE;
export const PLAYER_WALK_HD_COLS = 8;
export const PLAYER_WALK_HD_FRAMES = [0, 1, 2, 3, 4, 5, 6, 7];
export const PLAYER_WALK_HD_FPS = 13.5;

export interface PlayerAnimFrameSpec {
  cols: number[];
  frameRate: number;
  repeat: number;
}

export const PLAYER_ACTION_ANIM_SPECS: Record<
  'idle' | 'walk' | 'atk' | 'hoe' | 'water' | 'plant' | 'fish_cast' | 'fish_wait' | 'fish_pull',
  PlayerAnimFrameSpec
> = {
  idle: { cols: [0], frameRate: 2, repeat: -1 },
  walk: { cols: [1, 0, 2, 0], frameRate: 10.5, repeat: -1 },
  atk: { cols: [3, 0], frameRate: 12, repeat: 0 },
  hoe: { cols: [4, 5, 5, 0], frameRate: 12, repeat: 0 },
  water: { cols: [6, 7, 6, 7], frameRate: 10, repeat: 0 },
  plant: { cols: [8, 9, 9, 0], frameRate: 11, repeat: 0 },
  fish_cast: { cols: [10, 11], frameRate: 10, repeat: 0 },
  fish_wait: { cols: [11, 12], frameRate: 2.4, repeat: -1 },
  fish_pull: { cols: [13, 13, 11, 0], frameRate: 10, repeat: 0 }
};

/**
 * Returns the pixel offset relative to centered player (32x32) where the bamboo fishing rod tip
 * sits in the corresponding `player.png` frame column so the fishing line connects accurately.
 */
export function getFishingRodTipOffset(facing: FacingDir, frameIndex: number): { x: number; y: number } {
  const colIdx = frameIndex % PLAYER_SHEET_COLS;
  if (colIdx === 10) {
    if (facing === 'down') return { x: -12.5, y: -9.5 };
    if (facing === 'up') return { x: 12.5, y: -10.5 };
    if (facing === 'right') return { x: -14.0, y: -7.5 };
    return { x: 14.0, y: -7.5 };
  }
  if (colIdx === 13) {
    if (facing === 'down') return { x: 14.0, y: -13.5 };
    if (facing === 'up') return { x: 12.0, y: -12.5 };
    if (facing === 'right') return { x: 13.0, y: -13.0 };
    return { x: -13.0, y: -13.0 };
  }
  if (colIdx === 12) {
    if (facing === 'down') return { x: -14.0, y: -3.0 };
    if (facing === 'up') return { x: 13.5, y: -7.5 };
    if (facing === 'right') return { x: 14.0, y: -3.0 };
    return { x: -14.0, y: -3.0 };
  }
  if (facing === 'down') return { x: -14.0, y: -4.0 };
  if (facing === 'up') return { x: 13.5, y: -8.0 };
  if (facing === 'right') return { x: 14.0, y: -4.0 };
  return { x: -14.0, y: -4.0 };
}
