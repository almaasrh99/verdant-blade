import { ElementType, PlayerData, StatusEffect } from '../types/game';

export interface DamageResult {
  damage: number;
  isCrit: boolean;
  affinity: 'weak' | 'resist' | 'normal';
  appliedStatus: StatusEffect | null;
}

export function getElementalMultiplier(
  attackElement: ElementType,
  targetElement: ElementType,
  targetWeakness: ElementType
): { multiplier: number; affinity: 'weak' | 'resist' | 'normal' } {
  if (attackElement !== 'neutral' && attackElement === targetWeakness) {
    return { multiplier: 1.5, affinity: 'weak' };
  }
  if (attackElement !== 'neutral' && attackElement === targetElement) {
    return { multiplier: 0.75, affinity: 'resist' };
  }
  return { multiplier: 1.0, affinity: 'normal' };
}

export function calculatePlayerHitDamage(params: {
  basePower: number;
  targetDef: number;
  critChance: number;
  attackElement: ElementType;
  targetElement: ElementType;
  targetWeakness: ElementType;
  comboMultiplier?: number;
  statusEffects?: { effect: StatusEffect; chance: number }[];
  rng?: () => number;
}): DamageResult {
  const rand = params.rng ?? Math.random;
  const combo = params.comboMultiplier ?? 1.0;
  const raw = Math.max(2, params.basePower * combo - params.targetDef * 0.45);
  const { multiplier, affinity } = getElementalMultiplier(
    params.attackElement,
    params.targetElement,
    params.targetWeakness
  );
  const isCrit = rand() * 100 < params.critChance;
  const critMult = isCrit ? 1.55 : 1.0;
  const variance = 0.94 + rand() * 0.12;
  const damage = Math.max(1, Math.round(raw * multiplier * critMult * variance));

  let appliedStatus: StatusEffect | null = null;
  if (params.statusEffects && params.statusEffects.length > 0) {
    for (const se of params.statusEffects) {
      if (rand() * 100 < se.chance) {
        appliedStatus = se.effect;
        break;
      }
    }
  }

  return { damage, isCrit, affinity, appliedStatus };
}

export function calculateMonsterHitDamage(
  monsterAtk: number,
  playerDef: number,
  rng: () => number = Math.random
): number {
  const raw = Math.max(1, monsterAtk - playerDef * 0.55);
  return Math.max(1, Math.round(raw * (0.9 + rng() * 0.2)));
}

/**
 * Consumes RP first; per PRD 3.2, if RP is exhausted, remaining cost drains HP.
 */
export function spendRpOrHp(
  player: PlayerData,
  cost: number
): { drainedHp: boolean; fainted: boolean; lowRp: boolean } {
  if (cost <= 0) {
    return { drainedHp: false, fainted: false, lowRp: player.rp / player.maxRp < 0.15 };
  }

  let drainedHp = false;
  if (player.rp >= cost) {
    player.rp -= cost;
  } else {
    const overflow = cost - player.rp;
    player.rp = 0;
    player.hp = Math.max(0, player.hp - overflow);
    drainedHp = true;
  }

  return {
    drainedHp,
    fainted: player.hp <= 0,
    lowRp: player.maxRp > 0 && player.rp / player.maxRp < 0.15
  };
}
