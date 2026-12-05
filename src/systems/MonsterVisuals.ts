export type RegularMonsterId =
  | 'emerald_slime'
  | 'goblin_raider'
  | 'ember_wisp'
  | 'gale_bat'
  | 'thorn_wolf'
  | 'spore_shroom'
  | 'moss_treant'
  | 'luna_moth';

export type BossMonsterId = 'elder_bramble_warden' | 'shadowfang_alpha';

export const MONSTER_HD_FRAME_SIZE = 256;
export const MONSTER_HD_COLS = 6;
export const MONSTER_HD_ROWS = 8;
export const MONSTER_LEGACY_FRAME_SIZE = 32;

export const BOSS_HD_FRAME_SIZE = 384;
export const BOSS_HD_COLS = 9;
export const BOSS_HD_ROWS = 2;
export const BOSS_LEGACY_FRAME_SIZE = 64;

export const MONSTER_COL_IDLE = 0;
export const MONSTER_COL_MOVE_A = 1;
export const MONSTER_COL_MOVE_B = 2;
export const MONSTER_COL_TELEGRAPH = 3;
export const MONSTER_COL_ATTACK = 4;
export const MONSTER_COL_HURT = 5;

export const BOSS_COL_IDLE = 0;
export const BOSS_COL_WALK_A = 1;
export const BOSS_COL_WALK_B = 2;
export const BOSS_COL_TELEGRAPH = 3;
export const BOSS_COL_MELEE_STRIKE = 4;
export const BOSS_COL_RANGED_CAST = 5;
export const BOSS_COL_PHASE2_ROAR = 6;
export const BOSS_COL_HURT_RECOIL = 7;
export const BOSS_COL_HURT_FLASH = 8;

export const ALL_REGULAR_MONSTER_IDS: readonly RegularMonsterId[] = [
  'emerald_slime',
  'goblin_raider',
  'ember_wisp',
  'gale_bat',
  'thorn_wolf',
  'spore_shroom',
  'moss_treant',
  'luna_moth'
];

export const ALL_BOSS_IDS: readonly BossMonsterId[] = ['elder_bramble_warden', 'shadowfang_alpha'];

/** Target in-world display box (world pixels, where Player = 32px) per monster species. */
export const REGULAR_MONSTER_WORLD_SIZE: Record<RegularMonsterId, number> = {
  emerald_slime: 24,
  goblin_raider: 30,
  ember_wisp: 26,
  gale_bat: 28,
  thorn_wolf: 34,
  spore_shroom: 28,
  moss_treant: 42,
  luna_moth: 32
};

export const BOSS_WORLD_SIZE: Record<BossMonsterId, number> = {
  elder_bramble_warden: 68,
  shadowfang_alpha: 72
};

export function getMonsterSheetConfig(): {
  path: string;
  frameSize: number;
  cols: number;
  rows: number;
  isHd: boolean;
} {
  return {
    path: 'assets/sprites/monsters_hd.png',
    frameSize: MONSTER_HD_FRAME_SIZE,
    cols: MONSTER_HD_COLS,
    rows: MONSTER_HD_ROWS,
    isHd: true
  };
}

export function getMonsterRenderScale(monsterId: string): number {
  const worldPx = REGULAR_MONSTER_WORLD_SIZE[monsterId as RegularMonsterId] ?? 30;
  return worldPx / MONSTER_HD_FRAME_SIZE;
}

export function getMonsterShadowOffsetY(monsterId: string): number {
  const worldPx = REGULAR_MONSTER_WORLD_SIZE[monsterId as RegularMonsterId] ?? 30;
  return Math.round(worldPx * 0.41);
}

export function getMonsterHpBarOffsetY(monsterId: string): number {
  const worldPx = REGULAR_MONSTER_WORLD_SIZE[monsterId as RegularMonsterId] ?? 30;
  return Math.round(worldPx * 0.5) + 3;
}

export function getBossSheetConfig(): {
  path: string;
  frameSize: number;
  cols: number;
  rows: number;
  isHd: boolean;
} {
  return {
    path: 'assets/sprites/boss_hd.png',
    frameSize: BOSS_HD_FRAME_SIZE,
    cols: BOSS_HD_COLS,
    rows: BOSS_HD_ROWS,
    isHd: true
  };
}

export function getBossRenderScale(bossId: string): number {
  const worldPx = BOSS_WORLD_SIZE[bossId as BossMonsterId] ?? 68;
  return worldPx / BOSS_HD_FRAME_SIZE;
}

export function getBossShadowOffsetY(bossId: string): number {
  const worldPx = BOSS_WORLD_SIZE[bossId as BossMonsterId] ?? 68;
  return Math.round(worldPx * 0.42);
}

export function getBossHpBarOffsetY(bossId: string): number {
  const worldPx = BOSS_WORLD_SIZE[bossId as BossMonsterId] ?? 68;
  return Math.round(worldPx * 0.48) + 4;
}
