import { ActiveSkillDef, ItemData } from '../types/game';

export const ITEMS: Record<string, ItemData> = {
  // === WEAPONS (All 5 PRD Classes) ===
  broad_short_sword: {
    itemId: 'broad_short_sword',
    name: 'Short Sword',
    category: 'weapon',
    basePrice: 120,
    buyPrice: 240,
    maxStack: 1,
    description: 'Pedang pendek seimbang dengan kombo 4-hit cepat. Dapat dipasangkan dengan Shield.',
    iconCol: 0,
    iconRow: 0,
    weaponProfile: {
      weaponClass: 'short_sword',
      canUseShield: true,
      comboHits: 4,
      attackCooldownMs: 250,
      rangePx: 34,
      arcDegrees: 110,
      baseAtk: 14,
      baseMatk: 2,
      baseCrit: 8
    }
  },
  iron_spear: {
    itemId: 'iron_spear',
    name: 'Iron Spear',
    category: 'weapon',
    basePrice: 150,
    buyPrice: 320,
    maxStack: 1,
    description: 'Tombak berjangkauan jauh dengan tusukan lurus untuk menjaga jarak aman.',
    iconCol: 2,
    iconRow: 0,
    weaponProfile: {
      weaponClass: 'spear',
      canUseShield: false,
      comboHits: 3,
      attackCooldownMs: 360,
      rangePx: 54,
      arcDegrees: 42,
      baseAtk: 17,
      baseMatk: 2,
      baseCrit: 10
    }
  },
  claymore_long_sword: {
    itemId: 'claymore_long_sword',
    name: 'Verdant Claymore',
    category: 'weapon',
    basePrice: 260,
    buyPrice: 480,
    maxStack: 1,
    description: 'Pedang besar dengan tebasan lebar dan damage tinggi per ayunan.',
    iconCol: 1,
    iconRow: 0,
    weaponProfile: {
      weaponClass: 'long_sword',
      canUseShield: false,
      comboHits: 3,
      attackCooldownMs: 520,
      rangePx: 44,
      arcDegrees: 155,
      baseAtk: 25,
      baseMatk: 4,
      baseCrit: 12
    }
  },
  twin_fangs_dual: {
    itemId: 'twin_fangs_dual',
    name: 'Twin Fangs',
    category: 'weapon',
    basePrice: 240,
    buyPrice: 450,
    maxStack: 1,
    description: 'Belati ganda super cepat dengan Critical Rate tinggi. Tidak bisa memakai Shield.',
    iconCol: 3,
    iconRow: 0,
    weaponProfile: {
      weaponClass: 'dual_blades',
      canUseShield: false,
      comboHits: 4,
      attackCooldownMs: 175,
      rangePx: 29,
      arcDegrees: 95,
      baseAtk: 12,
      baseMatk: 2,
      baseCrit: 26
    }
  },
  rune_staff: {
    itemId: 'rune_staff',
    name: 'Rune Staff',
    category: 'weapon',
    basePrice: 240,
    buyPrice: 450,
    maxStack: 1,
    description: 'Tongkat sihir yang menembakkan proyektil elemen jarak jauh dan Charge Spell.',
    iconCol: 4,
    iconRow: 0,
    weaponProfile: {
      weaponClass: 'staff',
      canUseShield: false,
      comboHits: 3,
      attackCooldownMs: 380,
      rangePx: 140,
      arcDegrees: 30,
      isRanged: true,
      baseAtk: 6,
      baseMatk: 22,
      baseCrit: 12
    }
  },

  // === SHIELDS & ACCESSORIES ===
  wooden_shield: {
    itemId: 'wooden_shield',
    name: 'Wooden Shield',
    category: 'shield',
    basePrice: 80,
    buyPrice: 180,
    maxStack: 1,
    description: 'Perisai kayu ringan untuk Short Sword. Menambah +5 DEF.',
    iconCol: 5,
    iconRow: 0,
    shieldStats: { def: 5, mdef: 2 }
  },
  iron_shield: {
    itemId: 'iron_shield',
    name: 'Iron Shield',
    category: 'shield',
    basePrice: 210,
    buyPrice: 380,
    maxStack: 1,
    description: 'Perisai besi kokoh untuk Short Sword. Menambah +11 DEF dan +4 MDEF.',
    iconCol: 5,
    iconRow: 5,
    shieldStats: { def: 11, mdef: 4, maxHp: 15 }
  },
  verdant_charm: {
    itemId: 'verdant_charm',
    name: 'Verdant Charm',
    category: 'accessory',
    basePrice: 300,
    buyPrice: 520,
    maxStack: 1,
    description: 'Jimat penempaan kuno. Menambah +25 Max RP dan +5 CRIT.',
    iconCol: 3,
    iconRow: 2,
    accessoryStats: { maxRp: 25, crit: 5, mdef: 4 }
  },

  // === TOOLS (3 Upgrade Tiers per PRD) ===
  cheap_hoe: {
    itemId: 'cheap_hoe',
    name: 'Cheap Hoe',
    category: 'tool',
    basePrice: 40,
    maxStack: 1,
    description: 'Cangkul dasar untuk mengolah 1 tile tanah menjadi Tilled Soil.',
    iconCol: 6,
    iconRow: 0,
    toolTier: { toolType: 'hoe', tier: 1, chargeRadius: 'single', rpCost: 3 }
  },
  sturdy_hoe: {
    itemId: 'sturdy_hoe',
    name: 'Sturdy Hoe',
    category: 'tool',
    basePrice: 160,
    maxStack: 1,
    description: 'Cangkul besi kuat. Tahan tombol aksi (Charge) untuk mencangkul 3 tile berurutan.',
    iconCol: 6,
    iconRow: 5,
    toolTier: { toolType: 'hoe', tier: 2, chargeRadius: 'line3', rpCost: 4 }
  },
  seasoned_hoe: {
    itemId: 'seasoned_hoe',
    name: 'Seasoned Hoe',
    category: 'tool',
    basePrice: 360,
    maxStack: 1,
    description: 'Cangkul master. Charge untuk mencangkul area 3x3 sekaligus.',
    iconCol: 7,
    iconRow: 5,
    toolTier: { toolType: 'hoe', tier: 3, chargeRadius: 'area3x3', rpCost: 6 }
  },
  cheap_watering_can: {
    itemId: 'cheap_watering_can',
    name: 'Cheap Watering Can',
    category: 'tool',
    basePrice: 40,
    maxStack: 1,
    description: 'Penyiram dasar untuk 1 tile tanah.',
    iconCol: 7,
    iconRow: 0,
    toolTier: { toolType: 'watering_can', tier: 1, chargeRadius: 'single', rpCost: 2 }
  },
  sturdy_watering_can: {
    itemId: 'sturdy_watering_can',
    name: 'Sturdy Watering Can',
    category: 'tool',
    basePrice: 160,
    maxStack: 1,
    description: 'Penyiram besi. Charge untuk menyiram 3 tile berurutan.',
    iconCol: 8,
    iconRow: 5,
    toolTier: { toolType: 'watering_can', tier: 2, chargeRadius: 'line3', rpCost: 3 }
  },
  seasoned_watering_can: {
    itemId: 'seasoned_watering_can',
    name: 'Seasoned Watering Can',
    category: 'tool',
    basePrice: 360,
    maxStack: 1,
    description: 'Penyiram master. Charge untuk menyiram area 3x3 sekaligus.',
    iconCol: 9,
    iconRow: 5,
    toolTier: { toolType: 'watering_can', tier: 3, chargeRadius: 'area3x3', rpCost: 5 }
  },
  fertilizer: {
    itemId: 'fertilizer',
    name: 'Rich Fertilizer',
    category: 'tool',
    basePrice: 15,
    buyPrice: 30,
    maxStack: 99,
    description: 'Memulihkan +35 Soil Health dan menaikkan kualitas Crop Level (+1 Lv).',
    iconCol: 8,
    iconRow: 0,
    toolTier: { toolType: 'fertilizer', tier: 1, chargeRadius: 'single', rpCost: 1 }
  },

  // === SEEDS ===
  turnip_seed: {
    itemId: 'turnip_seed',
    name: 'Turnip Seeds',
    category: 'seed',
    basePrice: 10,
    buyPrice: 20,
    maxStack: 99,
    description: 'Benih lobak cepat tumbuh (2 hari). Optimal di musim Semi & Gugur.',
    iconCol: 9,
    iconRow: 0,
    seedCropId: 'turnip'
  },
  strawberry_seed: {
    itemId: 'strawberry_seed',
    name: 'Strawberry Seeds',
    category: 'seed',
    basePrice: 25,
    buyPrice: 55,
    maxStack: 99,
    description: 'Benih stroberi (4 hari, panen berulang tiap 2 hari). Optimal di Semi.',
    iconCol: 10,
    iconRow: 5,
    seedCropId: 'strawberry'
  },
  moonblossom_seed: {
    itemId: 'moonblossom_seed',
    name: 'Moonblossom Seeds',
    category: 'seed',
    basePrice: 35,
    buyPrice: 75,
    maxStack: 99,
    description: 'Bunga rune berkilau pemulih RP (3 hari). Optimal di Semi & Dingin.',
    iconCol: 11,
    iconRow: 5,
    seedCropId: 'moonblossom'
  },
  pumpkin_seed: {
    itemId: 'pumpkin_seed',
    name: 'Pumpkin Seeds',
    category: 'seed',
    basePrice: 40,
    buyPrice: 90,
    maxStack: 99,
    description: 'Labu bernilai jual tinggi (4 hari). Terbuka setelah mengirim 5 Turnip. Optimal di Panas & Gugur.',
    iconCol: 0,
    iconRow: 6,
    seedCropId: 'pumpkin'
  },
  fire_pepper_seed: {
    itemId: 'fire_pepper_seed',
    name: 'Fire Pepper Seeds',
    category: 'seed',
    basePrice: 55,
    buyPrice: 120,
    maxStack: 99,
    description: 'Cabai api peningkat ATK masakan (4 hari, panen ulang). Terbuka setelah mengirim 5 Strawberry.',
    iconCol: 1,
    iconRow: 6,
    seedCropId: 'fire_pepper'
  },

  // === CROPS ===
  turnip: {
    itemId: 'turnip',
    name: 'Turnip',
    category: 'crop',
    basePrice: 45,
    buyPrice: 75,
    maxStack: 99,
    description: 'Lobak segar. Bisa dijual lewat Shipping Bin atau dimasak menjadi sup.',
    iconCol: 10,
    iconRow: 0,
    cropId: 'turnip'
  },
  strawberry: {
    itemId: 'strawberry',
    name: 'Strawberry',
    category: 'crop',
    basePrice: 80,
    buyPrice: 135,
    maxStack: 99,
    description: 'Buah manis kaya energi untuk Cooking atau dikirim ke Shipping Bin.',
    iconCol: 11,
    iconRow: 0,
    cropId: 'strawberry'
  },
  moonblossom: {
    itemId: 'moonblossom',
    name: 'Moonblossom',
    category: 'crop',
    basePrice: 110,
    maxStack: 99,
    description: 'Kelopak bunga magis untuk ramuan pemulih RP dan buff sihir.',
    iconCol: 0,
    iconRow: 1,
    cropId: 'moonblossom'
  },
  pumpkin: {
    itemId: 'pumpkin',
    name: 'Pumpkin',
    category: 'crop',
    basePrice: 155,
    maxStack: 99,
    description: 'Labu padat bernutrisi tinggi untuk sup pelindung (DEF buff).',
    iconCol: 1,
    iconRow: 1,
    cropId: 'pumpkin'
  },
  fire_pepper: {
    itemId: 'fire_pepper',
    name: 'Fire Pepper',
    category: 'crop',
    basePrice: 165,
    maxStack: 99,
    description: 'Cabai pedas berenergi api. Memberi buff ATK kuat saat dimasak.',
    iconCol: 2,
    iconRow: 1,
    cropId: 'fire_pepper'
  },

  // === MATERIALS (Upgrade + Crafting) ===
  iron_ore: {
    itemId: 'iron_ore',
    name: 'Iron Ore',
    category: 'material',
    basePrice: 28,
    buyPrice: 55,
    maxStack: 99,
    description: 'Bijih besi dari batu tambang. Upgrade senjata: +5 ATK.',
    iconCol: 3,
    iconRow: 1,
    upgradeBonuses: { stats: { atk: 5 } }
  },
  fire_crystal: {
    itemId: 'fire_crystal',
    name: 'Fire Crystal',
    category: 'material',
    basePrice: 65,
    maxStack: 99,
    description: 'Kristal panas langka. Upgrade senjata: ubah elemen ke Api +3 MATK, +3 ATK.',
    iconCol: 4,
    iconRow: 1,
    upgradeBonuses: { stats: { atk: 3, matk: 3 }, elementOverride: 'fire', statusEffect: 'burn', statusChance: 20 }
  },
  poison_powder: {
    itemId: 'poison_powder',
    name: 'Poison Powder',
    category: 'material',
    basePrice: 40,
    buyPrice: 75,
    maxStack: 99,
    description: 'Serbuk spora beracun. Upgrade senjata: +2 ATK dan peluang efek Poison (25%).',
    iconCol: 5,
    iconRow: 1,
    upgradeBonuses: { stats: { atk: 2 }, statusEffect: 'poison', statusChance: 25 }
  },
  wind_feather: {
    itemId: 'wind_feather',
    name: 'Wind Feather',
    category: 'material',
    basePrice: 52,
    buyPrice: 95,
    maxStack: 99,
    description: 'Bulu ringan bertuah angin. Upgrade senjata: elemen Angin +5 CRIT.',
    iconCol: 6,
    iconRow: 1,
    upgradeBonuses: { stats: { crit: 5, atk: 2 }, elementOverride: 'wind' }
  },
  water_dew: {
    itemId: 'water_dew',
    name: 'Slime Dew',
    category: 'material',
    basePrice: 22,
    buyPrice: 45,
    maxStack: 99,
    description: 'Sari lendir biru. Upgrade senjata: elemen Air +4 DEF, +3 MATK.',
    iconCol: 7,
    iconRow: 1,
    upgradeBonuses: { stats: { def: 4, matk: 3 }, elementOverride: 'water' }
  },
  monster_fang: {
    itemId: 'monster_fang',
    name: 'Monster Fang',
    category: 'material',
    basePrice: 36,
    maxStack: 99,
    description: 'Taring tajam goblin. Upgrade senjata: +4 ATK, +3 CRIT.',
    iconCol: 8,
    iconRow: 1,
    upgradeBonuses: { stats: { atk: 4, crit: 3 } }
  },
  wood: {
    itemId: 'wood',
    name: 'Hardwood',
    category: 'material',
    basePrice: 12,
    buyPrice: 24,
    maxStack: 99,
    description: 'Kayu keras hasil menebang pohon. Upgrade senjata: +3 DEF.',
    iconCol: 9,
    iconRow: 1,
    upgradeBonuses: { stats: { def: 3, maxHp: 5 } }
  },
  stone: {
    itemId: 'stone',
    name: 'Rune Stone',
    category: 'material',
    basePrice: 14,
    buyPrice: 28,
    maxStack: 99,
    description: 'Batu padat dari kebun dan gua. Upgrade senjata: elemen Tanah +4 ATK.',
    iconCol: 2,
    iconRow: 6,
    upgradeBonuses: { stats: { atk: 4, def: 2 }, elementOverride: 'earth' }
  },
  bramble_core: {
    itemId: 'bramble_core',
    name: 'Bramble Core',
    category: 'material',
    basePrice: 280,
    maxStack: 99,
    description: 'Inti rune dari Elder Bramble Warden. Upgrade senjata: +10 ATK, +10 MATK, +5 CRIT.',
    iconCol: 10,
    iconRow: 1,
    upgradeBonuses: { stats: { atk: 10, matk: 10, crit: 5 } }
  },
  scrap_metal: {
    itemId: 'scrap_metal',
    name: 'Scrap Metal',
    category: 'material',
    basePrice: 5,
    maxStack: 99,
    description: 'Sisa tempaan gagal. Tetap dapat dipakai upgrade kecil (+1 ATK).',
    iconCol: 11,
    iconRow: 1,
    upgradeBonuses: { stats: { atk: 1 } }
  },

  // === CONSUMABLES & INN / RANCH GOODS ===
  herb_potion: {
    itemId: 'herb_potion',
    name: 'Herb Potion',
    category: 'consumable',
    basePrice: 25,
    buyPrice: 60,
    maxStack: 99,
    description: 'Memulihkan 50 HP dan 20 RP seketika.',
    iconCol: 2,
    iconRow: 2,
    consumableEffect: { hpRestore: 50, rpRestore: 20 }
  },
  turnip_soup: {
    itemId: 'turnip_soup',
    name: 'Turnip Soup',
    category: 'consumable',
    basePrice: 60,
    buyPrice: 115,
    maxStack: 99,
    description: 'Sup hangat: memulihkan 45 HP & 45 RP, plus buff +4 DEF selama 90 dtk.',
    iconCol: 0,
    iconRow: 2,
    consumableEffect: {
      hpRestore: 45,
      rpRestore: 45,
      buff: { id: 'buff_def', label: 'Warm Soup (+DEF)', durationSec: 90, stats: { def: 4, maxHp: 15 } }
    }
  },
  berry_tart: {
    itemId: 'berry_tart',
    name: 'Berry Tart',
    category: 'consumable',
    basePrice: 110,
    buyPrice: 195,
    maxStack: 99,
    description: 'Kue stroberi: memulihkan 70 HP & 65 RP, plus buff +8 CRIT selama 120 dtk.',
    iconCol: 1,
    iconRow: 2,
    consumableEffect: {
      hpRestore: 70,
      rpRestore: 65,
      buff: { id: 'buff_crit', label: 'Berry Focus (+CRIT)', durationSec: 120, stats: { crit: 8 } }
    }
  },
  moon_elixir: {
    itemId: 'moon_elixir',
    name: 'Moon Elixir',
    category: 'consumable',
    basePrice: 150,
    buyPrice: 260,
    maxStack: 99,
    description: 'Ramuan bulan: memulihkan 60 HP & 110 RP, plus buff +10 MATK selama 120 dtk.',
    iconCol: 7,
    iconRow: 6,
    consumableEffect: {
      hpRestore: 60,
      rpRestore: 110,
      buff: { id: 'buff_matk', label: 'Moon Glow (+MATK)', durationSec: 120, stats: { matk: 10 } }
    }
  },
  pumpkin_stew: {
    itemId: 'pumpkin_stew',
    name: 'Pumpkin Stew',
    category: 'consumable',
    basePrice: 195,
    buyPrice: 340,
    maxStack: 99,
    description: 'Rebusan labu: memulihkan 130 HP & 60 RP, plus buff +10 DEF selama 150 dtk.',
    iconCol: 4,
    iconRow: 6,
    consumableEffect: {
      hpRestore: 130,
      rpRestore: 60,
      buff: { id: 'buff_iron', label: 'Stout Stew (+DEF)', durationSec: 150, stats: { def: 10, maxHp: 30 } }
    }
  },
  pepper_roast: {
    itemId: 'pepper_roast',
    name: 'Fire Pepper Roast',
    category: 'consumable',
    basePrice: 210,
    buyPrice: 360,
    maxStack: 99,
    description: 'Hidangan pedas: memulihkan 95 HP & 75 RP, plus buff +12 ATK selama 150 dtk.',
    iconCol: 5,
    iconRow: 6,
    consumableEffect: {
      hpRestore: 95,
      rpRestore: 75,
      buff: { id: 'buff_atk', label: 'Blaze Spice (+ATK)', durationSec: 150, stats: { atk: 12 } }
    }
  },
  fresh_milk: {
    itemId: 'fresh_milk',
    name: 'Fresh Ranch Milk',
    category: 'consumable',
    basePrice: 48,
    buyPrice: 75,
    maxStack: 99,
    description: 'Susu sapi segar dari Verdant Ranch. Memulihkan 40 HP dan 55 RP.',
    iconCol: 8,
    iconRow: 2,
    consumableEffect: { hpRestore: 40, rpRestore: 55 }
  },
  farm_egg: {
    itemId: 'farm_egg',
    name: 'Farm Egg',
    category: 'consumable',
    basePrice: 38,
    buyPrice: 60,
    maxStack: 99,
    description: 'Telur segar peternakan. Memulihkan 30 HP & 35 RP, atau dimasak jadi Fondue.',
    iconCol: 9,
    iconRow: 2,
    consumableEffect: { hpRestore: 30, rpRestore: 35 }
  },
  soft_wool: {
    itemId: 'soft_wool',
    name: 'Soft Sheep Wool',
    category: 'material',
    basePrice: 65,
    buyPrice: 115,
    maxStack: 99,
    description: 'Wol domba lembut dari peternakan. Upgrade senjata/pelindung: +4 DEF, +4 MDEF.',
    iconCol: 10,
    iconRow: 2,
    upgradeBonuses: { stats: { def: 4, mdef: 4 } }
  },
  animal_feed: {
    itemId: 'animal_feed',
    name: 'Golden Ranch Feed',
    category: 'material',
    basePrice: 12,
    buyPrice: 25,
    maxStack: 99,
    description: 'Pakan jerami manis untuk ternak Verdant Ranch. Upgrade ringan: +4 Max HP, +1 VIT.',
    iconCol: 11,
    iconRow: 2,
    upgradeBonuses: { stats: { maxHp: 4, vit: 1 } }
  },
  cheese_fondue: {
    itemId: 'cheese_fondue',
    name: 'Ranch Cheese Fondue',
    category: 'consumable',
    basePrice: 145,
    buyPrice: 225,
    maxStack: 99,
    description: 'Fondue susu & telur khas peternakan: pulih 90 HP & 85 RP plus +6 ATK/DEF.',
    iconCol: 6,
    iconRow: 6,
    consumableEffect: {
      hpRestore: 90,
      rpRestore: 85,
      buff: { id: 'buff_ranch', label: 'Warm Fondue (+ATK/+DEF)', durationSec: 130, stats: { atk: 6, def: 6 } }
    }
  },
  failed_dish: {
    itemId: 'failed_dish',
    name: 'Failed Dish',
    category: 'consumable',
    basePrice: 1,
    maxStack: 99,
    description: 'Masakan gosong akibat gagal memasak. Hanya memulihkan 5 HP.',
    iconCol: 3,
    iconRow: 6,
    consumableEffect: { hpRestore: 5, rpRestore: 0 }
  },

  // === ACTIVE SKILL SCROLLS ===
  scroll_dash_slash: {
    itemId: 'scroll_dash_slash',
    name: 'Scroll: Dash Slash',
    category: 'skill_scroll',
    basePrice: 180,
    buyPrice: 350,
    maxStack: 1,
    description: 'Membuka Active Skill Dash Slash: menerjang dan menebas cepat ke depan.',
    iconCol: 4,
    iconRow: 2,
    activeSkillUnlock: 'dash_slash'
  },
  scroll_whirlwind: {
    itemId: 'scroll_whirlwind',
    name: 'Scroll: Whirlwind',
    category: 'skill_scroll',
    basePrice: 250,
    buyPrice: 480,
    maxStack: 1,
    description: 'Membuka Active Skill Whirlwind: tebasan berputar 360 derajat mengenai semua musuh.',
    iconCol: 5,
    iconRow: 2,
    activeSkillUnlock: 'whirlwind'
  },
  scroll_fireball: {
    itemId: 'scroll_fireball',
    name: 'Scroll: Fireball',
    category: 'skill_scroll',
    basePrice: 220,
    buyPrice: 420,
    maxStack: 1,
    description: 'Membuka Active Skill Fireball: melontarkan bola api elemen Api berdamage area.',
    iconCol: 6,
    iconRow: 2,
    activeSkillUnlock: 'fireball'
  },
  scroll_heal: {
    itemId: 'scroll_heal',
    name: 'Scroll: Rune Heal',
    category: 'skill_scroll',
    basePrice: 240,
    buyPrice: 450,
    maxStack: 1,
    description: 'Membuka Active Skill Heal: memulihkan HP menggunakan Rune Points.',
    iconCol: 7,
    iconRow: 2,
    activeSkillUnlock: 'heal'
  },
  scroll_earth_spike: {
    itemId: 'scroll_earth_spike',
    name: 'Scroll: Earth Spike',
    category: 'skill_scroll',
    basePrice: 320,
    maxStack: 1,
    description: 'Membuka Active Skill Earth Spike: memanggil pilar tanah penghancur musuh.',
    iconCol: 8,
    iconRow: 6,
    activeSkillUnlock: 'earth_spike'
  },

  // === FOREST & MOUNTAIN EXPANSION ITEMS ===
  cobalt_ore: {
    itemId: 'cobalt_ore',
    name: 'Cobalt Ore',
    category: 'material',
    basePrice: 85,
    buyPrice: 145,
    maxStack: 99,
    description: 'Bijih biru pegunungan tinggi yang padat. Upgrade senjata: +7 ATK, +4 DEF.',
    iconCol: 0,
    iconRow: 3,
    upgradeBonuses: { stats: { atk: 7, def: 4 } }
  },
  ancient_amber: {
    itemId: 'ancient_amber',
    name: 'Ancient Amber',
    category: 'material',
    basePrice: 110,
    buyPrice: 190,
    maxStack: 99,
    description: 'Getah purba membatu dari Hutan Rimba. Upgrade senjata: elemen Tanah +4 ATK, +6 MATK.',
    iconCol: 1,
    iconRow: 3,
    upgradeBonuses: { stats: { atk: 4, matk: 6 }, elementOverride: 'earth' }
  },
  wolf_pelt: {
    itemId: 'wolf_pelt',
    name: 'Thorn Wolf Pelt',
    category: 'material',
    basePrice: 70,
    maxStack: 99,
    description: 'Bulu tebal Serigala Duri Rimba. Upgrade senjata: +3 ATK, +5 CRIT.',
    iconCol: 2,
    iconRow: 3,
    upgradeBonuses: { stats: { atk: 3, crit: 5 } }
  },
  spore_cap: {
    itemId: 'spore_cap',
    name: 'Toxic Sporecap',
    category: 'material',
    basePrice: 60,
    maxStack: 99,
    description: 'Topi jamur berduri beracun. Upgrade senjata: +4 ATK & efek Poison (35%).',
    iconCol: 3,
    iconRow: 3,
    upgradeBonuses: { stats: { atk: 4 }, statusEffect: 'poison', statusChance: 35 }
  },
  alpha_fang_relic: {
    itemId: 'alpha_fang_relic',
    name: 'Alpha Wolf Fang',
    category: 'material',
    basePrice: 360,
    maxStack: 99,
    description: 'Taring pusaka Raja Serigala Rimba. Upgrade senjata: elemen Angin +12 ATK, +8 CRIT.',
    iconCol: 4,
    iconRow: 3,
    upgradeBonuses: { stats: { atk: 12, crit: 8 }, elementOverride: 'wind' }
  },
  pine_resin: {
    itemId: 'pine_resin',
    name: 'Pine Resin',
    category: 'material',
    basePrice: 34,
    buyPrice: 65,
    maxStack: 99,
    description: 'Getah pinus harum dari hutan & pegunungan. Upgrade senjata: +3 ATK, +3 DEF.',
    iconCol: 5,
    iconRow: 3,
    upgradeBonuses: { stats: { atk: 3, def: 3 } }
  },
  cobalt_blade: {
    itemId: 'cobalt_blade',
    name: 'Highland Cobalt Claymore',
    category: 'weapon',
    basePrice: 440,
    buyPrice: 760,
    maxStack: 1,
    description: 'Pedang baja biru tempaan pegunungan dengan jangkauan luas dan daya tebas tinggi.',
    iconCol: 6,
    iconRow: 3,
    weaponProfile: {
      weaponClass: 'long_sword',
      canUseShield: false,
      comboHits: 3,
      attackCooldownMs: 470,
      rangePx: 48,
      arcDegrees: 160,
      baseAtk: 34,
      baseMatk: 8,
      baseCrit: 16
    }
  },
  wolf_fang_charm: {
    itemId: 'wolf_fang_charm',
    name: 'Forest Fang Talisman',
    category: 'accessory',
    basePrice: 420,
    maxStack: 1,
    description: 'Amulet bertuah penjaga hutan. Menambah +8 ATK, +8 CRIT, dan +20 Max HP.',
    iconCol: 7,
    iconRow: 3,
    accessoryStats: { atk: 8, crit: 8, maxHp: 20 }
  },
  mountain_stew: {
    itemId: 'mountain_stew',
    name: 'Highland Mountain Stew',
    category: 'consumable',
    basePrice: 185,
    buyPrice: 295,
    maxStack: 99,
    description: 'Sup hangat pendaki gunung: memulihkan 110 HP & 90 RP plus +8 ATK & +8 DEF.',
    iconCol: 8,
    iconRow: 3,
    consumableEffect: {
      hpRestore: 110,
      rpRestore: 90,
      buff: { id: 'buff_mountain', label: 'Alpine Warmth (+ATK/DEF)', durationSec: 150, stats: { atk: 8, def: 8 } }
    }
  },
  forest_tonic: {
    itemId: 'forest_tonic',
    name: 'Ranger Forest Tonic',
    category: 'consumable',
    basePrice: 140,
    buyPrice: 230,
    maxStack: 99,
    description: 'Racikan rimba Kael: memulihkan 75 HP & 70 RP serta menambah +10 CRIT selama 120 dtk.',
    iconCol: 9,
    iconRow: 3,
    consumableEffect: {
      hpRestore: 75,
      rpRestore: 70,
      buff: { id: 'buff_ranger', label: 'Ranger Focus (+CRIT)', durationSec: 120, stats: { crit: 10 } }
    }
  },
  // === FISHING & HUNTING PACKAGE ===
  fishing_rod: {
    itemId: 'fishing_rod',
    name: 'Joran Bambu Verdant',
    category: 'tool',
    basePrice: 120,
    maxStack: 1,
    description: 'Alat pancing gratis dari Finn di Dermaga Selatan. Tekan [J]/[Klik] atau [F] di tepi sungai & danau mana saja—tanpa perlu umpan!',
    iconCol: 10,
    iconRow: 3,
    toolTier: { toolType: 'fishing_rod', tier: 1, chargeRadius: 'single', rpCost: 2 }
  },
  hunter_bow: {
    itemId: 'hunter_bow',
    name: "Hunter's Bow",
    category: 'weapon',
    basePrice: 230,
    buyPrice: 360,
    maxStack: 1,
    description: 'Busur pemburu cepat yang menembakkan anak panah fisik jarak jauh—ideal untuk berburu satwa liar maupun bertarung.',
    iconCol: 11,
    iconRow: 3,
    weaponProfile: {
      weaponClass: 'bow',
      canUseShield: false,
      comboHits: 3,
      attackCooldownMs: 260,
      rangePx: 175,
      arcDegrees: 24,
      isRanged: true,
      baseAtk: 17,
      baseMatk: 3,
      baseCrit: 12
    }
  },
  river_carp: {
    itemId: 'river_carp',
    name: 'River Carp',
    category: 'fish',
    basePrice: 34,
    maxStack: 99,
    description: 'Ikan karper air tawar segar dari Sungai Selatan & Danau Lembah Verdant.',
    iconCol: 0,
    iconRow: 4
  },
  silver_minnow: {
    itemId: 'silver_minnow',
    name: 'Silver Minnow',
    category: 'fish',
    basePrice: 24,
    maxStack: 99,
    description: 'Ikan kecil bersisik perak mengilap yang lincah di semua sungai jernih.',
    iconCol: 1,
    iconRow: 4
  },
  emerald_perch: {
    itemId: 'emerald_perch',
    name: 'Emerald Perch',
    category: 'fish',
    basePrice: 54,
    maxStack: 99,
    description: 'Ikan air dingin bermotif hijau zamrud dari danau dan aliran sungai hutan.',
    iconCol: 2,
    iconRow: 4
  },
  golden_koi: {
    itemId: 'golden_koi',
    name: 'Golden Koi',
    category: 'fish',
    basePrice: 175,
    maxStack: 99,
    description: 'Koi keemasan langka kebanggaan Danau Selatan—sangat digemari Finn & berharga tinggi!',
    iconCol: 3,
    iconRow: 4
  },
  moss_catfish: {
    itemId: 'moss_catfish',
    name: 'Moss Catfish',
    category: 'fish',
    basePrice: 72,
    maxStack: 99,
    description: 'Lele hutan berkumis panjang yang bersembunyi di sungai berlumut Hutan Rimba.',
    iconCol: 4,
    iconRow: 4
  },
  shadow_eel: {
    itemId: 'shadow_eel',
    name: 'Shadow Eel',
    category: 'fish',
    basePrice: 150,
    maxStack: 99,
    description: 'Belut malam misterius dari sungai rimba saat senja, malam, atau hujan turun.',
    iconCol: 5,
    iconRow: 4
  },
  alpine_trout: {
    itemId: 'alpine_trout',
    name: 'Alpine Trout',
    category: 'fish',
    basePrice: 92,
    maxStack: 99,
    description: 'Ikan trout pegunungan yang hidup di sungai es jernih Puncak Kristal.',
    iconCol: 6,
    iconRow: 4
  },
  glacier_salmon: {
    itemId: 'glacier_salmon',
    name: 'Glacier Salmon',
    category: 'fish',
    basePrice: 195,
    maxStack: 99,
    description: 'Salmon raksasa aliran gletser pegunungan yang tangguh dan sangat lezat.',
    iconCol: 7,
    iconRow: 4
  },
  wild_meat: {
    itemId: 'wild_meat',
    name: 'Wild Meat',
    category: 'material',
    basePrice: 46,
    buyPrice: 85,
    maxStack: 99,
    description: 'Daging buruan segar hasil perburuan kelinci dan rusa hutan.',
    iconCol: 8,
    iconRow: 4
  },
  boar_cut: {
    itemId: 'boar_cut',
    name: 'Prime Boar Cut',
    category: 'material',
    basePrice: 82,
    maxStack: 99,
    description: 'Potongan daging tebal babi hutan & ibex pegunungan, cocok untuk hidangan puncak.',
    iconCol: 9,
    iconRow: 4
  },
  stag_antler: {
    itemId: 'stag_antler',
    name: 'Stag Antler',
    category: 'material',
    basePrice: 118,
    maxStack: 99,
    description: 'Tanduk rusa rimba bermutu tinggi. Upgrade senjata: +6 ATK, +4 CRIT.',
    iconCol: 10,
    iconRow: 4,
    upgradeBonuses: { stats: { atk: 6, crit: 4 } }
  },
  alpine_horn: {
    itemId: 'alpine_horn',
    name: 'Alpine Ice Horn',
    category: 'material',
    basePrice: 158,
    maxStack: 99,
    description: 'Tanduk melengkung kambing gunung es. Upgrade senjata: elemen Air +8 ATK, +4 DEF.',
    iconCol: 11,
    iconRow: 4,
    upgradeBonuses: { stats: { atk: 8, def: 4 }, elementOverride: 'water' }
  },
  boar_tusk: {
    itemId: 'boar_tusk',
    name: 'Razor Boar Tusk',
    category: 'material',
    basePrice: 96,
    maxStack: 99,
    description: 'Gading tajam babi hutan liar. Upgrade senjata: +7 ATK, +5 CRIT.',
    iconCol: 0,
    iconRow: 5,
    upgradeBonuses: { stats: { atk: 7, crit: 5 } }
  },
  grilled_fish: {
    itemId: 'grilled_fish',
    name: 'Grilled River Fish',
    category: 'consumable',
    basePrice: 80,
    buyPrice: 140,
    maxStack: 99,
    description: 'Ikan bakar harum ala Dermaga Finn: memulihkan 65 HP & 50 RP serta +5 ATK selama 90 dtk.',
    iconCol: 1,
    iconRow: 5,
    consumableEffect: {
      hpRestore: 65,
      rpRestore: 50,
      buff: { id: 'buff_fisher', label: "Angler's Vigor (+5 ATK)", durationSec: 90, stats: { atk: 5 } }
    }
  },
  koi_sashimi: {
    itemId: 'koi_sashimi',
    name: 'Golden Koi Sashimi',
    category: 'consumable',
    basePrice: 245,
    buyPrice: 380,
    maxStack: 99,
    description: 'Hidangan sashimi istimewa: memulihkan 130 HP & 110 RP serta +12 CRIT & +6 MATK selama 150 dtk.',
    iconCol: 2,
    iconRow: 5,
    consumableEffect: {
      hpRestore: 130,
      rpRestore: 110,
      buff: { id: 'buff_koi', label: 'Golden Focus (+CRIT/MATK)', durationSec: 150, stats: { crit: 12, matk: 6 } }
    }
  },
  venison_skewer: {
    itemId: 'venison_skewer',
    name: 'Forest Venison Skewer',
    category: 'consumable',
    basePrice: 145,
    buyPrice: 235,
    maxStack: 99,
    description: 'Sate daging buruan panggang pinus: memulihkan 95 HP & 75 RP serta +8 ATK & +6 CRIT selama 120 dtk.',
    iconCol: 3,
    iconRow: 5,
    consumableEffect: {
      hpRestore: 95,
      rpRestore: 75,
      buff: { id: 'buff_venison', label: 'Hunter Stamina (+ATK/CRIT)', durationSec: 120, stats: { atk: 8, crit: 6 } }
    }
  },
  glacier_steak: {
    itemId: 'glacier_steak',
    name: 'Glacier Herb Steak',
    category: 'consumable',
    basePrice: 265,
    buyPrice: 410,
    maxStack: 99,
    description: 'Steik daging buruan tebal bumbu pegunungan: memulihkan 150 HP & 100 RP serta +12 ATK & +8 DEF.',
    iconCol: 4,
    iconRow: 5,
    consumableEffect: {
      hpRestore: 150,
      rpRestore: 100,
      buff: { id: 'buff_glacier', label: 'Apex Feast (+ATK/DEF)', durationSec: 180, stats: { atk: 12, def: 8 } }
    }
  }
};

export const ACTIVE_SKILLS: Record<string, ActiveSkillDef> = {
  dash_slash: {
    id: 'dash_slash',
    name: 'Dash Slash',
    description: 'Menerjang maju sambil menebas semua musuh di jalur (1.6x ATK).',
    rpCost: 14,
    cooldownSec: 4,
    element: 'wind',
    powerMultiplier: 1.6,
    iconCol: 4,
    iconRow: 2
  },
  whirlwind: {
    id: 'whirlwind',
    name: 'Whirlwind',
    description: 'Putaran senjata 360° menyerang musuh di sekeliling (1.9x ATK).',
    rpCost: 20,
    cooldownSec: 6,
    element: 'neutral',
    powerMultiplier: 1.9,
    iconCol: 5,
    iconRow: 2
  },
  fireball: {
    id: 'fireball',
    name: 'Fireball',
    description: 'Menembakkan bola api eksplosif berelemen Api (2.1x MATK).',
    rpCost: 18,
    cooldownSec: 5,
    element: 'fire',
    powerMultiplier: 2.1,
    iconCol: 6,
    iconRow: 2
  },
  heal: {
    id: 'heal',
    name: 'Rune Heal',
    description: 'Memulihkan HP sebesar 40 + 1.4x MATK.',
    rpCost: 22,
    cooldownSec: 8,
    element: 'water',
    powerMultiplier: 1.4,
    iconCol: 7,
    iconRow: 2
  },
  earth_spike: {
    id: 'earth_spike',
    name: 'Earth Spike',
    description: 'Hantaman akar & batu area berelemen Tanah (2.4x ATK/MATK).',
    rpCost: 26,
    cooldownSec: 8,
    element: 'earth',
    powerMultiplier: 2.4,
    iconCol: 8,
    iconRow: 6
  }
};
