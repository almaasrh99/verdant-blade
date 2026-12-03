import { ITEMS } from '../data/items';
import {
  ActiveSkillId,
  InventorySlot,
  SaveState,
  WeaponInstance,
  ZoneId
} from '../types/game';
import { createInitialFarmTiles } from './FarmingSystem';
import { createInitialSkills, getDerivedStats } from './SkillSystem';

const SAVE_STORAGE_KEY = 'verdant_blade_save_v1';
export const MAX_INVENTORY_SLOTS = 24;
export const QUICKBAR_SIZE = 9;

let uidCounter = 1;
export function nextUid(prefix: string): string {
  uidCounter += 1;
  return `${prefix}_${Date.now().toString(36)}_${uidCounter}`;
}

export function createNewGameState(): SaveState {
  const starterSwordInst: WeaponInstance = {
    instanceId: 'wpn_starter_sword',
    baseItemId: 'broad_short_sword',
    upgradeLevel: 1,
    bonusStats: {},
    elementType: 'neutral',
    statusEffects: [],
    usedMaterials: []
  };

  const slots: InventorySlot[] = [
    { slotId: 'slot_1', itemId: 'broad_short_sword', quantity: 1, level: 1, weaponInstanceId: starterSwordInst.instanceId },
    { slotId: 'slot_2', itemId: 'cheap_hoe', quantity: 1, level: 1 },
    { slotId: 'slot_3', itemId: 'cheap_watering_can', quantity: 1, level: 1 },
    { slotId: 'slot_4', itemId: 'turnip_seed', quantity: 6, level: 1 },
    { slotId: 'slot_5', itemId: 'strawberry_seed', quantity: 2, level: 1 },
    { slotId: 'slot_6', itemId: 'fertilizer', quantity: 3, level: 1 },
    { slotId: 'slot_7', itemId: 'herb_potion', quantity: 2, level: 1 },
    { slotId: 'slot_8', itemId: 'iron_ore', quantity: 2, level: 1 },
    { slotId: 'slot_9', itemId: 'wood', quantity: 2, level: 1 }
  ];

  const state: SaveState = {
    version: 1,
    savedAt: new Date().toISOString(),
    zone: 'farm',
    playerPos: { x: 136, y: 152 },
    player: {
      heroName: 'Arel',
      level: 1,
      exp: 0,
      nextExp: 50,
      hp: 100,
      maxHp: 100,
      rp: 100,
      maxRp: 100,
      gold: 250,
      baseStats: { str: 6, vit: 6, int: 5 },
      equippedGear: {
        weaponSlotId: 'slot_1',
        shieldItemId: null,
        accessoryItemId: null
      },
      skillLevels: createInitialSkills(),
      unlockedActiveSkills: ['dash_slash'],
      equippedActiveSkills: ['dash_slash', null, null, null],
      activeBuffs: []
    },
    time: {
      day: 1,
      season: 'spring',
      weather: 'sunny',
      minutesOfDay: 6 * 60
    },
    inventory: slots,
    quickbarSlotIds: [
      'slot_1',
      'slot_2',
      'slot_3',
      'slot_4',
      'slot_5',
      'slot_6',
      'slot_7',
      null,
      null
    ],
    selectedQuickbarIndex: 0,
    weaponInstances: {
      [starterSwordInst.instanceId]: starterSwordInst
    },
    farmTiles: createInitialFarmTiles(),
    pendingShipping: [],
    worldDrops: [],
    bestiary: {},
    openedChests: [],
    clearedRooms: [],
    quests: {
      turnipsShipped: 0,
      strawberriesShipped: 0,
      pumpkinsShipped: 0,
      unlockedSummerSeeds: false,
      unlockedAutumnSeeds: false,
      bossDefeatedCount: 0
    },
    story: {
      chapter: 1,
      introShown: false,
      dungeonEntered: false,
      bossIntroShown: false,
      forestDungeonEntered: false,
      wolfBossIntroShown: false,
      talkedToNpc: false,
      upgradedOrForged: false,
      clearedMonsterGate: false,
      garrickGiftGiven: false,
      finnRodGiven: false
    },
    npcRelations: {
      mira: { points: 20, talkedToday: false, giftedToday: false, specialUsedToday: false },
      bram: { points: 15, talkedToday: false, giftedToday: false, specialUsedToday: false },
      garrick: { points: 15, talkedToday: false, giftedToday: false, specialUsedToday: false },
      sera: { points: 20, talkedToday: false, giftedToday: false, specialUsedToday: false },
      hana: { points: 20, talkedToday: false, giftedToday: false, specialUsedToday: false },
      elara: { points: 15, talkedToday: false, giftedToday: false, specialUsedToday: false },
      pip: { points: 25, talkedToday: false, giftedToday: false, specialUsedToday: false },
      rowan: { points: 15, talkedToday: false, giftedToday: false, specialUsedToday: false },
      kael: { points: 15, talkedToday: false, giftedToday: false, specialUsedToday: false },
      torin: { points: 15, talkedToday: false, giftedToday: false, specialUsedToday: false },
      finn: { points: 25, talkedToday: false, giftedToday: false, specialUsedToday: false }
    },
    ranchClaimedDay: {},
    fishingCaught: {},
    huntingCaught: {}
  };

  return state;
}

export class GameStore {
  public state: SaveState;
  private listeners: Set<() => void> = new Set();

  constructor(initialState?: SaveState) {
    this.state = initialState ?? createNewGameState();
  }

  public subscribe(fn: () => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  public notify(): void {
    for (const fn of this.listeners) fn();
  }

  public hasSave(): boolean {
    try {
      return Boolean(localStorage.getItem(SAVE_STORAGE_KEY));
    } catch {
      return false;
    }
  }

  public saveGame(): boolean {
    try {
      this.state.savedAt = new Date().toISOString();
      localStorage.setItem(SAVE_STORAGE_KEY, JSON.stringify(this.state));
      return true;
    } catch {
      return false;
    }
  }

  public loadGame(): boolean {
    try {
      const raw = localStorage.getItem(SAVE_STORAGE_KEY);
      if (!raw) return false;
      const parsed = JSON.parse(raw) as SaveState;
      if (!parsed || parsed.version !== 1) return false;
      const defaultSkills = createInitialSkills();
      parsed.player.skillLevels = { ...defaultSkills, ...(parsed.player.skillLevels ?? {}) };
      if (parsed.story) {
        parsed.story.finnRodGiven ??= false;
      }
      parsed.fishingCaught ??= {};
      parsed.huntingCaught ??= {};
      this.state = parsed;
      this.notify();
      return true;
    } catch {
      return false;
    }
  }

  public resetNewGame(): void {
    this.state = createNewGameState();
    this.notify();
  }

  public addItem(itemId: string, qty: number = 1, level: number = 1, weaponInstId?: string): boolean {
    const item = ITEMS[itemId];
    if (!item || qty <= 0) return false;

    if (item.category === 'skill_scroll' && item.activeSkillUnlock) {
      this.unlockActiveSkill(item.activeSkillUnlock);
      this.notify();
      return true;
    }

    if (item.maxStack > 1) {
      let remaining = qty;
      for (const slot of this.state.inventory) {
        if (slot.itemId === itemId && slot.level === level && slot.quantity < item.maxStack) {
          const add = Math.min(remaining, item.maxStack - slot.quantity);
          slot.quantity += add;
          remaining -= add;
          if (remaining === 0) {
            this.notify();
            return true;
          }
        }
      }
      while (remaining > 0) {
        if (this.state.inventory.length >= MAX_INVENTORY_SLOTS) {
          this.notify();
          return false;
        }
        const add = Math.min(remaining, item.maxStack);
        const newSlot: InventorySlot = {
          slotId: nextUid('slot'),
          itemId,
          quantity: add,
          level
        };
        this.state.inventory.push(newSlot);
        this.assignFirstEmptyQuickbar(newSlot.slotId);
        remaining -= add;
      }
      this.notify();
      return true;
    }

    // Non-stackable (weapons, tools, shields, accessories)
    for (let i = 0; i < qty; i++) {
      if (this.state.inventory.length >= MAX_INVENTORY_SLOTS) {
        this.notify();
        return false;
      }
      let wpnId = weaponInstId;
      if (item.category === 'weapon' && !wpnId) {
        wpnId = nextUid('wpn');
        this.state.weaponInstances[wpnId] = {
          instanceId: wpnId,
          baseItemId: itemId,
          upgradeLevel: 1,
          bonusStats: {},
          elementType: 'neutral',
          statusEffects: [],
          usedMaterials: []
        };
      }
      const newSlot: InventorySlot = {
        slotId: nextUid('slot'),
        itemId,
        quantity: 1,
        level,
        weaponInstanceId: wpnId
      };
      this.state.inventory.push(newSlot);
      this.assignFirstEmptyQuickbar(newSlot.slotId);
    }
    this.notify();
    return true;
  }

  public addOrDropItem(
    zone: ZoneId,
    x: number,
    y: number,
    itemId: string,
    qty: number = 1,
    level: number = 1
  ): { added: boolean; dropped: boolean } {
    const added = this.addItem(itemId, qty, level);
    if (added) return { added: true, dropped: false };
    this.state.worldDrops.push({
      id: nextUid('drop'),
      zone,
      x,
      y,
      itemId,
      quantity: qty,
      level
    });
    this.notify();
    return { added: false, dropped: true };
  }

  public consumeOneFromSlot(slotId: string): void {
    const idx = this.state.inventory.findIndex((s) => s.slotId === slotId);
    if (idx === -1) return;
    const slot = this.state.inventory[idx];
    slot.quantity -= 1;
    if (slot.quantity <= 0) {
      this.state.quickbarSlotIds = this.state.quickbarSlotIds.map((id) =>
        id === slot.slotId ? null : id
      );
      this.state.inventory.splice(idx, 1);
    }
    this.notify();
  }

  public equipSlot(slotId: string): string {
    const slot = this.state.inventory.find((s) => s.slotId === slotId);
    if (!slot) return 'Slot tidak ditemukan.';
    const item = ITEMS[slot.itemId];
    if (!item) return 'Item tidak valid.';

    if (item.category === 'weapon') {
      this.state.player.equippedGear.weaponSlotId = slot.slotId;
      if (item.weaponProfile && !item.weaponProfile.canUseShield && this.state.player.equippedGear.shieldItemId) {
        this.state.player.equippedGear.shieldItemId = null;
      }
      this.assignToSelectedOrEmptyQuickbar(slot.slotId);
      this.notify();
      return `Memakai senjata: ${item.name}`;
    }
    if (item.category === 'shield') {
      const derived = getDerivedStats(this.state);
      if (!derived.canUseShield) {
        return 'Senjata yang sedang dipakai tidak kompatibel dengan Shield!';
      }
      this.state.player.equippedGear.shieldItemId = item.itemId;
      this.notify();
      return `Memakai perisai: ${item.name}`;
    }
    if (item.category === 'accessory') {
      this.state.player.equippedGear.accessoryItemId = item.itemId;
      this.notify();
      return `Memakai aksesori: ${item.name}`;
    }
    this.assignToSelectedOrEmptyQuickbar(slot.slotId);
    this.notify();
    return `${item.name} dipasang ke Quickbar.`;
  }

  public consumeSlot(slotId: string): { ok: boolean; message: string } {
    const slot = this.state.inventory.find((s) => s.slotId === slotId);
    if (!slot) return { ok: false, message: 'Item tidak ada.' };
    const item = ITEMS[slot.itemId];
    if (!item?.consumableEffect) return { ok: false, message: 'Item tidak bisa dikonsumsi.' };

    const eff = item.consumableEffect;
    const scale = 1 + Math.max(0, slot.level - 1) * 0.15;
    const derived = getDerivedStats(this.state);

    const hpGain = Math.round(eff.hpRestore * scale);
    const rpGain = Math.round(eff.rpRestore * scale);
    this.state.player.hp = Math.min(derived.maxHp, this.state.player.hp + hpGain);
    this.state.player.rp = Math.min(derived.maxRp, this.state.player.rp + rpGain);

    if (eff.buff) {
      const idx = this.state.player.activeBuffs.findIndex((b) => b.id === eff.buff!.id);
      const scaledStats = { ...eff.buff.stats };
      const buffEntry = {
        id: eff.buff.id,
        label: eff.buff.label,
        remainingSec: Math.round(eff.buff.durationSec * scale),
        stats: scaledStats
      };
      if (idx >= 0) this.state.player.activeBuffs[idx] = buffEntry;
      else this.state.player.activeBuffs.push(buffEntry);
    }

    this.consumeOneFromSlot(slotId);
    return { ok: true, message: `${item.name}: +${hpGain} HP, +${rpGain} RP` };
  }

  public unlockActiveSkill(skillId: ActiveSkillId): void {
    if (!this.state.player.unlockedActiveSkills.includes(skillId)) {
      this.state.player.unlockedActiveSkills.push(skillId);
      const emptyIdx = this.state.player.equippedActiveSkills.findIndex((s) => s === null);
      if (emptyIdx >= 0) {
        this.state.player.equippedActiveSkills[emptyIdx] = skillId;
      }
    }
  }

  public getSelectedQuickbarSlot(): InventorySlot | undefined {
    const slotId = this.state.quickbarSlotIds[this.state.selectedQuickbarIndex];
    if (!slotId) return undefined;
    return this.state.inventory.find((s) => s.slotId === slotId);
  }

  private assignFirstEmptyQuickbar(slotId: string): void {
    if (this.state.quickbarSlotIds.includes(slotId)) return;
    const idx = this.state.quickbarSlotIds.findIndex((id) => id === null);
    if (idx >= 0) this.state.quickbarSlotIds[idx] = slotId;
  }

  private assignToSelectedOrEmptyQuickbar(slotId: string): void {
    if (this.state.quickbarSlotIds.includes(slotId)) {
      this.state.selectedQuickbarIndex = this.state.quickbarSlotIds.indexOf(slotId);
      return;
    }
    const emptyIdx = this.state.quickbarSlotIds.findIndex((id) => id === null);
    const targetIdx = emptyIdx >= 0 ? emptyIdx : this.state.selectedQuickbarIndex;
    this.state.quickbarSlotIds[targetIdx] = slotId;
    this.state.selectedQuickbarIndex = targetIdx;
  }
}

export const gameStore = new GameStore();
