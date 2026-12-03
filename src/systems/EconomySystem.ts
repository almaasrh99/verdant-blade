import { ITEMS } from '../data/items';
import { SaveState, ShopId } from '../types/game';

export const SHIPPING_PAYOUT_MINUTE = 8 * 60; // 08:00 AM
export const INN_REST_FEE_GOLD = 40;

export interface ShopMeta {
  shopId: ShopId;
  title: string;
  npcName: string;
  avatarPath: string;
  bannerPath: string;
  greeting: string;
  accent: string;
}

export const SHOP_META: Record<ShopId, ShopMeta> = {
  seed_shop: {
    shopId: 'seed_shop',
    title: 'Toko Benih & Pupuk Mira',
    npcName: 'Mira',
    avatarPath: 'assets/art/avatar_mira.jpg',
    bannerPath: 'assets/art/bg_market.jpg',
    greeting: '"Benih segar pilihan! Kirim hasil panen lewat Shipping Bin untuk membuka stok benih musiman baru."',
    accent: '#fbb6ce'
  },
  material_shop: {
    shopId: 'material_shop',
    title: 'Gudang Bahan & Pangan Bram',
    npcName: 'Bram',
    avatarPath: 'assets/art/avatar_bram.jpg',
    bannerPath: 'assets/art/bg_market.jpg',
    greeting: '"Butuh kayu, bijih besi, atau bahan dapur mendadak? Semua stok mentah Lembah Verdant tersedia di sini!"',
    accent: '#8ae0a8'
  },
  gear_shop: {
    shopId: 'gear_shop',
    title: 'Verdant Armory — Peralatan Garrick',
    npcName: 'Garrick',
    avatarPath: 'assets/art/avatar_garrick.jpg',
    bannerPath: 'assets/art/bg_workshop.jpg',
    greeting: '"Senjata seimbang, perisai kokoh, dan gulungan jurus! Jangan masuk Reruntuhan dengan tangan kosong!"',
    accent: '#fbd38d'
  },
  inn_shop: {
    shopId: 'inn_shop',
    title: 'Verdant Inn & Kedai Hangat Sera',
    npcName: 'Sera',
    avatarPath: 'assets/art/avatar_sera.jpg',
    bannerPath: 'assets/art/bg_workshop.jpg',
    greeting: '"Selamat datang di Penginapan Verdant! Silakan nikmati masakan hangat atau pesan kamar untuk memulihkan tenaga."',
    accent: '#feb2b2'
  },
  ranch_shop: {
    shopId: 'ranch_shop',
    title: 'Peternakan Verdant Ranch — Hana',
    npcName: 'Hana',
    avatarPath: 'assets/art/avatar_hana.jpg',
    bannerPath: 'assets/art/bg_market.jpg',
    greeting: '"Sapi, domba, dan ayam kami dirawat penuh kasih! Susu segar, telur, dan wol siap pakai menantimu."',
    accent: '#90cdf4'
  },
  forest_shop: {
    shopId: 'forest_shop',
    title: 'Kemah Penjelajah Hutan — Kael',
    npcName: 'Kael',
    avatarPath: 'assets/art/avatar_kael.jpg',
    bannerPath: 'assets/art/bg_forest.jpg',
    greeting: '"Hutan Rimba penuh berkah sekaligus bahaya! Siapkan Tonik Rimba dan amati kelemahan monster sebelum masuk sarang serigala!"',
    accent: '#68d391'
  },
  mountain_shop: {
    shopId: 'mountain_shop',
    title: 'Pos Tambang Pegunungan — Torin',
    npcName: 'Torin',
    avatarPath: 'assets/art/avatar_torin.jpg',
    bannerPath: 'assets/art/bg_mountain.jpg',
    greeting: '"Ha ha! Udara puncak memang dingin, tapi bijih Cobalt dan sup panas dari tungkuku bakal menghangatkan perjalananmu!"',
    accent: '#63b3ed'
  },
  dock_shop: {
    shopId: 'dock_shop',
    title: 'Dermaga Nelayan & Pemburu — Finn',
    npcName: 'Finn',
    avatarPath: 'assets/art/avatar_finn.jpg',
    bannerPath: 'assets/art/bg_market.jpg',
    greeting: '"Angin danau lagi tenang nih! Pancing gratis dari saya siap dipakai di setiap sungai tanpa umpan—kalau mau berburu di hutan, coba Hunter\'s Bow ini!"',
    accent: '#38b2ac'
  }
};

export function calculateSellPrice(itemId: string, level: number = 1): number {
  const item = ITEMS[itemId];
  if (!item) return 1;
  const lvScale = 1 + Math.max(0, level - 1) * 0.2;
  return Math.max(1, Math.round(item.basePrice * lvScale));
}

export function depositToShippingBin(
  state: SaveState,
  slotId: string,
  qty: number = 1
): { ok: boolean; value: number; message: string; unlockedQuest?: string } {
  const idx = state.inventory.findIndex((s) => s.slotId === slotId);
  if (idx === -1) return { ok: false, value: 0, message: 'Item tidak ditemukan.' };
  const slot = state.inventory[idx];
  const item = ITEMS[slot.itemId];
  if (!item) return { ok: false, value: 0, message: 'Item tidak valid.' };

  if (slot.weaponInstanceId && state.player.equippedGear.weaponSlotId === slot.slotId) {
    return { ok: false, value: 0, message: 'Lepas senjata yang sedang dipakai terlebih dahulu.' };
  }

  const shipQty = Math.min(qty, slot.quantity);
  const unitPrice = calculateSellPrice(slot.itemId, slot.level);
  const totalValue = unitPrice * shipQty;

  slot.quantity -= shipQty;
  if (slot.quantity <= 0) {
    state.quickbarSlotIds = state.quickbarSlotIds.map((id) => (id === slot.slotId ? null : id));
    state.inventory.splice(idx, 1);
  }

  const existing = state.pendingShipping.find(
    (e) => e.itemId === slot.itemId && e.level === slot.level
  );
  if (existing) {
    existing.quantity += shipQty;
    existing.totalValue += totalValue;
  } else {
    state.pendingShipping.push({
      itemId: slot.itemId,
      quantity: shipQty,
      level: slot.level,
      totalValue
    });
  }

  let unlockedQuest: string | undefined;
  if (slot.itemId === 'turnip') {
    state.quests.turnipsShipped += shipQty;
    if (!state.quests.unlockedSummerSeeds && state.quests.turnipsShipped >= 5) {
      state.quests.unlockedSummerSeeds = true;
      unlockedQuest = 'Toko Mira membuka stok Pumpkin Seeds!';
    }
  } else if (slot.itemId === 'strawberry') {
    state.quests.strawberriesShipped += shipQty;
    if (!state.quests.unlockedAutumnSeeds && state.quests.strawberriesShipped >= 5) {
      state.quests.unlockedAutumnSeeds = true;
      unlockedQuest = 'Toko Mira membuka stok Fire Pepper Seeds!';
    }
  } else if (slot.itemId === 'pumpkin') {
    state.quests.pumpkinsShipped += shipQty;
  }

  return {
    ok: true,
    value: totalValue,
    unlockedQuest,
    message: `Dimasukkan ke Shipping Bin: ${item.name} x${shipQty} (+${totalValue}G besok 08:00).`
  };
}

export function processMorningShipping(state: SaveState): number {
  if (state.pendingShipping.length === 0) return 0;
  const total = state.pendingShipping.reduce((acc, e) => acc + e.totalValue, 0);
  state.player.gold += total;
  state.pendingShipping = [];
  return total;
}

export interface ShopCatalogItem {
  itemId: string;
  price: number;
  lockedReason?: string;
}

export function getShopCatalogFor(shopId: ShopId, state: SaveState): ShopCatalogItem[] {
  const maxWeaponLv = Math.max(
    state.player.skillLevels.short_sword.level,
    state.player.skillLevels.long_sword.level,
    state.player.skillLevels.spear.level,
    state.player.skillLevels.dual_blades.level,
    state.player.skillLevels.magic.level
  );

  if (shopId === 'seed_shop') {
    return [
      { itemId: 'turnip_seed', price: ITEMS.turnip_seed.buyPrice! },
      { itemId: 'strawberry_seed', price: ITEMS.strawberry_seed.buyPrice! },
      { itemId: 'moonblossom_seed', price: ITEMS.moonblossom_seed.buyPrice! },
      {
        itemId: 'pumpkin_seed',
        price: ITEMS.pumpkin_seed.buyPrice!,
        lockedReason: state.quests.unlockedSummerSeeds ? undefined : 'Kirim 5 Turnip'
      },
      {
        itemId: 'fire_pepper_seed',
        price: ITEMS.fire_pepper_seed.buyPrice!,
        lockedReason: state.quests.unlockedAutumnSeeds ? undefined : 'Kirim 5 Strawberry'
      },
      { itemId: 'fertilizer', price: ITEMS.fertilizer.buyPrice! }
    ];
  }

  if (shopId === 'material_shop') {
    return [
      { itemId: 'wood', price: ITEMS.wood.buyPrice! },
      { itemId: 'stone', price: ITEMS.stone.buyPrice! },
      { itemId: 'iron_ore', price: ITEMS.iron_ore.buyPrice! },
      { itemId: 'water_dew', price: ITEMS.water_dew.buyPrice! },
      { itemId: 'poison_powder', price: ITEMS.poison_powder.buyPrice! },
      { itemId: 'wind_feather', price: ITEMS.wind_feather.buyPrice! },
      { itemId: 'turnip', price: ITEMS.turnip.buyPrice! },
      { itemId: 'strawberry', price: ITEMS.strawberry.buyPrice! }
    ];
  }

  if (shopId === 'gear_shop') {
    const gearList: ShopCatalogItem[] = [
      { itemId: 'broad_short_sword', price: ITEMS.broad_short_sword.buyPrice! },
      { itemId: 'iron_spear', price: ITEMS.iron_spear.buyPrice! },
      { itemId: 'claymore_long_sword', price: ITEMS.claymore_long_sword.buyPrice! },
      { itemId: 'twin_fangs_dual', price: ITEMS.twin_fangs_dual.buyPrice! },
      { itemId: 'rune_staff', price: ITEMS.rune_staff.buyPrice! },
      { itemId: 'wooden_shield', price: ITEMS.wooden_shield.buyPrice! },
      { itemId: 'iron_shield', price: ITEMS.iron_shield.buyPrice! },
      { itemId: 'verdant_charm', price: ITEMS.verdant_charm.buyPrice! }
    ];
    if (!state.player.unlockedActiveSkills.includes('dash_slash')) {
      gearList.push({ itemId: 'scroll_dash_slash', price: ITEMS.scroll_dash_slash.buyPrice! });
    }
    if (!state.player.unlockedActiveSkills.includes('whirlwind')) {
      gearList.push({
        itemId: 'scroll_whirlwind',
        price: ITEMS.scroll_whirlwind.buyPrice!,
        lockedReason: maxWeaponLv >= 2 ? undefined : 'Weapon Skill Lv.2'
      });
    }
    if (!state.player.unlockedActiveSkills.includes('heal')) {
      gearList.push({
        itemId: 'scroll_heal',
        price: ITEMS.scroll_heal.buyPrice!,
        lockedReason:
          state.player.skillLevels.magic.level >= 2 || maxWeaponLv >= 3
            ? undefined
            : 'Skill Senjata/Magic Lv.2'
      });
    }
    return gearList;
  }

  if (shopId === 'inn_shop') {
    return [
      { itemId: 'herb_potion', price: ITEMS.herb_potion.buyPrice! },
      { itemId: 'turnip_soup', price: ITEMS.turnip_soup.buyPrice! },
      { itemId: 'berry_tart', price: ITEMS.berry_tart.buyPrice! },
      { itemId: 'moon_elixir', price: ITEMS.moon_elixir.buyPrice! },
      { itemId: 'pumpkin_stew', price: ITEMS.pumpkin_stew.buyPrice! },
      { itemId: 'pepper_roast', price: ITEMS.pepper_roast.buyPrice! },
      { itemId: 'cheese_fondue', price: ITEMS.cheese_fondue.buyPrice! }
    ];
  }

  if (shopId === 'ranch_shop') {
    return [
      { itemId: 'animal_feed', price: ITEMS.animal_feed.buyPrice! },
      { itemId: 'fresh_milk', price: ITEMS.fresh_milk.buyPrice! },
      { itemId: 'farm_egg', price: ITEMS.farm_egg.buyPrice! },
      { itemId: 'soft_wool', price: ITEMS.soft_wool.buyPrice! },
      { itemId: 'cheese_fondue', price: ITEMS.cheese_fondue.buyPrice! }
    ];
  }

  if (shopId === 'forest_shop') {
    return [
      { itemId: 'forest_tonic', price: ITEMS.forest_tonic.buyPrice! },
      { itemId: 'herb_potion', price: ITEMS.herb_potion.buyPrice! },
      { itemId: 'pine_resin', price: ITEMS.pine_resin.buyPrice! },
      { itemId: 'ancient_amber', price: ITEMS.ancient_amber.buyPrice! },
      { itemId: 'moonblossom_seed', price: ITEMS.moonblossom_seed.buyPrice! },
      { itemId: 'fertilizer', price: ITEMS.fertilizer.buyPrice! },
      { itemId: 'twin_fangs_dual', price: ITEMS.twin_fangs_dual.buyPrice! }
    ];
  }

  if (shopId === 'dock_shop') {
    return [
      { itemId: 'hunter_bow', price: ITEMS.hunter_bow.buyPrice! },
      { itemId: 'grilled_fish', price: ITEMS.grilled_fish.buyPrice! },
      { itemId: 'venison_skewer', price: ITEMS.venison_skewer.buyPrice! },
      { itemId: 'koi_sashimi', price: ITEMS.koi_sashimi.buyPrice! },
      { itemId: 'glacier_steak', price: ITEMS.glacier_steak.buyPrice! },
      { itemId: 'wild_meat', price: ITEMS.wild_meat.buyPrice! },
      { itemId: 'herb_potion', price: ITEMS.herb_potion.buyPrice! }
    ];
  }

  return [
    { itemId: 'cobalt_ore', price: ITEMS.cobalt_ore.buyPrice! },
    { itemId: 'mountain_stew', price: ITEMS.mountain_stew.buyPrice! },
    { itemId: 'cobalt_blade', price: ITEMS.cobalt_blade.buyPrice! },
    { itemId: 'iron_ore', price: ITEMS.iron_ore.buyPrice! },
    { itemId: 'stone', price: ITEMS.stone.buyPrice! },
    { itemId: 'wood', price: ITEMS.wood.buyPrice! }
  ];
}

export function getShopCatalog(state: SaveState, shopId?: ShopId): ShopCatalogItem[] {
  if (shopId) return getShopCatalogFor(shopId, state);
  // Legacy aggregated view preserving backward compatibility across all shops
  const seen = new Set<string>();
  const merged: ShopCatalogItem[] = [];
  const order: ShopId[] = [
    'seed_shop',
    'inn_shop',
    'gear_shop',
    'material_shop',
    'ranch_shop',
    'dock_shop',
    'forest_shop',
    'mountain_shop'
  ];
  for (const id of order) {
    for (const entry of getShopCatalogFor(id, state)) {
      if (!seen.has(entry.itemId)) {
        seen.add(entry.itemId);
        merged.push(entry);
      }
    }
  }
  return merged;
}

export function buyShopItem(
  state: SaveState,
  itemId: string,
  qty: number,
  addItemFn: (itemId: string, qty: number, level?: number) => boolean,
  shopId?: ShopId
): { ok: boolean; message: string } {
  const catalog = getShopCatalog(state, shopId).find((c) => c.itemId === itemId);
  const item = ITEMS[itemId];
  if (!catalog || !item) return { ok: false, message: 'Barang tidak tersedia.' };
  if (catalog.lockedReason) {
    return { ok: false, message: `Terkunci: ${catalog.lockedReason}` };
  }
  const totalCost = catalog.price * qty;
  if (state.player.gold < totalCost) {
    return { ok: false, message: `Gold tidak cukup (butuh ${totalCost}G).` };
  }
  const added = addItemFn(itemId, qty, 1);
  if (!added) {
    return { ok: false, message: 'Tas Penuh! Kosongkan slot terlebih dahulu.' };
  }
  state.player.gold -= totalCost;
  return { ok: true, message: `Membeli ${item.name} x${qty} (-${totalCost}G).` };
}

export function restAtInn(
  state: SaveState,
  maxHp: number,
  maxRp: number
): { ok: boolean; message: string } {
  if (state.player.gold < INN_REST_FEE_GOLD) {
    return { ok: false, message: `Gold tidak cukup untuk beristirahat di Inn (butuh ${INN_REST_FEE_GOLD}G).` };
  }
  state.player.gold -= INN_REST_FEE_GOLD;
  state.player.hp = maxHp;
  state.player.rp = maxRp;
  state.time.minutesOfDay = Math.min(23 * 60 + 30, state.time.minutesOfDay + 60);
  return {
    ok: true,
    message: `Beristirahat nyaman di Verdant Inn (-${INN_REST_FEE_GOLD}G): HP & RP pulih penuh!`
  };
}

export function applyFaintPenalty(state: SaveState): number {
  const fee = Math.min(state.player.gold, Math.max(25, Math.round(state.player.gold * 0.15)));
  state.player.gold = Math.max(0, state.player.gold - fee);
  return fee;
}
