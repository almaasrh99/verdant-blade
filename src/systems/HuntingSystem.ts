import { SaveState, ZoneId } from '../types/game';
import { gainSkillExp, grantCharacterExp } from './SkillSystem';

export type WildPreyId = 'wild_rabbit' | 'forest_deer' | 'wild_boar' | 'mountain_ibex';

export interface PreyLootEntry {
  itemId: string;
  dropRate: number;
  minQty?: number;
  maxQty?: number;
}

export interface WildPreySpec {
  preyId: WildPreyId;
  name: string;
  spriteRow: number;
  maxHp: number;
  walkSpeed: number;
  fleeSpeed: number;
  spookRadius: number;
  expReward: number;
  huntingExp: number;
  lootTable: PreyLootEntry[];
}

export const WILD_PREY_SPECS: Record<WildPreyId, WildPreySpec> = {
  wild_rabbit: {
    preyId: 'wild_rabbit',
    name: 'Kelinci Liar',
    spriteRow: 0,
    maxHp: 20,
    walkSpeed: 28,
    fleeSpeed: 74,
    spookRadius: 68,
    expReward: 10,
    huntingExp: 12,
    lootTable: [
      { itemId: 'wild_meat', dropRate: 0.92, minQty: 1, maxQty: 1 },
      { itemId: 'wind_feather', dropRate: 0.18, minQty: 1, maxQty: 1 }
    ]
  },
  forest_deer: {
    preyId: 'forest_deer',
    name: 'Rusa Rimba',
    spriteRow: 1,
    maxHp: 46,
    walkSpeed: 23,
    fleeSpeed: 84,
    spookRadius: 84,
    expReward: 20,
    huntingExp: 18,
    lootTable: [
      { itemId: 'wild_meat', dropRate: 1.0, minQty: 1, maxQty: 2 },
      { itemId: 'stag_antler', dropRate: 0.58, minQty: 1, maxQty: 1 }
    ]
  },
  wild_boar: {
    preyId: 'wild_boar',
    name: 'Babi Hutan',
    spriteRow: 2,
    maxHp: 64,
    walkSpeed: 21,
    fleeSpeed: 66,
    spookRadius: 72,
    expReward: 26,
    huntingExp: 22,
    lootTable: [
      { itemId: 'boar_cut', dropRate: 1.0, minQty: 1, maxQty: 2 },
      { itemId: 'boar_tusk', dropRate: 0.65, minQty: 1, maxQty: 1 }
    ]
  },
  mountain_ibex: {
    preyId: 'mountain_ibex',
    name: 'Kambing Gunung Es',
    spriteRow: 3,
    maxHp: 74,
    walkSpeed: 24,
    fleeSpeed: 72,
    spookRadius: 80,
    expReward: 32,
    huntingExp: 26,
    lootTable: [
      { itemId: 'boar_cut', dropRate: 1.0, minQty: 1, maxQty: 2 },
      { itemId: 'alpine_horn', dropRate: 0.68, minQty: 1, maxQty: 1 }
    ]
  }
};

export interface PreyZoneSpawn {
  preyId: WildPreyId;
  tx: number;
  ty: number;
}

export const PREY_ZONE_SPAWNS: Partial<Record<ZoneId, PreyZoneSpawn[]>> = {
  farm: [
    { preyId: 'wild_rabbit', tx: 62, ty: 14 },
    { preyId: 'wild_rabbit', tx: 65, ty: 18 },
    { preyId: 'wild_rabbit', tx: 68, ty: 22 }
  ],
  wild_forest: [
    { preyId: 'wild_rabbit', tx: 7, ty: 6 },
    { preyId: 'wild_rabbit', tx: 19, ty: 19 },
    { preyId: 'forest_deer', tx: 15, ty: 7 },
    { preyId: 'forest_deer', tx: 34, ty: 7 },
    { preyId: 'forest_deer', tx: 33, ty: 20 },
    { preyId: 'wild_boar', tx: 9, ty: 24 },
    { preyId: 'wild_boar', tx: 35, ty: 11 }
  ],
  highland_peaks: [
    { preyId: 'wild_rabbit', tx: 35, ty: 22 },
    { preyId: 'wild_rabbit', tx: 10, ty: 22 },
    { preyId: 'mountain_ibex', tx: 9, ty: 13 },
    { preyId: 'mountain_ibex', tx: 32, ty: 13 },
    { preyId: 'mountain_ibex', tx: 11, ty: 5 },
    { preyId: 'mountain_ibex', tx: 25, ty: 6 }
  ]
};

export function calculateHuntHitDamage(
  baseDamage: number,
  huntingLevel: number,
  isBowShot: boolean,
  isCrit: boolean
): number {
  const hunterMult = (isBowShot ? 1.35 : 1.0) * (1 + Math.max(0, huntingLevel - 1) * 0.04);
  return Math.max(1, Math.round(baseDamage * hunterMult * (isCrit ? 1.5 : 1.0)));
}

export function recordPreyCapture(
  state: SaveState,
  preyId: WildPreyId
): { huntingLeveledUp: boolean; newHuntingLevel: number; charLeveledUp: boolean } {
  const spec = WILD_PREY_SPECS[preyId];
  state.huntingCaught ??= {};
  state.huntingCaught[preyId] = (state.huntingCaught[preyId] ?? 0) + 1;
  const huntingRes = gainSkillExp(state.player, 'hunting', spec.huntingExp);
  const charLeveledUp = grantCharacterExp(state.player, spec.expReward);
  return {
    huntingLeveledUp: huntingRes.leveledUp,
    newHuntingLevel: huntingRes.newLevel,
    charLeveledUp
  };
}
