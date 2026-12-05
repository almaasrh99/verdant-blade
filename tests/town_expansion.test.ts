import { describe, expect, it } from 'vitest';
import { getBgmKeyForZone } from '../src/audio/SoundManager';
import {
  buyShopItem,
  getShopCatalogFor,
  INN_REST_FEE_GOLD,
  restAtInn
} from '../src/systems/EconomySystem';
import {
  ALL_VILLAGE_ANIMAL_KINDS,
  ANIMAL_HD_FRAME_SIZE,
  getVillageAnimalRenderScale,
  getVillageAnimalShadowOffsetY,
  getVillageAnimalSheetConfig
} from '../src/systems/AnimalVisuals';
import { GameStore } from '../src/systems/GameState';
import {
  ALL_NPC_IDS,
  getNpcRenderScale,
  getNpcSheetConfig,
  HD_NPC_IDS,
  NPC_HD_FRAME_SIZE,
  NPC_HD_RENDER_SCALE,
  usesUniformNpcAnims
} from '../src/systems/NpcVisuals';
import {
  ensureStoryAndRelations,
  NPC_PROFILES,
  triggerNpcSpecial
} from '../src/systems/StorySystem';
import { NpcId } from '../src/types/game';
import {
  computeNpcSeparationVector,
  INN_SHELTERING_WAYPOINTS,
  isNpcShelteringInInn,
  OUTDOOR_NPC_ROUTES
} from '../src/world/TownSchedule';
import { buildZoneStaticSolids, isFootBoxBlocked, NPC_FOOT_BOX, PLAYER_FOOT_BOX } from '../src/world/WorldPhysics';
import { TILE_SIZE, ZONES } from '../src/world/ZoneDefinitions';

describe('Expanded Town, Specialist Shops, Inn & 8 NPCs', () => {
  it('provides distinct catalogs for each specialist NPC shop and supports buying from Bram, Garrick, Sera & Hana', () => {
    const store = new GameStore();
    store.state.player.gold = 2000;

    expect(getShopCatalogFor('seed_shop', store.state).some((i) => i.itemId === 'turnip_seed')).toBe(true);
    expect(getShopCatalogFor('material_shop', store.state).some((i) => i.itemId === 'iron_ore')).toBe(true);
    expect(getShopCatalogFor('gear_shop', store.state).some((i) => i.itemId === 'claymore_long_sword')).toBe(true);
    expect(getShopCatalogFor('inn_shop', store.state).some((i) => i.itemId === 'cheese_fondue')).toBe(true);
    expect(getShopCatalogFor('ranch_shop', store.state).some((i) => i.itemId === 'fresh_milk')).toBe(true);

    const buyMat = buyShopItem(
      store.state,
      'iron_ore',
      2,
      (id, q, lv) => store.addItem(id, q, lv),
      'material_shop'
    );
    const buyRanch = buyShopItem(
      store.state,
      'soft_wool',
      1,
      (id, q, lv) => store.addItem(id, q, lv),
      'ranch_shop'
    );
    expect(buyMat.ok).toBe(true);
    expect(buyRanch.ok).toBe(true);
  });

  it('restores full HP & RP at Sera Inn for 40G and blocks when Gold is insufficient', () => {
    const store = new GameStore();
    store.state.player.hp = 18;
    store.state.player.rp = 5;
    store.state.player.gold = INN_REST_FEE_GOLD;

    const restOk = restAtInn(store.state, 100, 100);
    expect(restOk.ok).toBe(true);
    expect(store.state.player.gold).toBe(0);
    expect(store.state.player.hp).toBe(100);
    expect(store.state.player.rp).toBe(100);

    const restFail = restAtInn(store.state, 100, 100);
    expect(restFail.ok).toBe(false);
  });

  it('registers all 8 town NPC profiles, routes their special shop triggers, and expands farm town map cleanly', () => {
    const store = new GameStore();
    const { relations } = ensureStoryAndRelations(store.state);
    const allIds: NpcId[] = ['mira', 'bram', 'garrick', 'sera', 'hana', 'elara', 'pip', 'rowan'];

    for (const id of allIds) {
      expect(NPC_PROFILES[id]).toBeDefined();
      expect(relations[id]).toBeDefined();
    }

    const seraSpecial = triggerNpcSpecial(store.state, 'sera', (id, q, lv) => store.addItem(id, q, lv));
    expect(seraSpecial.openShopId).toBe('inn_shop');

    const bramSpecial = triggerNpcSpecial(store.state, 'bram', (id, q, lv) => store.addItem(id, q, lv));
    expect(bramSpecial.openShopId).toBe('material_shop');

    const hanaSpecial = triggerNpcSpecial(store.state, 'hana', (id, q, lv) => store.addItem(id, q, lv));
    expect(hanaSpecial.openShopId).toBe('ranch_shop');

    expect(ZONES.farm.cols).toBe(56);
    expect(ZONES.farm.rows).toBe(36);
    expect(ZONES.farm.interactables.filter((i) => i.kind === 'shop').length).toBe(5); // mira, bram, garrick, hana, finn dock
    expect(ZONES.farm.portals.some((p) => p.targetZone === 'inn')).toBe(true);
    expect(ZONES.inn.interactables.some((i) => i.kind === 'shop' && i.shopId === 'inn_shop')).toBe(true);
    expect(ZONES.inn.interactables.some((i) => i.kind === 'bed')).toBe(true);
    expect(ZONES.inn.portals.some((p) => p.targetZone === 'farm')).toBe(true);
  });

  it('keeps enterable house and Inn spawns, doorways, archways, and station approach tiles walkable', () => {
    const house = ZONES.house;
    const houseSolids = buildZoneStaticSolids(house, [], []);
    expect(
      isFootBoxBlocked(
        house.defaultSpawn.tx * TILE_SIZE + 8,
        house.defaultSpawn.ty * TILE_SIZE + 8,
        PLAYER_FOOT_BOX,
        house,
        houseSolids
      )
    ).toBe(false);
    // Forge & Kitchen stations are solid props themselves, while the tile in front is unobstructed
    expect(isFootBoxBlocked(4 * TILE_SIZE + 8, 5 * TILE_SIZE + 8, PLAYER_FOOT_BOX, house, houseSolids)).toBe(false);
    expect(isFootBoxBlocked(16 * TILE_SIZE + 8, 5 * TILE_SIZE + 8, PLAYER_FOOT_BOX, house, houseSolids)).toBe(false);

    const inn = ZONES.inn;
    const innSolids = buildZoneStaticSolids(inn, [], []);
    expect(
      isFootBoxBlocked(
        inn.defaultSpawn.tx * TILE_SIZE + 8,
        inn.defaultSpawn.ty * TILE_SIZE + 8,
        PLAYER_FOOT_BOX,
        inn,
        innSolids
      )
    ).toBe(false);
    // Bar reception standing tile, East Wing connecting archway (tx: 17, ty: 9), & guest bed front stay walkable
    expect(isFootBoxBlocked(11 * TILE_SIZE + 8, 7.6 * TILE_SIZE + 8, PLAYER_FOOT_BOX, inn, innSolids)).toBe(false);
    expect(isFootBoxBlocked(17 * TILE_SIZE + 8, 9 * TILE_SIZE + 8, PLAYER_FOOT_BOX, inn, innSolids)).toBe(false);
    expect(isFootBoxBlocked(22.5 * TILE_SIZE + 8, 5.5 * TILE_SIZE + 8, PLAYER_FOOT_BOX, inn, innSolids)).toBe(false);

    // Verdant Inn plays dedicated Inn BGM instead of falling back to Dungeon BGM
    expect(getBgmKeyForZone('inn')).toBe('bgm_inn');
    expect(getBgmKeyForZone('inn')).not.toBe(getBgmKeyForZone('dungeon_1'));
    expect(getBgmKeyForZone('farm')).toBe('bgm_farm');
    expect(getBgmKeyForZone('house')).toBe('bgm_farm');
    expect(getBgmKeyForZone('dungeon_boss')).toBe('bgm_boss');
  });

  it('shelters villagers in Verdant Inn during rain or night (after intro) on walkable interior waypoints', () => {
    const residents: NpcId[] = ['mira', 'bram', 'garrick', 'elara', 'pip'];
    // Sunny daytime -> stay outdoors; intro not shown yet -> stay outdoors for arrival cutscene
    for (const id of residents) {
      expect(isNpcShelteringInInn(id, 'sunny', 12 * 60, true)).toBe(false);
      expect(isNpcShelteringInInn(id, 'rainy', 12 * 60, false)).toBe(false);
    }

    // Rainy daytime or evening >= 19:00 after intro -> gather in Inn
    for (const id of residents) {
      expect(isNpcShelteringInInn(id, 'rainy', 12 * 60, true)).toBe(true);
      expect(isNpcShelteringInInn(id, 'sunny', 19 * 60 + 15, true)).toBe(true);
    }

    // Sera always in Inn; Hana & Rowan stay outdoors
    expect(isNpcShelteringInInn('sera', 'sunny', 10 * 60, true)).toBe(true);
    expect(isNpcShelteringInInn('hana', 'rainy', 20 * 60, true)).toBe(false);
    expect(isNpcShelteringInInn('rowan', 'rainy', 20 * 60, true)).toBe(false);

    // Every sheltering NPC spawn & waypoint inside Verdant Inn (both wings) must stay unobstructed
    const inn = ZONES.inn;
    const innSolids = buildZoneStaticSolids(inn, [], []);
    for (const cfg of Object.values(INN_SHELTERING_WAYPOINTS)) {
      for (const [tx, ty] of [...cfg.day, ...cfg.evening]) {
        expect(isFootBoxBlocked(tx * TILE_SIZE + 8, ty * TILE_SIZE + 8, PLAYER_FOOT_BOX, inn, innSolids)).toBe(false);
      }
    }
    // Verify Inn guests spread across West Lounge (<16) and East Wing (>18)
    expect(INN_SHELTERING_WAYPOINTS.elara.day.every(([tx]) => tx >= 18)).toBe(true);
    expect(INN_SHELTERING_WAYPOINTS.garrick.day.every(([tx]) => tx < 10)).toBe(true);
  });

  it('spreads outdoor NPC district waypoints cleanly without obstructions and computes personal-space separation', () => {
    const farm = ZONES.farm;
    const farmSolids = buildZoneStaticSolids(farm, farm.resourceNodes, []);

    const blockedPoints: string[] = [];
    for (const [npcId, cfg] of Object.entries(OUTDOOR_NPC_ROUTES)) {
      for (const [tx, ty] of [...cfg.day, ...cfg.evening]) {
        if (isFootBoxBlocked(tx * TILE_SIZE + 8, ty * TILE_SIZE + 8, NPC_FOOT_BOX, farm, farmSolids)) {
          blockedPoints.push(`${npcId}@(${tx},${ty})`);
        }
      }
    }
    expect(blockedPoints).toEqual([]);

    // Initial spawn points (day[0]) must stay comfortably separated (>= 4 tiles / 64px apart)
    const starts = Object.values(OUTDOOR_NPC_ROUTES).map((c) => c.day[0]);
    for (let i = 0; i < starts.length; i++) {
      for (let j = i + 1; j < starts.length; j++) {
        const dist = Math.hypot((starts[i][0] - starts[j][0]) * TILE_SIZE, (starts[i][1] - starts[j][1]) * TILE_SIZE);
        expect(dist).toBeGreaterThanOrEqual(64);
      }
    }

    // Separation steering vector repels close peers and rests at zero beyond minRadius
    const push = computeNpcSeparationVector(100, 100, [{ x: 112, y: 100 }], 36);
    expect(push.x).toBeLessThan(-0.3);
    expect(Math.abs(push.y)).toBeLessThan(0.01);

    const calm = computeNpcSeparationVector(100, 100, [{ x: 200, y: 200 }], 36);
    expect(calm.x).toBe(0);
    expect(calm.y).toBe(0);
  });

  it('routes all 11 village NPCs to 256x256 smooth HD spritesheets at 1/8 world scale with uniform 4-dir animations', () => {
    expect(HD_NPC_IDS.size).toBe(ALL_NPC_IDS.length);
    for (const id of ALL_NPC_IDS) {
      expect(HD_NPC_IDS.has(id)).toBe(true);
      expect(getNpcSheetConfig(id)).toEqual({
        path: `assets/sprites/npc_${id}_hd.png`,
        frameSize: NPC_HD_FRAME_SIZE
      });
      expect(getNpcRenderScale(id)).toBeCloseTo(NPC_HD_RENDER_SCALE, 5);
      expect(usesUniformNpcAnims(id)).toBe(true);
    }
  });

  it('routes all 6 village & ranch animals to 256x256 smooth HD spritesheet with proportional species scales', () => {
    const cfg = getVillageAnimalSheetConfig();
    expect(cfg).toEqual({
      path: 'assets/sprites/animals_hd.png',
      frameSize: ANIMAL_HD_FRAME_SIZE,
      isHd: true
    });
    expect(ALL_VILLAGE_ANIMAL_KINDS).toHaveLength(6);
    expect(getVillageAnimalRenderScale('cow')).toBeGreaterThan(getVillageAnimalRenderScale('sheep'));
    expect(getVillageAnimalRenderScale('sheep')).toBeGreaterThan(getVillageAnimalRenderScale('cat'));
    expect(getVillageAnimalRenderScale('cat')).toBeGreaterThan(getVillageAnimalRenderScale('chicken_white'));
    expect(getVillageAnimalRenderScale('chicken_white')).toBeGreaterThan(getVillageAnimalRenderScale('bird'));
    for (const kind of ALL_VILLAGE_ANIMAL_KINDS) {
      expect(getVillageAnimalShadowOffsetY(kind)).toBeGreaterThan(0);
    }
  });
});
