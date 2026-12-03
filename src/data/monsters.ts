import { MonsterData } from '../types/game';

export const MONSTERS: Record<string, MonsterData> = {
  emerald_slime: {
    monsterId: 'emerald_slime',
    name: 'Emerald Slime',
    maxHp: 46,
    atk: 9,
    def: 3,
    speed: 44,
    element: 'water',
    weakness: 'earth',
    expReward: 16,
    spriteRow: 0,
    attackRange: 26,
    attackCooldownMs: 1450,
    telegraphMs: 420,
    lootTable: [
      { itemId: 'water_dew', dropRate: 0.72, minQty: 1, maxQty: 2 },
      { itemId: 'poison_powder', dropRate: 0.25, minQty: 1, maxQty: 1 }
    ]
  },
  goblin_raider: {
    monsterId: 'goblin_raider',
    name: 'Goblin Raider',
    maxHp: 68,
    atk: 14,
    def: 5,
    speed: 62,
    element: 'earth',
    weakness: 'wind',
    expReward: 24,
    spriteRow: 1,
    attackRange: 30,
    attackCooldownMs: 1300,
    telegraphMs: 450,
    lootTable: [
      { itemId: 'monster_fang', dropRate: 0.68, minQty: 1, maxQty: 2 },
      { itemId: 'iron_ore', dropRate: 0.45, minQty: 1, maxQty: 1 }
    ]
  },
  ember_wisp: {
    monsterId: 'ember_wisp',
    name: 'Ember Wisp',
    maxHp: 62,
    atk: 17,
    def: 4,
    speed: 55,
    element: 'fire',
    weakness: 'water',
    expReward: 28,
    spriteRow: 2,
    attackRange: 95,
    attackCooldownMs: 1700,
    telegraphMs: 520,
    lootTable: [
      { itemId: 'fire_crystal', dropRate: 0.55, minQty: 1, maxQty: 1 },
      { itemId: 'herb_potion', dropRate: 0.28, minQty: 1, maxQty: 1 }
    ]
  },
  gale_bat: {
    monsterId: 'gale_bat',
    name: 'Gale Bat',
    maxHp: 56,
    atk: 15,
    def: 3,
    speed: 78,
    element: 'wind',
    weakness: 'fire',
    expReward: 26,
    spriteRow: 3,
    attackRange: 30,
    attackCooldownMs: 1200,
    telegraphMs: 380,
    lootTable: [
      { itemId: 'wind_feather', dropRate: 0.65, minQty: 1, maxQty: 1 },
      { itemId: 'poison_powder', dropRate: 0.3, minQty: 1, maxQty: 1 }
    ]
  },
  elder_bramble_warden: {
    monsterId: 'elder_bramble_warden',
    name: 'Elder Bramble Warden',
    maxHp: 420,
    atk: 24,
    def: 8,
    speed: 48,
    element: 'earth',
    weakness: 'fire',
    expReward: 160,
    spriteRow: 0,
    isBoss: true,
    attackRange: 54,
    attackCooldownMs: 1700,
    telegraphMs: 650,
    lootTable: [
      { itemId: 'bramble_core', dropRate: 1.0, minQty: 1, maxQty: 1 },
      { itemId: 'scroll_earth_spike', dropRate: 1.0, minQty: 1, maxQty: 1 },
      { itemId: 'fire_crystal', dropRate: 0.85, minQty: 1, maxQty: 2 }
    ]
  },

  // === FOREST DUNGEON MONSTERS (Sarang Rimba Kuno) ===
  thorn_wolf: {
    monsterId: 'thorn_wolf',
    name: 'Thorn Wolf',
    maxHp: 82,
    atk: 17,
    def: 5,
    speed: 84,
    element: 'earth',
    weakness: 'fire',
    expReward: 34,
    spriteRow: 4,
    attackRange: 32,
    attackCooldownMs: 1120,
    telegraphMs: 360,
    lootTable: [
      { itemId: 'wolf_pelt', dropRate: 0.72, minQty: 1, maxQty: 1 },
      { itemId: 'monster_fang', dropRate: 0.45, minQty: 1, maxQty: 2 }
    ]
  },
  spore_shroom: {
    monsterId: 'spore_shroom',
    name: 'Toxic Sporecap',
    maxHp: 94,
    atk: 16,
    def: 6,
    speed: 50,
    element: 'earth',
    weakness: 'wind',
    expReward: 36,
    spriteRow: 5,
    attackRange: 88,
    attackCooldownMs: 1600,
    telegraphMs: 480,
    lootTable: [
      { itemId: 'spore_cap', dropRate: 0.75, minQty: 1, maxQty: 2 },
      { itemId: 'poison_powder', dropRate: 0.45, minQty: 1, maxQty: 1 }
    ]
  },
  moss_treant: {
    monsterId: 'moss_treant',
    name: 'Moss Treant',
    maxHp: 138,
    atk: 21,
    def: 10,
    speed: 42,
    element: 'earth',
    weakness: 'fire',
    expReward: 46,
    spriteRow: 6,
    attackRange: 36,
    attackCooldownMs: 1550,
    telegraphMs: 520,
    lootTable: [
      { itemId: 'ancient_amber', dropRate: 0.65, minQty: 1, maxQty: 1 },
      { itemId: 'wood', dropRate: 0.85, minQty: 2, maxQty: 3 }
    ]
  },
  luna_moth: {
    monsterId: 'luna_moth',
    name: 'Luna Moth',
    maxHp: 88,
    atk: 20,
    def: 4,
    speed: 74,
    element: 'water',
    weakness: 'fire',
    expReward: 42,
    spriteRow: 7,
    attackRange: 105,
    attackCooldownMs: 1480,
    telegraphMs: 440,
    lootTable: [
      { itemId: 'wind_feather', dropRate: 0.65, minQty: 1, maxQty: 2 },
      { itemId: 'cobalt_ore', dropRate: 0.35, minQty: 1, maxQty: 1 }
    ]
  },
  shadowfang_alpha: {
    monsterId: 'shadowfang_alpha',
    name: 'Shadowfang Alpha',
    maxHp: 560,
    atk: 29,
    def: 9,
    speed: 68,
    element: 'wind',
    weakness: 'fire',
    expReward: 240,
    spriteRow: 1,
    isBoss: true,
    attackRange: 62,
    attackCooldownMs: 1450,
    telegraphMs: 560,
    lootTable: [
      { itemId: 'alpha_fang_relic', dropRate: 1.0, minQty: 1, maxQty: 1 },
      { itemId: 'ancient_amber', dropRate: 1.0, minQty: 1, maxQty: 2 },
      { itemId: 'cobalt_ore', dropRate: 0.9, minQty: 2, maxQty: 3 }
    ]
  }
};
