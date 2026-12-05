export const ICON_HD_COLS = 12;
export const ICON_HD_ROWS = 7;
export const ICON_HD_FRAME_SIZE = 128;
export const ICON_LEGACY_FRAME_SIZE = 16;
export const ICON_WORLD_BASE_SCALE = ICON_LEGACY_FRAME_SIZE / ICON_HD_FRAME_SIZE;

export function getIconSheetConfig(): {
  path: string;
  frameSize: number;
  cols: number;
  rows: number;
  isHd: boolean;
} {
  return {
    path: 'assets/sprites/icons_hd.png',
    frameSize: ICON_HD_FRAME_SIZE,
    cols: ICON_HD_COLS,
    rows: ICON_HD_ROWS,
    isHd: true
  };
}
