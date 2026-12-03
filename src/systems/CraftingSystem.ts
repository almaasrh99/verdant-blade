import { ITEMS } from '../data/items';
import { RECIPES } from '../data/recipes';
import { RecipeDef, SaveState, StatBonuses, WeaponInstance } from '../types/game';
import { spendRpOrHp } from './CombatMath';
import { gainSkillExp } from './SkillSystem';

export function computeDiminishingMultiplier(usedMaterials: string[], materialId: string): number {
  const priorUses = usedMaterials.filter((id) => id === materialId).length;
  return Math.pow(0.5, priorUses);
}

export function calculateCraftingSuccessRate(skillLevel: number, recipeLevel: number): number {
  if (skillLevel >= recipeLevel) {
    return Math.min(100, 95 + (skillLevel - recipeLevel) * 2);
  }
  const diff = recipeLevel - skillLevel;
  return Math.max(20, 95 - diff * 22);
}

export function calculateCraftingRpCost(
  baseRpCost: number,
  skillLevel: number,
  recipeLevel: number
): number {
  if (skillLevel >= recipeLevel) {
    const reduction = Math.min(0.35, (skillLevel - recipeLevel) * 0.04);
    return Math.max(2, Math.round(baseRpCost * (1 - reduction)));
  }
  const diff = recipeLevel - skillLevel;
  return Math.round(baseRpCost * (1 + diff * 0.45));
}

export interface CraftResult {
  ok: boolean;
  succeeded: boolean;
  message: string;
  producedItemId?: string;
  producedLevel?: number;
  fainted?: boolean;
}

export function findInventoryCount(state: SaveState, itemId: string): number {
  return state.inventory
    .filter((s) => s.itemId === itemId)
    .reduce((sum, s) => sum + s.quantity, 0);
}

export function consumeIngredients(
  state: SaveState,
  reqs: { itemId: string; qty: number }[]
): boolean {
  for (const r of reqs) {
    if (findInventoryCount(state, r.itemId) < r.qty) return false;
  }
  for (const r of reqs) {
    let remaining = r.qty;
    for (let i = state.inventory.length - 1; i >= 0 && remaining > 0; i--) {
      const slot = state.inventory[i];
      if (slot.itemId !== r.itemId) continue;
      const take = Math.min(remaining, slot.quantity);
      slot.quantity -= take;
      remaining -= take;
      if (slot.quantity <= 0) {
        if (state.player.equippedGear.weaponSlotId === slot.slotId) {
          state.player.equippedGear.weaponSlotId = null;
        }
        state.quickbarSlotIds = state.quickbarSlotIds.map((id) => (id === slot.slotId ? null : id));
        state.inventory.splice(i, 1);
      }
    }
  }
  return true;
}

export function getAverageIngredientLevel(
  state: SaveState,
  reqs: { itemId: string; qty: number }[]
): number {
  let totalLv = 0;
  let totalItems = 0;
  for (const r of reqs) {
    const matching = state.inventory.filter((s) => s.itemId === r.itemId);
    if (matching.length > 0) {
      totalLv += matching[0].level * r.qty;
      totalItems += r.qty;
    }
  }
  return totalItems > 0 ? Math.max(1, Math.min(10, Math.round(totalLv / totalItems))) : 1;
}

export function craftRecipe(
  state: SaveState,
  recipeId: string,
  addItemFn: (itemId: string, qty: number, level?: number) => boolean,
  rng: () => number = Math.random
): CraftResult {
  const recipe: RecipeDef | undefined = RECIPES.find((r) => r.recipeId === recipeId);
  if (!recipe) return { ok: false, succeeded: false, message: 'Resep tidak ditemukan.' };

  for (const ing of recipe.ingredients) {
    if (findInventoryCount(state, ing.itemId) < ing.qty) {
      return { ok: false, succeeded: false, message: 'Bahan tidak mencukupi.' };
    }
  }

  const skillId = recipe.station === 'forge' ? 'forging' : 'cooking';
  const skillLevel = state.player.skillLevels[skillId].level;
  const rpCost = calculateCraftingRpCost(recipe.rpCost, skillLevel, recipe.recipeLevel);
  const successRate = calculateCraftingSuccessRate(skillLevel, recipe.recipeLevel);
  const avgLevel = getAverageIngredientLevel(state, recipe.ingredients);

  consumeIngredients(state, recipe.ingredients);
  const rpRes = spendRpOrHp(state.player, rpCost);

  const succeeded = rng() * 100 < successRate;
  if (!succeeded) {
    const failItem = recipe.station === 'forge' ? 'scrap_metal' : 'failed_dish';
    addItemFn(failItem, 1, 1);
    gainSkillExp(state.player, skillId, 5);
    return {
      ok: true,
      succeeded: false,
      producedItemId: failItem,
      fainted: rpRes.fainted,
      message: `Crafting gagal! Menghasilkan ${ITEMS[failItem].name}.`
    };
  }

  const outLevel = recipe.station === 'cooking' ? avgLevel : 1;
  addItemFn(recipe.resultItemId, recipe.resultQty, outLevel);
  gainSkillExp(state.player, skillId, 16 + recipe.recipeLevel * 4);

  return {
    ok: true,
    succeeded: true,
    producedItemId: recipe.resultItemId,
    producedLevel: outLevel,
    fainted: rpRes.fainted,
    message: `Berhasil membuat ${ITEMS[recipe.resultItemId].name}!`
  };
}

export interface UpgradePreview {
  nextLevel: number;
  rpCost: number;
  diminishingFactor: number;
  appliedBonuses: StatBonuses;
  elementOverride?: string;
}

export function previewWeaponUpgrade(
  inst: WeaponInstance,
  materialId: string,
  forgingSkillLevel: number
): UpgradePreview | null {
  const mat = ITEMS[materialId];
  if (!mat || inst.upgradeLevel >= 10) return null;

  const mult = computeDiminishingMultiplier(inst.usedMaterials, materialId);
  const baseBonus = mat.upgradeBonuses?.stats ?? { atk: 1 };
  const appliedBonuses: StatBonuses = {};
  for (const [k, v] of Object.entries(baseBonus)) {
    if (typeof v === 'number' && v > 0) {
      const scaled = Math.max(mult >= 0.5 ? 1 : 0, Math.round(v * mult));
      if (scaled > 0) {
        (appliedBonuses as Record<string, number>)[k] = scaled;
      }
    }
  }

  const baseRp = 10 + inst.upgradeLevel * 2;
  const rpCost = Math.max(4, Math.round(baseRp * Math.max(0.65, 1 - (forgingSkillLevel - 1) * 0.04)));

  return {
    nextLevel: inst.upgradeLevel + 1,
    rpCost,
    diminishingFactor: mult,
    appliedBonuses,
    elementOverride: mat.upgradeBonuses?.elementOverride
  };
}

export function upgradeWeapon(
  state: SaveState,
  weaponSlotId: string,
  materialId: string
): { ok: boolean; message: string; fainted?: boolean } {
  const slot = state.inventory.find((s) => s.slotId === weaponSlotId);
  if (!slot || !slot.weaponInstanceId) {
    return { ok: false, message: 'Pilih senjata untuk di-upgrade.' };
  }
  const inst = state.weaponInstances[slot.weaponInstanceId];
  if (!inst) return { ok: false, message: 'Data senjata tidak valid.' };
  if (inst.upgradeLevel >= 10) {
    return { ok: false, message: 'Senjata sudah mencapai level maksimal (Lv. 10).' };
  }
  if (findInventoryCount(state, materialId) < 1) {
    return { ok: false, message: 'Material tidak tersedia di tas.' };
  }

  const forgingLv = state.player.skillLevels.forging.level;
  const prev = previewWeaponUpgrade(inst, materialId, forgingLv);
  if (!prev) return { ok: false, message: 'Upgrade tidak valid.' };

  consumeIngredients(state, [{ itemId: materialId, qty: 1 }]);
  const rpRes = spendRpOrHp(state.player, prev.rpCost);

  inst.upgradeLevel = prev.nextLevel;
  for (const [k, v] of Object.entries(prev.appliedBonuses)) {
    const key = k as keyof StatBonuses;
    inst.bonusStats[key] = (inst.bonusStats[key] ?? 0) + (v ?? 0);
  }

  const mat = ITEMS[materialId];
  if (mat.upgradeBonuses?.elementOverride) {
    inst.elementType = mat.upgradeBonuses.elementOverride;
  }
  if (mat.upgradeBonuses?.statusEffect && mat.upgradeBonuses.statusChance) {
    const scaledChance = Math.max(5, Math.round(mat.upgradeBonuses.statusChance * prev.diminishingFactor));
    const existing = inst.statusEffects.find((s) => s.effect === mat.upgradeBonuses!.statusEffect);
    if (existing) {
      existing.chance = Math.min(75, existing.chance + scaledChance);
    } else {
      inst.statusEffects.push({ effect: mat.upgradeBonuses.statusEffect, chance: scaledChance });
    }
  }
  inst.usedMaterials.push(materialId);
  gainSkillExp(state.player, 'forging', 14);

  const dimText =
    prev.diminishingFactor < 1 ? ` (Efek ${Math.round(prev.diminishingFactor * 100)}% - diminishing)` : '';
  return {
    ok: true,
    fainted: rpRes.fainted,
    message: `${ITEMS[inst.baseItemId].name} naik ke Lv.${inst.upgradeLevel}!${dimText}`
  };
}
