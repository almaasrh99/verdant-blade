import { ITEMS } from '../data/items';
import { DailyQuestBoardState, DailyQuestEntry, NpcId, SaveState } from '../types/game';
import { ensureStoryAndRelations, NPC_PROFILES } from './StorySystem';

interface QuestTemplate {
  npcId: NpcId;
  title: string;
  description: string;
  targetItemId: string;
  requiredQty: number;
  rewardGold: number;
  rewardFriendship: number;
  minDay?: number;
}

const DAILY_QUEST_POOL: QuestTemplate[] = [
  {
    npcId: 'mira',
    title: 'Stok Lobak Segar Kios',
    description: 'Mira butuh lobak segar untuk pelanggan pagi di Alun-Alun.',
    targetItemId: 'turnip',
    requiredQty: 2,
    rewardGold: 95,
    rewardFriendship: 15
  },
  {
    npcId: 'bram',
    title: 'Kayu Keras Bengkel Kota',
    description: 'Bram meminta pasokan kayu tebangan untuk peti dagangan.',
    targetItemId: 'wood',
    requiredQty: 3,
    rewardGold: 90,
    rewardFriendship: 15
  },
  {
    npcId: 'garrick',
    title: 'Bijih Besi Tempaan',
    description: 'Garrick memerlukan bijih besi untuk menempa perisai pesanan.',
    targetItemId: 'iron_ore',
    requiredQty: 2,
    rewardGold: 145,
    rewardFriendship: 20
  },
  {
    npcId: 'sera',
    title: 'Pesanan Sup Hangat Inn',
    description: 'Sera mencari semangkuk Turnip Soup tambahan untuk meja kedai.',
    targetItemId: 'turnip_soup',
    requiredQty: 1,
    rewardGold: 130,
    rewardFriendship: 18
  },
  {
    npcId: 'hana',
    title: 'Pasokan Batu Kandang Ranch',
    description: 'Hana memperbaiki tepi pagar batu kandang domba hari ini.',
    targetItemId: 'stone',
    requiredQty: 3,
    rewardGold: 95,
    rewardFriendship: 15
  },
  {
    npcId: 'elara',
    title: 'Embun Ramuan Herbal',
    description: 'Elara meneliti Water Dew dari Slime untuk ramuan penyembuh.',
    targetItemId: 'water_dew',
    requiredQty: 2,
    rewardGold: 125,
    rewardFriendship: 18,
    minDay: 2
  },
  {
    npcId: 'mira',
    title: 'Stroberi Manis Alun-Alun',
    description: 'Mira ingin memajang keranjang stroberi segar di kios benihnya.',
    targetItemId: 'strawberry',
    requiredQty: 2,
    rewardGold: 145,
    rewardFriendship: 18,
    minDay: 3
  },
  {
    npcId: 'pip',
    title: 'Koleksi Bulu Angin Pip',
    description: 'Pip mengumpulkan Wind Feather sebagai jimat penjelajah cilik!',
    targetItemId: 'wind_feather',
    requiredQty: 1,
    rewardGold: 120,
    rewardFriendship: 22,
    minDay: 2
  },
  {
    npcId: 'sera',
    title: 'Susu Sapi untuk Fondue',
    description: 'Dapur Verdant Inn kehabisan susu segar untuk Cheese Fondue malam ini.',
    targetItemId: 'fresh_milk',
    requiredQty: 1,
    rewardGold: 115,
    rewardFriendship: 18
  },
  {
    npcId: 'garrick',
    title: 'Taring Goblin Penguji Baja',
    description: 'Garrick menguji ketajaman pedang baru dengan taring monster.',
    targetItemId: 'monster_fang',
    requiredQty: 2,
    rewardGold: 165,
    rewardFriendship: 20,
    minDay: 2
  },
  {
    npcId: 'rowan',
    title: 'Teh & Kue Sore Tetua',
    description: 'Kakek Rowan mengidamkan Berry Tart buatan rumah sembari bersantai.',
    targetItemId: 'berry_tart',
    requiredQty: 1,
    rewardGold: 140,
    rewardFriendship: 20,
    minDay: 2
  },
  {
    npcId: 'elara',
    title: 'Kelopak Bunga Moonblossom',
    description: 'Elara meracik ekstrak Moonblossom untuk menenangkan distorsi Rune.',
    targetItemId: 'moonblossom',
    requiredQty: 1,
    rewardGold: 150,
    rewardFriendship: 22,
    minDay: 2
  },
  {
    npcId: 'kael',
    title: 'Getah Pinus Perkemahan Hutan',
    description: 'Kael mengumpulkan Pine Resin di Hutan Rimba untuk obor penjaga malam.',
    targetItemId: 'pine_resin',
    requiredQty: 2,
    rewardGold: 155,
    rewardFriendship: 20,
    minDay: 2
  },
  {
    npcId: 'torin',
    title: 'Bijih Kobalt Puncak Kristal',
    description: 'Torin membutuhkan Cobalt Ore tambahan untuk menguji tempaan baja gunung.',
    targetItemId: 'cobalt_ore',
    requiredQty: 1,
    rewardGold: 195,
    rewardFriendship: 22,
    minDay: 3
  },
  {
    npcId: 'finn',
    title: 'Tangkapan Ikan Dermaga',
    description: 'Finn sedang mengolah ikan bakar di dermaga—antar 2 River Carp dari sungai atau danau!',
    targetItemId: 'river_carp',
    requiredQty: 2,
    rewardGold: 115,
    rewardFriendship: 20
  },
  {
    npcId: 'finn',
    title: 'Lele Lumut Rimba',
    description: 'Finn penasaran dengan cita rasa Moss Catfish dari aliran sungai di Hutan Rimba!',
    targetItemId: 'moss_catfish',
    requiredQty: 1,
    rewardGold: 155,
    rewardFriendship: 22,
    minDay: 2
  },
  {
    npcId: 'kael',
    title: 'Bekal Daging Perkemahan',
    description: 'Kael meminta 2 potong Wild Meat hasil berburu kelinci atau rusa hutan untuk pos jaga.',
    targetItemId: 'wild_meat',
    requiredQty: 2,
    rewardGold: 145,
    rewardFriendship: 20,
    minDay: 2
  }
];

const SEASON_SEED_OFFSET: Record<SaveState['time']['season'], number> = {
  spring: 0,
  summer: 31,
  autumn: 67,
  winter: 97
};

export function ensureDailyQuestsForToday(state: SaveState): DailyQuestBoardState {
  const existing = state.dailyQuests;
  if (
    existing &&
    existing.generatedDay === state.time.day &&
    existing.season === state.time.season &&
    existing.quests.length > 0
  ) {
    return existing;
  }

  const eligible = DAILY_QUEST_POOL.filter((q) => (q.minDay ?? 1) <= state.time.day);
  const seed = state.time.day * 13 + SEASON_SEED_OFFSET[state.time.season];
  const chosen: DailyQuestEntry[] = [];
  const usedNpcs = new Set<NpcId>();

  for (let offset = 0; offset < eligible.length * 2 && chosen.length < 3; offset++) {
    const idx = (seed + offset * 5) % eligible.length;
    const tpl = eligible[idx];
    if (usedNpcs.has(tpl.npcId)) continue;
    usedNpcs.add(tpl.npcId);
    chosen.push({
      questId: `dq_${state.time.season}_${state.time.day}_${tpl.npcId}`,
      npcId: tpl.npcId,
      title: tpl.title,
      description: tpl.description,
      targetItemId: tpl.targetItemId,
      requiredQty: tpl.requiredQty,
      rewardGold: tpl.rewardGold,
      rewardFriendship: tpl.rewardFriendship,
      completed: false
    });
  }

  state.dailyQuests = {
    generatedDay: state.time.day,
    season: state.time.season,
    quests: chosen
  };
  return state.dailyQuests;
}

export function countAvailableQuestItem(state: SaveState, itemId: string): number {
  return state.inventory
    .filter((s) => s.itemId === itemId && s.slotId !== state.player.equippedGear.weaponSlotId)
    .reduce((sum, s) => sum + s.quantity, 0);
}

export function completeDailyQuest(
  state: SaveState,
  questId: string,
  consumeSlotOneFn: (slotId: string) => void
): { ok: boolean; message: string } {
  const board = ensureDailyQuestsForToday(state);
  const quest = board.quests.find((q) => q.questId === questId);
  if (!quest) return { ok: false, message: 'Misi harian tidak ditemukan.' };
  if (quest.completed) return { ok: false, message: 'Misi ini sudah diselesaikan hari ini.' };

  const owned = countAvailableQuestItem(state, quest.targetItemId);
  if (owned < quest.requiredQty) {
    const itemName = ITEMS[quest.targetItemId]?.name ?? quest.targetItemId;
    return {
      ok: false,
      message: `Kurang ${quest.requiredQty - owned}x ${itemName} di tas untuk ${NPC_PROFILES[quest.npcId].name}.`
    };
  }

  let left = quest.requiredQty;
  while (left > 0) {
    const slot = state.inventory.find(
      (s) => s.itemId === quest.targetItemId && s.slotId !== state.player.equippedGear.weaponSlotId
    );
    if (!slot) break;
    consumeSlotOneFn(slot.slotId);
    left -= 1;
  }

  quest.completed = true;
  state.player.gold += quest.rewardGold;
  const { relations } = ensureStoryAndRelations(state);
  relations[quest.npcId].points = Math.min(100, relations[quest.npcId].points + quest.rewardFriendship);

  const npcName = NPC_PROFILES[quest.npcId].name;
  return {
    ok: true,
    message: `Misi ${npcName} selesai! +${quest.rewardGold} Gold & +${quest.rewardFriendship} Persahabatan ♥`
  };
}
