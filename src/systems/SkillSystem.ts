import { ITEMS } from '../data/items';
import {
  ElementType,
  PlayerData,
  SaveState,
  SkillCategory,
  SkillId,
  SkillProgress,
  StatusEffect
} from '../types/game';

export interface SkillMeta {
  id: SkillId;
  name: string;
  category: SkillCategory;
  bonusSummary: string;
}

export const SKILL_METADATA: SkillMeta[] = [
  { id: 'farming', name: 'Farming', category: 'farming', bonusSummary: '+2 Max RP, +1 STR, +1 VIT / Lv' },
  { id: 'logging', name: 'Logging', category: 'farming', bonusSummary: '+2 Max RP, +1 STR / Lv' },
  { id: 'mining', name: 'Mining', category: 'farming', bonusSummary: '+2 Max RP, +1 VIT / Lv' },
  { id: 'fishing', name: 'Fishing', category: 'survival', bonusSummary: '+2 Max RP, +1 INT, Peluang Ikan Langka / Lv' },
  { id: 'hunting', name: 'Hunting', category: 'survival', bonusSummary: '+2 Max RP, +1 STR, +1 CRIT tiap 2 Lv' },
  { id: 'short_sword', name: 'Short Sword', category: 'weapon', bonusSummary: '+2 STR (+ATK) / Lv' },
  { id: 'long_sword', name: 'Long Sword', category: 'weapon', bonusSummary: '+2 STR (+ATK) / Lv' },
  { id: 'spear', name: 'Spear', category: 'weapon', bonusSummary: '+2 STR (+ATK) / Lv' },
  { id: 'dual_blades', name: 'Dual Blades', category: 'weapon', bonusSummary: '+1 STR, +1 CRIT / Lv' },
  { id: 'magic', name: 'Magic', category: 'weapon', bonusSummary: '+2 INT (+MATK), +2 Max RP / Lv' },
  { id: 'forging', name: 'Forging', category: 'crafting', bonusSummary: '+2 Max RP, -RP Cost / Lv' },
  { id: 'cooking', name: 'Cooking', category: 'crafting', bonusSummary: '+2 Max RP, +1 INT / Lv' },
  { id: 'walking', name: 'Walking', category: 'survival', bonusSummary: '+4 Max HP, +1 VIT / Lv' },
  { id: 'sleeping', name: 'Sleeping', category: 'survival', bonusSummary: '+5 Max HP, +2 Max RP / Lv' },
  { id: 'resistance', name: 'Resistance', category: 'survival', bonusSummary: '+4 Max HP, +1 VIT / Lv' }
];

export function createInitialSkills(): Record<SkillId, SkillProgress> {
  const skills = {} as Record<SkillId, SkillProgress>;
  for (const meta of SKILL_METADATA) {
    skills[meta.id] = { level: 1, exp: 0, nextExp: 25 };
  }
  return skills;
}

export function gainSkillExp(
  player: PlayerData,
  skillId: SkillId,
  amount: number
): { leveledUp: boolean; newLevel: number } {
  const prog = (player.skillLevels[skillId] ??= { level: 1, exp: 0, nextExp: 25 });
  prog.exp += amount;
  let leveledUp = false;

  while (prog.exp >= prog.nextExp) {
    prog.exp -= prog.nextExp;
    prog.level += 1;
    prog.nextExp = Math.round(25 * Math.pow(1.32, prog.level - 1));
    leveledUp = true;
    applySkillLevelBonus(player, skillId);
  }
  return { leveledUp, newLevel: prog.level };
}

function applySkillLevelBonus(player: PlayerData, skillId: SkillId): void {
  switch (skillId) {
    case 'farming':
      player.maxRp += 2;
      player.rp = Math.min(player.maxRp, player.rp + 2);
      player.baseStats.str += 1;
      player.baseStats.vit += 1;
      break;
    case 'logging':
      player.maxRp += 2;
      player.baseStats.str += 1;
      break;
    case 'hunting':
      player.maxRp += 2;
      player.baseStats.str += 1;
      break;
    case 'fishing':
      player.maxRp += 2;
      player.baseStats.int += 1;
      break;
    case 'mining':
      player.maxRp += 2;
      player.baseStats.vit += 1;
      break;
    case 'short_sword':
    case 'long_sword':
    case 'spear':
      player.baseStats.str += 2;
      break;
    case 'dual_blades':
      player.baseStats.str += 1;
      break;
    case 'magic':
      player.baseStats.int += 2;
      player.maxRp += 2;
      break;
    case 'forging':
      player.maxRp += 2;
      break;
    case 'cooking':
      player.maxRp += 2;
      player.baseStats.int += 1;
      break;
    case 'walking':
    case 'resistance':
      player.maxHp += 4;
      player.hp = Math.min(player.maxHp, player.hp + 4);
      player.baseStats.vit += 1;
      break;
    case 'sleeping':
      player.maxHp += 5;
      player.maxRp += 2;
      break;
  }
}

export function grantCharacterExp(player: PlayerData, exp: number): boolean {
  player.exp += exp;
  let leveled = false;
  while (player.exp >= player.nextExp) {
    player.exp -= player.nextExp;
    player.level += 1;
    player.nextExp = Math.round(50 * Math.pow(1.35, player.level - 1));
    player.maxHp += 12;
    player.maxRp += 6;
    player.baseStats.str += 2;
    player.baseStats.vit += 2;
    player.baseStats.int += 1;
    player.hp = player.maxHp;
    player.rp = player.maxRp;
    leveled = true;
  }
  return leveled;
}

export interface DerivedStats {
  atk: number;
  def: number;
  matk: number;
  mdef: number;
  crit: number;
  str: number;
  vit: number;
  int: number;
  maxHp: number;
  maxRp: number;
  element: ElementType;
  statusEffects: { effect: StatusEffect; chance: number }[];
  canUseShield: boolean;
}

export function getDerivedStats(state: SaveState): DerivedStats {
  const { player } = state;
  let str = player.baseStats.str;
  let vit = player.baseStats.vit;
  let int = player.baseStats.int;
  let atk = 4 + str;
  let def = 2 + Math.floor(vit * 0.8);
  let matk = 4 + int;
  let mdef = 2 + Math.floor(int * 0.7);
  let crit =
    5 +
    Math.max(0, (player.skillLevels.dual_blades?.level ?? 1) - 1) +
    Math.floor(Math.max(0, (player.skillLevels.hunting?.level ?? 1) - 1) / 2);
  let maxHp = player.maxHp;
  let maxRp = player.maxRp;
  let element: ElementType = 'neutral';
  let statusEffects: { effect: StatusEffect; chance: number }[] = [];
  let canUseShield = true;

  const weaponSlot = state.inventory.find((s) => s.slotId === player.equippedGear.weaponSlotId);
  if (weaponSlot) {
    const baseItem = ITEMS[weaponSlot.itemId];
    const prof = baseItem?.weaponProfile;
    const inst = weaponSlot.weaponInstanceId
      ? state.weaponInstances[weaponSlot.weaponInstanceId]
      : undefined;

    if (prof) {
      atk += prof.baseAtk;
      matk += prof.baseMatk;
      crit += prof.baseCrit;
      canUseShield = prof.canUseShield;
    }
    if (inst) {
      atk += (inst.upgradeLevel - 1) * 2 + (inst.bonusStats.atk ?? 0);
      def += inst.bonusStats.def ?? 0;
      matk += (inst.upgradeLevel - 1) + (inst.bonusStats.matk ?? 0);
      mdef += inst.bonusStats.mdef ?? 0;
      crit += inst.bonusStats.crit ?? 0;
      maxHp += inst.bonusStats.maxHp ?? 0;
      maxRp += inst.bonusStats.maxRp ?? 0;
      element = inst.elementType;
      statusEffects = inst.statusEffects;
    }
  }

  if (canUseShield && player.equippedGear.shieldItemId) {
    const shield = ITEMS[player.equippedGear.shieldItemId]?.shieldStats;
    if (shield) {
      def += shield.def ?? 0;
      mdef += shield.mdef ?? 0;
      maxHp += shield.maxHp ?? 0;
    }
  }

  if (player.equippedGear.accessoryItemId) {
    const acc = ITEMS[player.equippedGear.accessoryItemId]?.accessoryStats;
    if (acc) {
      atk += acc.atk ?? 0;
      def += acc.def ?? 0;
      matk += acc.matk ?? 0;
      mdef += acc.mdef ?? 0;
      crit += acc.crit ?? 0;
      maxRp += acc.maxRp ?? 0;
      maxHp += acc.maxHp ?? 0;
    }
  }

  for (const buff of player.activeBuffs) {
    atk += buff.stats.atk ?? 0;
    def += buff.stats.def ?? 0;
    matk += buff.stats.matk ?? 0;
    mdef += buff.stats.mdef ?? 0;
    crit += buff.stats.crit ?? 0;
    maxHp += buff.stats.maxHp ?? 0;
    maxRp += buff.stats.maxRp ?? 0;
  }

  return {
    atk,
    def,
    matk,
    mdef,
    crit: Math.min(85, crit),
    str,
    vit,
    int,
    maxHp,
    maxRp,
    element,
    statusEffects,
    canUseShield
  };
}
