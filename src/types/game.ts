export type ElementType = 'neutral' | 'fire' | 'water' | 'earth' | 'wind';

export type Season = 'spring' | 'summer' | 'autumn' | 'winter';

export type Weather = 'sunny' | 'rainy' | 'windy';

export type WeaponClass = 'short_sword' | 'long_sword' | 'spear' | 'dual_blades' | 'staff' | 'bow';

export type ToolType = 'hoe' | 'watering_can' | 'fertilizer' | 'fishing_rod';

export type ItemCategory =
  | 'weapon'
  | 'tool'
  | 'shield'
  | 'accessory'
  | 'seed'
  | 'crop'
  | 'fish'
  | 'material'
  | 'consumable'
  | 'skill_scroll';

export type SkillCategory = 'farming' | 'weapon' | 'crafting' | 'survival';

export type SkillId =
  | 'farming'
  | 'logging'
  | 'mining'
  | 'fishing'
  | 'hunting'
  | 'short_sword'
  | 'long_sword'
  | 'spear'
  | 'dual_blades'
  | 'magic'
  | 'forging'
  | 'cooking'
  | 'walking'
  | 'sleeping'
  | 'resistance';

export type ActiveSkillId = 'dash_slash' | 'whirlwind' | 'fireball' | 'heal' | 'earth_spike';

export type StatusEffect = 'poison' | 'burn';

export type ZoneId =
  | 'farm'
  | 'house'
  | 'inn'
  | 'wild_forest'
  | 'highland_peaks'
  | 'dungeon_1'
  | 'dungeon_2'
  | 'dungeon_3'
  | 'dungeon_boss'
  | 'forest_dungeon_1'
  | 'forest_dungeon_2'
  | 'forest_dungeon_boss';

export type NpcId =
  | 'mira'
  | 'bram'
  | 'garrick'
  | 'sera'
  | 'hana'
  | 'elara'
  | 'pip'
  | 'rowan'
  | 'kael'
  | 'torin'
  | 'finn';

export type ShopId =
  | 'seed_shop'
  | 'material_shop'
  | 'gear_shop'
  | 'inn_shop'
  | 'ranch_shop'
  | 'forest_shop'
  | 'mountain_shop'
  | 'dock_shop';

export interface NpcRelationship {
  points: number;
  talkedToday: boolean;
  giftedToday: boolean;
  specialUsedToday: boolean;
}

export interface StoryState {
  chapter: 1 | 2 | 3 | 4 | 5;
  introShown: boolean;
  dungeonEntered?: boolean;
  bossIntroShown?: boolean;
  forestDungeonEntered?: boolean;
  wolfBossIntroShown?: boolean;
  talkedToNpc: boolean;
  upgradedOrForged: boolean;
  clearedMonsterGate: boolean;
  garrickGiftGiven: boolean;
  finnRodGiven?: boolean;
  finnBowGiven?: boolean;
}

export interface StatBonuses {
  atk?: number;
  def?: number;
  matk?: number;
  mdef?: number;
  crit?: number;
  str?: number;
  vit?: number;
  int?: number;
  maxHp?: number;
  maxRp?: number;
}

export interface UpgradeMaterialBonus {
  stats: StatBonuses;
  elementOverride?: ElementType;
  statusEffect?: StatusEffect;
  statusChance?: number;
}

export interface WeaponProfile {
  weaponClass: WeaponClass;
  canUseShield: boolean;
  comboHits: number;
  attackCooldownMs: number;
  rangePx: number;
  arcDegrees: number;
  isRanged?: boolean;
  baseAtk: number;
  baseMatk: number;
  baseCrit: number;
}

export interface ConsumableEffect {
  hpRestore: number;
  rpRestore: number;
  buff?: {
    id: string;
    label: string;
    durationSec: number;
    stats: StatBonuses;
  };
}

export interface ItemData {
  itemId: string;
  name: string;
  category: ItemCategory;
  basePrice: number;
  buyPrice?: number;
  maxStack: number;
  description: string;
  iconCol: number;
  iconRow: number;
  weaponProfile?: WeaponProfile;
  toolTier?: {
    toolType: ToolType;
    tier: 1 | 2 | 3;
    chargeRadius: 'single' | 'line3' | 'area3x3';
    rpCost: number;
  };
  shieldStats?: StatBonuses;
  accessoryStats?: StatBonuses;
  seedCropId?: string;
  cropId?: string;
  upgradeBonuses?: UpgradeMaterialBonus;
  consumableEffect?: ConsumableEffect;
  activeSkillUnlock?: ActiveSkillId;
}

export interface WeaponInstance {
  instanceId: string;
  baseItemId: string;
  upgradeLevel: number; // 1..10
  bonusStats: StatBonuses;
  elementType: ElementType;
  statusEffects: { effect: StatusEffect; chance: number }[];
  usedMaterials: string[];
}

export interface InventorySlot {
  slotId: string;
  itemId: string;
  quantity: number;
  level: number; // Crop/Food level 1..10 or 1
  weaponInstanceId?: string;
}

export interface CropData {
  cropId: string;
  name: string;
  seedItemId: string;
  harvestItemId: string;
  growthDays: number;
  regrowDays: number; // 0 if single-harvest
  preferredSeasons: Season[];
  soilDrain: number;
  spriteRow: number;
}

export interface FarmTileState {
  x: number;
  y: number;
  tilled: boolean;
  watered: boolean;
  soilHealth: number; // 0..100
  fertilized: boolean;
  cropId: string | null;
  cropDaysGrown: number;
  cropLevel: number;
  readyToHarvest: boolean;
}

export interface LootEntry {
  itemId: string;
  dropRate: number; // 0..1
  minQty?: number;
  maxQty?: number;
}

export interface MonsterData {
  monsterId: string;
  name: string;
  maxHp: number;
  atk: number;
  def: number;
  speed: number;
  element: ElementType;
  weakness: ElementType;
  expReward: number;
  spriteRow: number;
  isBoss?: boolean;
  attackRange: number;
  attackCooldownMs: number;
  telegraphMs: number;
  lootTable: LootEntry[];
}

export interface SkillProgress {
  level: number;
  exp: number;
  nextExp: number;
}

export interface ActiveSkillDef {
  id: ActiveSkillId;
  name: string;
  description: string;
  rpCost: number;
  cooldownSec: number;
  element: ElementType;
  powerMultiplier: number;
  iconCol: number;
  iconRow: number;
  unlockRequirement?: string;
  shopPrice?: number;
  requiredWeaponSkillLevel?: number;
}

export interface RecipeDef {
  recipeId: string;
  station: 'forge' | 'cooking';
  resultItemId: string;
  resultQty: number;
  recipeLevel: number;
  rpCost: number;
  ingredients: { itemId: string; qty: number }[];
  consumesWeaponBaseId?: string;
}

export interface ActiveBuffState {
  id: string;
  label: string;
  remainingSec: number;
  stats: StatBonuses;
}

export interface ShippingEntry {
  itemId: string;
  quantity: number;
  level: number;
  totalValue: number;
}

export interface WorldDropItem {
  id: string;
  zone: ZoneId;
  x: number;
  y: number;
  itemId: string;
  quantity: number;
  level: number;
  weaponInstanceId?: string;
}

export interface BestiaryEntry {
  monsterId: string;
  defeatedCount: number;
  discoveredDrops: string[];
}

export interface QuestProgress {
  turnipsShipped: number;
  strawberriesShipped: number;
  pumpkinsShipped: number;
  unlockedSummerSeeds: boolean;
  unlockedAutumnSeeds: boolean;
  bossDefeatedCount: number;
}

export interface DailyQuestEntry {
  questId: string;
  npcId: NpcId;
  title: string;
  description: string;
  targetItemId: string;
  requiredQty: number;
  rewardGold: number;
  rewardFriendship: number;
  completed: boolean;
}

export interface DailyQuestBoardState {
  generatedDay: number;
  season: Season;
  quests: DailyQuestEntry[];
}

export interface PlayerData {
  heroName?: string;
  level: number;
  exp: number;
  nextExp: number;
  hp: number;
  maxHp: number;
  rp: number;
  maxRp: number;
  gold: number;
  baseStats: {
    str: number;
    vit: number;
    int: number;
  };
  equippedGear: {
    weaponSlotId: string | null;
    shieldItemId: string | null;
    accessoryItemId: string | null;
  };
  skillLevels: Record<SkillId, SkillProgress>;
  unlockedActiveSkills: ActiveSkillId[];
  equippedActiveSkills: (ActiveSkillId | null)[];
  activeBuffs: ActiveBuffState[];
}

export interface TimeState {
  day: number;
  season: Season;
  weather: Weather;
  minutesOfDay: number; // 360 = 06:00, 1440 = 24:00, 1560 = 02:00 next morning
}

export interface SaveState {
  version: number;
  savedAt: string;
  zone: ZoneId;
  playerPos: { x: number; y: number };
  player: PlayerData;
  time: TimeState;
  inventory: InventorySlot[];
  quickbarSlotIds: (string | null)[];
  selectedQuickbarIndex: number;
  weaponInstances: Record<string, WeaponInstance>;
  farmTiles: FarmTileState[];
  pendingShipping: ShippingEntry[];
  worldDrops: WorldDropItem[];
  bestiary: Record<string, BestiaryEntry>;
  openedChests: string[];
  clearedRooms: string[];
  quests: QuestProgress;
  dailyQuests?: DailyQuestBoardState;
  story?: StoryState;
  npcRelations?: Record<NpcId, NpcRelationship>;
  ranchClaimedDay?: Record<string, number>;
  fishingCaught?: Record<string, number>;
  huntingCaught?: Record<string, number>;
}
