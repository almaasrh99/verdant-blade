import { ITEMS } from '../data/items';
import { NpcId, NpcRelationship, SaveState, ShopId, StoryState } from '../types/game';
import { StoryEventPayload } from '../world/WorldEvents';
import { createInitialSkills, gainSkillExp, getDerivedStats } from './SkillSystem';

export interface ProloguePage {
  badge: string;
  title: string;
  art: string;
  speakerName: string;
  speakerAvatar: string;
  paragraphs: string[];
}

export const HERO_BACKSTORY_LORE: string[] = [
  'Kamu adalah cucu mendiang Cedric, mantan Pandai Besi Rune & Penjaga terakhir Lembah Verdant.',
  'Setelah tiga musim merantau untuk mempelajari ilmu pertanian dan pedang, sepucuk surat bersegel daun dari Kakek Rowan dan Mira memanggilmu pulang: ladang kakekmu meranggas dan kabut ungu mulai keluar dari Reruntuhan Timur.',
  'Hanya berbekal Cangkul tua, beberapa bibit Turnip, dan pedang pusaka Verdant Blade yang cahayanya kian meredup, misimu jelas: hidupkan kembali tanah warisan, pererat ikatan warga desa, tempa kembali bilah pedangmu, dan tenangkan Elder Bramble Warden!'
];

export const PROLOGUE_PAGES: ProloguePage[] = [
  {
    badge: 'Pengenalan Dunia 1/3 · Legenda Lembah',
    title: 'Harmoni Lembah Verdant & Verdant Blade',
    art: 'assets/art/lore_valley.jpg',
    speakerName: 'Kisah Lembah Verdant',
    speakerAvatar: 'assets/art/avatar_rowan.jpg',
    paragraphs: [
      'Dahulu kala, Lembah Verdant dikenal sebagai tanah paling subur di selatan—diberkahi oleh aliran Rune Bumi dan sebilah pedang pusaka bernama Verdant Blade yang ditempa kakekmu, sang Penjaga Cedric.',
      'Di lembah ini, kesuburan kebun, kehangatan dapur penginapan, dan ketajaman baja selalu berjalan beriringan.'
    ]
  },
  {
    badge: 'Pengenalan Dunia 2/3 · Ancaman Timur',
    title: 'Retaknya Segel & Amukan Elder Bramble Warden',
    art: 'assets/art/lore_blight.jpg',
    speakerName: 'Misteri Hutan Timur',
    speakerAvatar: 'assets/art/avatar_boss.jpg',
    paragraphs: [
      'Tiga musim setelah kakekmu berpulang, segel batu kuno di Reruntuhan Timur melemah. Kabut ungu pekat merembes ke hutan, membuat sang penjaga purba—Elder Bramble Warden—kehilangan kendali.',
      'Tanah ladang menjadi sepi dan warga kota merindukan sosok penerus Cedric untuk menyatukan kembali lembah.'
    ]
  },
  {
    badge: 'Pengenalan Dunia 3/3 · Kepulangan Sang Pewaris',
    title: 'Surat Bersegel Daun di Bukit Fajar',
    art: 'assets/art/lore_return.jpg',
    speakerName: 'Perjalanan Pulangmu',
    speakerAvatar: 'assets/art/avatar_player.jpg',
    paragraphs: [
      'Sepucuk surat dari Kakek Rowan dan Mira akhirnya membawamu pulang saat fajar merekah.',
      'Menggenggam Verdant Blade yang cahayanya meredup, kamu melangkah turun menuju pondok tua kakekmu—tempat warga desa telah datang menyambut kedatanganmu!'
    ]
  }
];

export function getHeroName(state: SaveState): string {
  const custom = state.player.heroName?.trim();
  return custom && custom.length > 0 ? custom : 'Arel';
}

export function getHeroRankTitle(chapter: number): string {
  const ranks: Record<number, string> = {
    1: 'Pewaris Kebun & Verdant Blade',
    2: 'Petani & Penempa Harapan',
    3: 'Penembus Reruntuhan Timur',
    4: 'Pemegang Sumpah Verdant',
    5: 'Pahlawan Lembah Verdant'
  };
  return ranks[chapter] ?? ranks[5];
}

export interface NpcProfile {
  id: NpcId;
  name: string;
  role: string;
  avatarPath: string;
  specialLabel: string;
  shopId?: ShopId;
  loreLines: string[];
  postBossLine: string;
}

export const NPC_PROFILES: Record<NpcId, NpcProfile> = {
  mira: {
    id: 'mira',
    name: 'Mira',
    role: 'Pemilik Toko Benih & Pupuk',
    avatarPath: 'assets/art/avatar_mira.jpg',
    specialLabel: 'Buka Toko Benih',
    shopId: 'seed_shop',
    loreLines: [
      'Selamat datang di Alun-Alun Lembah Verdant! Benih segarku selalu siap membantumu menghidupkan kembali kebun tua itu.',
      'Jika kamu mengirim 5 Turnip lewat Shipping Bin, aku bisa mendatangkan benih labu musim panas dari kota sebelah!',
      'Di sebelah timur kiosku ada Bram si pedagang bahan dan Garrick di bengkel peralatannya. Kota kita semakin ramai sekarang!'
    ],
    postBossLine: 'Luar biasa! Berkat keberanianmu menenangkan Elder Bramble Warden, panen warga Lembah Verdant makin melimpah!'
  },
  bram: {
    id: 'bram',
    name: 'Bram',
    role: 'Pedagang Toko Bahan & Pangan',
    avatarPath: 'assets/art/avatar_bram.jpg',
    specialLabel: 'Buka Toko Bahan',
    shopId: 'material_shop',
    loreLines: [
      'Butuh kayu keras, batu rune, atau bijih besi tanpa harus menebang seharian? Mampir saja ke Gudang Bahanku di utara alun-alun!',
      'Setiap pagi aku juga menyetor lobak dan stroberi cadangan untuk dapur Sera di Verdant Inn.',
      'Coba bawa beberapa bahan elemen berbeda ke Tungku Tempa—Garrick sering memuji kombinasi materialku!'
    ],
    postBossLine: 'Sejak reruntuhan aman, jalur pasokan kayu dan mineral dari hutan timur kembali lancar! Terima kasih, petualang!'
  },
  garrick: {
    id: 'garrick',
    name: 'Garrick',
    role: 'Pandai Besi & Toko Peralatan',
    avatarPath: 'assets/art/avatar_garrick.jpg',
    specialLabel: 'Buka Toko Peralatan',
    shopId: 'gear_shop',
    loreLines: [
      'Haha! Sekarang bengkelku berdiri megah di timur laut alun-alun! Cek rak pedang, tombak, perisai, dan gulungan jurus di tokoku!',
      'Monster di Reruntuhan Timur punya kelemahan elemen. Cobalah tempa Fire Crystal ke pedangmu sebelum menghadapi Guardian hutan!',
      'Gunakan material berbeda-beda di Tungku Tempa rumahmu agar bonus Upgrade Lv.1–10 tidak terkena diminishing return 50%!'
    ],
    postBossLine: 'Pedang Verdant bersinar lagi di tanganmu! Rak senjata terbaik Verdant Armory selalu terbuka untukmu, kawan!'
  },
  sera: {
    id: 'sera',
    name: 'Sera',
    role: 'Penjaga Penginapan (Verdant Inn)',
    avatarPath: 'assets/art/avatar_sera.jpg',
    specialLabel: 'Menu & Kamar Inn',
    shopId: 'inn_shop',
    loreLines: [
      'Selamat datang di dalam Verdant Inn & Kedai Hangat! Sup panas di meja kedai dan kamar nyaman di sayap kanan selalu siap menantimu.',
      'Jika RP habis di tengah hari, kamu bisa bersantai di meja kasirku hanya dengan 40G atau menginap di ranjang tamu hingga besok pagi!',
      'Susu segar dari peternakan Hana di selatan membuat Cheese Fondue buatan kami jadi hidangan favorit seluruh kota.'
    ],
    postBossLine: 'Malam ini seluruh warga merayakan kemenanganmu di Verdant Inn! Silakan nikmati hidangan hangat sepuasnya!'
  },
  hana: {
    id: 'hana',
    name: 'Hana',
    role: 'Pemilik Peternakan Verdant Ranch',
    avatarPath: 'assets/art/avatar_hana.jpg',
    specialLabel: 'Buka Toko Peternakan',
    shopId: 'ranch_shop',
    loreLines: [
      'Selamat datang di Verdant Ranch di selatan kebunmu! Sapi, domba, dan ayam kami hidup tenang di padang rumput ini.',
      'Tekan [F] di dekat sapi, domba, atau ayam sekali sehari untuk mengelus mereka—kamu bisa memanen Susu Segar, Wol, atau Telur!',
      'Benang wol domba lembut sekali kalau ditempakan ke perisai atau senjatamu untuk menambah ketahanan!'
    ],
    postBossLine: 'Hewan-hewan ternak ikut tenang setelah suara gemuruh dari hutan timur hilang! Mampir mengelus mereka kapan saja ya!'
  },
  elara: {
    id: 'elara',
    name: 'Elara',
    role: 'Tabib & Peneliti Rune',
    avatarPath: 'assets/art/avatar_elara.jpg',
    specialLabel: 'Minum Teh Herbal (+25 RP)',
    loreLines: [
      'Taman herbal di barat daya alun-alun ini kubangun agar wangi daun obat menenangkan seluruh kota.',
      'Elder Bramble Warden sebenarnya penjaga kuno reruntuhan yang terganggu oleh distorsi mana. Api dan air sangat membantu di sana.',
      'Sore hari aku suka berjalan menuju dermaga danau di tenggara melihat pantulan senja di air.'
    ],
    postBossLine: 'Aliran Rune Bumi sudah tenang kembali. Cahaya bunga Moonblossom di taman terasa begitu damai malam ini.'
  },
  pip: {
    id: 'pip',
    name: 'Pip',
    role: 'Penjelajah Cilik & Pengamat Hewan',
    avatarPath: 'assets/art/avatar_pip.jpg',
    specialLabel: 'Dengar Rumor Desa',
    loreLines: [
      'Hei Kak! Kota kita seru banget sekarang! Aku suka lari dari taman api unggun selatan ke kandang domba Kak Hana!',
      'Katanya di dalam ruangan Reruntuhan Timur ada peti harta berisi gulungan sihir kuno, tapi dijaga Monster Gate!',
      'Kucing Oren, ayam, sapi perah, dan domba bisa kamu elus dengan tombol [F] lho!'
    ],
    postBossLine: 'Wahh! Kakak benar-benar mengalahkan raksasa di reruntuhan! Nanti ajari aku jurus Dash Slash ya!'
  },
  rowan: {
    id: 'rowan',
    name: 'Kakek Rowan',
    role: 'Sesepuh & Penjaga Sejarah Lembah',
    avatarPath: 'assets/art/avatar_rowan.jpg',
    specialLabel: 'Berkah Tetua (+15 RP)',
    loreLines: [
      'Ho ho, anak muda! Dulu kakekmu dan aku ikut menanam pohon ek raksasa di perbatasan hutan timur.',
      'Jangan lupa siapkan bekal masakan dari Verdant Inn Sera dan Upgrade alat di Tungku Tempa sebelum memasuki Reruntuhan!',
      'Bila malam tiba, lentera jalan menuju dermaga dan taman api unggun menyala hangat menyatukan seluruh warga.'
    ],
    postBossLine: 'Lembah Verdant kembali bersinar seperti masa keemasannya dahulu. Kau benar-benar penerus sejati penjaga lembah!'
  },
  kael: {
    id: 'kael',
    name: 'Kael',
    role: 'Penjelajah & Penjaga Hutan Rimba',
    avatarPath: 'assets/art/avatar_kael.jpg',
    specialLabel: 'Buka Kemah Hutan',
    shopId: 'forest_shop',
    loreLines: [
      'Di sebelah timur jembatan sungai terdapat Sarang Rimba Kuno—hutan tempat kawanan Thorn Wolf, jamur spora, dan Treant bersarang.',
      'Jika ingin mendaki ke Pegunungan Puncak Kristal untuk bertemu Torin dan menambang Cobalt Ore, ikuti jalan batu ke arah utara dari sini!',
      'Bila stamina mulai menipis di hutan, racikan Ranger Forest Tonic milikku bisa mengembalikan tenaga sekaligus mempertajam serangan kritismu!'
    ],
    postBossLine: 'Lembah dan Hutan Rimba kini terasa begitu damai—terima kasih atas keberanianmu menembus dua dungeon sekaligus!'
  },
  torin: {
    id: 'torin',
    name: 'Torin',
    role: 'Penambang & Pandai Besi Pegunungan',
    avatarPath: 'assets/art/avatar_torin.jpg',
    specialLabel: 'Buka Pos Tambang',
    shopId: 'mountain_shop',
    loreLines: [
      'Ha ha! Selamat datang di puncak berangin! Di lereng bersalju utara terdapat urat bijih Cobalt Ore berkilau dan kolam mata air panas alami.',
      'Cobalt Blade yang kubuat di puncak gunung punya daya tebas jauh melampaui baja biasa di lembah—cocok melawan Shadowfang Alpha di hutan!',
      'Setelah lelah memecah batu tambang, nikmati semangkuk Highland Mountain Stew untuk menjaga tubuh tetap hangat dan kokoh!'
    ],
    postBossLine: 'Gema auman di hutan bawah sana sudah reda! Datanglah ke puncak kapan saja kalau ingin menambang Cobalt Ore terbaik!'
  },
  finn: {
    id: 'finn',
    name: 'Finn',
    role: 'Pemancing & Penjaga Dermaga',
    avatarPath: 'assets/art/avatar_finn.jpg',
    specialLabel: 'Buka Dermaga & Pancing Gratis',
    shopId: 'dock_shop',
    loreLines: [
      'Selamat datang di Dermaga Danau Selatan! Joran Bambu Verdant dariku gratis dan bisa dipakai di SETIAP sungai & danau tanpa umpan!',
      'Di sungai lembah kamu bisa mendapat River Carp atau Golden Koi langka, sedangkan sungai Hutan Rimba menyimpan Moss Catfish & Shadow Eel!',
      'Kalau ingin berburu kelinci, rusa, atau babi hutan di Hutan Rimba & Puncak Kristal, coba lengkapi Hunter\'s Bow—dagingnya enak sekali dibakar!'
    ],
    postBossLine: 'Air sungai kini sejernih kristal lagi—saatnya melempar kail dan menikmati damainya Dermaga Lembah Verdant!'
  }
};

export interface StoryChapterInfo {
  chapter: number;
  title: string;
  objective: string;
  rewardText: string;
}

export const STORY_CHAPTERS: Record<number, StoryChapterInfo> = {
  1: {
    chapter: 1,
    title: 'Bab 1: Akar Kehidupan',
    objective: 'Tanam benih pertamamu di kebun dan sapa warga di Alun-Alun Kota (Mira, Garrick, atau Elara).',
    rewardText: '80 Gold + 2x Herb Potion'
  },
  2: {
    chapter: 2,
    title: 'Bab 2: Persiapan Penjaga',
    objective: 'Tempa/Upgrade senjatamu di Forge rumah dan kirim minimal 2 barang lewat Shipping Bin.',
    rewardText: 'Wooden Shield + 150 Gold'
  },
  3: {
    chapter: 3,
    title: 'Bab 3: Menembus Reruntuhan',
    objective: 'Masuki Reruntuhan Verdant di timur kota dan bersihkan Ruang 1 (hancurkan Monster Gate).',
    rewardText: '3x Iron Ore + Berry Tart'
  },
  4: {
    chapter: 4,
    title: 'Bab 4: Jantung Bramble',
    objective: 'Tembus Ruang 1–3 dan kalahkan Boss Elder Bramble Warden di Boss Arena!',
    rewardText: '500 Gold + Verdant Charm'
  },
  5: {
    chapter: 5,
    title: 'Epilog: Penjaga Lembah Verdant',
    objective: 'Lembah Verdant damai kembali! Perluas kebunmu, lengkapi Bestiary, dan pererat persahabatan kota.',
    rewardText: 'Gelar Pahlawan Desa'
  }
};

const INITIAL_POINTS: Record<NpcId, number> = {
  mira: 20,
  bram: 15,
  garrick: 15,
  sera: 20,
  hana: 20,
  elara: 15,
  pip: 25,
  rowan: 15,
  kael: 20,
  torin: 15,
  finn: 25
};

export function ensureStoryAndRelations(state: SaveState): {
  story: StoryState;
  relations: Record<NpcId, NpcRelationship>;
} {
  if (state.player) {
    state.player.skillLevels = { ...createInitialSkills(), ...(state.player.skillLevels ?? {}) };
  }
  state.fishingCaught ??= {};
  state.huntingCaught ??= {};
  if (!state.story) {
    state.story = {
      chapter: 1,
      introShown: false,
      dungeonEntered: false,
      bossIntroShown: false,
      talkedToNpc: false,
      upgradedOrForged: false,
      clearedMonsterGate: false,
      garrickGiftGiven: false,
      finnRodGiven: false
    };
  }
  state.story.dungeonEntered ??= false;
  state.story.bossIntroShown ??= false;
  state.story.forestDungeonEntered ??= false;
  state.story.wolfBossIntroShown ??= false;
  state.story.finnRodGiven ??= false;
  if (!state.npcRelations) {
    state.npcRelations = {} as Record<NpcId, NpcRelationship>;
  }
  for (const id of Object.keys(NPC_PROFILES) as NpcId[]) {
    if (!state.npcRelations[id]) {
      state.npcRelations[id] = {
        points: INITIAL_POINTS[id] ?? 15,
        talkedToday: false,
        giftedToday: false,
        specialUsedToday: false
      };
    }
  }
  return { story: state.story, relations: state.npcRelations };
}

export function getStoryBannerText(state: SaveState): StoryChapterInfo {
  const { story } = ensureStoryAndRelations(state);
  return STORY_CHAPTERS[story.chapter] ?? STORY_CHAPTERS[5];
}

export function evaluateStoryProgress(
  state: SaveState,
  addItemFn: (itemId: string, qty: number, level?: number) => boolean
): string[] {
  const { story } = ensureStoryAndRelations(state);
  const announcements: string[] = [];

  if (story.chapter === 1) {
    const hasPlanted = state.farmTiles.some((t) => t.cropId !== null);
    if (hasPlanted && story.talkedToNpc) {
      story.chapter = 2;
      state.player.gold += 80;
      addItemFn('herb_potion', 2, 1);
      announcements.push('Cerita Bab 1 Selesai! Hadiah: +80G & 2x Herb Potion. Lanjut ke Bab 2!');
    }
  }

  if (story.chapter === 2) {
    const upgraded =
      story.upgradedOrForged ||
      Object.values(state.weaponInstances).some((w) => w.upgradeLevel >= 2) ||
      Object.keys(state.weaponInstances).length > 1;
    const shippedAny =
      state.pendingShipping.reduce((a, b) => a + b.quantity, 0) +
        state.quests.turnipsShipped +
        state.quests.strawberriesShipped +
        state.quests.pumpkinsShipped >=
      2;
    if (upgraded && shippedAny) {
      story.chapter = 3;
      state.player.gold += 150;
      addItemFn('wooden_shield', 1, 1);
      announcements.push('Cerita Bab 2 Selesai! Hadiah: Wooden Shield & +150G. Lanjut ke Bab 3!');
    }
  }

  if (story.chapter === 3) {
    const clearedR1 = story.clearedMonsterGate || state.clearedRooms.includes('dungeon_1');
    if (clearedR1) {
      story.chapter = 4;
      addItemFn('iron_ore', 3, 1);
      addItemFn('berry_tart', 1, 2);
      announcements.push('Cerita Bab 3 Selesai! Hadiah: 3x Iron Ore & Berry Tart. Bab Final terbuka!');
    }
  }

  if (story.chapter === 4 && state.quests.bossDefeatedCount > 0) {
    story.chapter = 5;
    state.player.gold += 500;
    addItemFn('verdant_charm', 1, 1);
    announcements.push('BAB 4 SELESAI! Kamu menyelamatkan Lembah Verdant (+500G & Verdant Charm)!');
  }

  return announcements;
}

export function getStoryProgressChecklist(state: SaveState): { label: string; done: boolean }[] {
  const { story } = ensureStoryAndRelations(state);
  const hasPlanted = state.farmTiles.some((t) => t.cropId !== null);
  const upgraded =
    story.upgradedOrForged ||
    Object.values(state.weaponInstances).some((w) => w.upgradeLevel >= 2) ||
    Object.keys(state.weaponInstances).length > 1;
  const shippedCount =
    state.pendingShipping.reduce((a, b) => a + b.quantity, 0) +
    state.quests.turnipsShipped +
    state.quests.strawberriesShipped +
    state.quests.pumpkinsShipped;
  const clearedR1 = story.clearedMonsterGate || state.clearedRooms.includes('dungeon_1');

  switch (story.chapter) {
    case 1:
      return [
        { label: 'Tanam minimal 1 benih di kebun ([2] Cangkul → [4] Tanam)', done: hasPlanted },
        { label: 'Pergi ke timur & sapa warga desa di Alun-Alun ([F])', done: story.talkedToNpc }
      ];
    case 2:
      return [
        { label: 'Tempa / Upgrade senjata di Tungku Tempa dalam rumah', done: upgraded },
        { label: `Kirim hasil kebun/alam lewat Shipping Bin (${Math.min(2, shippedCount)}/2)`, done: shippedCount >= 2 }
      ];
    case 3:
      return [
        { label: 'Masuk Reruntuhan Timur & hancurkan Monster Gate Ruang 1', done: clearedR1 }
      ];
    case 4:
      return [
        { label: 'Tembus Ruang 1–3 & kalahkan Boss Elder Bramble Warden', done: state.quests.bossDefeatedCount > 0 }
      ];
    default:
      return [
        { label: 'Lembah Verdant Damai — Kembangkan Kebun, Ranch & Bestiary', done: true }
      ];
  }
}

export function getChapterStoryEvent(chapter: 2 | 3 | 4 | 5, heroName: string): StoryEventPayload {
  if (chapter === 2) {
    return {
      kind: 'chapter',
      title: 'Bab 2 Dimulai: Persiapan Penjaga',
      subtitle: 'Kebun Mulai Hidup & Warga Menyambutmu',
      speakerName: 'Garrick — Verdant Armory',
      speakerAvatar: 'assets/art/avatar_garrick.jpg',
      bannerArt: 'assets/art/bg_workshop.jpg',
      paragraphs: [
        `"Bagus sekali, ${heroName}! Tunas hijau pertama sudah tumbuh di tanah warisan kakekmu Cedric, dan seluruh alun-alun membicarakan kepulanganmu!"`,
        'Sekarang waktunya mengasah kembali kekuatan Verdant Blade yang redup: gunakan Tungku Tempa di dalam rumahmu untuk meng-upgrade senjata, dan kirim hasil kebun atau sumber daya alam lewat Shipping Bin untuk menghidupkan ekonomi desa!'
      ],
      rewardText: 'Hadiah Bab 1: +80 Gold & 2x Herb Potion'
    };
  }
  if (chapter === 3) {
    return {
      kind: 'chapter',
      title: 'Bab 3 Dimulai: Menembus Reruntuhan',
      subtitle: 'Kabut Timur Semakin Menebal',
      speakerName: 'Elara — Peneliti Rune',
      speakerAvatar: 'assets/art/avatar_elara.jpg',
      bannerArt: 'assets/art/bg_dungeon.jpg',
      paragraphs: [
        `"Aku merasakan getaran kuat dari arah Hutan Timur, ${heroName}. Segel kuno di Reruntuhan Verdant makin melemah, memunculkan Monster Gate ungu yang terus memanggil Slime dan Goblin."`,
        'Bilah senjatamu sudah jauh lebih tajam sekarang! Siapkan Herb Potion atau sup hangat dari Sera Inn, berjalanlah menyusuri jalan timur melewati kota, dan bersihkan Ruang 1 Reruntuhan!'
      ],
      rewardText: 'Hadiah Bab 2: Wooden Shield & +150 Gold'
    };
  }
  if (chapter === 4) {
    return {
      kind: 'chapter',
      title: 'Bab 4 Dimulai: Jantung Bramble',
      subtitle: 'Panggilan Terakhir Sang Penjaga Hutan',
      speakerName: 'Kakek Rowan',
      speakerAvatar: 'assets/art/avatar_rowan.jpg',
      bannerArt: 'assets/art/bg_dungeon.jpg',
      paragraphs: [
        `"Kamu berhasil menghancurkan gerbang pertama reruntuhan, ${heroName}! Kakekmu Cedric pasti sangat bangga melihat tekadmu."`,
        'Di ruang terdalam di balik Ruang 2 dan Ruang 3, Elder Bramble Warden menunggu dalam amukan distorsi Rune. Gunakan elemen Api atau kelemahan elemen musuh, tembus ketiga ruangan, dan pulihkan hati sang Penjaga Hutan!'
      ],
      rewardText: 'Hadiah Bab 3: 3x Iron Ore & Berry Tart Lv.2'
    };
  }
  return {
    kind: 'boss_victory',
    title: 'Kemenangan Besar: Lembah Verdant Pulih!',
    subtitle: 'Epilog — Pahlawan Penerus Cedric',
    speakerName: 'Seluruh Warga Lembah Verdant',
    speakerAvatar: 'assets/art/avatar_player.jpg',
    bannerArt: 'assets/art/title_bg.jpg',
    paragraphs: [
      `Dengan ayunan terakhir Verdant Blade milikmu, kabut ungu pekat dari Jantung Reruntuhan sirna menjadi cahaya Rune zamrud yang tenang. Elder Bramble Warden menunduk penuh hormat sebelum kembali tertidur damai.`,
      `Angin musim semi berembus lembut kembali melintasi kebun, peternakan Verdant Ranch, hingga dermaga danau. Namamu—${heroName}—akan selalu dikenang sebagai Penjaga Lembah Verdant yang mempersatukan kembali tanah dan warganya!`,
      'Perjalananmu belum berakhir: perluas kebunmu, tempa senjata hingga Lv.10, penuhi Bestiary, dan bangun persahabatan abadi di kota.'
    ],
    rewardText: 'Hadiah Final: +500 Gold, Verdant Charm & Gelar Pahlawan Desa!'
  };
}

export function getDungeonEntryStoryEvent(heroName: string, zoneId: 'dungeon_1' | 'forest_dungeon_1' = 'dungeon_1'): StoryEventPayload {
  if (zoneId === 'forest_dungeon_1') {
    return {
      kind: 'dungeon_entry',
      title: 'Memasuki Sarang Rimba Kuno',
      subtitle: 'Dungeon Hutan — Gerbang Akar Purba',
      speakerName: 'Peringatan Penjelajah Kael',
      speakerAvatar: 'assets/art/avatar_kael.jpg',
      bannerArt: 'assets/art/bg_forest.jpg',
      paragraphs: [
        `Aroma pinus tua, lumut lembap, dan geraman buas terdengar dari balik akar raksasa ini, ${heroName}.`,
        'Berbeda dengan Reruntuhan kota, gua akar ini dihuni Thorn Wolf gesit, Toxic Sporecap beracun, Moss Treant, hingga penguasanya **Shadowfang Alpha**! Elemen Api dan Cobalt Blade dari puncak gunung akan sangat membantu di sini.',
        'Hancurkan kedua Monster Gate di tiap ruangan untuk membuka jalan menuju Altar Raja Serigala!'
      ]
    };
  }
  return {
    kind: 'dungeon_entry',
    title: 'Memasuki Reruntuhan Verdant',
    subtitle: 'Ruang 1 — Gerbang Batu Kuno',
    speakerName: 'Catatan Rune Elara',
    speakerAvatar: 'assets/art/avatar_elara.jpg',
    bannerArt: 'assets/art/bg_dungeon.jpg',
    paragraphs: [
      `Udara dingin beraroma lumut dan mana kuno menyambut langkah pertamamu ke dalam Reruntuhan Verdant, ${heroName}.`,
      'Portal menuju ruangan selanjutnya terkunci segel ungu! Hancurkan **Monster Gate** bercahaya ungu di ruangan ini untuk menghentikan monster dan membuka jalan menuju ruang terdalam.',
      'Tips bertarung: Gunakan [Space]/[Shift] untuk Dash menghindar dari lingkaran merah serangan musuh, dan tahan [J] atau tombol skill [Q/E/R/T]!'
    ]
  };
}

export function getBossIntroStoryEvent(
  heroName: string,
  bossId: 'elder_bramble_warden' | 'shadowfang_alpha' = 'elder_bramble_warden'
): StoryEventPayload {
  if (bossId === 'shadowfang_alpha') {
    return {
      kind: 'boss_intro',
      title: 'Altar Rimba Kuno: Raja Serigala',
      subtitle: 'Boss Arena — Shadowfang Alpha',
      speakerName: 'Shadowfang Alpha',
      speakerAvatar: 'assets/art/avatar_wolf_boss.jpg',
      bannerArt: 'assets/art/bg_forest.jpg',
      paragraphs: [
        `Raungan menggelegar mengguncang akar rimba! Seekor serigala raksasa bermahkota rune cyan melompat dari kabut hutan di hadapanmu, ${heroName}!`,
        'Shadowfang Alpha sangat cepat dan dapat memasuki fase amarah crimson yang memanggil kawanan Thorn Wolf serta melesatkan serangan Angin! Waspadai kelemahannya terhadap elemen Api.',
        `Tunjukkan ketangguhanmu sebagai Penjaga Lembah Verdant dan rebut kembali ketenangan Hutan Rimba!`
      ]
    };
  }
  return {
    kind: 'boss_intro',
    title: 'Jantung Reruntuhan: Penjaga Purba',
    subtitle: 'Boss Arena — Elder Bramble Warden',
    speakerName: 'Elder Bramble Warden',
    speakerAvatar: 'assets/art/avatar_boss.jpg',
    bannerArt: 'assets/art/bg_dungeon.jpg',
    paragraphs: [
      `"Siapa yang berani melangkah ke Jantung Hutan Purba...? Bau tanah kebun Cedric dan kilau Verdant Blade..."`,
      `Akar-akar batu raksasa bergetar di hadapanmu! Elder Bramble Warden dirasuki distorsi mana sehingga kehilangan kendali—waspadai terjangan proyektil Bumi dan fase mengamuknya saat HP di bawah 50%!`,
      `Genggam senjatamu, ${heroName}! Tenangkan penjaga kuno ini dan kembalikan kedamaian Lembah Verdant!`
    ]
  };
}

const CHAPTER_NPC_GREETINGS: Record<NpcId, Record<number, string>> = {
  mira: {
    1: 'Oh! Kamu pasti {name}, cucunya Tuan Cedric! Senang sekali kebun keluargamu di barat hidup lagi—ambillah beberapa benih jika butuh!',
    2: 'Lihatlah tunas-tunas di kebunmu, {name}! Kirimkan minimal 5 Turnip di Shipping Bin nanti aku buka stok benih labu musim panas!',
    3: 'Aku agak cemas melihat kabut dari Hutan Timur, {name}. Hati-hati ya jika kamu hendak menyelidiki Reruntuhan Verdant.',
    4: '{name}, dengar-dengar segel terdalam Reruntuhan bergetar hebat! Bawa bekal sup dan buah stroberi segar sebelum menghadapi penjaganya!',
    5: 'Selamat {name}! Tanah kebun seluruh lembah terasa jauh lebih subur setelah kabut reruntuhan lenyap!'
  },
  bram: {
    1: 'Selamat datang pulang ke Lembah Verdant, {name}! Kalau butuh kayu atau bijih batu untuk membangun lagi, Gudang Bahanku terbuka!',
    2: 'Pedang warisan kakekmu terlihat makin terawat, {name}! Coba padukan kayu, bijih besi, dan Slime Dew di Tungku Tempa.',
    3: 'Pasokan besi sedang banyak dicari warga sejak monster muncul di timur. Jaga dirimu di dalam ruang reruntuhan, {name}!',
    4: 'Satu langkah lagi menenangkan Hutan Timur, {name}! Jika kurang material upgrade terakhir, cek saja rak bahanku!',
    5: 'Hidup {name}! Sekarang gerobak kayuku bisa mengirim bahan hingga ke tepi hutan tanpa takut Slime lagi!'
  },
  garrick: {
    1: 'Haha! Jadi kaulah {name}, pewaris Verdant Blade milik sahabat lamaku Cedric! Kunjungi bengkel tempa di rumahmu dan mampirlah kapan saja!',
    2: 'Sudah mulai menempa di rumah, {name}? Pastikan kamu tahu cara kerja material unik saat upgrade senjata di Tungku Tempa!',
    3: 'Reruntuhan Ruang 1 dipenuhi slime air dan makhluk gua—senjata yang di-upgrade atau berelemen akan mempermudah jalanmu, {name}!',
    4: 'Elder Bramble Warden punya kulit kayu keras seperti batu bumi, {name}. Api dari Fire Crystal atau skill Fireball akan menembus pertahanannya!',
    5: 'Sungguh luar biasa, {name}! Verdant Blade di tanganmu bersinar lebih terang daripada di masa kejayaan Cedric dulu!'
  },
  sera: {
    1: 'Selamat pulang, {name}! Aku Sera pemilik Verdant Inn. Kakekmu sering bercerita tentangmu sambil menikmati semangkuk sup hangat.',
    2: 'Kalau RP habis saat mencangkul atau menempa, jangan paksakan diri ya {name}—mampir ke Inn untuk istirahat 40G!',
    3: 'Perbekalan makanan itu kunci bertahan di Dungeon, {name}! Sup dan Tart di kedai ini bisa memberimu buff pertahanan dan serangan.',
    4: 'Seluruh tamu Inn mendoakan keselamatanmu melawan Penjaga Bramble, {name}. Bawalah hidangan hangat sebelum berangkat!',
    5: 'Mari bersulang di Verdant Inn, {name}! Malam ini aroma keju fondue dan teh manis merayakan kemenanganmu!'
  },
  hana: {
    1: 'Hai {name}! Kebunmu tepat di sebelah utara Verdant Ranch milikku! Kapan-kapan turun ke selatan ya, sapi dan dombaku ramah sekali!',
    2: 'Terima kasih sudah menghidupkan kebun di dekat sini, {name}! Jangan lupa tekan [F] pada sapi, domba, atau ayam tiap hari!',
    3: 'Susu sapi dan wol domba bisa membantumu memulihkan RP atau memperkuat perlengkapan sebelum melawan monster, {name}.',
    4: 'Semua hewan di padang rumput gelisah merasakan getaran dari timur, {name}. Kami percaya padamu untuk menenangkan hutan!',
    5: 'Sapi Bella dan Domba Mochi melompat riang pagi ini, {name}! Udara lembah kembali sejuk dan tenang!'
  },
  elara: {
    1: 'Selamat datang kembali ke Lembah Verdant, {name}. Aku Elara—aura Verdant Blade di pinggangmu masih hangat meski lama tertidur.',
    2: 'Aku meneliti distorsi Rune di utara alun-alun, {name}. Perkuat fisikmu dengan memasak dan menempa sebelum pergi ke timur.',
    3: 'Monster Gate ungu memancarkan mana yang mengganggu Elder Bramble Warden. Hancurkan gerbangnya agar ruangan tenang, {name}.',
    4: 'Jangan lupa minum teh herbalku sebelum masuk ke Ruang Boss, {name}! Harmoni RP dan elemen adalah kunci mengalahkan Warden.',
    5: 'Cahaya Rune Bumi mengalir murni kembali di seluruh lembah, {name}. Kau telah menuntaskan janji sejati seorang Penjaga!'
  },
  pip: {
    1: 'Wahh! Kak {name} beneran pindah ke rumah tua di sebelah kebun?! Kucing Oren pasti senang ada teman main lagi!',
    2: 'Kak {name}, aku lihat pedangmu keren banget! Nanti kalau udah ditempa berkilau, ajari aku jurus berputar dong!',
    3: 'Hati-hati masuk Reruntuhan Timur, Kak {name}! Aku pernah mengintip dari jauh—katanya ada Peti Harta rahasia lho!',
    4: 'Semua anak dan burung di alun-alun dukung Kak {name} buat mengalahkan raksasa kayu di Reruntuhan!',
    5: 'HOREE! Kak {name} memang pahlawan terhebat Lembah Verdant! Aku mau jadi penjelajah hebat seperti Kakak!'
  },
  rowan: {
    1: 'Akhirnya kau pulang juga, {name}... Mata dan keteguhanmu persis seperti mendiang kakekmu Cedric. Mulailah dari petak tanah di depan rumahmu.',
    2: 'Lembah ini mulai tersenyum lagi melihatmu merawat kebun dan mengenal warga, {name}. Tempa terus senjatamu dengan sabar.',
    3: 'Segel Gerbang Timur sudah terbuka untuk diuji, {name}. Tembuslah Ruang 1 dan lihat seberapa besar distorsi mana di sana.',
    4: 'Saatnya tiba, {name}. Hadapi Elder Bramble Warden di jantung reruntuhan dengan hati tenang dan bilah Verdant Blade!',
    5: 'Terima kasih banyak, {name}. Kini aku bisa beristirahat lega melihat Lembah Verdant hidup makmur dan penuh tawa lagi.'
  },
  kael: {
    1: 'Hei {name}! Aku Kael penjaga Hutan Rimba di timur kota. Hati-hati jika menuju gua timur, atau naiklah ke utara menuju Pegunungan Kristal!',
    2: 'Di puncak utara ada kakek Torin si penambang tangguh, {name}. Bawa banyak bijih Cobalt sebelum menantang gua hutan!',
    3: 'Kawanan serigala duri dan jamur beracun muncul di Sarang Rimba Kuno timur! Bawa Tonik Rimba jika ingin masuk ke sana, {name}!',
    4: 'Aura hutan dan reruntuhan bergetar bersamaan, {name}. Tetap waspada baik melawan Warden maupun Raja Serigala!',
    5: 'Lembah dan rimba terasa lega berkat pedangmu, {name}! Kalau butuh getah pinus atau Tonik Rimba, kemahku selalu terbuka!'
  },
  torin: {
    1: 'Haha, salam petualang muda {name}! Aku Torin—jika berani menapaki tangga batu ke puncak bersalju, banyak Cobalt Ore menantimu!',
    2: 'Udara gunung membekukan semangat pengecut, tapi menghangatkan tungku penempa! Tempa senjatamu dengan Cobalt Ore, {name}!',
    3: 'Bilah baja gunung milikku sangat efektif menembus kawanan beast dan Treant di Hutan Rimba bawah sana, {name}!',
    4: 'Bawalah semangkuk Highland Mountain Stew sebelum menantang Boss terkuat di Hutan maupun Reruntuhan, {name}!',
    5: 'Luar biasa {name}! Penempa lembah dan gunung bersulang untuk kemenanganmu menjaga seluruh wilayah!'
  },
  finn: {
    1: 'Hei {name}! Aku Finn penjaga Dermaga Danau Selatan. Ambil Joran Bambu Verdant GRATIS ini—bisa langsung memancing di setiap sungai tanpa perlu umpan!',
    2: 'Coba lempar kail di sungai dekat ladang atau Danau Selatan, {name}! Kalau sudah punya hasil tangkapan, bisa langsung dimasak atau dijual!',
    3: 'Di sungai Hutan Rimba timur konon sering muncul Shadow Eel saat malam atau hujan, sementara kelinci & rusa liar berkeliaran bebas untuk diburu!',
    4: 'Bawa Hunter\'s Bow dan segelas sup ikan hangat sebelum menghadapi Boss besar nanti, {name}!',
    5: 'Sungai dan danau Lembah Verdant kembali tenang, {name}! Ayo lomba memancing Golden Koi dan Glacier Salmon!'
  }
};

export interface NpcGiftPreference {
  loved: string[];
  liked: string[];
  lovedReaction: string;
}

export const NPC_FAVORITE_GIFTS: Record<NpcId, NpcGiftPreference> = {
  mira: {
    loved: ['strawberry', 'moonblossom', 'berry_tart'],
    liked: ['turnip', 'pumpkin', 'water_dew'],
    lovedReaction: '"Wah, {item}?! Ini kesukaanku sejak dulu! Warnanya indah sekali, terima kasih {hero}!"'
  },
  bram: {
    loved: ['iron_ore', 'wood', 'pumpkin_stew'],
    liked: ['stone', 'turnip', 'cheese_fondue'],
    lovedReaction: '"Haha! {item} kelas satu! Pas sekali untuk stok dagangan maupun pengisi perut!"'
  },
  garrick: {
    loved: ['fire_crystal', 'iron_ore', 'pepper_roast'],
    liked: ['monster_fang', 'stone', 'wood'],
    lovedReaction: '"Mantap jiwa, {hero}! {item} begini bikin semangat menempaku berkobar!"'
  },
  sera: {
    loved: ['cheese_fondue', 'fresh_milk', 'strawberry'],
    liked: ['farm_egg', 'turnip', 'pumpkin'],
    lovedReaction: '"Astaga, {item}?! Dapur Verdant Inn langsung harum sekali dengan ini, makasih {hero}!"'
  },
  hana: {
    loved: ['fresh_milk', 'soft_wool', 'berry_tart'],
    liked: ['farm_egg', 'turnip', 'strawberry'],
    lovedReaction: '"Uwahh~ {item}! Manisnya pas sekali—sapi dan dombaku pasti ikut senang melihatmu!"'
  },
  elara: {
    loved: ['moonblossom', 'moon_elixir', 'herb_potion'],
    liked: ['water_dew', 'wind_feather', 'turnip_soup'],
    lovedReaction: '"Aura {item} terasa sangat damai dan selaras, {hero}. Aku akan menjaganya baik-baik."'
  },
  pip: {
    loved: ['berry_tart', 'strawberry', 'wind_feather'],
    liked: ['farm_egg', 'fresh_milk', 'fire_pepper'],
    lovedReaction: '"SERIUS Kak {hero} kasih aku {item}?! Ini hadiah terbaik sepanjang minggu!!"'
  },
  rowan: {
    loved: ['turnip_soup', 'moon_elixir', 'pumpkin_stew'],
    liked: ['moonblossom', 'cheese_fondue', 'wood'],
    lovedReaction: '"Ho ho! Menghangatkan sekali menerima {item} dari penerus Cedric. Terima kasih, {hero}!"'
  },
  kael: {
    loved: ['forest_tonic', 'ancient_amber', 'pine_resin'],
    liked: ['wolf_pelt', 'berry_tart', 'wind_feather'],
    lovedReaction: '"Wah, {item}! Aroma rimba sejati—ini bakal sangat berguna saat berpatroli, makasih {hero}!"'
  },
  torin: {
    loved: ['cobalt_ore', 'mountain_stew', 'fire_crystal'],
    liked: ['iron_ore', 'pumpkin_stew', 'pine_resin'],
    lovedReaction: '"HA HA! {item} kelas puncak! Rasanya seperti mendapat harta karun gunung, terima kasih {hero}!"'
  },
  finn: {
    loved: ['golden_koi', 'glacier_salmon', 'koi_sashimi'],
    liked: ['river_carp', 'grilled_fish', 'wild_meat'],
    lovedReaction: '"WHOA! {item}?! Kualitas pemancing kelas wahid nih, makasih banyak {hero}!"'
  }
};

export function getGiftPreferenceTier(npcId: NpcId, itemId: string): 'loved' | 'liked' | 'neutral' {
  const pref = NPC_FAVORITE_GIFTS[npcId];
  if (pref.loved.includes(itemId)) return 'loved';
  if (pref.liked.includes(itemId)) return 'liked';
  return 'neutral';
}

export function isGiftableCategory(category: string | undefined): boolean {
  return category === 'crop' || category === 'consumable' || category === 'material' || category === 'fish';
}

export function getNpcDialogueLine(state: SaveState, npcId: NpcId, lineIndex: number): string {
  const { story, relations } = ensureStoryAndRelations(state);
  const prof = NPC_PROFILES[npcId];
  const hero = getHeroName(state);
  const pts = relations[npcId].points;

  if (lineIndex === 0) {
    if (pts >= 80) {
      return `♥ [Sahabat Erat] ${prof.name}: "Kehadiranmu di Lembah Verdant selalu membuat hari kami terasa lengkap, ${hero}!"`;
    }
    const line = CHAPTER_NPC_GREETINGS[npcId]?.[story.chapter];
    if (line) return line.replaceAll('{name}', hero);
  }

  if (pts >= 60 && lineIndex === 1) {
    return `♥ [Akrab] ${prof.name} tersenyum hangat pada ${hero}: "Ngomong-ngomong, aku paling suka diberi ${NPC_FAVORITE_GIFTS[npcId].loved.map((id) => ITEMS[id]?.name ?? id).join(' atau ')}!"`;
  }

  if (story.chapter >= 5 && lineIndex % 3 === 1) return prof.postBossLine;

  if (state.time.weather === 'rainy' && lineIndex % 4 === 3) {
    const rainLines: Partial<Record<NpcId, string>> = {
      mira: 'Hujan turun hari ini—untung Verdant Inn hangat sekali buat berteduh sambil menyeduh teh!',
      bram: 'Hujan begini lebih nyaman ngobrol di dalam Verdant Inn sambil mengeringkan mantel!',
      elara: 'Suara rintik hujan di atap Inn membuat aliran mana lembah terasa begitu menenangkan.',
      garrick: 'Hujan deras di luar—sekali-kali istirahat di Verdant Inn menikmati sup hangat tidak ada salahnya!',
      sera: 'Di luar hujan deras, kan? Ayo duduk dekat perapian Verdant Inn—semua warga sedang kumpul di sini!',
      hana: 'Sapi dan domba berteduh rapi di dekat lumbung saat hujan begini.',
      rowan: 'Air sungai dan danau timur penuh berkah setiap musim hujan datang.',
      kael: 'Bau tanah basah dan pinus di rimba saat hujan terasa magis sekali, bukan?',
      torin: 'Hujan di dataran bawah jadi salju tipis di Puncak Kristal—tungku hangatku siap!',
      finn: 'Saat hujan turun begini, ikan-ikan langka seperti Golden Koi dan Shadow Eel jauh lebih sering menyambar kail!'
    };
    return rainLines[npcId] ?? 'Hujan bikin genangan seru di luar, asyiknya berteduh bareng di Verdant Inn!';
  }

  return prof.loreLines[(lineIndex - 1 + prof.loreLines.length) % prof.loreLines.length];
}

function tryGrantFreeFishingRod(
  state: SaveState,
  addItemFn: (itemId: string, qty: number, level?: number) => boolean
): boolean {
  const { story, relations } = ensureStoryAndRelations(state);
  if (story.finnRodGiven) return false;
  const alreadyHasRod = state.inventory.some((s) => s.itemId === 'fishing_rod');
  if (alreadyHasRod) {
    story.finnRodGiven = true;
    return false;
  }
  if (!addItemFn('fishing_rod', 1, 1)) return false;
  story.finnRodGiven = true;
  relations.finn.points = Math.min(100, relations.finn.points + 15);
  return true;
}

export function talkToNpc(
  state: SaveState,
  npcId: NpcId,
  addItemFn: (itemId: string, qty: number, level?: number) => boolean
): { message: string; storyAnnouncements: string[] } {
  const { story, relations } = ensureStoryAndRelations(state);
  story.talkedToNpc = true;
  const rel = relations[npcId];
  let bonusMsg = '';
  if (!rel.talkedToday) {
    rel.talkedToday = true;
    rel.points = Math.min(100, rel.points + 10);
    bonusMsg = ' (+10 Persahabatan ♥)';
  }
  const rodGranted = npcId === 'finn' && tryGrantFreeFishingRod(state, addItemFn);
  const storyAnnouncements = evaluateStoryProgress(state, addItemFn);
  if (rodGranted) {
    storyAnnouncements.unshift(
      'Finn menghadiahimu Joran Bambu Verdant GRATIS! Tekan [J]/[Klik] atau [F] di tepi sungai & danau mana saja (tanpa umpan)!'
    );
  }
  return { message: `Berbicara dengan ${NPC_PROFILES[npcId].name}${bonusMsg}`, storyAnnouncements };
}

export function giftNpcFromInventory(
  state: SaveState,
  npcId: NpcId,
  consumeSlotFn: (slotId: string) => void,
  preferredSlotId?: string
): { ok: boolean; tier?: 'loved' | 'liked' | 'neutral'; reaction?: string; message: string } {
  const { relations } = ensureStoryAndRelations(state);
  const rel = relations[npcId];
  if (rel.giftedToday) {
    return { ok: false, message: `Kamu sudah memberi hadiah kepada ${NPC_PROFILES[npcId].name} hari ini.` };
  }
  const candidate = preferredSlotId
    ? state.inventory.find((s) => s.slotId === preferredSlotId && isGiftableCategory(ITEMS[s.itemId]?.category))
    : undefined;
  const giftSlot =
    candidate ??
    state.inventory.find((s) => isGiftableCategory(ITEMS[s.itemId]?.category));

  if (!giftSlot) {
    return { ok: false, message: 'Tidak ada hasil panen, makanan, atau bahan di tas untuk dihadiahkan.' };
  }

  const itemName = ITEMS[giftSlot.itemId].name;
  const tier = getGiftPreferenceTier(npcId, giftSlot.itemId);
  const gain = tier === 'loved' ? 35 : tier === 'liked' ? 25 : 15;
  const hero = getHeroName(state);
  consumeSlotFn(giftSlot.slotId);
  rel.giftedToday = true;
  rel.points = Math.min(100, rel.points + gain);

  const reaction =
    tier === 'loved'
      ? NPC_FAVORITE_GIFTS[npcId].lovedReaction.replaceAll('{item}', itemName).replaceAll('{hero}', hero)
      : tier === 'liked'
        ? `"Wah, ${itemName} terasa pas sekali! Terima kasih banyak, ${hero}!"`
        : `"Terima kasih atas ${itemName}-nya ya, ${hero}."`;

  const tierLabel = tier === 'loved' ? '♥ SANGAT SUKA!' : tier === 'liked' ? 'Suka' : 'Terima kasih';
  return {
    ok: true,
    tier,
    reaction,
    message: `${NPC_PROFILES[npcId].name} (${tierLabel}) menerima ${itemName}! (+${gain} Persahabatan ♥)`
  };
}

export function triggerNpcSpecial(
  state: SaveState,
  npcId: NpcId,
  addItemFn: (itemId: string, qty: number, level?: number) => boolean
): { ok: boolean; message: string; openShopId?: ShopId } {
  const { story, relations } = ensureStoryAndRelations(state);
  const rel = relations[npcId];
  const prof = NPC_PROFILES[npcId];

  if (prof.shopId) {
    if (npcId === 'finn' && tryGrantFreeFishingRod(state, addItemFn)) {
      return {
        ok: true,
        openShopId: prof.shopId,
        message: 'Finn menghadiahimu Joran Bambu Verdant GRATIS (tanpa umpan)! & membuka Dermaga Nelayan!'
      };
    }
    // Garrick also gifts starter Iron Ore once alongside opening Verdant Armory
    if (npcId === 'garrick' && !story.garrickGiftGiven && addItemFn('iron_ore', 2, 1)) {
      story.garrickGiftGiven = true;
      rel.points = Math.min(100, rel.points + 15);
      return {
        ok: true,
        openShopId: prof.shopId,
        message: 'Garrick menghadiahimu 2x Iron Ore & membuka Verdant Armory!'
      };
    }
    return { ok: true, message: `Membuka ${prof.specialLabel}...`, openShopId: prof.shopId };
  }
  if (npcId === 'elara') {
    if (rel.specialUsedToday) {
      return { ok: false, message: 'Elara: "Minum lagi besok ya, tubuhmu butuh waktu menyerap herbalnya."' };
    }
    rel.specialUsedToday = true;
    const derived = getDerivedStats(state);
    state.player.rp = Math.min(derived.maxRp, state.player.rp + 25);
    state.player.hp = Math.min(derived.maxHp, state.player.hp + 15);
    gainSkillExp(state.player, 'resistance', 5);
    return {
      ok: true,
      message: 'Elara menyeduhkan Teh Moonblossom (+15 HP & +25 RP)!'
    };
  }
  if (npcId === 'rowan') {
    if (rel.specialUsedToday) {
      return { ok: false, message: 'Kakek Rowan: "Semangatmu sudah cukup kuat hari ini, nak!"' };
    }
    rel.specialUsedToday = true;
    const derived = getDerivedStats(state);
    state.player.rp = Math.min(derived.maxRp, state.player.rp + 15);
    return {
      ok: true,
      message: 'Kakek Rowan berbagi kisah kuno dan doa ketenangan (+15 RP)!'
    };
  }
  // Pip
  const rumors = [
    'Pip: "Kalau menekan [F] dekat Sapi, Domba, Ayam, atau Kucing Oren, mereka bakal senang & beri hadiah harian!"',
    'Pip: "Di Reruntuhan Ruang 1 ada Peti Harta berisi Fireball Scroll di sisi utara ruangan!"',
    'Pip: "Kamu bisa beristirahat di Verdant Inn milik Kak Sera dengan 40G kalau kehabisan RP!"'
  ];
  return { ok: true, message: rumors[state.time.day % rumors.length] };
}
