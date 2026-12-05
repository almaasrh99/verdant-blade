import { describe, expect, it } from 'vitest';
import {
  ALL_WILD_PREY_KINDS,
  getWildPreyHpBarOffsetY,
  getWildPreyRenderScale,
  getWildPreyShadowOffsetY,
  getWildPreySheetConfig,
  PREY_HD_FRAME_SIZE
} from '../src/systems/AnimalVisuals';
import {
  getFishingRodTipOffset,
  PLAYER_ACTION_ANIM_SPECS,
  PLAYER_FRAME_SIZE,
  PLAYER_RENDER_SCALE,
  PLAYER_SHEET_COLS,
  PLAYER_SHEET_ROWS,
  PLAYER_WALK_HD_COLS
} from '../src/systems/PlayerActionVisuals';
import { ITEMS } from '../src/data/items';
import { craftRecipe } from '../src/systems/CraftingSystem';
import { ensureDailyQuestsForToday } from '../src/systems/DailyQuestSystem';
import { buyShopItem, getShopCatalogFor } from '../src/systems/EconomySystem';
import {
  computeRiverFishSpots,
  findTargetFishingTile,
  isFishableWaterTile,
  pickCaughtFish,
  recordFishCatch,
  rollBiteDelayMs
} from '../src/systems/FishingSystem';
import { createNewGameState, GameStore } from '../src/systems/GameState';
import {
  ensureStoryAndRelations,
  getGiftPreferenceTier,
  giftNpcFromInventory,
  NPC_PROFILES,
  talkToNpc,
  triggerNpcSpecial
} from '../src/systems/StorySystem';
import {
  calculateHuntHitDamage,
  PREY_ZONE_SPAWNS,
  recordPreyCapture,
  WILD_PREY_SPECS
} from '../src/systems/HuntingSystem';
import {
  ANIMAL_FOOT_BOX,
  buildZoneStaticSolids,
  isFootBoxBlocked
} from '../src/world/WorldPhysics';
import { TILE_SIZE, ZONES } from '../src/world/ZoneDefinitions';

describe('Fishing & Hunting Package (Finn Pier, Baitless Rivers, Wild Game & Bow)', () => {
  it('gifts a FREE fishing rod from pier NPC Finn without spending Gold or needing bait', () => {
    const store = new GameStore();
    const startGold = store.state.player.gold;

    expect(NPC_PROFILES.finn).toBeDefined();
    expect(store.state.story?.finnRodGiven).toBe(false);
    expect(store.state.inventory.some((s) => s.itemId === 'fishing_rod')).toBe(false);

    const talkRes = talkToNpc(store.state, 'finn', (id, q, lv) => store.addItem(id, q, lv));
    expect(store.state.story?.finnRodGiven).toBe(true);
    expect(store.state.player.gold).toBe(startGold);
    expect(store.state.inventory.some((s) => s.itemId === 'fishing_rod')).toBe(true);
    expect(talkRes.storyAnnouncements.some((m) => m.includes('GRATIS'))).toBe(true);

    // Second talk or special action does not duplicate the rod and opens dock_shop
    const specialRes = triggerNpcSpecial(store.state, 'finn', (id, q, lv) => store.addItem(id, q, lv));
    expect(specialRes.openShopId).toBe('dock_shop');
    expect(store.state.inventory.filter((s) => s.itemId === 'fishing_rod')).toHaveLength(1);

    // Can also receive rod straight from dock special on fresh state before talking
    const fresh = new GameStore();
    const freshSpecial = triggerNpcSpecial(fresh.state, 'finn', (id, q, lv) => fresh.addItem(id, q, lv));
    expect(freshSpecial.ok).toBe(true);
    expect(freshSpecial.openShopId).toBe('dock_shop');
    expect(fresh.state.inventory.some((s) => s.itemId === 'fishing_rod')).toBe(true);
  });

  it('allows baitless fishing in every river & lake across farm, wild_forest & highland_peaks with biome species', () => {
    // Farm South Valley River & Redesigned 76x48 T-Head Danau Selatan Pier
    expect(findTargetFishingTile(ZONES.farm, 26 * TILE_SIZE + 8, 41 * TILE_SIZE + 8, 'down')).not.toBeNull();
    expect(findTargetFishingTile(ZONES.farm, 61 * TILE_SIZE + 8, 35 * TILE_SIZE + 8, 'up')).not.toBeNull();
    expect(findTargetFishingTile(ZONES.farm, 63 * TILE_SIZE + 8, 38 * TILE_SIZE + 8, 'right')).not.toBeNull();
    expect(findTargetFishingTile(ZONES.farm, 61 * TILE_SIZE + 8, 41 * TILE_SIZE + 8, 'down')).not.toBeNull();

    // Animated swimming fish shadows populate every river & lake zone cleanly on water tiles
    for (const zId of ['farm', 'wild_forest', 'highland_peaks'] as const) {
      const fishSpots = computeRiverFishSpots(ZONES[zId]);
      expect(fishSpots.length).toBeGreaterThanOrEqual(4);
      for (const sp of fishSpots) {
        expect(isFishableWaterTile(ZONES[zId], sp.tx, sp.ty)).toBe(true);
      }
    }

    // Wild Forest Woodland River & footbridge
    expect(findTargetFishingTile(ZONES.wild_forest, 28 * TILE_SIZE + 8, 12 * TILE_SIZE + 8, 'right')).not.toBeNull();
    expect(findTargetFishingTile(ZONES.wild_forest, 29 * TILE_SIZE + 8, 14 * TILE_SIZE + 8, 'up')).not.toBeNull();

    // Highland Peaks Glacier Brook & footbridge
    expect(findTargetFishingTile(ZONES.highland_peaks, 30 * TILE_SIZE + 8, 23 * TILE_SIZE + 8, 'down')).not.toBeNull();
    expect(findTargetFishingTile(ZONES.highland_peaks, 31 * TILE_SIZE + 8, 24 * TILE_SIZE + 8, 'left')).not.toBeNull();

    // Biome species distribution & skill leveling
    const store = new GameStore();
    const valleyCatch = pickCaughtFish({
      zoneId: 'farm',
      weather: 'sunny',
      minutesOfDay: 10 * 60,
      fishingLevel: 3,
      rng: () => 0.05
    });
    expect(valleyCatch.itemId).toBe('river_carp');

    const forestCatch = pickCaughtFish({
      zoneId: 'wild_forest',
      weather: 'rainy',
      minutesOfDay: 21 * 60,
      fishingLevel: 5,
      rng: () => 0.96
    });
    expect(forestCatch.itemId).toBe('shadow_eel');

    const mountainCatch = pickCaughtFish({
      zoneId: 'highland_peaks',
      weather: 'sunny',
      minutesOfDay: 11 * 60,
      fishingLevel: 4,
      rng: () => 0.95
    });
    expect(mountainCatch.itemId).toBe('glacier_salmon');

    const rec = recordFishCatch(store.state, valleyCatch.itemId, 60);
    expect(rec.isNewSpecies).toBe(true);
    expect(store.state.fishingCaught?.[valleyCatch.itemId]).toBe(1);
    expect(store.state.player.skillLevels.fishing.level).toBeGreaterThanOrEqual(2);
    expect(rollBiteDelayMs(1)).toBeGreaterThanOrEqual(1350);
  });

  it("supports dock shop Hunter's Bow, fish/game recipes, Finn fish gifting & safe wild prey spawns", () => {
    const store = new GameStore();
    store.state.player.gold = 2000;
    const dockItems = getShopCatalogFor('dock_shop', store.state);
    expect(dockItems.some((i) => i.itemId === 'hunter_bow')).toBe(true);

    const buyBow = buyShopItem(
      store.state,
      'hunter_bow',
      1,
      (id, q, lv) => store.addItem(id, q, lv),
      'dock_shop'
    );
    expect(buyBow.ok).toBe(true);
    expect(ITEMS.hunter_bow.weaponProfile?.weaponClass).toBe('bow');
    expect(ITEMS.hunter_bow.weaponProfile?.isRanged).toBe(true);

    // Cooking new fish & hunting meat dishes
    store.addItem('river_carp', 1, 1);
    const grilledRes = craftRecipe(
      store.state,
      'cook_grilled_fish',
      (id, q, lv) => store.addItem(id, q, lv),
      () => 0.01
    );
    expect(grilledRes.ok).toBe(true);
    expect(grilledRes.succeeded).toBe(true);
    expect(store.state.inventory.some((s) => s.itemId === 'grilled_fish')).toBe(true);

    store.addItem('wild_meat', 1, 1);
    store.addItem('pine_resin', 1, 1);
    const skewerRes = craftRecipe(
      store.state,
      'cook_venison_skewer',
      (id, q, lv) => store.addItem(id, q, lv),
      () => 0.01
    );
    expect(skewerRes.ok).toBe(true);
    expect(skewerRes.succeeded).toBe(true);
    expect(store.state.inventory.some((s) => s.itemId === 'venison_skewer')).toBe(true);

    // Fish is giftable & Golden Koi is loved by Finn
    store.addItem('golden_koi', 1, 1);
    const koiSlot = store.state.inventory.find((s) => s.itemId === 'golden_koi')!;
    expect(getGiftPreferenceTier('finn', 'golden_koi')).toBe('loved');
    const giftRes = giftNpcFromInventory(
      store.state,
      'finn',
      (sid) => store.consumeOneFromSlot(sid),
      koiSlot.slotId
    );
    expect(giftRes.ok).toBe(true);
    expect(giftRes.tier).toBe('loved');

    // Wild prey specs, bow hunting bonus & zone spawn positions stay unobstructed across farm, wild_forest & highland_peaks
    expect(Object.keys(WILD_PREY_SPECS)).toEqual(['wild_rabbit', 'forest_deer', 'wild_boar', 'mountain_ibex']);
    expect(calculateHuntHitDamage(20, 1, true, false)).toBe(27);
    expect(calculateHuntHitDamage(20, 1, false, false)).toBe(20);
    const huntRes = recordPreyCapture(store.state, 'mountain_ibex');
    expect(store.state.huntingCaught?.mountain_ibex).toBe(1);
    expect(huntRes.newHuntingLevel).toBeGreaterThanOrEqual(1);
    for (const zoneId of ['farm', 'wild_forest', 'highland_peaks'] as const) {
      const zone = ZONES[zoneId];
      const solids = buildZoneStaticSolids(zone, zone.resourceNodes, []);
      const spawns = PREY_ZONE_SPAWNS[zoneId] ?? [];
      expect(spawns.length).toBeGreaterThan(0);
      for (const s of spawns) {
        const px = s.tx * TILE_SIZE + 8;
        const py = s.ty * TILE_SIZE + 8;
        expect(isFootBoxBlocked(px, py, ANIMAL_FOOT_BOX, zone, solids), `${zoneId}:${s.preyId}@(${s.tx},${s.ty})`).toBe(
          false
        );
      }
    }
  });

  it('migrates legacy save data safely without losing progress or crashing missing fishing/hunting/Finn keys', () => {
    const legacy = createNewGameState() as unknown as Record<string, unknown>;
    const player = legacy.player as Record<string, unknown>;
    const skillLevels = { ...(player.skillLevels as Record<string, unknown>) };
    delete skillLevels.fishing;
    delete skillLevels.hunting;
    player.skillLevels = skillLevels;

    const story = legacy.story as Record<string, unknown>;
    delete story.finnRodGiven;
    const relations = { ...(legacy.npcRelations as Record<string, unknown>) };
    delete relations.finn;
    legacy.npcRelations = relations;
    delete legacy.fishingCaught;
    delete legacy.huntingCaught;

    const store = new GameStore(legacy as unknown as ReturnType<typeof createNewGameState>);
    const { relations: ensured } = ensureStoryAndRelations(store.state);
    expect(ensured.finn).toBeDefined();
    expect(store.state.player.skillLevels.fishing.level).toBe(1);
    expect(store.state.player.skillLevels.hunting.level).toBe(1);
    expect(store.state.story?.finnRodGiven).toBe(false);
    expect(store.state.fishingCaught).toEqual({});
    expect(store.state.huntingCaught).toEqual({});

    const board = ensureDailyQuestsForToday(store.state);
    expect(board.quests).toHaveLength(3);

    // Verify activity animation specs (hoe, water, plant, fish cast/wait/pull) and rod tip attachment
    expect(PLAYER_SHEET_COLS).toBe(14);
    expect(PLAYER_SHEET_ROWS).toBe(4);
    expect(PLAYER_FRAME_SIZE).toBe(256);
    expect(PLAYER_RENDER_SCALE).toBeCloseTo(32 / 256, 6);
    expect(PLAYER_WALK_HD_COLS).toBe(8);
    expect(PLAYER_ACTION_ANIM_SPECS.hoe.cols).toEqual([4, 5, 5, 0]);
    expect(PLAYER_ACTION_ANIM_SPECS.water.cols).toEqual([6, 7, 6, 7]);
    expect(PLAYER_ACTION_ANIM_SPECS.plant.cols).toEqual([8, 9, 9, 0]);
    expect(PLAYER_ACTION_ANIM_SPECS.fish_cast.cols).toEqual([10, 11]);
    expect(PLAYER_ACTION_ANIM_SPECS.fish_wait.cols).toEqual([11, 12]);
    expect(PLAYER_ACTION_ANIM_SPECS.fish_pull.cols).toEqual([13, 13, 11, 0]);
    expect(getFishingRodTipOffset('right', 11).x).toBeGreaterThan(10);
    expect(getFishingRodTipOffset('left', 11).x).toBeLessThan(-10);
    expect(getFishingRodTipOffset('down', 12).y).toBe(getFishingRodTipOffset('down', 11).y + 1);

    // Verify all 4 wild prey species use smooth 256x256 HD prey_hd.png with proportional scales
    expect(getWildPreySheetConfig()).toEqual({
      path: 'assets/sprites/prey_hd.png',
      frameSize: PREY_HD_FRAME_SIZE,
      isHd: true
    });
    expect(ALL_WILD_PREY_KINDS).toHaveLength(4);
    expect(getWildPreyRenderScale('forest_deer')).toBeGreaterThan(getWildPreyRenderScale('mountain_ibex'));
    expect(getWildPreyRenderScale('mountain_ibex')).toBeGreaterThan(getWildPreyRenderScale('wild_boar'));
    expect(getWildPreyRenderScale('wild_boar')).toBeGreaterThan(getWildPreyRenderScale('wild_rabbit'));
    for (const kind of ALL_WILD_PREY_KINDS) {
      expect(getWildPreyShadowOffsetY(kind)).toBeGreaterThan(0);
      expect(getWildPreyHpBarOffsetY(kind)).toBeGreaterThan(8);
    }
  });
});
