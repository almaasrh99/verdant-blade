export type VillageAnimalKind = 'cat' | 'chicken_white' | 'chicken_brown' | 'bird' | 'cow' | 'sheep';
export type WildPreyKind = 'wild_rabbit' | 'forest_deer' | 'wild_boar' | 'mountain_ibex';

export const ANIMAL_HD_FRAME_SIZE = 256;
export const ANIMAL_LEGACY_FRAME_SIZE = 24;
export const PREY_HD_FRAME_SIZE = 256;
export const PREY_LEGACY_FRAME_SIZE = 32;

export const ALL_VILLAGE_ANIMAL_KINDS: readonly VillageAnimalKind[] = [
  'cat',
  'chicken_white',
  'chicken_brown',
  'bird',
  'cow',
  'sheep'
];

export const ALL_WILD_PREY_KINDS: readonly WildPreyKind[] = [
  'wild_rabbit',
  'forest_deer',
  'wild_boar',
  'mountain_ibex'
];

/** Target in-world display box (world pixels, where Player = 32px) per species for cozy RPG scale harmony. */
export const VILLAGE_ANIMAL_WORLD_SIZE: Record<VillageAnimalKind, number> = {
  cow: 34,
  sheep: 29,
  cat: 21,
  chicken_white: 19,
  chicken_brown: 19,
  bird: 15
};

export const WILD_PREY_WORLD_SIZE: Record<WildPreyKind, number> = {
  forest_deer: 40,
  mountain_ibex: 36,
  wild_boar: 31,
  wild_rabbit: 18
};

/** Grounded shadow Y offset relative to sprite center (aligned with ANIMAL_FOOT_Y = 236 inside 256x256). */
export function getVillageAnimalShadowOffsetY(kind: VillageAnimalKind): number {
  const worldPx = VILLAGE_ANIMAL_WORLD_SIZE[kind];
  // Foot rests at (236 - 128) / 256 = 0.422 of sprite height below center
  return Math.round(worldPx * 0.41);
}

export function getVillageAnimalSheetConfig(): { path: string; frameSize: number; isHd: boolean } {
  return {
    path: 'assets/sprites/animals_hd.png',
    frameSize: ANIMAL_HD_FRAME_SIZE,
    isHd: true
  };
}

export function getVillageAnimalRenderScale(kind: VillageAnimalKind): number {
  return VILLAGE_ANIMAL_WORLD_SIZE[kind] / ANIMAL_HD_FRAME_SIZE;
}

export function getWildPreySheetConfig(): { path: string; frameSize: number; isHd: boolean } {
  return {
    path: 'assets/sprites/prey_hd.png',
    frameSize: PREY_HD_FRAME_SIZE,
    isHd: true
  };
}

export function getWildPreyRenderScale(kind: WildPreyKind): number {
  return WILD_PREY_WORLD_SIZE[kind] / PREY_HD_FRAME_SIZE;
}

export function getWildPreyShadowOffsetY(kind: WildPreyKind): number {
  return Math.round(WILD_PREY_WORLD_SIZE[kind] * 0.41);
}

export function getWildPreyHpBarOffsetY(kind: WildPreyKind): number {
  return Math.round(WILD_PREY_WORLD_SIZE[kind] * 0.52) + 2;
}
