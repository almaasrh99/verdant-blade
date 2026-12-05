import { describe, expect, it } from 'vitest';
import { ACTIVE_SKILLS, ITEMS } from '../src/data/items';
import {
  buyShopItem,
  depositToShippingBin,
  getShopCatalog
} from '../src/systems/EconomySystem';
import { GameStore, MAX_INVENTORY_SLOTS } from '../src/systems/GameState';
import {
  getIconSheetConfig,
  ICON_HD_COLS,
  ICON_HD_FRAME_SIZE,
  ICON_HD_ROWS,
  ICON_WORLD_BASE_SCALE
} from '../src/systems/IconVisuals';
import { advanceInGameTime, transitionToNextDay } from '../src/systems/TimeSystem';
import { iconStyle } from '../src/ui/UiStyles';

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

  it('maps all 81 registered items and 5 active skills to unique smooth 128x128 HD icon slots', () => {
    const cfg = getIconSheetConfig();
    expect(cfg).toEqual({
      path: 'assets/sprites/icons_hd.png',
      frameSize: ICON_HD_FRAME_SIZE,
      cols: ICON_HD_COLS,
      rows: ICON_HD_ROWS,
      isHd: true
    });
    expect(ICON_WORLD_BASE_SCALE).toBeCloseTo(16 / 128, 6);

    const allItems = Object.values(ITEMS);
    expect(allItems).toHaveLength(81);
    const seen = new Set<string>();
    for (const item of allItems) {
      expect(item.iconCol).toBeGreaterThanOrEqual(0);
      expect(item.iconCol).toBeLessThan(ICON_HD_COLS);
      expect(item.iconRow).toBeGreaterThanOrEqual(0);
      expect(item.iconRow).toBeLessThan(ICON_HD_ROWS);
      const key = `${item.iconRow},${item.iconCol}`;
      expect(seen.has(key), `Duplicate icon slot ${key} for ${item.itemId}`).toBe(false);
      seen.add(key);
    }

    const skillKeys = new Set(Object.values(ACTIVE_SKILLS).map((s) => `${s.iconRow},${s.iconCol}`));
    expect(skillKeys.size).toBe(Object.keys(ACTIVE_SKILLS).length);

    const css = iconStyle(8, 6, 32);
    expect(css).toContain('icons_hd.png');
    expect(css).toContain('image-rendering:auto');
    expect(css).toContain('background-size:384px 224px');
  });
});
