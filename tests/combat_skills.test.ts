import { describe, expect, it } from 'vitest';
import {
  calculatePlayerHitDamage,
  getElementalMultiplier,
  spendRpOrHp
} from '../src/systems/CombatMath';
import { GameStore } from '../src/systems/GameState';
import { gainSkillExp, getDerivedStats } from '../src/systems/SkillSystem';

describe('Combat Math & Skill Progression', () => {
  it('computes elemental weakness (1.5x) and resistance (0.75x)', () => {
    expect(getElementalMultiplier('fire', 'earth', 'fire')).toEqual({
      multiplier: 1.5,
      affinity: 'weak'
    });
    expect(getElementalMultiplier('fire', 'fire', 'water')).toEqual({
      multiplier: 0.75,
      affinity: 'resist'
    });

    const hit = calculatePlayerHitDamage({
      basePower: 20,
      targetDef: 4,
      critChance: 100,
      attackElement: 'fire',
      targetElement: 'earth',
      targetWeakness: 'fire',
      rng: () => 0.5
    });
    expect(hit.isCrit).toBe(true);
    expect(hit.affinity).toBe('weak');
    expect(hit.damage).toBeGreaterThan(35);
  });

  it('drains HP when RP hits zero and flags low RP below 15%', () => {
    const store = new GameStore();
    store.state.player.rp = 10;
    store.state.player.hp = 100;

    const res = spendRpOrHp(store.state.player, 25);
    expect(store.state.player.rp).toBe(0);
    expect(store.state.player.hp).toBe(85);
    expect(res.drainedHp).toBe(true);
    expect(res.lowRp).toBe(true);
    expect(res.fainted).toBe(false);
  });

  it('grants permanent stats on skill level-up and enforces weapon shield compatibility', () => {
    const store = new GameStore();
    const initialMaxRp = store.state.player.maxRp;
    const lvRes = gainSkillExp(store.state.player, 'farming', 30);
    expect(lvRes.leveledUp).toBe(true);
    expect(store.state.player.maxRp).toBeGreaterThan(initialMaxRp);

    // Equip Wooden Shield with Short Sword (allowed)
    store.addItem('wooden_shield', 1, 1);
    const shieldMsg = store.equipSlot(
      store.state.inventory.find((s) => s.itemId === 'wooden_shield')!.slotId
    );
    expect(shieldMsg).toContain('Wooden Shield');
    expect(getDerivedStats(store.state).canUseShield).toBe(true);

    // Switch to Dual Blades -> shield automatically unequipped & incompatible
    store.addItem('twin_fangs_dual', 1, 1);
    const dualSlot = store.state.inventory.find((s) => s.itemId === 'twin_fangs_dual')!;
    store.equipSlot(dualSlot.slotId);
    expect(getDerivedStats(store.state).canUseShield).toBe(false);
    expect(store.state.player.equippedGear.shieldItemId).toBeNull();
  });
});
