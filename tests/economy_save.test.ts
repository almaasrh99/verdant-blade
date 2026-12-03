import { describe, expect, it } from 'vitest';
import {
  buyShopItem,
  depositToShippingBin,
  getShopCatalog
} from '../src/systems/EconomySystem';
import { GameStore, MAX_INVENTORY_SLOTS } from '../src/systems/GameState';
import { advanceInGameTime, transitionToNextDay } from '../src/systems/TimeSystem';

describe('Economy, Time Cycle, Inventory Overflow & Save/Load', () => {
  it('pays out Shipping Bin at 08:00 AM and unlocks seasonal seeds via shipping quest', () => {
    const store = new GameStore();
    store.addItem('turnip', 5, 2);
    const turnipSlot = store.state.inventory.find((s) => s.itemId === 'turnip')!;

    const shipRes = depositToShippingBin(store.state, turnipSlot.slotId, 5);
    expect(shipRes.ok).toBe(true);
    expect(store.state.quests.unlockedSummerSeeds).toBe(true);
    expect(getShopCatalog(store.state).find((c) => c.itemId === 'pumpkin_seed')?.lockedReason).toBeUndefined();

    // Advance from 06:00 (360) -> 08:00 (480) = 120 real seconds
    const goldBefore = store.state.player.gold;
    const tEvents = advanceInGameTime(store.state, 120, false);
    expect(tEvents.shippingPaidGold).toBe(shipRes.value);
    expect(store.state.player.gold).toBe(goldBefore + shipRes.value);

    // Buy newly unlocked Pumpkin Seeds
    const buyRes = buyShopItem(store.state, 'pumpkin_seed', 1, (id, q, lv) =>
      store.addItem(id, q, lv)
    );
    expect(buyRes.ok).toBe(true);
  });

  it('pauses time when UI is open and triggers faint penalty past 02:00 AM', () => {
    const store = new GameStore();
    const startMin = store.state.time.minutesOfDay;
    advanceInGameTime(store.state, 60, true);
    expect(store.state.time.minutesOfDay).toBe(startMin);

    store.state.time.minutesOfDay = 25 * 60 + 50;
    const ev = advanceInGameTime(store.state, 15, false);
    expect(ev.exhaustionFainted).toBe(true);

    const goldBefore = store.state.player.gold;
    const dayRes = transitionToNextDay(store.state, { fainted: true, rng: () => 0.8 });
    expect(dayRes.clinicFeeGold).toBeGreaterThan(0);
    expect(store.state.player.gold).toBe(goldBefore - dayRes.clinicFeeGold);
    expect(store.state.time.minutesOfDay).toBe(8 * 60);
  });

  it('drops items on the ground when inventory is full until next day transition', () => {
    const store = new GameStore();
    // Fill remaining inventory slots up to MAX_INVENTORY_SLOTS
    let idx = 0;
    while (store.state.inventory.length < MAX_INVENTORY_SLOTS) {
      store.addItem('broad_short_sword', 1, 1);
      idx++;
      if (idx > 40) break;
    }
    expect(store.state.inventory.length).toBe(MAX_INVENTORY_SLOTS);

    const dropRes = store.addOrDropItem('dungeon_1', 100, 100, 'fire_crystal', 1, 1);
    expect(dropRes.added).toBe(false);
    expect(dropRes.dropped).toBe(true);
    expect(store.state.worldDrops).toHaveLength(1);

    transitionToNextDay(store.state, { fainted: false });
    expect(store.state.worldDrops).toHaveLength(0);
  });

  it('persists and restores SaveState via storage', () => {
    const mem: Record<string, string> = {};
    (globalThis as unknown as { localStorage: Storage }).localStorage = {
      getItem: (k: string) => mem[k] ?? null,
      setItem: (k: string, v: string) => {
        mem[k] = v;
      },
      removeItem: (k: string) => {
        delete mem[k];
      },
      clear: () => {},
      key: () => null,
      length: 0
    };

    const store = new GameStore();
    store.state.player.gold = 999;
    expect(store.saveGame()).toBe(true);

    const store2 = new GameStore();
    expect(store2.loadGame()).toBe(true);
    expect(store2.state.player.gold).toBe(999);
  });
});
