import { NpcId, ShopId, ZoneId } from '../types/game';

export type ModalType =
  | null
  | 'menu'
  | 'forge'
  | 'cooking'
  | 'shop'
  | 'shipping'
  | 'bed'
  | 'dialogue'
  | 'notice_board'
  | 'prologue'
  | 'cutscene'
  | 'story_event';

export interface CutsceneCaption {
  beatIndex: number;
  totalBeats: number;
  sceneTitle: string;
  speakerName: string;
  speakerRole: string;
  speakerAvatar: string;
  text: string;
}

export interface StoryEventPayload {
  kind: 'chapter' | 'dungeon_entry' | 'boss_intro' | 'boss_victory';
  title: string;
  subtitle: string;
  speakerName: string;
  speakerAvatar: string;
  bannerArt: string;
  paragraphs: string[];
  rewardText?: string;
}

export type MenuTab = 'inventory' | 'crafting' | 'skills' | 'map';

export interface ToastMessage {
  id: number;
  text: string;
  tone: 'info' | 'success' | 'warn' | 'danger';
}

export interface BossHudInfo {
  name: string;
  hp: number;
  maxHp: number;
  phase: 1 | 2;
}

class WorldEventBus {
  private listeners: Map<string, Set<(payload?: unknown) => void>> = new Map();

  public on<T = unknown>(event: string, fn: (payload: T) => void): () => void {
    if (!this.listeners.has(event)) this.listeners.set(event, new Set());
    const wrapped = fn as (payload?: unknown) => void;
    this.listeners.get(event)!.add(wrapped);
    return () => this.listeners.get(event)?.delete(wrapped);
  }

  public emit<T = unknown>(event: string, payload?: T): void {
    const set = this.listeners.get(event);
    if (!set) return;
    for (const fn of set) fn(payload);
  }
}

export const worldEvents = new WorldEventBus();

export interface NpcRadarPoint {
  id: NpcId;
  name: string;
  zone: ZoneId;
  tx: number;
  ty: number;
}

export interface UiBridgeState {
  activeModal: ModalType;
  activeMenuTab: MenuTab;
  activeNpcId: NpcId;
  activeShopId: ShopId;
  dialogueLineIndex: number;
  giftReactionText: string | null;
  prologuePage: number;
  cutsceneCaption: CutsceneCaption | null;
  storyEvent: StoryEventPayload | null;
  pendingStoryEvent: StoryEventPayload | null;
  bossHud: BossHudInfo | null;
  nearbyPrompt: string | null;
  skillCooldowns: Record<number, number>; // slot 0..3 remaining sec
  currentZone: ZoneId;
  npcLocations: Partial<Record<NpcId, NpcRadarPoint>>;
}

export const uiBridge: UiBridgeState = {
  activeModal: null,
  activeMenuTab: 'inventory',
  activeNpcId: 'mira',
  activeShopId: 'seed_shop',
  dialogueLineIndex: 0,
  giftReactionText: null,
  prologuePage: 0,
  cutsceneCaption: null,
  storyEvent: null,
  pendingStoryEvent: null,
  bossHud: null,
  nearbyPrompt: null,
  skillCooldowns: { 0: 0, 1: 0, 2: 0, 3: 0 },
  currentZone: 'farm',
  npcLocations: {}
};
