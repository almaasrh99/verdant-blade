import { describe, expect, it } from 'vitest';
import { upgradeWeapon } from '../src/systems/CraftingSystem';
import { completeDailyQuest, ensureDailyQuestsForToday } from '../src/systems/DailyQuestSystem';
import { depositToShippingBin } from '../src/systems/EconomySystem';
import { plantSeedOnTile, useHoeOnTiles } from '../src/systems/FarmingSystem';
import { GameStore } from '../src/systems/GameState';
import {
  evaluateStoryProgress,
  getBossIntroStoryEvent,
  getChapterStoryEvent,
  getDungeonEntryStoryEvent,
  getGiftPreferenceTier,
  getHeroName,
  getHeroRankTitle,
  getNpcDialogueLine,
  getStoryProgressChecklist,
  giftNpcFromInventory,
  NPC_FAVORITE_GIFTS,
  NPC_PROFILES,
  PROLOGUE_PAGES,
  talkToNpc,
  triggerNpcSpecial
} from '../src/systems/StorySystem';
import { transitionToNextDay } from '../src/systems/TimeSystem';

describe('Story Progression & Town NPC Interactions', () => {
  it('advances story chapters from Chapter 1 through Chapter 5 Epilogue', () => {
    const store = new GameStore();
    expect(store.state.story?.chapter).toBe(1);

    // Chapter 1: plant a seed + talk to an NPC
    useHoeOnTiles(store.state, [{ x: 0, y: 0 }], 3);
    plantSeedOnTile(store.state, 0, 0, 'turnip_seed');
    const tRes = talkToNpc(store.state, 'mira', (id, q, lv) => store.addItem(id, q, lv));
    expect(tRes.storyAnnouncements.some((m) => m.includes('Bab 1 Selesai'))).toBe(true);
    expect(store.state.story?.chapter).toBe(2);

    // Chapter 2: upgrade a weapon + ship 2 items
    const swordSlotId = store.state.player.equippedGear.weaponSlotId!;
    upgradeWeapon(store.state, swordSlotId, 'iron_ore');
    store.addItem('turnip', 2, 1);
    const turnipSlot = store.state.inventory.find((s) => s.itemId === 'turnip')!;
    depositToShippingBin(store.state, turnipSlot.slotId, 2);

    const ch2Msgs = evaluateStoryProgress(store.state, (id, q, lv) => store.addItem(id, q, lv));
    expect(ch2Msgs.some((m) => m.includes('Bab 2 Selesai'))).toBe(true);
    expect(store.state.story?.chapter).toBe(3);

    // Chapter 3: clear dungeon_1 -> Chapter 4
    store.state.clearedRooms.push('dungeon_1');
    const ch3Msgs = evaluateStoryProgress(store.state, (id, q, lv) => store.addItem(id, q, lv));
    expect(ch3Msgs.some((m) => m.includes('Bab 3 Selesai'))).toBe(true);
    expect(store.state.story?.chapter).toBe(4);

    // Chapter 4: defeat Boss -> Chapter 5 Epilogue
    store.state.quests.bossDefeatedCount = 1;
    const ch4Msgs = evaluateStoryProgress(store.state, (id, q, lv) => store.addItem(id, q, lv));
    expect(ch4Msgs.some((m) => m.includes('BAB 4 SELESAI'))).toBe(true);
    expect(store.state.story?.chapter).toBe(5);
  });

  it('tracks NPC friendship, gifting, Elara daily tea, and daily reset', () => {
    const store = new GameStore();
    store.addItem('turnip', 2, 1);
    const giftRes = giftNpcFromInventory(store.state, 'elara', (sid) =>
      store.consumeOneFromSlot(sid)
    );
    expect(giftRes.ok).toBe(true);
    // Starter slot_7 is herb_potion (Loved by Elara: +35 on base 15 = 50)
    expect(store.state.npcRelations?.elara.points).toBe(50);
    expect(store.state.npcRelations?.elara.giftedToday).toBe(true);

    // Elara tea restores RP once per day
    store.state.player.rp = 40;
    const tea1 = triggerNpcSpecial(store.state, 'elara', (id, q, lv) => store.addItem(id, q, lv));
    expect(tea1.ok).toBe(true);
    expect(store.state.player.rp).toBe(65);
    const tea2 = triggerNpcSpecial(store.state, 'elara', (id, q, lv) => store.addItem(id, q, lv));
    expect(tea2.ok).toBe(false);

    // Next day resets daily flags
    transitionToNextDay(store.state, { fainted: false });
    expect(store.state.npcRelations?.elara.giftedToday).toBe(false);
    expect(store.state.npcRelations?.elara.specialUsedToday).toBe(false);
  });

  it('delivers 3-page illustrated world lore prologue, dynamic hero name, checklist & chapter-reactive NPC lines', () => {
    const store = new GameStore();
    expect(PROLOGUE_PAGES).toHaveLength(3);
    expect(PROLOGUE_PAGES.every((page) => page.art.startsWith('assets/art/lore_'))).toBe(true);
    expect(getHeroName(store.state)).toBe('Arel');
    store.state.player.heroName = 'Kaito';
    expect(getHeroName(store.state)).toBe('Kaito');
    expect(getHeroRankTitle(1)).toContain('Pewaris');

    const initialChecklist = getStoryProgressChecklist(store.state);
    expect(initialChecklist.every((c) => !c.done)).toBe(true);

    // Chapter 1 Mira dialogue uses hero custom name & context
    const miraCh1 = getNpcDialogueLine(store.state, 'mira', 0);
    expect(miraCh1).toContain('Kaito');
    expect(miraCh1).toContain('Cedric');

    // Completing Chapter 1 sub-steps reflects in checklist and story events
    useHoeOnTiles(store.state, [{ x: 0, y: 0 }], 3);
    plantSeedOnTile(store.state, 0, 0, 'turnip_seed');
    expect(getStoryProgressChecklist(store.state)[0].done).toBe(true);

    expect(getChapterStoryEvent(2, 'Kaito').title).toContain('Bab 2');
    expect(getDungeonEntryStoryEvent('Kaito').paragraphs.join(' ')).toContain('Monster Gate');
    expect(getBossIntroStoryEvent('Kaito').speakerName).toContain('Elder Bramble Warden');
    expect(Object.values(NPC_PROFILES).every((p) => p.avatarPath.endsWith('.jpg'))).toBe(true);
  });

  it('rewards Loved (+35), Liked (+25), and Neutral (+15) gift preferences and unlocks heart dialogues', () => {
    const store = new GameStore();
    store.addItem('strawberry', 1, 1); // Loved by Mira
    store.addItem('turnip', 1, 1); // Liked by Mira
    store.addItem('wood', 1, 1); // Neutral to Mira, material category allowed
    store.addItem('iron_ore', 1, 1); // Loved material by Garrick

    expect(getGiftPreferenceTier('mira', 'strawberry')).toBe('loved');
    expect(getGiftPreferenceTier('mira', 'turnip')).toBe('liked');
    expect(getGiftPreferenceTier('mira', 'wood')).toBe('neutral');
    expect(NPC_FAVORITE_GIFTS.garrick.loved).toContain('iron_ore');

    const strawSlot = store.state.inventory.find((s) => s.itemId === 'strawberry')!;
    const lovedRes = giftNpcFromInventory(
      store.state,
      'mira',
      (sid) => store.consumeOneFromSlot(sid),
      strawSlot.slotId
    );
    expect(lovedRes.ok).toBe(true);
    expect(lovedRes.tier).toBe('loved');
    expect(lovedRes.reaction).toBeTruthy();
    expect(store.state.npcRelations?.mira.points).toBe(55); // base 20 + 35 loved

    // Same day gifting Loved material (wood) to Bram & (iron_ore) to Garrick (+35 each)
    const woodSlot = store.state.inventory.find((s) => s.itemId === 'wood')!;
    const likedBram = giftNpcFromInventory(
      store.state,
      'bram',
      (sid) => store.consumeOneFromSlot(sid),
      woodSlot.slotId
    );
    expect(likedBram.ok).toBe(true);
    expect(likedBram.tier).toBe('loved');
    expect(store.state.npcRelations?.bram.points).toBe(50); // base 15 + 35

    const ironSlot = store.state.inventory.find((s) => s.itemId === 'iron_ore')!;
    const garrickRes = giftNpcFromInventory(
      store.state,
      'garrick',
      (sid) => store.consumeOneFromSlot(sid),
      ironSlot.slotId
    );
    expect(garrickRes.ok).toBe(true);
    expect(garrickRes.tier).toBe('loved');

    // Liked gift (+25) test on Pip (wind_feather is loved, farm_egg/turnip — let's use turnip on Mira next day, or moon_elixir? Let's test Liked turnip on Hana & Neutral herb_potion on Mira!)
    store.addItem('turnip', 2, 1);
    const turnipSlot = store.state.inventory.find((s) => s.itemId === 'turnip')!;
    const likedHana = giftNpcFromInventory(
      store.state,
      'hana',
      (sid) => store.consumeOneFromSlot(sid),
      turnipSlot.slotId
    );
    expect(likedHana.ok).toBe(true);
    expect(likedHana.tier).toBe('liked');
    expect(store.state.npcRelations?.hana.points).toBe(45); // base 20 + 25 liked

    // Neutral gift (+15) test on Mira next day
    transitionToNextDay(store.state, { fainted: false });
    const potSlot = store.state.inventory.find((s) => s.itemId === 'herb_potion')!;
    const neutralRes = giftNpcFromInventory(
      store.state,
      'mira',
      (sid) => store.consumeOneFromSlot(sid),
      potSlot.slotId
    );
    expect(neutralRes.ok).toBe(true);
    expect(neutralRes.tier).toBe('neutral');
    expect(store.state.npcRelations?.mira.points).toBe(70); // 55 + 15 neutral

    // Heart milestone dialogues at >=60 and >=80 points
    store.state.npcRelations!.mira.points = 65;
    expect(getNpcDialogueLine(store.state, 'mira', 1)).toContain('Akrab');
    store.state.npcRelations!.mira.points = 85;
    expect(getNpcDialogueLine(store.state, 'mira', 0)).toContain('Sahabat Erat');
  });

  it('generates 3 daily village quests, validates bag supply, grants Gold & ♥ rewards, and refreshes next day', () => {
    const store = new GameStore();
    const board = ensureDailyQuestsForToday(store.state);
    expect(board.generatedDay).toBe(1);
    expect(board.quests).toHaveLength(3);
    expect(new Set(board.quests.map((q) => q.npcId)).size).toBe(3);

    // Pick first quest and verify missing item fails cleanly
    const q1 = board.quests[0];
    store.state.inventory = store.state.inventory.filter((s) => s.itemId !== q1.targetItemId);
    const failRes = completeDailyQuest(store.state, q1.questId, (sid) => store.consumeOneFromSlot(sid));
    expect(failRes.ok).toBe(false);

    // Add exact required items, claim reward, and verify gold + friendship increment
    store.addItem(q1.targetItemId, q1.requiredQty, 1);
    const prevGold = store.state.player.gold;
    const prevPts = store.state.npcRelations?.[q1.npcId]?.points ?? 0;
    const okRes = completeDailyQuest(store.state, q1.questId, (sid) => store.consumeOneFromSlot(sid));
    expect(okRes.ok).toBe(true);
    expect(q1.completed).toBe(true);
    expect(store.state.player.gold).toBe(prevGold + q1.rewardGold);
    expect(store.state.npcRelations?.[q1.npcId].points).toBe(Math.min(100, prevPts + q1.rewardFriendship));

    // Double claim rejected
    expect(completeDailyQuest(store.state, q1.questId, (sid) => store.consumeOneFromSlot(sid)).ok).toBe(false);

    // Next day resets and regenerates Day 2 quests
    transitionToNextDay(store.state, { fainted: false });
    const day2Board = ensureDailyQuestsForToday(store.state);
    expect(day2Board.generatedDay).toBe(2);
    expect(day2Board.quests).toHaveLength(3);
    expect(day2Board.quests.every((q) => !q.completed)).toBe(true);
  });
});
