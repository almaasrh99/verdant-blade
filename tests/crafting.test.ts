import { describe, expect, it } from 'vitest';
import {
  calculateCraftingRpCost,
  calculateCraftingSuccessRate,
  computeDiminishingMultiplier,
  craftRecipe,
  upgradeWeapon
} from '../src/systems/CraftingSystem';
import { GameStore } from '../src/systems/GameState';

describe('Crafting & Weapon Upgrade System', () => {
  it('applies 50% diminishing returns when repeating the same upgrade material', () => {
    const used: string[] = [];
    expect(computeDiminishingMultiplier(used, 'iron_ore')).toBe(1);
    used.push('iron_ore');
    expect(computeDiminishingMultiplier(used, 'iron_ore')).toBe(0.5);
    used.push('iron_ore');
    expect(computeDiminishingMultiplier(used, 'iron_ore')).toBe(0.25);
    expect(computeDiminishingMultiplier(used, 'fire_crystal')).toBe(1);
  });

  it('upgrades weapon level, adds element/status, and diminishes repeated material bonuses', () => {
    const store = new GameStore();
    store.addItem('iron_ore', 2, 1);
    store.addItem('fire_crystal', 1, 1);
    const swordSlotId = store.state.player.equippedGear.weaponSlotId!;
    const instId = store.state.inventory.find((s) => s.slotId === swordSlotId)!.weaponInstanceId!;

    // First Iron Ore: +5 ATK
    const u1 = upgradeWeapon(store.state, swordSlotId, 'iron_ore');
    expect(u1.ok).toBe(true);
    expect(store.state.weaponInstances[instId].upgradeLevel).toBe(2);
    expect(store.state.weaponInstances[instId].bonusStats.atk).toBe(5);

    // Second Iron Ore: 50% diminishing return -> +3 ATK (rounded 2.5)
    const u2 = upgradeWeapon(store.state, swordSlotId, 'iron_ore');
    expect(u2.ok).toBe(true);
    expect(store.state.weaponInstances[instId].upgradeLevel).toBe(3);
    expect(store.state.weaponInstances[instId].bonusStats.atk).toBe(8);

    // Fire Crystal overrides element to fire and adds burn status
    const u3 = upgradeWeapon(store.state, swordSlotId, 'fire_crystal');
    expect(u3.ok).toBe(true);
    expect(store.state.weaponInstances[instId].elementType).toBe('fire');
    expect(store.state.weaponInstances[instId].statusEffects.some((s) => s.effect === 'burn')).toBe(true);
  });

  it('spikes RP cost and lowers success rate when skill < recipe level, producing Scrap Metal on failure', () => {
    expect(calculateCraftingSuccessRate(1, 5)).toBeLessThan(50);
    expect(calculateCraftingRpCost(20, 1, 5)).toBeGreaterThan(20);

    const store = new GameStore();
    store.addItem('iron_ore', 4, 1);
    store.addItem('monster_fang', 2, 1);

    // Force failure roll (0.99 * 100 >= successRate)
    const failRes = craftRecipe(
      store.state,
      'forge_claymore',
      (id, q, lv) => store.addItem(id, q, lv),
      () => 0.99
    );
    expect(failRes.ok).toBe(true);
    expect(failRes.succeeded).toBe(false);
    expect(failRes.producedItemId).toBe('scrap_metal');
    expect(store.state.inventory.some((s) => s.itemId === 'scrap_metal')).toBe(true);
  });
});
