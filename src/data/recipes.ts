import { RecipeDef } from '../types/game';

export const RECIPES: RecipeDef[] = [
  // === FORGE RECIPES ===
  {
    recipeId: 'forge_short_sword',
    station: 'forge',
    resultItemId: 'broad_short_sword',
    resultQty: 1,
    recipeLevel: 1,
    rpCost: 14,
    ingredients: [
      { itemId: 'iron_ore', qty: 2 },
      { itemId: 'wood', qty: 1 }
    ]
  },
  {
    recipeId: 'forge_iron_spear',
    station: 'forge',
    resultItemId: 'iron_spear',
    resultQty: 1,
    recipeLevel: 2,
    rpCost: 18,
    ingredients: [
      { itemId: 'iron_ore', qty: 2 },
      { itemId: 'wood', qty: 2 }
    ]
  },
  {
    recipeId: 'forge_claymore',
    station: 'forge',
    resultItemId: 'claymore_long_sword',
    resultQty: 1,
    recipeLevel: 4,
    rpCost: 26,
    ingredients: [
      { itemId: 'iron_ore', qty: 4 },
      { itemId: 'monster_fang', qty: 2 }
    ]
  },
  {
    recipeId: 'forge_dual_blades',
    station: 'forge',
    resultItemId: 'twin_fangs_dual',
    resultQty: 1,
    recipeLevel: 4,
    rpCost: 24,
    ingredients: [
      { itemId: 'iron_ore', qty: 3 },
      { itemId: 'wind_feather', qty: 2 },
      { itemId: 'monster_fang', qty: 2 }
    ]
  },
  {
    recipeId: 'forge_rune_staff',
    station: 'forge',
    resultItemId: 'rune_staff',
    resultQty: 1,
    recipeLevel: 4,
    rpCost: 26,
    ingredients: [
      { itemId: 'wood', qty: 3 },
      { itemId: 'fire_crystal', qty: 2 },
      { itemId: 'water_dew', qty: 2 }
    ]
  },
  {
    recipeId: 'forge_iron_shield',
    station: 'forge',
    resultItemId: 'iron_shield',
    resultQty: 1,
    recipeLevel: 3,
    rpCost: 20,
    ingredients: [
      { itemId: 'iron_ore', qty: 3 },
      { itemId: 'stone', qty: 2 }
    ]
  },
  {
    recipeId: 'forge_verdant_charm',
    station: 'forge',
    resultItemId: 'verdant_charm',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 28,
    ingredients: [
      { itemId: 'bramble_core', qty: 1 },
      { itemId: 'wind_feather', qty: 2 }
    ]
  },
  {
    recipeId: 'upgrade_sturdy_hoe',
    station: 'forge',
    resultItemId: 'sturdy_hoe',
    resultQty: 1,
    recipeLevel: 2,
    rpCost: 16,
    ingredients: [
      { itemId: 'cheap_hoe', qty: 1 },
      { itemId: 'iron_ore', qty: 2 }
    ]
  },
  {
    recipeId: 'upgrade_seasoned_hoe',
    station: 'forge',
    resultItemId: 'seasoned_hoe',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 28,
    ingredients: [
      { itemId: 'sturdy_hoe', qty: 1 },
      { itemId: 'iron_ore', qty: 3 },
      { itemId: 'fire_crystal', qty: 1 }
    ]
  },
  {
    recipeId: 'upgrade_sturdy_can',
    station: 'forge',
    resultItemId: 'sturdy_watering_can',
    resultQty: 1,
    recipeLevel: 2,
    rpCost: 16,
    ingredients: [
      { itemId: 'cheap_watering_can', qty: 1 },
      { itemId: 'iron_ore', qty: 2 },
      { itemId: 'water_dew', qty: 1 }
    ]
  },
  {
    recipeId: 'upgrade_seasoned_can',
    station: 'forge',
    resultItemId: 'seasoned_watering_can',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 28,
    ingredients: [
      { itemId: 'sturdy_watering_can', qty: 1 },
      { itemId: 'water_dew', qty: 3 },
      { itemId: 'wind_feather', qty: 1 }
    ]
  },

  // === COOKING RECIPES ===
  {
    recipeId: 'cook_turnip_soup',
    station: 'cooking',
    resultItemId: 'turnip_soup',
    resultQty: 1,
    recipeLevel: 1,
    rpCost: 10,
    ingredients: [{ itemId: 'turnip', qty: 1 }]
  },
  {
    recipeId: 'cook_berry_tart',
    station: 'cooking',
    resultItemId: 'berry_tart',
    resultQty: 1,
    recipeLevel: 2,
    rpCost: 14,
    ingredients: [{ itemId: 'strawberry', qty: 2 }]
  },
  {
    recipeId: 'cook_moon_elixir',
    station: 'cooking',
    resultItemId: 'moon_elixir',
    resultQty: 1,
    recipeLevel: 3,
    rpCost: 16,
    ingredients: [
      { itemId: 'moonblossom', qty: 1 },
      { itemId: 'water_dew', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_pumpkin_stew',
    station: 'cooking',
    resultItemId: 'pumpkin_stew',
    resultQty: 1,
    recipeLevel: 4,
    rpCost: 18,
    ingredients: [
      { itemId: 'pumpkin', qty: 1 },
      { itemId: 'turnip', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_pepper_roast',
    station: 'cooking',
    resultItemId: 'pepper_roast',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 20,
    ingredients: [
      { itemId: 'fire_pepper', qty: 1 },
      { itemId: 'turnip', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_cheese_fondue',
    station: 'cooking',
    resultItemId: 'cheese_fondue',
    resultQty: 1,
    recipeLevel: 2,
    rpCost: 14,
    ingredients: [
      { itemId: 'fresh_milk', qty: 1 },
      { itemId: 'farm_egg', qty: 1 }
    ]
  },
  {
    recipeId: 'forge_cobalt_blade',
    station: 'forge',
    resultItemId: 'cobalt_blade',
    resultQty: 1,
    recipeLevel: 6,
    rpCost: 30,
    ingredients: [
      { itemId: 'cobalt_ore', qty: 4 },
      { itemId: 'iron_ore', qty: 3 },
      { itemId: 'ancient_amber', qty: 1 }
    ]
  },
  {
    recipeId: 'forge_wolf_fang_charm',
    station: 'forge',
    resultItemId: 'wolf_fang_charm',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 26,
    ingredients: [
      { itemId: 'alpha_fang_relic', qty: 1 },
      { itemId: 'wolf_pelt', qty: 2 }
    ]
  },
  {
    recipeId: 'cook_forest_tonic',
    station: 'cooking',
    resultItemId: 'forest_tonic',
    resultQty: 1,
    recipeLevel: 3,
    rpCost: 16,
    ingredients: [
      { itemId: 'pine_resin', qty: 1 },
      { itemId: 'moonblossom', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_mountain_stew',
    station: 'cooking',
    resultItemId: 'mountain_stew',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 22,
    ingredients: [
      { itemId: 'pumpkin', qty: 1 },
      { itemId: 'fresh_milk', qty: 1 },
      { itemId: 'pine_resin', qty: 1 }
    ]
  },
  {
    recipeId: 'forge_hunter_bow',
    station: 'forge',
    resultItemId: 'hunter_bow',
    resultQty: 1,
    recipeLevel: 3,
    rpCost: 20,
    ingredients: [
      { itemId: 'wood', qty: 4 },
      { itemId: 'iron_ore', qty: 2 },
      { itemId: 'wind_feather', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_grilled_fish',
    station: 'cooking',
    resultItemId: 'grilled_fish',
    resultQty: 1,
    recipeLevel: 1,
    rpCost: 10,
    ingredients: [
      { itemId: 'river_carp', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_koi_sashimi',
    station: 'cooking',
    resultItemId: 'koi_sashimi',
    resultQty: 1,
    recipeLevel: 4,
    rpCost: 18,
    ingredients: [
      { itemId: 'golden_koi', qty: 1 },
      { itemId: 'water_dew', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_venison_skewer',
    station: 'cooking',
    resultItemId: 'venison_skewer',
    resultQty: 1,
    recipeLevel: 3,
    rpCost: 15,
    ingredients: [
      { itemId: 'wild_meat', qty: 1 },
      { itemId: 'pine_resin', qty: 1 }
    ]
  },
  {
    recipeId: 'cook_glacier_steak',
    station: 'cooking',
    resultItemId: 'glacier_steak',
    resultQty: 1,
    recipeLevel: 5,
    rpCost: 24,
    ingredients: [
      { itemId: 'boar_cut', qty: 1 },
      { itemId: 'fresh_milk', qty: 1 },
      { itemId: 'pine_resin', qty: 1 }
    ]
  }
];
