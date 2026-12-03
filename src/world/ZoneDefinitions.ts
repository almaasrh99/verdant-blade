import { NpcId, ShopId, ZoneId } from '../types/game';

export const TILE_SIZE = 16;

// Tileset indices (16 cols x 4 rows in tileset.png)
export const T = {
  GRASS_A: 0,
  GRASS_B: 1,
  GRASS_FLOWER: 2,
  DIRT_PATH: 3,
  SOIL_UNTILLED: 4,
  SOIL_TILLED: 5,
  SOIL_WATERED: 6,
  WATER: 7,
  WOOD_FLOOR: 8,
  STONE_WALL: 9,
  DUNGEON_FLOOR: 10,
  DUNGEON_MOSS: 11,
  DUNGEON_WALL: 12,
  BOSS_FLOOR: 13,
  FENCE: 14,
  PORTAL: 15,
  CARPET: 16,
  PLAZA_TILE: 17,
  HEDGE: 18,
  BARRIER: 19,
  WATER_F1: 20,
  WATER_F2: 21,
  BRIDGE: 22,
  FARM_EDGE: 23,
  WOOD_PLANK_WARM: 32,
  INN_PARQUET: 33,
  WALL_TOP_TRIM: 34,
  WALL_WAINSCOT: 35,
  WALL_WINDOW_SUN: 36,
  WALL_HEARTH_STONE: 37,
  HEARTH_SLAB: 38,
  RUG_EMERALD_GOLD: 39,
  DOORMAT_COZY: 40,
  WALL_PARTITION: 41,
  KITCHEN_TILE: 42,
  FOREST_GRASS: 24,
  FOREST_LEAVES: 25,
  FOREST_PATH: 26,
  MOUNTAIN_GRASS: 27,
  MOUNTAIN_ROCK: 28,
  SNOW_GROUND: 29,
  MOUNTAIN_CLIFF: 30,
  HOT_SPRING: 31,
  FOREST_DUNG_FLOOR: 43,
  FOREST_DUNG_MOSS: 44,
  FOREST_DUNG_WALL: 45,
  FOREST_PORTAL: 46,
  PEAK_STAIRS: 47
} as const;

export interface PortalDef {
  id: string;
  tx: number;
  ty: number;
  targetZone: ZoneId;
  spawnTx: number;
  spawnTy: number;
  label: string;
  requiresRoomClear?: boolean;
}

export interface InteractableDef {
  id: string;
  kind: 'shipping_bin' | 'shop' | 'forge' | 'cooking' | 'bed' | 'chest' | 'npc' | 'notice_board';
  tx: number;
  ty: number;
  label: string;
  npcId?: NpcId;
  shopId?: ShopId;
  chestLoot?: { itemId: string; qty: number }[];
}

export interface TownPropDef {
  id: string;
  kind:
    | 'fountain'
    | 'lantern'
    | 'bench'
    | 'notice_board'
    | 'well'
    | 'anvil_rack'
    | 'planter'
    | 'herb_stand'
    | 'market_crates'
    | 'hay_bale'
    | 'campfire';
  tx: number;
  ty: number;
  solid?: boolean;
}

export interface ResourceNodeDef {
  id: string;
  kind: 'tree' | 'pine_tree' | 'iron_rock' | 'fire_crystal' | 'cobalt_rock';
  tx: number;
  ty: number;
}

export interface MonsterGateDef {
  id: string;
  tx: number;
  ty: number;
  hp: number;
  monsterPool: string[];
  maxAlive: number;
}

export interface InteriorPropDef {
  id: string;
  frame: number;
  tx: number;
  ty: number;
  solid?: boolean;
  animatedFireplace?: boolean;
  wallHang?: boolean;
}

export interface ZoneDef {
  id: ZoneId;
  name: string;
  cols: number;
  rows: number;
  defaultSpawn: { tx: number; ty: number };
  farmOrigin?: { tx: number; ty: number };
  tiles: number[][];
  solidTiles: Set<number>;
  portals: PortalDef[];
  interactables: InteractableDef[];
  resourceNodes: ResourceNodeDef[];
  monsterGates: MonsterGateDef[];
  townProps?: TownPropDef[];
  interiorProps?: InteriorPropDef[];
  windowSunbeams?: { tx: number; ty: number }[];
  hasBoss?: boolean;
  bossMonsterId?: string;
}

function makeGrid(cols: number, rows: number, fill: number): number[][] {
  return Array.from({ length: rows }, () => Array.from({ length: cols }, () => fill));
}

function paintBorder(grid: number[][], wallTile: number): void {
  const rows = grid.length;
  const cols = grid[0].length;
  for (let x = 0; x < cols; x++) {
    grid[0][x] = wallTile;
    grid[rows - 1][x] = wallTile;
  }
  for (let y = 0; y < rows; y++) {
    grid[y][0] = wallTile;
    grid[y][cols - 1] = wallTile;
  }
}

function buildFarmZone(): ZoneDef {
  const cols = 56;
  const rows = 36;
  const grid = makeGrid(cols, rows, T.GRASS_A);

  for (let y = 1; y < rows - 1; y++) {
    for (let x = 1; x < cols - 1; x++) {
      const h = (x * 37 + y * 17) % 11;
      if (h === 0) grid[y][x] = T.GRASS_FLOWER;
      else if (h <= 3) grid[y][x] = T.GRASS_B;
    }
  }
  paintBorder(grid, T.HEDGE);

  // River across the southern valley + scenic crescent Danau Selatan with Grand T-Pier
  for (let x = 1; x < cols - 1; x++) {
    grid[rows - 4][x] = x === 11 || x === 12 || x === 28 || x === 29 ? T.BRIDGE : T.WATER;
  }
  const lakeBands: Array<[number, number, number]> = [
    [26, 43, 47],
    [27, 41, 48],
    [28, 41, 49],
    [29, 41, 49],
    [30, 41, 48],
    [31, 42, 47]
  ];
  for (const [ly, lx0, lx1] of lakeBands) {
    for (let x = lx0; x <= lx1; x++) {
      grid[ly][x] = T.WATER;
    }
  }
  // Panoramic T-Shaped Timber Pier & Extended Fishing Deck
  grid[28][40] = T.DIRT_PATH;
  grid[29][40] = T.DIRT_PATH;
  for (let x = 41; x <= 45; x++) {
    grid[28][x] = T.BRIDGE;
    grid[29][x] = T.BRIDGE;
  }
  grid[27][44] = T.BRIDGE;
  grid[30][44] = T.BRIDGE;

  // Main East-West Avenue connecting Farmhouse -> Expanded Town Square -> Ancient Forest Gate
  for (let x = 5; x <= 52; x++) {
    grid[9][x] = T.DIRT_PATH;
    grid[10][x] = T.DIRT_PATH;
  }
  grid[7][6] = T.DIRT_PATH;
  grid[7][7] = T.DIRT_PATH;
  grid[8][6] = T.DIRT_PATH;
  grid[8][7] = T.DIRT_PATH;

  // North-South Boulevard from Bram's Shop -> Plaza Fountain -> South Park -> South Bridge
  for (let y = 6; y <= rows - 2; y++) {
    grid[y][28] = T.DIRT_PATH;
    grid[y][29] = T.DIRT_PATH;
  }
  // West connector down east side of Farm toward Verdant Ranch & West Bridge
  for (let y = 10; y <= 24; y++) {
    grid[y][17] = T.DIRT_PATH;
  }
  for (let x = 10; x <= 29; x++) {
    grid[20][x] = T.DIRT_PATH;
    grid[21][x] = T.DIRT_PATH;
  }
  for (let y = 21; y <= rows - 2; y++) {
    grid[y][11] = T.DIRT_PATH;
    grid[y][12] = T.DIRT_PATH;
  }
  // Lakeside scenic promenade & Boathouse foundation on north bank
  for (let x = 30; x <= 46; x++) {
    grid[25][x] = T.DIRT_PATH;
  }
  for (let y = 25; y <= 29; y++) {
    grid[y][40] = T.DIRT_PATH;
  }
  grid[26][41] = T.DIRT_PATH;
  grid[26][42] = T.GRASS_A;
  // Angler's Boathouse solid wall footprint (x=42..45, y=22..23) overlooking promenade y=25
  for (let y = 22; y <= 23; y++) {
    for (let x = 42; x <= 45; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }

  // Farmhouse footprint (top-left)
  for (let y = 3; y <= 6; y++) {
    for (let x = 4; x <= 9; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }

  // Expanded Verdant Town Square / Alun-Alun Kota (tx 18..41, ty 4..17)
  for (let y = 4; y <= 17; y++) {
    for (let x = 18; x <= 41; x++) {
      grid[y][x] = T.PLAZA_TILE;
    }
  }
  // 1) Mira Seed Shop Stall footprint (Northwest Plaza)
  for (let y = 4; y <= 5; y++) {
    for (let x = 20; x <= 22; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }
  // 2) Bram Material Shop footprint (North-Center Plaza)
  for (let y = 3; y <= 5; y++) {
    for (let x = 26; x <= 29; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }
  // 3) Garrick Equipment Armory footprint (Northeast Plaza)
  for (let y = 3; y <= 5; y++) {
    for (let x = 34; x <= 38; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }
  // 4) Sera Verdant Inn & Tavern footprint (Southeast Plaza)
  for (let y = 12; y <= 14; y++) {
    for (let x = 33; x <= 38; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }
  // Center Plaza Stone Fountain basin
  grid[11][28] = T.STONE_WALL;
  grid[11][29] = T.STONE_WALL;

  // Farm plot 10x6 at (6, 12) (preserved coordinates for save compatibility)
  const farmOrigin = { tx: 6, ty: 12 };
  for (let y = farmOrigin.ty; y < farmOrigin.ty + 6; y++) {
    for (let x = farmOrigin.tx; x < farmOrigin.tx + 10; x++) {
      grid[y][x] = T.SOIL_UNTILLED;
    }
  }
  for (let x = 5; x <= 16; x++) {
    if (x !== 10 && x !== 11) grid[11][x] = T.FENCE;
  }
  for (let x = farmOrigin.tx; x < farmOrigin.tx + 10; x++) {
    grid[farmOrigin.ty + 6][x] = T.FARM_EDGE;
  }
  for (let y = 12; y <= 16; y++) {
    grid[y][1] = T.FENCE;
  }

  // Verdant Ranch Barn & Fenced Pasture (Southwest: tx 3..15, ty 22..30)
  for (let y = 22; y <= 24; y++) {
    for (let x = 3; x <= 8; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }
  for (let x = 9; x <= 15; x++) {
    if (x < 10 || x > 12) grid[24][x] = T.FENCE;
  }
  for (let y = 25; y <= 30; y++) {
    grid[y][2] = T.FENCE;
    grid[y][15] = T.FENCE;
  }
  for (let x = 3; x <= 14; x++) {
    if (x < 10 || x > 12) grid[30][x] = T.FENCE;
  }

  // Dungeon portal pad at east end of the Ancient Forest
  grid[9][52] = T.PORTAL;
  grid[10][52] = T.PORTAL;

  // Scenic trail south-east leading to Hutan Rimba Verdant & Pegunungan Puncak Kristal
  for (let y = 10; y <= 21; y++) {
    grid[y][40] = T.DIRT_PATH;
  }
  for (let x = 40; x <= 53; x++) {
    grid[21][x] = T.DIRT_PATH;
    grid[22][x] = T.DIRT_PATH;
  }
  grid[21][52] = T.FOREST_PORTAL;
  grid[22][52] = T.FOREST_PORTAL;

  return {
    id: 'farm',
    name: 'Kota & Kebun Lembah Verdant',
    cols,
    rows,
    defaultSpawn: { tx: 8, ty: 9 },
    farmOrigin,
    tiles: grid,
    solidTiles: new Set([T.HEDGE, T.STONE_WALL, T.WATER, T.FENCE]),
    portals: [
      { id: 'to_house', tx: 6, ty: 7, targetZone: 'house', spawnTx: 10, spawnTy: 11, label: 'Rumah & Bengkel' },
      { id: 'to_house_2', tx: 7, ty: 7, targetZone: 'house', spawnTx: 10, spawnTy: 11, label: 'Rumah & Bengkel' },
      { id: 'to_inn_1', tx: 35, ty: 15, targetZone: 'inn', spawnTx: 11, spawnTy: 13, label: 'Masuk Verdant Inn' },
      { id: 'to_inn_2', tx: 36, ty: 15, targetZone: 'inn', spawnTx: 12, spawnTy: 13, label: 'Masuk Verdant Inn' },
      { id: 'to_dungeon_1', tx: 52, ty: 9, targetZone: 'dungeon_1', spawnTx: 3, spawnTy: 9, label: 'Masuk Reruntuhan Verdant' },
      { id: 'to_dungeon_1b', tx: 52, ty: 10, targetZone: 'dungeon_1', spawnTx: 3, spawnTy: 9, label: 'Masuk Reruntuhan Verdant' },
      { id: 'to_wild_forest_1', tx: 52, ty: 21, targetZone: 'wild_forest', spawnTx: 4, spawnTy: 15, label: 'Menuju Hutan Rimba' },
      { id: 'to_wild_forest_2', tx: 52, ty: 22, targetZone: 'wild_forest', spawnTx: 4, spawnTy: 15, label: 'Menuju Hutan Rimba' }
    ],
    interactables: [
      { id: 'farm_shipping_bin', kind: 'shipping_bin', tx: 11, ty: 7, label: 'Shipping Bin [F]' },
      { id: 'town_notice_board', kind: 'notice_board', tx: 19, ty: 8, label: 'Papan Cerita & Misi Desa [F]' },
      { id: 'mira_shop', kind: 'shop', tx: 21, ty: 6, label: 'Toko Benih Mira [F]', npcId: 'mira', shopId: 'seed_shop' },
      { id: 'bram_shop', kind: 'shop', tx: 28, ty: 6, label: 'Toko Bahan Bram [F]', npcId: 'bram', shopId: 'material_shop' },
      { id: 'garrick_shop', kind: 'shop', tx: 36, ty: 6, label: 'Toko Peralatan Garrick [F]', npcId: 'garrick', shopId: 'gear_shop' },
      { id: 'hana_ranch', kind: 'shop', tx: 11, ty: 24, label: 'Verdant Ranch — Hana [F]', npcId: 'hana', shopId: 'ranch_shop' },
      { id: 'finn_dock_shop', kind: 'shop', tx: 43, ty: 24, label: 'Pos Nelayan Finn [F]', npcId: 'finn', shopId: 'dock_shop' }
    ],
    townProps: [
      { id: 'town_fountain', kind: 'fountain', tx: 28, ty: 11, solid: true },
      { id: 'town_notice', kind: 'notice_board', tx: 19, ty: 8, solid: true },
      { id: 'town_well', kind: 'well', tx: 2, ty: 9, solid: true },
      { id: 'town_herb_stand', kind: 'herb_stand', tx: 21, ty: 14, solid: true },
      { id: 'town_anvil', kind: 'anvil_rack', tx: 39, ty: 6, solid: true },
      { id: 'crates_mira', kind: 'market_crates', tx: 23, ty: 5, solid: true },
      { id: 'crates_bram', kind: 'market_crates', tx: 25, ty: 6, solid: true },
      { id: 'crates_inn', kind: 'market_crates', tx: 32, ty: 14, solid: true },
      { id: 'crates_dock', kind: 'market_crates', tx: 41, ty: 24, solid: true },
      { id: 'hay_ranch_1', kind: 'hay_bale', tx: 9, ty: 25, solid: true },
      { id: 'hay_ranch_2', kind: 'hay_bale', tx: 4, ty: 28, solid: true },
      { id: 'campfire_south', kind: 'campfire', tx: 25, ty: 25, solid: true },
      { id: 'bench_1', kind: 'bench', tx: 25, ty: 11, solid: true },
      { id: 'bench_2', kind: 'bench', tx: 31, ty: 11, solid: true },
      { id: 'bench_3', kind: 'bench', tx: 22, ty: 16, solid: true },
      { id: 'bench_4', kind: 'bench', tx: 33, ty: 16, solid: true },
      { id: 'bench_5', kind: 'bench', tx: 24, ty: 24, solid: true },
      { id: 'bench_6', kind: 'bench', tx: 26, ty: 26, solid: true },
      { id: 'bench_7', kind: 'bench', tx: 39, ty: 26, solid: true },
      { id: 'bench_8', kind: 'bench', tx: 14, ty: 33, solid: true },
      { id: 'planter_1', kind: 'planter', tx: 19, ty: 5, solid: false },
      { id: 'planter_2', kind: 'planter', tx: 24, ty: 5, solid: false },
      { id: 'planter_3', kind: 'planter', tx: 31, ty: 5, solid: false },
      { id: 'planter_4', kind: 'planter', tx: 26, ty: 12, solid: false },
      { id: 'planter_5', kind: 'planter', tx: 31, ty: 12, solid: false },
      { id: 'planter_6', kind: 'planter', tx: 20, ty: 14, solid: false },
      { id: 'planter_7', kind: 'planter', tx: 23, ty: 14, solid: false },
      { id: 'planter_8', kind: 'planter', tx: 39, ty: 14, solid: false },
      { id: 'lantern_1', kind: 'lantern', tx: 13, ty: 8, solid: false },
      { id: 'lantern_2', kind: 'lantern', tx: 18, ty: 8, solid: false },
      { id: 'lantern_3', kind: 'lantern', tx: 24, ty: 8, solid: false },
      { id: 'lantern_4', kind: 'lantern', tx: 32, ty: 8, solid: false },
      { id: 'lantern_5', kind: 'lantern', tx: 40, ty: 8, solid: false },
      { id: 'lantern_6', kind: 'lantern', tx: 23, ty: 16, solid: false },
      { id: 'lantern_7', kind: 'lantern', tx: 38, ty: 16, solid: false },
      { id: 'lantern_8', kind: 'lantern', tx: 45, ty: 8, solid: false },
      { id: 'lantern_9', kind: 'lantern', tx: 50, ty: 8, solid: false },
      { id: 'lantern_10', kind: 'lantern', tx: 13, ty: 21, solid: false },
      { id: 'lantern_11', kind: 'lantern', tx: 27, ty: 23, solid: false },
      { id: 'lantern_12', kind: 'lantern', tx: 46, ty: 24, solid: false },
      { id: 'lantern_13', kind: 'lantern', tx: 27, ty: 31, solid: false }
    ],
    resourceNodes: [
      { id: 'farm_tree_1', kind: 'tree', tx: 3, ty: 19 },
      { id: 'farm_tree_2', kind: 'tree', tx: 15, ty: 4 },
      { id: 'farm_tree_3', kind: 'tree', tx: 19, ty: 26 },
      { id: 'farm_tree_4', kind: 'tree', tx: 23, ty: 22 },
      { id: 'farm_tree_5', kind: 'tree', tx: 33, ty: 21 },
      { id: 'farm_tree_6', kind: 'tree', tx: 35, ty: 28 },
      { id: 'farm_tree_7', kind: 'tree', tx: 43, ty: 5 },
      { id: 'farm_tree_8', kind: 'tree', tx: 48, ty: 6 },
      { id: 'farm_tree_9', kind: 'tree', tx: 44, ty: 18 },
      { id: 'farm_tree_10', kind: 'tree', tx: 49, ty: 15 },
      { id: 'farm_tree_11', kind: 'tree', tx: 6, ty: 33 },
      { id: 'farm_ore_1', kind: 'iron_rock', tx: 15, ty: 19 },
      { id: 'farm_ore_2', kind: 'iron_rock', tx: 37, ty: 22 },
      { id: 'farm_ore_3', kind: 'iron_rock', tx: 46, ty: 14 },
      { id: 'farm_ore_4', kind: 'iron_rock', tx: 50, ty: 13 },
      { id: 'farm_ore_5', kind: 'iron_rock', tx: 20, ty: 34 }
    ],
    monsterGates: []
  };
}

function buildHouseZone(): ZoneDef {
  const cols = 22;
  const rows = 14;
  const grid = makeGrid(cols, rows, T.WOOD_FLOOR);
  for (let y = 2; y < rows - 1; y++) {
    for (let x = 1; x < cols - 1; x++) {
      if ((x + y * 2) % 3 === 0) grid[y][x] = T.WOOD_PLANK_WARM;
    }
  }
  paintBorder(grid, T.WALL_TOP_TRIM);

  // Interior wainscoted back wall (row 1) with brick hearths & morning-sunlit windows
  for (let x = 1; x < cols - 1; x++) {
    grid[1][x] = T.WALL_WAINSCOT;
  }
  for (const hx of [3, 4, 5, 16, 17]) {
    grid[1][hx] = T.WALL_HEARTH_STONE;
  }
  for (const wx of [8, 9, 12, 13]) {
    grid[1][wx] = T.WALL_WINDOW_SUN;
  }

  // Stone hearth slab under Forge (west) & Quarry terracotta floor under Kitchen (east)
  for (let y = 2; y <= 4; y++) {
    for (let x = 2; x <= 5; x++) grid[y][x] = T.HEARTH_SLAB;
    for (let x = 15; x <= 19; x++) grid[y][x] = T.KITCHEN_TILE;
  }

  // Ornate woven crimson & gold living area rug in room center
  for (let y = 5; y <= 8; y++) {
    for (let x = 9; x <= 12; x++) {
      grid[y][x] = T.CARPET;
    }
  }
  grid[12][10] = T.DOORMAT_COZY;
  grid[12][11] = T.DOORMAT_COZY;

  return {
    id: 'house',
    name: 'Rumah & Bengkel Tempa Cedric',
    cols,
    rows,
    defaultSpawn: { tx: 10, ty: 11 },
    tiles: grid,
    solidTiles: new Set([
      T.STONE_WALL,
      T.WALL_TOP_TRIM,
      T.WALL_WAINSCOT,
      T.WALL_WINDOW_SUN,
      T.WALL_HEARTH_STONE,
      T.WALL_PARTITION
    ]),
    portals: [
      { id: 'exit_house_1', tx: 10, ty: 12, targetZone: 'farm', spawnTx: 7, spawnTy: 8, label: 'Keluar ke Kebun' },
      { id: 'exit_house_2', tx: 11, ty: 12, targetZone: 'farm', spawnTx: 7, spawnTy: 8, label: 'Keluar ke Kebun' }
    ],
    interactables: [
      { id: 'house_forge', kind: 'forge', tx: 4, ty: 3, label: 'Tungku Tempa (Forge) [F]' },
      { id: 'house_cooking', kind: 'cooking', tx: 16, ty: 3, label: 'Dapur Masak [F]' },
      { id: 'house_bed', kind: 'bed', tx: 4, ty: 9, label: 'Kasur & Buku Harian (Tidur / Save) [F]' }
    ],
    interiorProps: [
      { id: 'h_shield_plaque', frame: 20, tx: 2, ty: 1, wallHang: true },
      { id: 'h_sconce_1', frame: 17, tx: 7, ty: 1, wallHang: true },
      { id: 'h_painting', frame: 16, tx: 10.5, ty: 1, wallHang: true },
      { id: 'h_sconce_2', frame: 17, tx: 14, ty: 1, wallHang: true },
      { id: 'h_firewood', frame: 19, tx: 2, ty: 3, solid: true },
      { id: 'h_bookshelf', frame: 2, tx: 7, ty: 2.6, solid: true },
      { id: 'h_weapon_rack', frame: 6, tx: 14, ty: 2.6, solid: true },
      { id: 'h_pantry', frame: 3, tx: 19, ty: 3, solid: true },
      { id: 'h_cafe_table', frame: 5, tx: 10.5, ty: 6.5, solid: true },
      { id: 'h_clock', frame: 15, tx: 19, ty: 8, solid: true },
      { id: 'h_fern_sw', frame: 7, tx: 2, ty: 11, solid: true },
      { id: 'h_fern_door_l', frame: 7, tx: 8, ty: 11, solid: true },
      { id: 'h_fern_door_r', frame: 7, tx: 13, ty: 11, solid: true }
    ],
    windowSunbeams: [
      { tx: 8.5, ty: 2.8 },
      { tx: 12.5, ty: 2.8 }
    ],
    resourceNodes: [],
    monsterGates: []
  };
}

function buildInnZone(): ZoneDef {
  const cols = 26;
  const rows = 16;
  const grid = makeGrid(cols, rows, T.INN_PARQUET);

  // Guest Bedroom wing (x: 18..24) uses soothing alternating honey-oak planks
  for (let y = 2; y < rows - 1; y++) {
    for (let x = 18; x < cols - 1; x++) {
      grid[y][x] = (x + y * 2) % 3 === 0 ? T.WOOD_PLANK_WARM : T.WOOD_FLOOR;
    }
  }
  paintBorder(grid, T.WALL_TOP_TRIM);

  // Wainscoting north wall, stone fireplace backsplash, & sunlit tavern windows
  for (let x = 1; x < cols - 1; x++) {
    grid[1][x] = T.WALL_WAINSCOT;
  }
  for (const wx of [2, 3, 9, 10, 14, 15, 19, 20, 23]) {
    grid[1][wx] = T.WALL_WINDOW_SUN;
  }
  grid[1][5] = T.WALL_HEARTH_STONE;
  grid[1][6] = T.WALL_HEARTH_STONE;

  // Slate hearth apron & Inn kitchen quarry tiles behind bar
  for (let y = 2; y <= 4; y++) {
    for (let x = 4; x <= 6; x++) grid[y][x] = T.HEARTH_SLAB;
    for (let x = 7; x <= 12; x++) grid[y][x] = T.KITCHEN_TILE;
  }

  // Timber arch wall separating Tavern Hall & East Guest Wing (wide 3-tile doorway at y=8..10)
  for (let y = 2; y < rows - 1; y++) {
    if (y < 8 || y > 10) grid[y][17] = T.WALL_PARTITION;
  }
  grid[1][17] = T.WALL_TOP_TRIM;

  // Plush Verdant emerald-gold carpets in tavern lounge & guest room
  for (let y = 8; y <= 12; y++) {
    for (let x = 3; x <= 14; x++) grid[y][x] = T.RUG_EMERALD_GOLD;
  }
  for (let y = 5; y <= 11; y++) {
    for (let x = 19; x <= 23; x++) grid[y][x] = T.RUG_EMERALD_GOLD;
  }

  grid[14][11] = T.DOORMAT_COZY;
  grid[14][12] = T.DOORMAT_COZY;

  return {
    id: 'inn',
    name: 'Verdant Inn & Kedai Hangat',
    cols,
    rows,
    defaultSpawn: { tx: 11, ty: 13 },
    tiles: grid,
    solidTiles: new Set([
      T.STONE_WALL,
      T.WALL_TOP_TRIM,
      T.WALL_WAINSCOT,
      T.WALL_WINDOW_SUN,
      T.WALL_HEARTH_STONE,
      T.WALL_PARTITION
    ]),
    portals: [
      { id: 'exit_inn_1', tx: 11, ty: 14, targetZone: 'farm', spawnTx: 35, spawnTy: 16, label: 'Keluar ke Alun-Alun' },
      { id: 'exit_inn_2', tx: 12, ty: 14, targetZone: 'farm', spawnTx: 36, spawnTy: 16, label: 'Keluar ke Alun-Alun' }
    ],
    interactables: [
      { id: 'inn_counter_shop', kind: 'shop', tx: 11.2, ty: 6.6, label: 'Meja Kedai & Resepsionis Inn [F]', npcId: 'sera', shopId: 'inn_shop' },
      { id: 'inn_guest_bed', kind: 'bed', tx: 22.5, ty: 4, label: 'Kamar Tamu Verdant Inn (40G) [F]' }
    ],
    interiorProps: [
      { id: 'inn_painting_w', frame: 16, tx: 1, ty: 1, wallHang: true },
      { id: 'inn_sconce_1', frame: 17, tx: 7, ty: 1, wallHang: true },
      { id: 'inn_menu_board', frame: 18, tx: 12.5, ty: 1, wallHang: true },
      { id: 'inn_sconce_2', frame: 17, tx: 16, ty: 1, wallHang: true },
      { id: 'inn_painting_e', frame: 16, tx: 21.5, ty: 1, wallHang: true },
      { id: 'inn_sconce_3', frame: 17, tx: 24, ty: 1, wallHang: true },
      { id: 'inn_fireplace', frame: 0, tx: 5.5, ty: 2.5, solid: true, animatedFireplace: true },
      { id: 'inn_firewood', frame: 19, tx: 2.5, ty: 2.7, solid: true },
      { id: 'inn_hutch', frame: 3, tx: 8, ty: 2.5, solid: true },
      { id: 'inn_stove', frame: 9, tx: 11, ty: 2.5, solid: true },
      { id: 'inn_clock', frame: 15, tx: 15, ty: 2.7, solid: true },
      { id: 'inn_bar_keg', frame: 14, tx: 6.6, ty: 6.2, solid: true },
      { id: 'inn_bar_l', frame: 12, tx: 8.6, ty: 6.2, solid: true },
      { id: 'inn_bar_r', frame: 13, tx: 10.6, ty: 6.2, solid: true },
      { id: 'inn_table_w', frame: 4, tx: 4, ty: 9.5, solid: true },
      { id: 'inn_cafe_mid', frame: 5, tx: 8.5, ty: 10.5, solid: true },
      { id: 'inn_table_e', frame: 4, tx: 13.5, ty: 9.5, solid: true },
      { id: 'inn_fern_1', frame: 7, tx: 2, ty: 13, solid: true },
      { id: 'inn_fern_2', frame: 7, tx: 15.5, ty: 13, solid: true },
      { id: 'inn_guest_bed_deco', frame: 11, tx: 19.5, ty: 4, solid: true },
      { id: 'inn_guest_shelf', frame: 2, tx: 21, ty: 2.6, solid: true },
      { id: 'inn_fern_3', frame: 7, tx: 19, ty: 13, solid: true },
      { id: 'inn_fern_4', frame: 7, tx: 23.8, ty: 13, solid: true }
    ],
    windowSunbeams: [
      { tx: 2.5, ty: 2.8 },
      { tx: 9.5, ty: 2.8 },
      { tx: 14.5, ty: 2.8 },
      { tx: 19.5, ty: 2.8 }
    ],
    resourceNodes: [],
    monsterGates: []
  };
}

function buildDungeonRoom(
  id: ZoneId,
  name: string,
  prevZone: ZoneId,
  prevSpawn: { tx: number; ty: number },
  nextZone: ZoneId | null,
  nextSpawn: { tx: number; ty: number },
  gates: MonsterGateDef[],
  nodes: ResourceNodeDef[],
  chests: InteractableDef[],
  hasBoss = false,
  forestCavern = false,
  bossMonsterId?: string
): ZoneDef {
  const cols = 26;
  const rows = 18;
  const floorTile = forestCavern ? T.FOREST_DUNG_FLOOR : hasBoss ? T.BOSS_FLOOR : T.DUNGEON_FLOOR;
  const mossTile = forestCavern ? T.FOREST_DUNG_MOSS : T.DUNGEON_MOSS;
  const wallTile = forestCavern ? T.FOREST_DUNG_WALL : T.DUNGEON_WALL;
  const portalTile = forestCavern ? T.FOREST_PORTAL : T.PORTAL;

  const grid = makeGrid(cols, rows, floorTile);
  if (!hasBoss || forestCavern) {
    for (let y = 1; y < rows - 1; y++) {
      for (let x = 1; x < cols - 1; x++) {
        if ((x * 29 + y * 13) % 9 === 0) grid[y][x] = mossTile;
      }
    }
  }
  paintBorder(grid, wallTile);

  // Interior cover pillars
  if (!hasBoss) {
    for (const [px, py] of [
      [8, 5],
      [8, 12],
      [17, 5],
      [17, 12]
    ]) {
      grid[py][px] = wallTile;
    }
  }

  grid[9][2] = portalTile;
  const portals: PortalDef[] = [
    { id: `${id}_back`, tx: 2, ty: 9, targetZone: prevZone, spawnTx: prevSpawn.tx, spawnTy: prevSpawn.ty, label: 'Kembali' }
  ];

  if (nextZone) {
    grid[9][23] = portalTile;
    portals.push({
      id: `${id}_next`,
      tx: 23,
      ty: 9,
      targetZone: nextZone,
      spawnTx: nextSpawn.tx,
      spawnTy: nextSpawn.ty,
      label: nextZone === 'dungeon_boss' || nextZone === 'forest_dungeon_boss' ? 'Ruang Boss' : 'Ruangan Berikutnya',
      requiresRoomClear: true
    });
  } else if (hasBoss) {
    grid[4][13] = portalTile;
    const exitTarget: ZoneId = forestCavern ? 'wild_forest' : 'farm';
    const exitSpawn = forestCavern ? { tx: 37, ty: 14 } : { tx: 50, ty: 10 };
    portals.push({
      id: `${id}_boss_exit`,
      tx: 13,
      ty: 4,
      targetZone: exitTarget,
      spawnTx: exitSpawn.tx,
      spawnTy: exitSpawn.ty,
      label: forestCavern ? 'Kembali ke Hutan Rimba' : 'Kembali ke Kebun',
      requiresRoomClear: true
    });
  }

  return {
    id,
    name,
    cols,
    rows,
    defaultSpawn: { tx: 3, ty: 9 },
    tiles: grid,
    solidTiles: new Set([wallTile]),
    portals,
    interactables: chests,
    resourceNodes: nodes,
    monsterGates: gates,
    hasBoss,
    bossMonsterId
  };
}

function buildWildForestZone(): ZoneDef {
  const cols = 44;
  const rows = 30;
  const grid = makeGrid(cols, rows, T.FOREST_GRASS);
  for (let y = 1; y < rows - 1; y++) {
    for (let x = 1; x < cols - 1; x++) {
      if ((x * 23 + y * 19) % 5 === 0) grid[y][x] = T.FOREST_LEAVES;
    }
  }
  paintBorder(grid, T.HEDGE);

  // Woodland river flowing north-to-south on East side, crossed by two sturdy timber bridges
  for (let y = 2; y <= rows - 3; y++) {
    grid[y][29] = y === 14 || y === 15 || y === 23 || y === 24 ? T.BRIDGE : T.WATER;
  }

  // Main West-East forest road from Town to Ancient Wolf Cavern (y=14..15)
  for (let x = 2; x <= 39; x++) {
    if (x !== 29) {
      grid[14][x] = T.FOREST_PATH;
      grid[15][x] = T.FOREST_PATH;
    }
  }
  // North Mountain Pass spur (x=22..23, y=1..14)
  for (let y = 1; y <= 14; y++) {
    grid[y][22] = y <= 3 ? T.PEAK_STAIRS : T.FOREST_PATH;
    grid[y][23] = y <= 3 ? T.PEAK_STAIRS : T.FOREST_PATH;
  }
  // South Glade loop trail
  for (let y = 15; y <= 24; y++) grid[y][12] = T.FOREST_PATH;
  for (let x = 12; x <= 35; x++) {
    if (x !== 29) {
      grid[23][x] = T.FOREST_PATH;
      grid[24][x] = T.FOREST_PATH;
    }
  }

  // Ranger Cabin footprint (x=10..13, y=8..10)
  for (let y = 8; y <= 10; y++) {
    for (let x = 10; x <= 13; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }

  // Portals
  grid[14][2] = T.FOREST_PORTAL;
  grid[15][2] = T.FOREST_PORTAL;
  grid[1][22] = T.FOREST_PORTAL;
  grid[1][23] = T.FOREST_PORTAL;
  grid[14][39] = T.FOREST_PORTAL;
  grid[15][39] = T.FOREST_PORTAL;

  return {
    id: 'wild_forest',
    name: 'Hutan Rimba Verdant',
    cols,
    rows,
    defaultSpawn: { tx: 4, ty: 15 },
    tiles: grid,
    solidTiles: new Set([T.HEDGE, T.STONE_WALL, T.WATER]),
    portals: [
      { id: 'wf_to_farm_1', tx: 2, ty: 14, targetZone: 'farm', spawnTx: 50, spawnTy: 21, label: 'Kembali ke Kota' },
      { id: 'wf_to_farm_2', tx: 2, ty: 15, targetZone: 'farm', spawnTx: 50, spawnTy: 22, label: 'Kembali ke Kota' },
      { id: 'wf_to_mtn_1', tx: 22, ty: 1, targetZone: 'highland_peaks', spawnTx: 20, spawnTy: 24, label: 'Menuju Pegunungan Kristal' },
      { id: 'wf_to_mtn_2', tx: 23, ty: 1, targetZone: 'highland_peaks', spawnTx: 21, spawnTy: 24, label: 'Menuju Pegunungan Kristal' },
      { id: 'wf_to_fdung_1', tx: 39, ty: 14, targetZone: 'forest_dungeon_1', spawnTx: 3, spawnTy: 9, label: 'Masuk Sarang Rimba Kuno' },
      { id: 'wf_to_fdung_2', tx: 39, ty: 15, targetZone: 'forest_dungeon_1', spawnTx: 3, spawnTy: 9, label: 'Masuk Sarang Rimba Kuno' }
    ],
    interactables: [
      { id: 'kael_forest_shop', kind: 'shop', tx: 12, ty: 11, label: 'Kemah Penjelajah Kael [F]', npcId: 'kael', shopId: 'forest_shop' },
      {
        id: 'chest_forest_glade',
        kind: 'chest',
        tx: 34,
        ty: 25,
        label: 'Peti Hutan Purba [F]',
        chestLoot: [
          { itemId: 'pine_resin', qty: 2 },
          { itemId: 'forest_tonic', qty: 1 },
          { itemId: 'iron_ore', qty: 2 }
        ]
      }
    ],
    townProps: [
      { id: 'wf_campfire', kind: 'campfire', tx: 15, ty: 11, solid: true },
      { id: 'wf_bench_1', kind: 'bench', tx: 14, ty: 12, solid: true },
      { id: 'wf_bench_2', kind: 'bench', tx: 24, ty: 17, solid: true },
      { id: 'wf_lantern_1', kind: 'lantern', tx: 4, ty: 13, solid: false },
      { id: 'wf_lantern_2', kind: 'lantern', tx: 10, ty: 12, solid: false },
      { id: 'wf_lantern_3', kind: 'lantern', tx: 21, ty: 13, solid: false },
      { id: 'wf_lantern_4', kind: 'lantern', tx: 21, ty: 4, solid: false },
      { id: 'wf_lantern_5', kind: 'lantern', tx: 28, ty: 13, solid: false },
      { id: 'wf_lantern_6', kind: 'lantern', tx: 38, ty: 13, solid: false }
    ],
    resourceNodes: [
      { id: 'wf_pine_1', kind: 'pine_tree', tx: 5, ty: 5 },
      { id: 'wf_pine_2', kind: 'pine_tree', tx: 16, ty: 4 },
      { id: 'wf_pine_3', kind: 'pine_tree', tx: 26, ty: 6 },
      { id: 'wf_pine_4', kind: 'pine_tree', tx: 34, ty: 5 },
      { id: 'wf_pine_5', kind: 'pine_tree', tx: 37, ty: 9 },
      { id: 'wf_pine_6', kind: 'pine_tree', tx: 18, ty: 20 },
      { id: 'wf_pine_7', kind: 'pine_tree', tx: 37, ty: 21 },
      { id: 'wf_oak_1', kind: 'tree', tx: 6, ty: 19 },
      { id: 'wf_oak_2', kind: 'tree', tx: 8, ty: 26 },
      { id: 'wf_oak_3', kind: 'tree', tx: 16, ty: 27 },
      { id: 'wf_oak_4', kind: 'tree', tx: 26, ty: 19 },
      { id: 'wf_oak_5', kind: 'tree', tx: 39, ty: 25 },
      { id: 'wf_rock_1', kind: 'iron_rock', tx: 8, ty: 19 },
      { id: 'wf_rock_2', kind: 'iron_rock', tx: 25, ty: 26 },
      { id: 'wf_rock_3', kind: 'iron_rock', tx: 32, ty: 26 },
      { id: 'wf_crystal_1', kind: 'fire_crystal', tx: 35, ty: 18 }
    ],
    monsterGates: []
  };
}

function buildHighlandPeaksZone(): ZoneDef {
  const cols = 42;
  const rows = 28;
  const grid = makeGrid(cols, rows, T.MOUNTAIN_GRASS);

  // Mid granite ridge (y=11..18) and snowy alpine summit (y=1..10)
  for (let y = 1; y <= 18; y++) {
    for (let x = 1; x < cols - 1; x++) {
      grid[y][x] = y <= 10 ? T.SNOW_GROUND : T.MOUNTAIN_ROCK;
    }
  }
  paintBorder(grid, T.MOUNTAIN_CLIFF);

  // Natural terraced cliff ledges with wide central stair passes
  for (let x = 2; x <= 16; x++) grid[19][x] = T.MOUNTAIN_CLIFF;
  for (let x = 25; x <= 39; x++) grid[19][x] = T.MOUNTAIN_CLIFF;
  for (let x = 2; x <= 15; x++) grid[10][x] = T.MOUNTAIN_CLIFF;
  for (let x = 26; x <= 39; x++) grid[10][x] = T.MOUNTAIN_CLIFF;

  // Granite trails & carved staircases
  for (let y = 11; y <= 26; y++) {
    for (let x = 19; x <= 22; x++) {
      grid[y][x] = y === 19 || y === 10 || y === 9 ? T.PEAK_STAIRS : T.MOUNTAIN_ROCK;
    }
  }
  for (let x = 18; x <= 23; x++) {
    grid[10][x] = T.PEAK_STAIRS;
    grid[9][x] = T.SNOW_GROUND;
  }
  for (let x = 12; x <= 29; x++) grid[14][x] = T.MOUNTAIN_ROCK;
  for (let x = 8; x <= 28; x++) grid[6][x] = T.MOUNTAIN_ROCK;

  // Steaming alpine crystal hot spring in Northeast Summit
  for (let y = 5; y <= 8; y++) {
    for (let x = 29; x <= 34; x++) {
      grid[y][x] = T.HOT_SPRING;
    }
  }

  // Torin's Mountain Outpost footprint (x=10..13, y=11..13)
  for (let y = 11; y <= 13; y++) {
    for (let x = 10; x <= 13; x++) {
      grid[y][x] = T.STONE_WALL;
    }
  }

  grid[25][20] = T.FOREST_PORTAL;
  grid[25][21] = T.FOREST_PORTAL;
  grid[26][20] = T.PEAK_STAIRS;
  grid[26][21] = T.PEAK_STAIRS;

  // Scenic Glacier Brook river with wooden footbridge in east alpine meadow
  for (let x = 25; x <= 39; x++) {
    grid[24][x] = x === 31 ? T.BRIDGE : T.WATER;
  }
  grid[23][31] = T.MOUNTAIN_ROCK;
  grid[25][31] = T.MOUNTAIN_ROCK;

  return {
    id: 'highland_peaks',
    name: 'Pegunungan Puncak Kristal',
    cols,
    rows,
    defaultSpawn: { tx: 20, ty: 23 },
    tiles: grid,
    solidTiles: new Set([T.MOUNTAIN_CLIFF, T.STONE_WALL, T.HOT_SPRING, T.WATER]),
    portals: [
      { id: 'hp_to_wf_1', tx: 20, ty: 25, targetZone: 'wild_forest', spawnTx: 22, spawnTy: 3, label: 'Turun ke Hutan Rimba' },
      { id: 'hp_to_wf_2', tx: 21, ty: 25, targetZone: 'wild_forest', spawnTx: 23, spawnTy: 3, label: 'Turun ke Hutan Rimba' }
    ],
    interactables: [
      { id: 'torin_mountain_shop', kind: 'shop', tx: 12, ty: 14, label: 'Pos Tambang Torin [F]', npcId: 'torin', shopId: 'mountain_shop' },
      {
        id: 'chest_peak_summit',
        kind: 'chest',
        tx: 7,
        ty: 5,
        label: 'Peti Puncak Kristal [F]',
        chestLoot: [
          { itemId: 'cobalt_ore', qty: 3 },
          { itemId: 'ancient_amber', qty: 1 },
          { itemId: 'mountain_stew', qty: 1 }
        ]
      }
    ],
    townProps: [
      { id: 'hp_anvil', kind: 'anvil_rack', tx: 15, ty: 14, solid: true },
      { id: 'hp_campfire', kind: 'campfire', tx: 16, ty: 16, solid: true },
      { id: 'hp_bench', kind: 'bench', tx: 14, ty: 17, solid: true },
      { id: 'hp_lantern_1', kind: 'lantern', tx: 19, ty: 25, solid: false },
      { id: 'hp_lantern_2', kind: 'lantern', tx: 18, ty: 17, solid: false },
      { id: 'hp_lantern_3', kind: 'lantern', tx: 11, ty: 15, solid: false },
      { id: 'hp_lantern_4', kind: 'lantern', tx: 25, ty: 11, solid: false },
      { id: 'hp_lantern_5', kind: 'lantern', tx: 28, ty: 9, solid: false }
    ],
    resourceNodes: [
      { id: 'hp_cobalt_1', kind: 'cobalt_rock', tx: 5, ty: 4 },
      { id: 'hp_cobalt_2', kind: 'cobalt_rock', tx: 14, ty: 4 },
      { id: 'hp_cobalt_3', kind: 'cobalt_rock', tx: 37, ty: 4 },
      { id: 'hp_cobalt_4', kind: 'cobalt_rock', tx: 29, ty: 14 },
      { id: 'hp_iron_1', kind: 'iron_rock', tx: 7, ty: 23 },
      { id: 'hp_iron_2', kind: 'iron_rock', tx: 34, ty: 23 },
      { id: 'hp_iron_3', kind: 'iron_rock', tx: 26, ty: 6 },
      { id: 'hp_crystal_1', kind: 'fire_crystal', tx: 36, ty: 13 },
      { id: 'hp_crystal_2', kind: 'fire_crystal', tx: 18, ty: 4 },
      { id: 'hp_pine_1', kind: 'pine_tree', tx: 4, ty: 15 },
      { id: 'hp_pine_2', kind: 'pine_tree', tx: 8, ty: 21 },
      { id: 'hp_pine_3', kind: 'pine_tree', tx: 15, ty: 23 },
      { id: 'hp_pine_4', kind: 'pine_tree', tx: 27, ty: 23 },
      { id: 'hp_pine_5', kind: 'pine_tree', tx: 36, ty: 21 },
      { id: 'hp_pine_6', kind: 'pine_tree', tx: 34, ty: 16 },
      { id: 'hp_pine_7', kind: 'pine_tree', tx: 25, ty: 16 }
    ],
    monsterGates: []
  };
}

export const ZONES: Record<ZoneId, ZoneDef> = {
  farm: buildFarmZone(),
  house: buildHouseZone(),
  inn: buildInnZone(),
  wild_forest: buildWildForestZone(),
  highland_peaks: buildHighlandPeaksZone(),
  dungeon_1: buildDungeonRoom(
    'dungeon_1',
    'Reruntuhan Verdant — Ruang 1',
    'farm',
    { tx: 50, ty: 10 },
    'dungeon_2',
    { tx: 3, ty: 9 },
    [{ id: 'gate_r1_1', tx: 14, ty: 9, hp: 90, monsterPool: ['emerald_slime'], maxAlive: 3 }],
    [
      { id: 'd1_ore_1', kind: 'iron_rock', tx: 6, ty: 3 },
      { id: 'd1_ore_2', kind: 'iron_rock', tx: 20, ty: 14 }
    ],
    [
      {
        id: 'chest_d1_fireball',
        kind: 'chest',
        tx: 14,
        ty: 3,
        label: 'Peti Harta [F]',
        chestLoot: [
          { itemId: 'scroll_fireball', qty: 1 },
          { itemId: 'herb_potion', qty: 2 }
        ]
      }
    ]
  ),
  dungeon_2: buildDungeonRoom(
    'dungeon_2',
    'Reruntuhan Verdant — Ruang 2',
    'dungeon_1',
    { tx: 22, ty: 9 },
    'dungeon_3',
    { tx: 3, ty: 9 },
    [
      { id: 'gate_r2_1', tx: 11, ty: 5, hp: 115, monsterPool: ['goblin_raider', 'emerald_slime'], maxAlive: 2 },
      { id: 'gate_r2_2', tx: 16, ty: 12, hp: 115, monsterPool: ['gale_bat', 'goblin_raider'], maxAlive: 2 }
    ],
    [
      { id: 'd2_ore_1', kind: 'iron_rock', tx: 6, ty: 14 },
      { id: 'd2_ore_2', kind: 'fire_crystal', tx: 21, ty: 4 }
    ],
    [
      {
        id: 'chest_d2_shield',
        kind: 'chest',
        tx: 19,
        ty: 14,
        label: 'Peti Harta [F]',
        chestLoot: [
          { itemId: 'iron_shield', qty: 1 },
          { itemId: 'iron_ore', qty: 3 }
        ]
      }
    ]
  ),
  dungeon_3: buildDungeonRoom(
    'dungeon_3',
    'Reruntuhan Verdant — Ruang 3',
    'dungeon_2',
    { tx: 22, ty: 9 },
    'dungeon_boss',
    { tx: 3, ty: 9 },
    [
      { id: 'gate_r3_1', tx: 11, ty: 6, hp: 140, monsterPool: ['ember_wisp', 'goblin_raider'], maxAlive: 2 },
      { id: 'gate_r3_2', tx: 17, ty: 12, hp: 140, monsterPool: ['ember_wisp', 'gale_bat'], maxAlive: 2 }
    ],
    [
      { id: 'd3_ore_1', kind: 'fire_crystal', tx: 7, ty: 3 },
      { id: 'd3_ore_2', kind: 'fire_crystal', tx: 20, ty: 14 }
    ],
    [
      {
        id: 'chest_d3_elixir',
        kind: 'chest',
        tx: 14,
        ty: 3,
        label: 'Peti Harta [F]',
        chestLoot: [
          { itemId: 'scroll_heal', qty: 1 },
          { itemId: 'moon_elixir', qty: 2 }
        ]
      }
    ]
  ),
  dungeon_boss: buildDungeonRoom(
    'dungeon_boss',
    'Jantung Reruntuhan — Boss Arena',
    'dungeon_3',
    { tx: 22, ty: 9 },
    null,
    { tx: 3, ty: 9 },
    [],
    [],
    [],
    true,
    false,
    'elder_bramble_warden'
  ),
  forest_dungeon_1: buildDungeonRoom(
    'forest_dungeon_1',
    'Sarang Rimba Kuno — Gerbang Akar',
    'wild_forest',
    { tx: 37, ty: 14 },
    'forest_dungeon_2',
    { tx: 3, ty: 9 },
    [
      { id: 'gate_fd1_1', tx: 12, ty: 6, hp: 125, monsterPool: ['thorn_wolf', 'spore_shroom'], maxAlive: 2 },
      { id: 'gate_fd1_2', tx: 16, ty: 12, hp: 125, monsterPool: ['spore_shroom', 'thorn_wolf'], maxAlive: 2 }
    ],
    [
      { id: 'fd1_ore_1', kind: 'iron_rock', tx: 6, ty: 3 },
      { id: 'fd1_ore_2', kind: 'cobalt_rock', tx: 20, ty: 14 }
    ],
    [
      {
        id: 'chest_fd1_tonic',
        kind: 'chest',
        tx: 14,
        ty: 3,
        label: 'Peti Harta [F]',
        chestLoot: [
          { itemId: 'forest_tonic', qty: 2 },
          { itemId: 'ancient_amber', qty: 2 }
        ]
      }
    ],
    false,
    true
  ),
  forest_dungeon_2: buildDungeonRoom(
    'forest_dungeon_2',
    'Sarang Rimba Kuno — Jantung Kanopi',
    'forest_dungeon_1',
    { tx: 21, ty: 9 },
    'forest_dungeon_boss',
    { tx: 3, ty: 9 },
    [
      { id: 'gate_fd2_1', tx: 11, ty: 5, hp: 155, monsterPool: ['moss_treant', 'thorn_wolf'], maxAlive: 2 },
      { id: 'gate_fd2_2', tx: 16, ty: 12, hp: 155, monsterPool: ['luna_moth', 'moss_treant'], maxAlive: 2 }
    ],
    [
      { id: 'fd2_ore_1', kind: 'cobalt_rock', tx: 6, ty: 14 },
      { id: 'fd2_ore_2', kind: 'fire_crystal', tx: 21, ty: 4 }
    ],
    [
      {
        id: 'chest_fd2_amber',
        kind: 'chest',
        tx: 19,
        ty: 14,
        label: 'Peti Harta [F]',
        chestLoot: [
          { itemId: 'cobalt_ore', qty: 2 },
          { itemId: 'wolf_pelt', qty: 2 },
          { itemId: 'moon_elixir', qty: 1 }
        ]
      }
    ],
    false,
    true
  ),
  forest_dungeon_boss: buildDungeonRoom(
    'forest_dungeon_boss',
    'Altar Rimba Kuno — Sarang Raja Serigala',
    'forest_dungeon_2',
    { tx: 21, ty: 9 },
    null,
    { tx: 3, ty: 9 },
    [],
    [],
    [],
    true,
    true,
    'shadowfang_alpha'
  )
};
