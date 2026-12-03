import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { ACTIVE_SKILLS, ITEMS } from '../data/items';
import { craftRecipe, upgradeWeapon } from '../systems/CraftingSystem';
import { completeDailyQuest, ensureDailyQuestsForToday } from '../systems/DailyQuestSystem';
import { buyShopItem, depositToShippingBin, INN_REST_FEE_GOLD, restAtInn } from '../systems/EconomySystem';
import { gameStore } from '../systems/GameState';
import { getDerivedStats } from '../systems/SkillSystem';
import {
  ensureStoryAndRelations,
  getHeroName,
  getHeroRankTitle,
  getStoryBannerText,
  getStoryProgressChecklist,
  giftNpcFromInventory,
  PROLOGUE_PAGES,
  triggerNpcSpecial
} from '../systems/StorySystem';
import { formatGameClock, SEASON_LABELS, WEATHER_LABELS } from '../systems/TimeSystem';
import { ActiveSkillId, NpcId, ZoneId } from '../types/game';
import { MenuFilterState, renderMainMenuContent } from '../ui/MenuPanels';
import { ForgeSelectionState, renderStationModal } from '../ui/StationModals';
import { escapeHtml, iconStyle, renderIconHtml, UI_CSS } from '../ui/UiStyles';
import { MenuTab, ModalType, ToastMessage, uiBridge, worldEvents } from '../world/WorldEvents';

export class UIScene extends Phaser.Scene {
  private rootEl!: HTMLElement;
  private toasts: ToastMessage[] = [];
  private toastId = 1;
  private menuFilter: MenuFilterState = { category: 'all', selectedSlotId: null };
  private forgeSel: ForgeSelectionState = { weaponSlotId: null, materialId: null };
  private storyCollapsed = false;
  private lastRenderSignature = '';

  constructor() {
    super('UIScene');
  }

  private getLocationLabel(zone: ZoneId, px: number, py: number): string {
    if (zone === 'house') return 'Rumah & Bengkel';
    if (zone === 'inn') return 'Verdant Inn (Interior)';
    if (zone === 'wild_forest') {
      const tx = Math.floor(px / 16);
      if (tx <= 16 && Math.floor(py / 16) <= 14) return 'Hutan Rimba · Pos Kael';
      if (tx >= 32) return 'Hutan Rimba · Mulut Gua';
      return 'Hutan Rimba Verdant';
    }
    if (zone === 'highland_peaks') {
      const ty = Math.floor(py / 16);
      if (ty <= 10) return 'Puncak Kristal Bersalju';
      if (ty <= 18) return 'Pegunungan · Pos Torin';
      return 'Kaki Pegunungan Puncak Kristal';
    }
    if (zone === 'forest_dungeon_1') return 'Sarang Rimba Kuno — Lantai 1';
    if (zone === 'forest_dungeon_2') return 'Sarang Rimba Kuno — Lantai 2';
    if (zone === 'forest_dungeon_boss') return 'Sarang Rimba Kuno — Tahta Alpha';
    if (zone === 'dungeon_1') return 'Reruntuhan Ruang 1';
    if (zone === 'dungeon_2') return 'Reruntuhan Ruang 2';
    if (zone === 'dungeon_3') return 'Reruntuhan Ruang 3';
    if (zone === 'dungeon_boss') return 'Boss Arena';
    const tx = Math.floor(px / 16);
    const ty = Math.floor(py / 16);
    if (tx <= 17 && ty <= 19) return 'Rumah & Kebun';
    if (tx <= 17 && ty >= 20) return 'Verdant Ranch';
    if (tx >= 18 && tx <= 41 && ty <= 18) return 'Alun-Alun Kota';
    if (tx >= 39 && ty >= 22) return 'Danau & Dermaga';
    if (tx >= 42 && ty <= 21) return 'Hutan Reruntuhan';
    return 'Taman Selatan';
  }

  private focusGameCanvas(): void {
    (document.activeElement as HTMLElement | null)?.blur?.();
    const canvas = document.querySelector('canvas') as HTMLElement | null;
    canvas?.focus?.();
  }

  private syncHeroNameFromInput(): void {
    const inp = document.getElementById('vb-hero-name-input') as HTMLInputElement | null;
    if (inp) {
      const trimmed = inp.value.trim();
      gameStore.state.player.heroName = trimmed.length > 0 ? trimmed.slice(0, 16) : 'Arel';
    }
  }

  private startCutsceneFromPrologue(): void {
    this.syncHeroNameFromInput();
    uiBridge.prologuePage = 0;
    this.focusGameCanvas();
    worldEvents.emit('start_opening_cutscene');
  }

  private finishPrologue(): void {
    this.syncHeroNameFromInput();
    const { story } = ensureStoryAndRelations(gameStore.state);
    story.introShown = true;
    uiBridge.activeModal = null;
    uiBridge.prologuePage = 0;
    uiBridge.cutsceneCaption = null;
    this.focusGameCanvas();
    this.render(true);
    const hero = getHeroName(gameStore.state);
    const st = getStoryBannerText(gameStore.state);
    this.pushToast(`Intro dilewati — Selamat pulang, ${hero}! ${st.title} dimulai.`, 'success');
  }

  private closeModalToGame(): void {
    if (uiBridge.pendingStoryEvent && uiBridge.activeModal !== 'story_event') {
      uiBridge.storyEvent = uiBridge.pendingStoryEvent;
      uiBridge.pendingStoryEvent = null;
      uiBridge.activeModal = 'story_event';
      this.render(true);
      return;
    }
    uiBridge.activeModal = null;
    uiBridge.storyEvent = null;
    uiBridge.giftReactionText = null;
    this.focusGameCanvas();
    this.render(true);
  }

  create(): void {
    const uiRoot = document.getElementById('ui-root');
    if (!uiRoot) return;
    uiRoot.innerHTML = `<style>${UI_CSS}</style><div id="vb-hud-host" style="position:relative;width:100%;height:100%;"></div>`;
    this.rootEl = document.getElementById('vb-hud-host')!;

    const onRootClick = (e: Event) => this.handleUiClick(e);
    const onRootInput = (e: Event) => {
      const target = e.target as HTMLInputElement | null;
      if (target?.id === 'vb-hero-name-input') {
        const val = target.value.trim();
        gameStore.state.player.heroName = val.length > 0 ? val.slice(0, 16) : 'Arel';
      }
    };
    const onWindowKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Enter') return;
      if (uiBridge.activeModal === 'prologue') {
        e.preventDefault();
        if (uiBridge.prologuePage < PROLOGUE_PAGES.length - 1) {
          uiBridge.prologuePage += 1;
          soundManager.playSfx('coin', 0.15);
          this.render(true);
        } else {
          this.startCutsceneFromPrologue();
          soundManager.playSfx('levelup', 0.3);
        }
      } else if (uiBridge.activeModal === 'cutscene') {
        e.preventDefault();
        soundManager.playSfx('coin', 0.15);
        worldEvents.emit('advance_cutscene_beat');
      } else if (uiBridge.activeModal === 'story_event') {
        e.preventDefault();
        soundManager.playSfx('coin', 0.15);
        this.closeModalToGame();
      }
    };

    this.rootEl.addEventListener('click', onRootClick);
    this.rootEl.addEventListener('input', onRootInput);
    window.addEventListener('keydown', onWindowKeyDown);

    const isTypingInInput = () =>
      (document.activeElement as HTMLElement | null)?.tagName === 'INPUT';

    const tabKey = this.input.keyboard!.addKey('TAB', false);
    const iKey = this.input.keyboard!.addKey('I', false);
    const escKey = this.input.keyboard!.addKey('ESC', false);

    tabKey.on('down', (ev: KeyboardEvent) => {
      if (
        isTypingInInput() ||
        uiBridge.activeModal === 'prologue' ||
        uiBridge.activeModal === 'cutscene' ||
        uiBridge.activeModal === 'story_event'
      ) {
        return;
      }
      ev.preventDefault();
      this.toggleMainMenu();
    });
    iKey.on('down', () => {
      if (
        isTypingInInput() ||
        uiBridge.activeModal === 'prologue' ||
        uiBridge.activeModal === 'cutscene' ||
        uiBridge.activeModal === 'story_event'
      ) {
        return;
      }
      this.toggleMainMenu();
    });
    escKey.on('down', () => {
      if (isTypingInInput()) {
        (document.activeElement as HTMLElement | null)?.blur?.();
        return;
      }
      if (uiBridge.activeModal === 'prologue') {
        this.finishPrologue();
        return;
      }
      if (uiBridge.activeModal === 'cutscene') {
        worldEvents.emit('skip_cutscene');
        this.focusGameCanvas();
        return;
      }
      if (uiBridge.activeModal) {
        this.closeModalToGame();
      } else {
        this.toggleMainMenu();
      }
    });

    const unsubRefresh = worldEvents.on('hud_refresh', () => this.render(false));
    const unsubModal = worldEvents.on<ModalType>('open_modal', (m) => {
      uiBridge.activeModal = m;
      this.render(true);
    });
    const unsubStoryEv = worldEvents.on<typeof uiBridge.storyEvent>('story_event', (ev) => {
      if (!ev) return;
      uiBridge.storyEvent = ev;
      uiBridge.activeModal = 'story_event';
      this.render(true);
    });
    const unsubToast = worldEvents.on<{ text: string; tone?: ToastMessage['tone'] }>('toast', (payload) => {
      this.pushToast(payload.text, payload.tone ?? 'info');
    });

    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      this.rootEl.removeEventListener('click', onRootClick);
      this.rootEl.removeEventListener('input', onRootInput);
      window.removeEventListener('keydown', onWindowKeyDown);
      unsubRefresh();
      unsubModal();
      unsubStoryEv();
      unsubToast();
    });

    this.render(true);
  }

  private toggleMainMenu(): void {
    uiBridge.activeModal = uiBridge.activeModal === 'menu' ? null : 'menu';
    if (!uiBridge.activeModal) this.focusGameCanvas();
    this.render(true);
  }

  private pushToast(text: string, tone: ToastMessage['tone']): void {
    const id = this.toastId++;
    this.toasts.push({ id, text, tone });
    if (this.toasts.length > 4) this.toasts.shift();
    this.render(true);
    window.setTimeout(() => {
      this.toasts = this.toasts.filter((t) => t.id !== id);
      this.render(true);
    }, 3200);
  }

  private handleUiClick(e: Event): void {
    const target = (e.target as HTMLElement).closest('[data-qb-idx],[data-skill-idx],[data-action],[data-tab],[data-cat],[data-select-slot],[data-equip-slot],[data-use-slot],[data-bind-skill],[data-ship-one],[data-ship-all],[data-buy-item],[data-inn-rest],[data-craft-recipe],[data-upg-wpn],[data-upg-mat],[data-do-upgrade],[data-bed-action],[data-npc-next],[data-npc-gift],[data-npc-special],[data-claim-daily-quest],[data-prologue-next],[data-prologue-prev],[data-prologue-skip],[data-prologue-finish],[data-prologue-scene],[data-cutscene-skip],[data-cutscene-next]') as HTMLElement | null;
    if (!target) return;
    if (target.tagName !== 'INPUT') {
      (document.activeElement as HTMLElement | null)?.blur?.();
    }

    const { dataset } = target;
    if (dataset.prologueNext) {
      uiBridge.prologuePage = Math.min(PROLOGUE_PAGES.length - 1, uiBridge.prologuePage + 1);
      soundManager.playSfx('coin', 0.15);
      this.render(true);
      return;
    }
    if (dataset.prologuePrev) {
      this.syncHeroNameFromInput();
      uiBridge.prologuePage = Math.max(0, uiBridge.prologuePage - 1);
      soundManager.playSfx('coin', 0.15);
      this.render(true);
      return;
    }
    if (dataset.prologueScene) {
      soundManager.playSfx('levelup', 0.25);
      this.startCutsceneFromPrologue();
      return;
    }
    if (dataset.cutsceneSkip) {
      soundManager.playSfx('coin', 0.2);
      worldEvents.emit('skip_cutscene');
      this.focusGameCanvas();
      return;
    }
    if (dataset.cutsceneNext) {
      soundManager.playSfx('coin', 0.15);
      worldEvents.emit('advance_cutscene_beat');
      return;
    }
    if (dataset.prologueSkip || dataset.prologueFinish) {
      soundManager.playSfx('levelup', 0.3);
      this.finishPrologue();
      return;
    }
    if (dataset.action === 'open_journal') {
      uiBridge.activeModal = 'notice_board';
      soundManager.playSfx('coin', 0.15);
      this.render(true);
      return;
    }
    if (dataset.qbIdx !== undefined) {
      gameStore.state.selectedQuickbarIndex = Number(dataset.qbIdx);
      this.render(true);
      return;
    }
    if (dataset.skillIdx !== undefined) {
      worldEvents.emit('cast_skill', Number(dataset.skillIdx));
      return;
    }
    if (dataset.action === 'menu') {
      this.toggleMainMenu();
      return;
    }
    if (dataset.action === 'mute') {
      soundManager.toggleMute();
      this.render(true);
      return;
    }
    if (dataset.action === 'toggle_story') {
      this.storyCollapsed = !this.storyCollapsed;
      this.render(true);
      return;
    }
    if (dataset.action === 'close_modal') {
      this.closeModalToGame();
      return;
    }
    if (dataset.tab) {
      uiBridge.activeMenuTab = dataset.tab as MenuTab;
      this.render(true);
      return;
    }
    if (dataset.cat) {
      this.menuFilter.category = dataset.cat as MenuFilterState['category'];
      this.render(true);
      return;
    }
    if (dataset.selectSlot) {
      this.menuFilter.selectedSlotId = dataset.selectSlot;
      this.render(true);
      return;
    }
    if (dataset.equipSlot) {
      const msg = gameStore.equipSlot(dataset.equipSlot);
      soundManager.playSfx('coin', 0.25);
      this.pushToast(msg, 'info');
      this.render(true);
      return;
    }
    if (dataset.useSlot) {
      const res = gameStore.consumeSlot(dataset.useSlot);
      if (res.ok) soundManager.playSfx('heal');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      this.render(true);
      return;
    }
    if (dataset.bindSkill) {
      const [skillId, idxStr] = dataset.bindSkill.split(':');
      const idx = Number(idxStr);
      const eq = gameStore.state.player.equippedActiveSkills;
      for (let i = 0; i < eq.length; i++) {
        if (eq[i] === skillId) eq[i] = null;
      }
      eq[idx] = skillId as ActiveSkillId;
      this.pushToast(`Skill dipasang ke slot ${['Q', 'E', 'R', 'T'][idx]}.`, 'info');
      this.render(true);
      return;
    }
    if (dataset.shipOne || dataset.shipAll) {
      const slotId = (dataset.shipOne ?? dataset.shipAll)!;
      const slot = gameStore.state.inventory.find((s) => s.slotId === slotId);
      const qty = dataset.shipAll && slot ? slot.quantity : 1;
      const res = depositToShippingBin(gameStore.state, slotId, qty);
      if (res.ok) soundManager.playSfx('coin');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      if (res.unlockedQuest) this.pushToast(res.unlockedQuest, 'success');
      worldEvents.emit('story_check');
      this.render(true);
      return;
    }
    if (dataset.buyItem) {
      const [itemId, qtyStr] = dataset.buyItem.split(':');
      const res = buyShopItem(
        gameStore.state,
        itemId,
        Number(qtyStr),
        (id, q, lv) => gameStore.addItem(id, q, lv),
        uiBridge.activeShopId
      );
      if (res.ok) soundManager.playSfx('coin');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      this.render(true);
      return;
    }
    if (dataset.innRest) {
      const stats = getDerivedStats(gameStore.state);
      if (dataset.innRest === 'sleep') {
        if (gameStore.state.player.gold < INN_REST_FEE_GOLD) {
          soundManager.playSfx('alert');
          this.pushToast(`Gold tidak cukup untuk menginap (butuh ${INN_REST_FEE_GOLD}G).`, 'warn');
          return;
        }
        gameStore.state.player.gold -= INN_REST_FEE_GOLD;
        soundManager.playSfx('heal');
        uiBridge.activeModal = null;
        this.render(true);
        worldEvents.emit('sleep_now');
        return;
      }
      const res = restAtInn(gameStore.state, stats.maxHp, stats.maxRp);
      soundManager.playSfx(res.ok ? 'heal' : 'alert');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      this.render(true);
      return;
    }
    if (dataset.craftRecipe) {
      const res = craftRecipe(gameStore.state, dataset.craftRecipe, (id, q, lv) =>
        gameStore.addItem(id, q, lv)
      );
      soundManager.playSfx(res.succeeded ? 'forge' : 'alert');
      this.pushToast(res.message, res.succeeded ? 'success' : 'warn');
      worldEvents.emit('story_check');
      this.render(true);
      return;
    }
    if (dataset.upgWpn) {
      this.forgeSel.weaponSlotId = dataset.upgWpn;
      this.render(true);
      return;
    }
    if (dataset.upgMat) {
      this.forgeSel.materialId = dataset.upgMat;
      this.render(true);
      return;
    }
    if (dataset.doUpgrade) {
      const [wpnSlotId, matId] = dataset.doUpgrade.split(':');
      const res = upgradeWeapon(gameStore.state, wpnSlotId, matId);
      soundManager.playSfx(res.ok ? 'forge' : 'alert');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      worldEvents.emit('story_check');
      this.render(true);
      return;
    }
    if (dataset.npcNext) {
      uiBridge.dialogueLineIndex += 1;
      uiBridge.giftReactionText = null;
      soundManager.playSfx('coin', 0.15);
      this.render(true);
      return;
    }
    if (dataset.npcGift) {
      const [npcRaw, slotId] = dataset.npcGift.split(':');
      const npcId = npcRaw as NpcId;
      const res = giftNpcFromInventory(
        gameStore.state,
        npcId,
        (sid) => gameStore.consumeOneFromSlot(sid),
        slotId
      );
      uiBridge.giftReactionText = res.reaction ?? null;
      soundManager.playSfx(res.ok ? 'harvest' : 'alert');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      this.render(true);
      return;
    }
    if (dataset.claimDailyQuest) {
      const res = completeDailyQuest(gameStore.state, dataset.claimDailyQuest, (sid) =>
        gameStore.consumeOneFromSlot(sid)
      );
      soundManager.playSfx(res.ok ? 'harvest' : 'alert');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      this.render(true);
      return;
    }
    if (dataset.npcSpecial) {
      const npcId = dataset.npcSpecial as NpcId;
      const res = triggerNpcSpecial(gameStore.state, npcId, (id, q, lv) =>
        gameStore.addItem(id, q, lv)
      );
      if (res.openShopId) {
        uiBridge.activeShopId = res.openShopId;
        uiBridge.activeModal = 'shop';
        soundManager.playSfx('coin', 0.25);
        this.pushToast(res.message, 'info');
        this.render(true);
        return;
      }
      soundManager.playSfx(res.ok ? 'heal' : 'alert');
      this.pushToast(res.message, res.ok ? 'success' : 'warn');
      this.render(true);
      return;
    }
    if (dataset.bedAction) {
      if (dataset.bedAction === 'save') {
        gameStore.saveGame();
        soundManager.playSfx('coin');
        this.pushToast('Progress tersimpan di Buku Harian!', 'success');
      } else {
        uiBridge.activeModal = null;
        this.render(true);
        worldEvents.emit('sleep_now');
      }
    }
  }

  private render(force: boolean): void {
    const state = gameStore.state;
    const stats = getDerivedStats(state);
    const sig = JSON.stringify({
      hp: Math.floor(state.player.hp),
      maxHp: stats.maxHp,
      rp: Math.floor(state.player.rp),
      maxRp: stats.maxRp,
      lv: state.player.level,
      gold: state.player.gold,
      clock: Math.floor(state.time.minutesOfDay),
      day: state.time.day,
      season: state.time.season,
      weather: state.time.weather,
      qb: state.selectedQuickbarIndex,
      qIds: state.quickbarSlotIds,
      invQty: state.inventory.reduce((sum, s) => sum + s.quantity, 0),
      shipLen: state.pendingShipping.length,
      modal: uiBridge.activeModal,
      tab: uiBridge.activeMenuTab,
      npc: uiBridge.activeNpcId,
      shop: uiBridge.activeShopId,
      dline: uiBridge.dialogueLineIndex,
      giftReact: uiBridge.giftReactionText,
      dq:
        uiBridge.activeModal === 'notice_board'
          ? ensureDailyQuestsForToday(state).quests.map((q) => q.completed)
          : null,
      npcLocs:
        uiBridge.activeModal === 'menu' && uiBridge.activeMenuTab === 'map'
          ? Object.values(uiBridge.npcLocations).map(
              (v) => `${v?.id}:${v?.zone}:${Math.round(v?.tx ?? 0)},${Math.round(v?.ty ?? 0)}`
            )
          : null,
      ppage: uiBridge.prologuePage,
      cut: uiBridge.cutsceneCaption ? `${uiBridge.cutsceneCaption.beatIndex}:${uiBridge.cutsceneCaption.text}` : null,
      sev: uiBridge.storyEvent?.title ?? null,
      hero: getHeroName(state),
      chap: state.story?.chapter ?? 1,
      chk: getStoryProgressChecklist(state).map((c) => c.done),
      zone: uiBridge.currentZone,
      loc: this.getLocationLabel(uiBridge.currentZone, state.playerPos.x, state.playerPos.y),
      prompt: uiBridge.nearbyPrompt,
      boss: uiBridge.bossHud,
      cds: Object.values(uiBridge.skillCooldowns).map((c) => Math.ceil(c)),
      buffs: state.player.activeBuffs.map((b) => Math.ceil(b.remainingSec)),
      toasts: this.toasts.length,
      muted: soundManager.muted,
      storyCol: this.storyCollapsed
    });

    if (!force && sig === this.lastRenderSignature) return;
    this.lastRenderSignature = sig;

    const hpPct = Math.max(0, Math.min(100, Math.round((state.player.hp / stats.maxHp) * 100)));
    const rpPct = Math.max(0, Math.min(100, Math.round((state.player.rp / stats.maxRp) * 100)));
    const lowRp = stats.maxRp > 0 && state.player.rp / stats.maxRp < 0.15;
    const pendingShip = state.pendingShipping.reduce((a, b) => a + b.totalValue, 0);
    const weatherIcon = state.time.weather === 'rainy' ? '🌧️' : state.time.weather === 'windy' ? '💨' : '☀️';
    const activeSlot = gameStore.getSelectedQuickbarSlot();
    const activeItemName = activeSlot ? ITEMS[activeSlot.itemId]?.name : null;
    const heroName = getHeroName(state);
    const { story } = ensureStoryAndRelations(state);
    const rankTitle = getHeroRankTitle(story.chapter);
    const st = getStoryBannerText(state);
    const checklist = getStoryProgressChecklist(state);
    const locLabel = this.getLocationLabel(uiBridge.currentZone, state.playerPos.x, state.playerPos.y);

    if (uiBridge.activeModal === 'cutscene' && uiBridge.cutsceneCaption) {
      const cap = uiBridge.cutsceneCaption;
      this.rootEl.innerHTML = `
        <div class="vb-cinema-top">
          <div style="display:flex;align-items:center;gap:10px;">
            <span style="background:linear-gradient(180deg,#2f855a,#1f5e3b);border:1px solid #8ae0a8;border-radius:4px;padding:2px 8px;font-size:11.5px;font-weight:800;color:#fff6e5;">🎬 ADEGAN CERITA (${cap.beatIndex}/${cap.totalBeats})</span>
            <span style="font-size:13.5px;font-weight:800;color:#fef08a;">${escapeHtml(cap.sceneTitle)}</span>
            <span style="font-size:11.5px;color:#cbb89d;">· Interaksi Otomatis</span>
          </div>
          <button class="vb-btn vb-btn-amber" data-cutscene-skip="1" style="padding:5px 14px;font-size:12.5px;">⏭ Lewati Scene (Skip)</button>
        </div>

        <div class="vb-cinema-bottom">
          <div class="vb-panel" style="width:min(820px,94vw);padding:12px 16px;display:flex;gap:14px;align-items:center;border-color:#d6a868;">
            <img src="${cap.speakerAvatar}" alt="${escapeHtml(cap.speakerName)}" style="width:84px;height:84px;border-radius:8px;border:2px solid #d6a868;object-fit:cover;image-rendering:pixelated;flex-shrink:0;background:#1a110c;" />
            <div style="flex:1;min-width:0;">
              <div style="display:flex;align-items:baseline;gap:10px;margin-bottom:5px;flex-wrap:wrap;">
                <span style="font-size:17px;font-weight:800;color:#fef08a;">${escapeHtml(cap.speakerName)}</span>
                <span style="font-size:12px;color:#8ae0a8;font-weight:700;">${escapeHtml(cap.speakerRole)}</span>
              </div>
              <div style="font-size:14.5px;line-height:1.55;color:#fff8ea;">${escapeHtml(cap.text)}</div>
            </div>
            <div style="display:flex;flex-direction:column;gap:6px;flex-shrink:0;">
              <button class="vb-btn vb-btn-sec" data-cutscene-next="1" style="padding:6px 12px;font-size:12px;white-space:nowrap;">Berikutnya ▸</button>
            </div>
          </div>
        </div>
      `;
      return;
    }

    this.rootEl.innerHTML = `
      ${lowRp ? '<div class="vb-vignette"></div>' : ''}

      <!-- TOP-LEFT HUD COLUMN (Zero overlap: Portrait Card + Dynamic Story Objective Tracker) -->
      <div style="position:absolute;top:12px;left:12px;width:316px;display:flex;flex-direction:column;gap:8px;pointer-events:none;">
        <div class="vb-panel interactive" style="padding:10px 12px;">
          <div style="display:flex;gap:11px;align-items:center;">
            <div style="position:relative;flex-shrink:0;">
              <img src="assets/art/avatar_player.jpg" alt="${escapeHtml(heroName)}" style="width:62px;height:62px;border-radius:7px;border:2px solid #d6a868;object-fit:cover;display:block;background:#1a110c;box-shadow:0 3px 8px rgba(0,0,0,0.6);" />
              <span style="position:absolute;bottom:-5px;right:-5px;background:linear-gradient(180deg,#3c9b64,#245c3a);border:1.5px solid #f6e05e;border-radius:999px;padding:1px 6px;font-size:11px;font-weight:800;color:#fffdf7;">Lv.${state.player.level}</span>
            </div>
            <div style="flex:1;min-width:0;">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
                <span style="font-size:13.5px;font-weight:800;color:#fef08a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(heroName)}</span>
                ${
                  lowRp
                    ? '<span style="font-size:11px;font-weight:800;color:#feb2b2;background:#742a2a;padding:1px 6px;border-radius:4px;">RP RENDAH!</span>'
                    : `<span style="font-size:11px;font-weight:700;color:#e6d5bc;">ATK ${stats.atk} · DEF ${stats.def}</span>`
                }
              </div>
              <div style="font-size:11px;color:#8ae0a8;font-weight:700;margin-bottom:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(rankTitle)}</div>
              <div class="vb-bar-wrap" style="margin-bottom:5px;">
                <div class="vb-bar-gloss" style="width:${hpPct}%;background:linear-gradient(90deg,#9b2c2c,#f56565);"></div>
                <div class="vb-bar-label"><span>HP</span><span class="vb-mono">${Math.ceil(state.player.hp)}/${stats.maxHp}</span></div>
              </div>
              <div class="vb-bar-wrap">
                <div class="vb-bar-gloss" style="width:${rpPct}%;background:linear-gradient(90deg,#2b6cb0,#38bdf8);"></div>
                <div class="vb-bar-label"><span>RP</span><span class="vb-mono">${Math.ceil(state.player.rp)}/${stats.maxRp}</span></div>
              </div>
            </div>
          </div>
          ${
            state.player.activeBuffs.length > 0
              ? `<div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:8px;">
                  ${state.player.activeBuffs
                    .map(
                      (b) => `<span style="background:linear-gradient(180deg,#2f855a,#22543d);border:1px solid #8ae0a8;font-size:11px;font-weight:700;padding:2px 7px;border-radius:4px;">${escapeHtml(b.label)} ${Math.ceil(b.remainingSec)}s</span>`
                    )
                    .join('')}
                </div>`
              : ''
          }
        </div>

        <div class="vb-panel interactive" style="padding:7px 10px;border-color:#9c7444;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
            <span style="font-size:12px;font-weight:800;color:#8ae0a8;cursor:pointer;" data-action="open_journal" title="Buka Jurnal Kisah">📖 ${escapeHtml(st.title)}</span>
            <div style="display:flex;gap:4px;">
              <button class="vb-btn vb-btn-sec" data-action="open_journal" style="padding:1px 6px;font-size:10.5px;line-height:1.25;">Kisah</button>
              <button class="vb-btn vb-btn-sec" data-action="toggle_story" style="padding:1px 7px;font-size:11px;line-height:1.2;">${this.storyCollapsed ? '+' : '−'}</button>
            </div>
          </div>
          ${
            this.storyCollapsed
              ? ''
              : `<div style="font-size:11.5px;color:#f7efe2;line-height:1.38;margin-top:4px;">${escapeHtml(st.objective)}</div>
                 <div style="margin-top:4px;padding-top:4px;border-top:1px solid rgba(184,139,82,0.28);display:flex;flex-direction:column;gap:2px;">
                   ${checklist
                     .map(
                       (c) => `<div style="font-size:11px;color:${c.done ? '#8ae0a8' : '#e6d5bc'};font-weight:${c.done ? '700' : '600'};">${c.done ? '☑' : '☐'} ${escapeHtml(c.label)}</div>`
                     )
                     .join('')}
                 </div>`
          }
        </div>
      </div>

      <!-- BOSS BAR (Top-Center when active) -->
      ${
        uiBridge.bossHud
          ? `<div class="vb-panel" style="position:absolute;top:12px;left:50%;transform:translateX(-50%);width:430px;padding:10px 14px;border-color:#e53e3e;display:flex;align-items:center;gap:12px;">
              <img src="assets/art/avatar_boss.jpg" alt="Boss" style="width:50px;height:50px;border-radius:6px;border:2px solid #fc8181;object-fit:cover;flex-shrink:0;" />
              <div style="flex:1;">
                <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:800;margin-bottom:5px;">
                  <span style="color:#feb2b2;">${uiBridge.bossHud.name}</span>
                  <span style="color:#fef08a;background:#742a2a;padding:1px 7px;border-radius:4px;">FASE ${uiBridge.bossHud.phase}</span>
                </div>
                <div class="vb-bar-wrap" style="height:17px;">
                  <div class="vb-bar-gloss" style="width:${Math.max(0, Math.round((uiBridge.bossHud.hp / uiBridge.bossHud.maxHp) * 100))}%;background:linear-gradient(90deg,#9b2c2c,#ed8936);"></div>
                  <div class="vb-bar-label"><span>BOSS HP</span><span class="vb-mono">${Math.ceil(uiBridge.bossHud.hp)} / ${uiBridge.bossHud.maxHp}</span></div>
                </div>
              </div>
            </div>`
          : ''
      }

      <!-- TOP-RIGHT HUD (Clock, Day, District, Weather, Gold) -->
      <div class="vb-panel interactive" style="position:absolute;top:12px;right:12px;padding:10px 12px;min-width:244px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
          <span class="vb-mono" style="font-size:18px;font-weight:800;color:#fef08a;">${formatGameClock(state.time.minutesOfDay)}</span>
          <span style="font-size:13px;font-weight:700;color:#fff6e5;">Hari ${state.time.day} · ${SEASON_LABELS[state.time.season]}</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;font-size:12.5px;margin-top:4px;padding-top:4px;border-top:1px solid rgba(184,139,82,0.35);gap:8px;">
          <span style="color:#f3e6cf;">${weatherIcon} ${WEATHER_LABELS[state.time.weather]}</span>
          <span class="vb-mono" style="color:#f6e05e;font-weight:800;font-size:14px;">🪙 ${state.player.gold} G</span>
        </div>
        <div style="font-size:11.5px;color:#8ae0a8;font-weight:700;margin-top:3px;">📍 ${escapeHtml(locLabel)}</div>
        ${pendingShip > 0 ? `<div style="font-size:11px;color:#8ae0a8;text-align:right;margin-top:2px;font-weight:700;">Shipping 08:00: +${pendingShip} G</div>` : ''}
        <div style="display:flex;gap:6px;margin-top:7px;">
          <button class="vb-btn vb-btn-amber" data-action="menu" style="flex:1;padding:5px 10px;font-size:12px;">Menu [Tab]</button>
          <button class="vb-btn vb-btn-sec" data-action="mute" style="padding:5px 10px;font-size:13px;" title="Suara">${soundManager.muted ? '🔇' : '🔊'}</button>
        </div>
      </div>

      <!-- TOAST NOTIFICATIONS -->
      <div style="position:absolute;top:150px;right:12px;display:flex;flex-direction:column;gap:6px;width:300px;pointer-events:none;">
        ${this.toasts
          .map((t) => {
            const border =
              t.tone === 'success' ? '#68d391' : t.tone === 'warn' ? '#f6e05e' : t.tone === 'danger' ? '#fc8181' : '#63b3ed';
            return `<div class="vb-panel" style="padding:8px 11px;font-size:13px;font-weight:700;line-height:1.35;border-left:5px solid ${border};">${escapeHtml(t.text)}</div>`;
          })
          .join('')}
      </div>

      <!-- CONTEXT PROMPT / ACTIVE ITEM NAMEPLATE -->
      ${
        uiBridge.nearbyPrompt || activeItemName
          ? `<div class="vb-panel" style="position:absolute;bottom:84px;left:50%;transform:translateX(-50%);padding:5px 14px;font-size:13px;font-weight:700;color:${uiBridge.nearbyPrompt ? '#fef08a' : '#f3e6cf'};border-color:${uiBridge.nearbyPrompt ? '#f6e05e' : '#9c7444'};white-space:nowrap;">
              ${escapeHtml(uiBridge.nearbyPrompt ?? `Aktif: ${activeItemName}`)}
            </div>`
          : ''
      }

      <!-- BOTTOM-CENTER QUICKBAR & ACTIVE SKILLS -->
      <div style="position:absolute;bottom:12px;left:50%;transform:translateX(-50%);display:flex;align-items:flex-end;gap:12px;">
        <div class="vb-panel interactive" style="display:flex;gap:5px;padding:6px;">
          ${state.quickbarSlotIds
            .map((slotId, idx) => {
              const slot = slotId ? state.inventory.find((s) => s.slotId === slotId) : undefined;
              const item = slot ? ITEMS[slot.itemId] : undefined;
              const inst = slot?.weaponInstanceId ? state.weaponInstances[slot.weaponInstanceId] : undefined;
              const isSelected = state.selectedQuickbarIndex === idx;
              return `
                <div class="vb-slot ${isSelected ? 'active' : ''}" data-qb-idx="${idx}" title="${item ? escapeHtml(item.name) : 'Slot Kosong'}">
                  <span class="vb-keycap">${idx + 1}</span>
                  ${slot ? renderIconHtml(slot.itemId, 32) : ''}
                  ${
                    slot && (slot.quantity > 1 || inst)
                      ? `<span class="vb-qty-badge vb-mono">${inst ? `+${inst.upgradeLevel}` : slot.quantity}</span>`
                      : ''
                  }
                </div>
              `;
            })
            .join('')}
        </div>

        <div class="vb-panel interactive" style="display:flex;gap:5px;padding:6px;">
          ${['Q', 'E', 'R', 'T']
            .map((key, idx) => {
              const skId = state.player.equippedActiveSkills[idx];
              const sk = skId ? ACTIVE_SKILLS[skId] : undefined;
              const cd = uiBridge.skillCooldowns[idx] ?? 0;
              return `
                <div class="vb-slot" data-skill-idx="${idx}" style="border-color:${sk ? '#63b3ed' : '#5c4332'};" title="${sk ? escapeHtml(sk.name) : 'Slot Skill Kosong'}">
                  <span class="vb-keycap" style="color:#90cdf4;">${key}</span>
                  ${sk ? `<span style="${iconStyle(sk.iconCol, sk.iconRow, 28)}"></span>` : ''}
                  ${cd > 0 ? `<span style="position:absolute;inset:0;background:rgba(12,8,6,0.78);border-radius:4px;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:800;color:#fef08a;">${cd.toFixed(1)}</span>` : ''}
                </div>
              `;
            })
            .join('')}
        </div>
      </div>

      <!-- MODAL OVERLAY (Main Tabbed Menu, Station Modals, or Bottom JRPG Dialogue) -->
      ${uiBridge.activeModal ? this.renderModalOverlay(uiBridge.activeModal) : ''}
    `;
  }

  private renderModalOverlay(modal: Exclude<ModalType, null>): string {
    if (modal === 'menu') {
      const tabs: { id: MenuTab; label: string }[] = [
        { id: 'inventory', label: '1. Inventory & Gear' },
        { id: 'crafting', label: '2. Resep & Upgrade' },
        { id: 'skills', label: '3. Skills' },
        { id: 'map', label: '4. World Map & Bestiary' }
      ];
      return `
        <div class="vb-modal-backdrop">
          <div class="vb-panel vb-modal">
            <div style="display:flex;justify-content:space-between;align-items:flex-end;padding:10px 14px 0;background:rgba(20,13,9,0.55);border-bottom:2px solid #9c7444;">
              <div style="display:flex;gap:5px;flex-wrap:wrap;">
                ${tabs
                  .map(
                    (t) => `<button class="vb-tab ${uiBridge.activeMenuTab === t.id ? 'active' : ''}" data-tab="${t.id}">${t.label}</button>`
                  )
                  .join('')}
              </div>
              <button class="vb-btn vb-btn-red" data-action="close_modal" style="margin-bottom:7px;padding:5px 11px;">Tutup [Esc]</button>
            </div>
            <div class="vb-scroll">
              ${renderMainMenuContent(uiBridge.activeMenuTab, this.menuFilter)}
            </div>
          </div>
        </div>
      `;
    }

    const isDialogue = modal === 'dialogue';
    const isLoreOverlay = modal === 'prologue';
    const isStoryOverlay = modal === 'story_event';
    const backdropCls = isDialogue
      ? 'dialogue-mode'
      : isLoreOverlay || isStoryOverlay
        ? 'prologue-mode'
        : '';
    const boxCls = isDialogue
      ? 'dialogue-box'
      : isLoreOverlay
        ? 'lore-box'
        : isStoryOverlay
          ? 'story-box'
          : '';

    return `
      <div class="vb-modal-backdrop ${backdropCls}">
        <div class="vb-panel vb-modal ${boxCls}">
          ${
            modal === 'prologue'
              ? ''
              : `<div style="display:flex;justify-content:flex-end;padding:10px 14px 0;">
                   <button class="vb-btn vb-btn-red" data-action="close_modal" style="padding:4px 11px;">Tutup [Esc]</button>
                 </div>`
          }
          <div class="vb-scroll" style="padding-top:${modal === 'prologue' ? '14px' : '8px'};">
            ${renderStationModal(modal, this.forgeSel)}
          </div>
        </div>
      </div>
    `;
  }
}
