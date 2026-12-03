import { describe, expect, it } from 'vitest';
import { getBgmKeyForZone } from '../src/audio/SoundManager';
import { ITEMS } from '../src/data/items';
import { MONSTERS } from '../src/data/monsters';
import { RECIPES } from '../src/data/recipes';
import { craftRecipe } from '../src/systems/CraftingSystem';
import { ensureDailyQuestsForToday } from '../src/systems/DailyQuestSystem';
import { buyShopItem, getShopCatalogFor, SHOP_META } from '../src/systems/EconomySystem';
import { GameStore } from '../src/systems/GameState';
import {
  ensureStoryAndRelations,
  getBossIntroStoryEvent,
  getDungeonEntryStoryEvent,
  getGiftPreferenceTier,
  NPC_PROFILES,
  triggerNpcSpecial
} from '../src/systems/StorySystem';
import { NpcId, ZoneId } from '../src/types/game';
import { computeAtmosphereSnapshot } from '../src/world/AtmosphereMath';
import { FOREST_NPC_ROUTE, MOUNTAIN_NPC_ROUTE } from '../src/world/TownSchedule';
import { buildZoneStaticSolids, isFootBoxBlocked, NPC_FOOT_BOX, PLAYER_FOOT_BOX } from '../src/world/WorldPhysics';
import { TILE_SIZE, ZONES } from '../src/world/ZoneDefinitions';

describe('Forest, Highland Peaks & Forest Dungeon Expansion', () => {
  it('links farm <-> wild_forest <-> highland_peaks and forest dungeon rooms cleanly with walkable spawns, portals, chests & NPC routes', () => {
    const wf = ZONES.wild_forest;
    const hp = ZONES.highland_peaks;
    const fd1 = ZONES.forest_dungeon_1;
    const fd2 = ZONES.forest_dungeon_2;
    const fdBoss = ZONES.forest_dungeon_boss;

    expect(wf).toBeDefined();
    expect(hp).toBeDefined();
    expect(fd1).toBeDefined();
    expect(fd2).toBeDefined();
    expect(fdBoss).toBeDefined();

    // Bidirectional connections across overworld wilderness and forest dungeon
    expect(ZONES.farm.portals.some((p) => p.targetZone === 'wild_forest')).toBe(true);
    expect(wf.portals.some((p) => p.targetZone === 'farm')).toBe(true);
    expect(wf.portals.some((p) => p.targetZone === 'highland_peaks')).toBe(true);
    expect(wf.portals.some((p) => p.targetZone === 'forest_dungeon_1')).toBe(true);
    expect(hp.portals.some((p) => p.targetZone === 'wild_forest')).toBe(true);
    expect(fd1.portals.some((p) => p.targetZone === 'wild_forest')).toBe(true);
    expect(fd1.portals.some((p) => p.targetZone === 'forest_dungeon_2')).toBe(true);
    expect(fd2.portals.some((p) => p.targetZone === 'forest_dungeon_1')).toBe(true);
    expect(fd2.portals.some((p) => p.targetZone === 'forest_dungeon_boss')).toBe(true);
    expect(fdBoss.bossMonsterId).toBe('shadowfang_alpha');
    expect(fdBoss.portals.some((p) => p.targetZone === 'wild_forest')).toBe(true);

    // Every zone's defaultSpawn & incoming portal destination must be unobstructed
    const newZones: ZoneId[] = [
      'wild_forest',
      'highland_peaks',
      'forest_dungeon_1',
      'forest_dungeon_2',
      'forest_dungeon_boss'
    ];
    for (const zId of newZones) {
      const zone = ZONES[zId];
      const solids = buildZoneStaticSolids(zone, zone.resourceNodes, []);
      expect(
        isFootBoxBlocked(
          zone.defaultSpawn.tx * TILE_SIZE + 8,
          zone.defaultSpawn.ty * TILE_SIZE + 8,
          PLAYER_FOOT_BOX,
          zone,
          solids
        )
      ).toBe(false);

      for (const p of zone.portals) {
        expect(
          isFootBoxBlocked(p.tx * TILE_SIZE + 8, p.ty * TILE_SIZE + 8, PLAYER_FOOT_BOX, zone, solids),
          `blocked portal ${zId}/${p.id}@(${p.tx},${p.ty})`
        ).toBe(false);
        const dest = ZONES[p.targetZone];
        const destSolids = buildZoneStaticSolids(dest, dest.resourceNodes, []);
        expect(
          isFootBoxBlocked(p.spawnTx * TILE_SIZE + 8, p.spawnTy * TILE_SIZE + 8, PLAYER_FOOT_BOX, dest, destSolids),
          `blocked dest spawn ${zId}/${p.id}->${p.targetZone}@(${p.spawnTx},${p.spawnTy})`
        ).toBe(false);
      }

      for (const inter of zone.interactables) {
        if (inter.kind !== 'shop') {
          expect(
            isFootBoxBlocked(inter.tx * TILE_SIZE + 8, (inter.ty + 1) * TILE_SIZE + 8, PLAYER_FOOT_BOX, zone, solids)
          ).toBe(false);
        }
      }
    }

    // Kael and Torin waypoints remain clear of cabin/props/trees/cliffs
    const wfSolids = buildZoneStaticSolids(wf, wf.resourceNodes, []);
    for (const [tx, ty] of [...FOREST_NPC_ROUTE.day, ...FOREST_NPC_ROUTE.evening]) {
      expect(isFootBoxBlocked(tx * TILE_SIZE + 8, ty * TILE_SIZE + 8, NPC_FOOT_BOX, wf, wfSolids)).toBe(false);
    }

    const hpSolids = buildZoneStaticSolids(hp, hp.resourceNodes, []);
    for (const [tx, ty] of [...MOUNTAIN_NPC_ROUTE.day, ...MOUNTAIN_NPC_ROUTE.evening]) {
      expect(
        isFootBoxBlocked(tx * TILE_SIZE + 8, ty * TILE_SIZE + 8, NPC_FOOT_BOX, hp, hpSolids),
        `blocked mountain waypoint @(${tx},${ty})`
      ).toBe(false);
    }
  });

  it('registers Kael & Torin NPCs, specialist frontier shops, gifts, and daily quests', () => {
    const store = new GameStore();
    store.state.player.gold = 3000;
    const { relations } = ensureStoryAndRelations(store.state);

    for (const id of ['kael', 'torin'] as NpcId[]) {
      expect(NPC_PROFILES[id]).toBeDefined();
      expect(NPC_PROFILES[id].avatarPath.endsWith('.jpg')).toBe(true);
      expect(relations[id]).toBeDefined();
    }

    expect(SHOP_META.forest_shop.npcName).toBe('Kael');
    expect(SHOP_META.mountain_shop.npcName).toBe('Torin');

    const kaelSpecial = triggerNpcSpecial(store.state, 'kael', (id, q, lv) => store.addItem(id, q, lv));
    expect(kaelSpecial.openShopId).toBe('forest_shop');
    const torinSpecial = triggerNpcSpecial(store.state, 'torin', (id, q, lv) => store.addItem(id, q, lv));
    expect(torinSpecial.openShopId).toBe('mountain_shop');

    expect(getShopCatalogFor('forest_shop', store.state).some((i) => i.itemId === 'forest_tonic')).toBe(true);
    expect(getShopCatalogFor('mountain_shop', store.state).some((i) => i.itemId === 'cobalt_blade')).toBe(true);

    const buyTonic = buyShopItem(
      store.state,
      'forest_tonic',
      2,
      (id, q, lv) => store.addItem(id, q, lv),
      'forest_shop'
    );
    const buyBlade = buyShopItem(
      store.state,
      'cobalt_blade',
      1,
      (id, q, lv) => store.addItem(id, q, lv),
      'mountain_shop'
    );
    expect(buyTonic.ok).toBe(true);
    expect(buyBlade.ok).toBe(true);
    expect(store.state.inventory.some((s) => s.itemId === 'cobalt_blade' && s.weaponInstanceId)).toBe(true);

    expect(getGiftPreferenceTier('kael', 'pine_resin')).toBe('loved');
    expect(getGiftPreferenceTier('torin', 'cobalt_ore')).toBe('loved');

    // Daily quests pool includes kael & torin across days
    const seenNpcs = new Set<NpcId>();
    for (let day = 1; day <= 12; day++) {
      store.state.time.day = day;
      const board = ensureDailyQuestsForToday(store.state);
      for (const q of board.quests) seenNpcs.add(q.npcId);
    }
    expect(seenNpcs.has('kael')).toBe(true);
    expect(seenNpcs.has('torin')).toBe(true);
  });

  it('defines distinct forest dungeon monsters, Shadowfang Alpha boss, story events & frontier recipes', () => {
    const forestIds = ['thorn_wolf', 'spore_shroom', 'moss_treant', 'luna_moth', 'shadowfang_alpha'];
    for (const id of forestIds) {
      expect(MONSTERS[id]).toBeDefined();
    }
    expect(MONSTERS.shadowfang_alpha.isBoss).toBe(true);
    expect(MONSTERS.shadowfang_alpha.spriteRow).toBe(1);

    const forestMonstersInDungeon = new Set([
      ...ZONES.forest_dungeon_1.monsterGates.flatMap((g) => g.monsterPool),
      ...ZONES.forest_dungeon_2.monsterGates.flatMap((g) => g.monsterPool)
    ]);
    expect(forestMonstersInDungeon.has('thorn_wolf')).toBe(true);
    expect(forestMonstersInDungeon.has('spore_shroom')).toBe(true);
    expect(forestMonstersInDungeon.has('moss_treant')).toBe(true);
    expect(forestMonstersInDungeon.has('luna_moth')).toBe(true);
    expect(forestMonstersInDungeon.has('emerald_slime')).toBe(false);

    expect(getDungeonEntryStoryEvent('Arel', 'forest_dungeon_1').speakerName).toContain('Kael');
    expect(getBossIntroStoryEvent('Arel', 'shadowfang_alpha').speakerName).toContain('Shadowfang');

    const newItemIds = [
      'cobalt_ore',
      'ancient_amber',
      'wolf_pelt',
      'spore_cap',
      'alpha_fang_relic',
      'pine_resin',
      'cobalt_blade',
      'wolf_fang_charm',
      'mountain_stew',
      'forest_tonic'
    ];
    for (const itemId of newItemIds) {
      expect(ITEMS[itemId]).toBeDefined();
    }

    const recipeIds = new Set(RECIPES.map((r) => r.recipeId));
    expect(recipeIds.has('forge_cobalt_blade')).toBe(true);
    expect(recipeIds.has('forge_wolf_fang_charm')).toBe(true);
    expect(recipeIds.has('cook_forest_tonic')).toBe(true);
    expect(recipeIds.has('cook_mountain_stew')).toBe(true);

    const store = new GameStore();
    store.addItem('cobalt_ore', 4, 1);
    store.addItem('iron_ore', 3, 1);
    store.addItem('ancient_amber', 2, 1);
    const craftRes = craftRecipe(
      store.state,
      'forge_cobalt_blade',
      (id, q, lv) => store.addItem(id, q, lv),
      () => 0
    );
    expect(craftRes.ok).toBe(true);
    expect(store.state.inventory.some((s) => s.itemId === 'cobalt_blade')).toBe(true);
  });

  it('routes bgm_wilds and computes dynamic 24h wind, clouds & shadows for Wild Forest & Highland Peaks', () => {
    expect(getBgmKeyForZone('wild_forest')).toBe('bgm_wilds');
    expect(getBgmKeyForZone('highland_peaks')).toBe('bgm_wilds');
    expect(getBgmKeyForZone('forest_dungeon_1')).toBe('bgm_dungeon');
    expect(getBgmKeyForZone('forest_dungeon_2')).toBe('bgm_dungeon');
    expect(getBgmKeyForZone('forest_dungeon_boss')).toBe('bgm_boss');

    const farmWind = computeAtmosphereSnapshot(12 * 60, 'windy', 'farm');
    const peakWind = computeAtmosphereSnapshot(12 * 60, 'windy', 'highland_peaks');
    const forestNight = computeAtmosphereSnapshot(22 * 60, 'sunny', 'wild_forest');
    const cavern = computeAtmosphereSnapshot(12 * 60, 'sunny', 'forest_dungeon_1');

    expect(peakWind.wind.speedX).toBeGreaterThan(farmWind.wind.speedX);
    expect(peakWind.cloudWispAlpha).toBeGreaterThan(0);
    expect(forestNight.fireflyActivity).toBe(1);
    expect(forestNight.starVisibility).toBe(1);
    expect(forestNight.lanternIntensity).toBe(1);
    expect(cavern.skyAlpha).toBeGreaterThan(0.15);
    expect(cavern.heroLightIntensity).toBeGreaterThan(0.5);
  });
});
