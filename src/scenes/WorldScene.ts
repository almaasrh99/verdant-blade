import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { CROPS } from '../data/crops';
import { ACTIVE_SKILLS, ITEMS } from '../data/items';
import { calculateMonsterHitDamage, spendRpOrHp } from '../systems/CombatMath';
import {
  applyFertilizerOnTile,
  getAreaCoords,
  getFarmTile,
  harvestTile,
  plantSeedOnTile,
  useHoeOnTiles,
  useWateringCanOnTiles
} from '../systems/FarmingSystem';
import {
  findTargetFishingTile,
  pickCaughtFish,
  recordFishCatch,
  rollBiteDelayMs
} from '../systems/FishingSystem';
import { ICON_HD_COLS, ICON_WORLD_BASE_SCALE } from '../systems/IconVisuals';
import { getFishingRodTipOffset, PLAYER_RENDER_SCALE } from '../systems/PlayerActionVisuals';
import {
  getBuildingRenderScale,
  OBJECT_HD_BASE_SCALE,
  TOWN_PROP_HD_RENDER_SCALE,
  TREE_HD_RENDER_SCALE
} from '../systems/BuildingVisuals';
import { gameStore } from '../systems/GameState';
import { gainSkillExp, getDerivedStats } from '../systems/SkillSystem';
import {
  ensureStoryAndRelations,
  evaluateStoryProgress,
  getBossIntroStoryEvent,
  getChapterStoryEvent,
  getDungeonEntryStoryEvent,
  getHeroName,
  talkToNpc,
  triggerNpcSpecial
} from '../systems/StorySystem';
import { advanceInGameTime, transitionToNextDay } from '../systems/TimeSystem';
import { ElementType, SkillId, ZoneId } from '../types/game';
import { AmbientWorldController } from '../world/AmbientWorld';
import { AtmosphereSnapshot, computeAtmosphereSnapshot, isOutdoorZone } from '../world/AtmosphereMath';
import { CombatController } from '../world/CombatController';
import { HuntingController } from '../world/HuntingController';
import { TownLifeController } from '../world/TownLifeController';
import { uiBridge, worldEvents } from '../world/WorldEvents';
import {
  boxesOverlap,
  buildZoneStaticSolids,
  calcYDepth,
  DEPTH_AIR_FX,
  DEPTH_CURSOR,
  DEPTH_LIGHT_ADD,
  DEPTH_NIGHT,
  DEPTH_RAIN,
  DEPTH_SHADOW,
  DEPTH_SIGN,
  DEPTH_SOIL,
  DEPTH_SPEECH_BUBBLE,
  getFootBox,
  isEntityOccludedByTree,
  isFootBoxBlocked,
  MONSTER_FOOT_BOX,
  PLAYER_FOOT_BOX,
  Rect,
  SolidRect,
  sweepMoveWithCollision
} from '../world/WorldPhysics';
import {
  buildZoneTerrainLayer,
  ensureHdFarmSoilTextures,
  ensureHdHarborDetailTextures,
  RenderedZoneTerrain
} from '../world/TerrainRenderer';
import { InteractableDef, ResourceNodeDef, TILE_SIZE, ZONES, ZoneDef } from '../world/ZoneDefinitions';

interface ActiveResourceNode {
  def: ResourceNodeDef;
  sprite: Phaser.GameObjects.Sprite;
  shadow?: Phaser.GameObjects.Image;
  hp: number;
}

interface EnvShadowRef {
  img: Phaser.GameObjects.Image;
  baseX: number;
  baseY: number;
  scaleX: number;
  scaleY: number;
}

interface CanopyStructure {
  img: Phaser.GameObjects.Image;
  groundY: number;
  roofBox: Rect;
  minAlpha: number;
}

export class WorldScene extends Phaser.Scene {
  private player!: Phaser.GameObjects.Sprite;
  private playerShadow!: Phaser.GameObjects.Image;
  private heroLightGlow!: Phaser.GameObjects.Image;
  private facing: 'up' | 'down' | 'left' | 'right' = 'down';
  private zoneDef!: ZoneDef;
  private combat!: CombatController;
  private ambient!: AmbientWorldController;
  private townLife!: TownLifeController;
  private hunting!: HuntingController;

  private tileLayer: Phaser.GameObjects.Image[] = [];
  private farmTileSprites: Map<string, Phaser.GameObjects.Image> = new Map();
  private cropSprites: Map<string, Phaser.GameObjects.Sprite> = new Map();
  private interactSprites: { def: InteractableDef; sprite: Phaser.GameObjects.Sprite }[] = [];
  private resourceNodes: ActiveResourceNode[] = [];
  private dropSprites: { id: string; sprite: Phaser.GameObjects.Sprite }[] = [];
  private decorSprites: Phaser.GameObjects.GameObject[] = [];
  private envShadows: EnvShadowRef[] = [];
  private rainDrops: Phaser.GameObjects.Rectangle[] = [];
  private renderedTerrain: RenderedZoneTerrain | null = null;
  private activeStaticSolids: SolidRect[] = [];
  private canopyStructures: CanopyStructure[] = [];
  private tileCursor!: Phaser.GameObjects.Rectangle;
  private nightOverlay!: Phaser.GameObjects.Rectangle;

  // Input & cooldown state
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private keys!: Record<string, Phaser.Input.Keyboard.Key>;
  private attackCooldownMs = 0;
  private comboIndex = 0;
  private comboResetMs = 0;
  private dashTimerMs = 0;
  private dashCooldownMs = 0;
  private playerVelX = 0;
  private playerVelY = 0;
  private dashDirX = 0;
  private dashDirY = 1;
  private footDustMs = 0;
  private iframeMs = 0;
  private portalLockMs = 0;
  private isCharging = false;
  private chargeElapsedMs = 0;
  private walkExpAccum = 0;
  private transitionBusy = false;
  private fishingSession: {
    phase: 'waiting' | 'bite';
    timerMs: number;
    expireMs: number;
    targetTx: number;
    targetTy: number;
    bobber: Phaser.GameObjects.Arc;
    ripple: Phaser.GameObjects.Arc;
    lineGfx: Phaser.GameObjects.Graphics;
    bubble?: Phaser.GameObjects.Text;
  } | null = null;
  private openingCutscene: {
    active: boolean;
    beat: number;
    beatElapsedMs: number;
    heroSaluted: boolean;
  } | null = null;

  constructor() {
    super('WorldScene');
  }

  create(): void {
    soundManager.bind(this);
    this.combat = new CombatController(this);
    this.ambient = new AmbientWorldController(this);
    this.townLife = new TownLifeController(this);
    this.hunting = new HuntingController(this);

    this.cursors = this.input.keyboard!.createCursorKeys();
    this.keys = {
      W: this.input.keyboard!.addKey('W', false),
      A: this.input.keyboard!.addKey('A', false),
      S: this.input.keyboard!.addKey('S', false),
      D: this.input.keyboard!.addKey('D', false),
      J: this.input.keyboard!.addKey('J', false),
      F: this.input.keyboard!.addKey('F', false),
      SPACE: this.input.keyboard!.addKey('SPACE', false),
      SHIFT: this.input.keyboard!.addKey('SHIFT', false),
      Q: this.input.keyboard!.addKey('Q', false),
      E: this.input.keyboard!.addKey('E', false),
      R: this.input.keyboard!.addKey('R', false),
      T: this.input.keyboard!.addKey('T', false)
    };
    this.input.keyboard!.clearCaptures();

    for (let idx = 1; idx <= 9; idx++) {
      const k = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.ONE + (idx - 1), false);
      k.on('down', () => {
        if (uiBridge.activeModal) return;
        gameStore.state.selectedQuickbarIndex = idx - 1;
        worldEvents.emit('hud_refresh');
      });
    }

    this.keys.F.on('down', () => this.handleInteract());
    this.keys.SPACE.on('down', () => this.tryDash());
    this.keys.SHIFT.on('down', () => this.tryDash());
    this.keys.Q.on('down', () => this.triggerActiveSkill(0));
    this.keys.E.on('down', () => this.triggerActiveSkill(1));
    this.keys.R.on('down', () => this.triggerActiveSkill(2));
    this.keys.T.on('down', () => this.triggerActiveSkill(3));

    this.input.on('pointerdown', (ptr: Phaser.Input.Pointer) => {
      if (uiBridge.activeModal) return;
      const evTarget = ptr.event?.target as HTMLElement | null;
      if (evTarget && evTarget.tagName !== 'CANVAS') return;
      if (ptr.rightButtonDown()) {
        this.handleInteract();
        return;
      }
      this.faceTowardPointer(ptr);
      this.isCharging = true;
      this.chargeElapsedMs = 0;
    });

    this.input.on('pointerup', () => {
      if (this.isCharging && !uiBridge.activeModal) {
        this.executePrimaryAction(this.chargeElapsedMs >= 380);
      }
      this.isCharging = false;
      this.chargeElapsedMs = 0;
    });

    this.keys.J.on('down', () => {
      if (uiBridge.activeModal) return;
      this.isCharging = true;
      this.chargeElapsedMs = 0;
    });

    this.keys.J.on('up', () => {
      if (this.isCharging && !uiBridge.activeModal) {
        this.executePrimaryAction(this.chargeElapsedMs >= 380);
      }
      this.isCharging = false;
      this.chargeElapsedMs = 0;
    });

    const unsubSleep = worldEvents.on('sleep_now', () => this.performSleep(false));
    const unsubSkill = worldEvents.on<number>('cast_skill', (idx: number) => this.triggerActiveSkill(idx));
    const unsubRefresh = worldEvents.on('farm_refresh', () => this.refreshFarmVisuals());
    const unsubStory = worldEvents.on('story_check', () => this.runStoryCheck());
    const unsubStartCut = worldEvents.on('start_opening_cutscene', () => this.startOpeningCutscene());
    const unsubSkipCut = worldEvents.on('skip_cutscene', () => this.finishOpeningCutscene(true));
    const unsubAdvCut = worldEvents.on('advance_cutscene_beat', () => this.advanceCutsceneBeat());

    this.events.once(Phaser.Scenes.Events.SHUTDOWN, () => {
      unsubSleep();
      unsubSkill();
      unsubRefresh();
      unsubStory();
      unsubStartCut();
      unsubSkipCut();
      unsubAdvCut();
    });

    this.cameras.main.setZoom(6);
    this.cameras.main.roundPixels = false;

    const camW = this.cameras.main.width;
    const camH = this.cameras.main.height;
    this.nightOverlay = this.add
      .rectangle(camW / 2, camH / 2, camW, camH, 0x0a1433, 0)
      .setScrollFactor(0)
      .setDepth(DEPTH_NIGHT);

    const startZone = gameStore.state.zone;
    const startPos = gameStore.state.playerPos;
    this.loadZone(startZone, Math.floor(startPos.x / TILE_SIZE), Math.floor(startPos.y / TILE_SIZE));
  }

  private loadZone(zoneId: ZoneId, spawnTx?: number, spawnTy?: number): void {
    this.zoneDef = ZONES[zoneId];
    gameStore.state.zone = zoneId;
    uiBridge.currentZone = zoneId;
    this.cameras.main.setBackgroundColor(
      zoneId === 'farm'
        ? '#1a3320'
        : zoneId === 'wild_forest'
          ? '#112a18'
          : zoneId === 'highland_peaks'
            ? '#1e2c3d'
            : zoneId === 'house' || zoneId === 'inn'
              ? '#1c140e'
              : '#0d111a'
    );

    // Clear previous objects
    this.renderedTerrain?.destroy();
    this.renderedTerrain = null;
    for (const t of this.tileLayer) t.destroy();
    for (const s of this.farmTileSprites.values()) s.destroy();
    for (const s of this.cropSprites.values()) s.destroy();
    for (const obj of this.interactSprites) obj.sprite.destroy();
    for (const n of this.resourceNodes) {
      n.sprite.destroy();
      n.shadow?.destroy();
    }
    for (const d of this.dropSprites) d.sprite.destroy();
    for (const d of this.decorSprites) d.destroy();
    for (const s of this.envShadows) s.img.destroy();
    for (const r of this.rainDrops) r.destroy();
    if (this.tileCursor) this.tileCursor.destroy();
    if (this.player) this.player.destroy();
    if (this.playerShadow) this.playerShadow.destroy();
    if (this.heroLightGlow) this.heroLightGlow.destroy();

    this.tileLayer = [];
    this.farmTileSprites.clear();
    this.cropSprites.clear();
    this.interactSprites = [];
    this.resourceNodes = [];
    this.dropSprites = [];
    this.decorSprites = [];
    this.envShadows = [];
    this.rainDrops = [];
    this.canopyStructures = [];
    this.activeStaticSolids = [];
    this.cancelFishingSession();
    this.hunting?.clear();
    this.ambient.clear();
    this.townLife.clear();

    // Render seamless 2x HD terrain composite with organic biome blending & 2.5D shorelines
    this.renderedTerrain = buildZoneTerrainLayer(this, this.zoneDef);

    // Outdoor zone extras & decor
    if (zoneId === 'farm') {
      this.renderFarmDecor();
      this.refreshFarmVisuals();
    } else if (zoneId === 'wild_forest') {
      this.renderWildForestDecor();
    } else if (zoneId === 'highland_peaks') {
      this.renderHighlandPeaksDecor();
    }
    if (isOutdoorZone(zoneId) && gameStore.state.time.weather === 'rainy') {
      this.spawnRainDrops();
    }

    // Interactables (Y-sorted)
    for (const inter of this.zoneDef.interactables) {
      const groundDepth = calcYDepth(inter.ty * TILE_SIZE + 14);
      if (inter.kind === 'chest' && gameStore.state.openedChests.includes(inter.id)) {
        const openChest = this.add
          .sprite(inter.tx * TILE_SIZE + 8, inter.ty * TILE_SIZE + 8, 'objects', 5)
          .setScale(OBJECT_HD_BASE_SCALE * 0.7)
          .setDepth(groundDepth);
        this.decorSprites.push(openChest);
        continue;
      }
      if (inter.kind === 'shop' || inter.kind === 'notice_board') {
        // Visual sprite rendered cleanly by TownLifeController / Bar Counter
        const marker = this.add.sprite(inter.tx * TILE_SIZE + 8, inter.ty * TILE_SIZE + 8, 'objects', 4).setVisible(false);
        this.decorSprites.push(marker);
        this.interactSprites.push({ def: inter, sprite: marker });
        continue;
      }
      if (inter.kind === 'forge' || inter.kind === 'cooking' || inter.kind === 'bed') {
        const indoorFrame = inter.kind === 'forge' ? 8 : inter.kind === 'cooking' ? 9 : zoneId === 'inn' ? 11 : 10;
        const sp = this.add
          .sprite(inter.tx * TILE_SIZE + 8, inter.ty * TILE_SIZE + 8, 'interior_props', indoorFrame)
          .setDepth(calcYDepth(inter.ty * TILE_SIZE + 19));
        this.interactSprites.push({ def: inter, sprite: sp });
        continue;
      }
      const frameMap: Record<InteractableDef['kind'], number> = {
        shipping_bin: 6,
        forge: 7,
        cooking: 8,
        bed: 9,
        shop: 10,
        chest: 4,
        npc: 10,
        notice_board: 4
      };
      const sp = this.add
        .sprite(inter.tx * TILE_SIZE + 8, inter.ty * TILE_SIZE + 8, 'objects', frameMap[inter.kind])
        .setScale(OBJECT_HD_BASE_SCALE * 0.85)
        .setDepth(groundDepth);
      this.interactSprites.push({ def: inter, sprite: sp });
      const shImg = this.add
        .image(inter.tx * TILE_SIZE + 8, inter.ty * TILE_SIZE + 14, 'shadow_oval')
        .setScale(0.68, 0.52)
        .setAlpha(0.28)
        .setDepth(DEPTH_SHADOW);
      this.envShadows.push({ img: shImg, baseX: shImg.x, baseY: shImg.y, scaleX: 0.68, scaleY: 0.52 });
    }

    // Interior furniture & architectural wall decor (Y-sorted)
    for (const prop of this.zoneDef.interiorProps ?? []) {
      const px = prop.tx * TILE_SIZE + 8;
      const py = prop.ty * TILE_SIZE + 8;
      const depthY = prop.wallHang ? 25 : prop.ty * TILE_SIZE + 19;
      const sp = this.add
        .sprite(px, py, 'interior_props', prop.frame)
        .setDepth(calcYDepth(depthY));
      this.decorSprites.push(sp);
      if (prop.animatedFireplace) {
        this.ambient.registerFireplace(sp);
      }
    }

    // Resource Nodes (lush swaying oak/blossom/pine trees + ore veins, Y-sorted at trunk/base + sun shadows)
    this.zoneDef.resourceNodes.forEach((node, idx) => {
      if (node.kind === 'tree' || node.kind === 'pine_tree') {
        const frame = node.kind === 'pine_tree' ? 3 : idx % 2;
        const treeBaseY = node.ty * TILE_SIZE + 12;
        const treeShadow = this.add
          .image(node.tx * TILE_SIZE + 8, treeBaseY + 2, 'shadow_oval')
          .setScale(1.38, 1.05)
          .setAlpha(0.32)
          .setDepth(DEPTH_SHADOW);
        const sp = this.add
          .sprite(node.tx * TILE_SIZE + 8, treeBaseY, 'trees', frame)
          .setOrigin(0.5, 0.85)
          .setScale(TREE_HD_RENDER_SCALE)
          .setDepth(calcYDepth(treeBaseY));
        this.ambient.addSwayingTree(sp, idx, treeShadow);
        this.resourceNodes.push({ def: node, sprite: sp, shadow: treeShadow, hp: 3 });
      } else {
        const frame = node.kind === 'iron_rock' ? 1 : node.kind === 'cobalt_rock' ? 14 : 2;
        const rx = node.tx * TILE_SIZE + 8;
        const ry = node.ty * TILE_SIZE + 8;
        const rockSh = this.add
          .image(rx, ry + 7, 'shadow_oval')
          .setScale(0.62, 0.52)
          .setAlpha(0.28)
          .setDepth(DEPTH_SHADOW);
        const sp = this.add
          .sprite(rx, ry, 'objects', frame)
          .setScale(OBJECT_HD_BASE_SCALE * 0.85)
          .setDepth(calcYDepth(node.ty * TILE_SIZE + 14));
        this.resourceNodes.push({ def: node, sprite: sp, shadow: rockSh, hp: 3 });
      }
    });

    // Living town NPCs, animals, fountain, lanterns, & ambient world life
    this.townLife.setupTown(
      this.zoneDef,
      gameStore.state.time.weather,
      gameStore.state.time.minutesOfDay,
      Boolean(gameStore.state.story?.introShown)
    );
    this.ambient.setupZoneLife(this.zoneDef, gameStore.state.time.weather);
    this.rebuildStaticSolids();
    this.hunting.setupZone(this.zoneDef, this.activeStaticSolids);

    // World Drops for this zone
    this.syncWorldDrops();

    // Tile selection cursor
    this.tileCursor = this.add
      .rectangle(0, 0, TILE_SIZE, TILE_SIZE)
      .setStrokeStyle(1, 0xfef08a, 0.9)
      .setFillStyle(0xfef08a, 0.12)
      .setDepth(DEPTH_CURSOR)
      .setVisible(false);

    // Spawn player at integer 1:1 scale for crispest pixels & Y-sorted foot anchor
    let stx = spawnTx ?? this.zoneDef.defaultSpawn.tx;
    let sty = spawnTy ?? this.zoneDef.defaultSpawn.ty;
    const isOutOrSolid =
      stx < 1 ||
      sty < 1 ||
      stx >= this.zoneDef.cols - 1 ||
      sty >= this.zoneDef.rows - 1 ||
      this.zoneDef.solidTiles.has(this.zoneDef.tiles[sty][stx]);
    if (isOutOrSolid) {
      stx = this.zoneDef.defaultSpawn.tx;
      sty = this.zoneDef.defaultSpawn.ty;
    }
    const px = stx * TILE_SIZE + 8;
    const py = sty * TILE_SIZE + 8;
    gameStore.state.playerPos = { x: px, y: py };

    this.playerShadow = this.add
      .image(px, py + 13, 'shadow_oval')
      .setScale(0.58, 0.58)
      .setAlpha(0.3)
      .setDepth(DEPTH_SHADOW);
    this.player = this.add
      .sprite(px, py, 'player', 0)
      .setScale(PLAYER_RENDER_SCALE)
      .setDepth(calcYDepth(py + 13));
    this.player.anims.play(`player_idle_${this.facing}`);

    const heroGlowColor = zoneId.startsWith('dungeon') ? 0x76e4f7 : 0xffcb74;
    this.heroLightGlow = this.add
      .image(px, py + 2, 'light_radial')
      .setTint(heroGlowColor)
      .setScale(zoneId.startsWith('dungeon') ? 2.4 : 2.15)
      .setAlpha(0)
      .setBlendMode(Phaser.BlendModes.ADD)
      .setDepth(DEPTH_LIGHT_ADD);

    // Camera setup
    const mapW = this.zoneDef.cols * TILE_SIZE;
    const mapH = this.zoneDef.rows * TILE_SIZE;
    this.playerVelX = 0;
    this.playerVelY = 0;
    this.cameras.main.setBounds(0, 0, mapW, mapH);
    this.cameras.main.startFollow(this.player, true, 0.25, 0.25);

    // Combat setup
    const alreadyCleared = gameStore.state.clearedRooms.includes(zoneId);
    this.combat.setupZone(this.zoneDef, alreadyCleared);

    soundManager.playBgmForZone(zoneId);
    this.portalLockMs = 450;

    // Story Cutscenes: Opening Prologue, First Dungeon Entry & Boss Arena Confrontation
    const { story } = ensureStoryAndRelations(gameStore.state);
    const heroName = getHeroName(gameStore.state);
    if (!story.introShown) {
      uiBridge.prologuePage = 0;
      uiBridge.activeModal = 'prologue';
      worldEvents.emit('open_modal', 'prologue');
    } else if (zoneId === 'dungeon_1' && !story.dungeonEntered) {
      story.dungeonEntered = true;
      const ev = getDungeonEntryStoryEvent(heroName, zoneId);
      uiBridge.storyEvent = ev;
      uiBridge.activeModal = 'story_event';
      worldEvents.emit('story_event', ev);
    } else if (zoneId === 'forest_dungeon_1' && !story.forestDungeonEntered) {
      story.forestDungeonEntered = true;
      const ev = getDungeonEntryStoryEvent(heroName, zoneId);
      uiBridge.storyEvent = ev;
      uiBridge.activeModal = 'story_event';
      worldEvents.emit('story_event', ev);
    } else if (zoneId === 'dungeon_boss' && !story.bossIntroShown && !alreadyCleared) {
      story.bossIntroShown = true;
      const ev = getBossIntroStoryEvent(heroName, 'elder_bramble_warden');
      uiBridge.storyEvent = ev;
      uiBridge.activeModal = 'story_event';
      worldEvents.emit('story_event', ev);
    } else if (zoneId === 'forest_dungeon_boss' && !story.wolfBossIntroShown && !alreadyCleared) {
      story.wolfBossIntroShown = true;
      const ev = getBossIntroStoryEvent(heroName, 'shadowfang_alpha');
      uiBridge.storyEvent = ev;
      uiBridge.activeModal = 'story_event';
      worldEvents.emit('story_event', ev);
    }
    worldEvents.emit('hud_refresh');
  }

  private renderFarmDecor(): void {
    // 2.5D HD Buildings across the redesigned 76x48 6-district Verdant Valley Town
    const houseFacade = this.add
      .image(8 * TILE_SIZE, 4.5 * TILE_SIZE, 'farmhouse_ext')
      .setScale(getBuildingRenderScale('farmhouse_ext'))
      .setDepth(calcYDepth(112));
    const marketStall = this.add
      .image(26 * TILE_SIZE, 5 * TILE_SIZE + 4, 'shop_stall')
      .setScale(getBuildingRenderScale('shop_stall'))
      .setDepth(calcYDepth(112));
    const matShop = this.add
      .image(38 * TILE_SIZE, 4.5 * TILE_SIZE + 2, 'material_shop')
      .setScale(getBuildingRenderScale('material_shop'))
      .setDepth(calcYDepth(112));
    const gearSmith = this.add
      .image(51 * TILE_SIZE, 4.5 * TILE_SIZE, 'gear_smith')
      .setScale(getBuildingRenderScale('gear_smith'))
      .setDepth(calcYDepth(112));
    const innTavern = this.add
      .image(50 * TILE_SIZE, 18.5 * TILE_SIZE - 2, 'inn_tavern')
      .setScale(getBuildingRenderScale('inn_tavern'))
      .setDepth(calcYDepth(336));
    const ranchBarn = this.add
      .image(7 * TILE_SIZE, 28 * TILE_SIZE + 6, 'ranch_barn')
      .setScale(getBuildingRenderScale('ranch_barn'))
      .setDepth(calcYDepth(496));
    const boathouse = this.add
      .image(61 * TILE_SIZE, 29 * TILE_SIZE + 4, 'fisherman_dock')
      .setScale(getBuildingRenderScale('fisherman_dock'))
      .setDepth(calcYDepth(496));
    const arch = this.add
      .image(71 * TILE_SIZE + 8, 9 * TILE_SIZE + 10, 'dungeon_arch')
      .setScale(getBuildingRenderScale('dungeon_arch'))
      .setDepth(calcYDepth(180));
    this.decorSprites.push(houseFacade, marketStall, matShop, gearSmith, innTavern, ranchBarn, boathouse, arch);
    const bShadows: Array<[number, number, number, number]> = [
      [8 * TILE_SIZE, 7 * TILE_SIZE - 1, 3.2, 1.3], // Farmhouse
      [26 * TILE_SIZE, 7 * TILE_SIZE - 2, 2.7, 1.05], // Mira shop
      [38 * TILE_SIZE, 7 * TILE_SIZE - 1, 3.2, 1.15], // Bram shop
      [51 * TILE_SIZE, 7 * TILE_SIZE - 1, 3.0, 1.15], // Garrick armory
      [50 * TILE_SIZE, 21 * TILE_SIZE - 1, 3.6, 1.3], // Verdant Inn
      [7 * TILE_SIZE, 31 * TILE_SIZE - 1, 3.1, 1.25], // Ranch Barn
      [61 * TILE_SIZE, 31 * TILE_SIZE - 1, 3.2, 1.15], // Finn Boathouse
      [71 * TILE_SIZE + 8, 11 * TILE_SIZE + 4, 2.5, 1.1] // Dungeon Arch
    ];
    for (const [bx, by, sx, sy] of bShadows) {
      const bs = this.add.image(bx, by, 'shadow_oval').setScale(sx, sy).setAlpha(0.28).setDepth(DEPTH_SHADOW);
      this.envShadows.push({ img: bs, baseX: bx, baseY: by, scaleX: sx, scaleY: sy });
    }
    this.canopyStructures.push(
      { img: houseFacade, groundY: 112, roofBox: { x0: 72, y0: 18, x1: 184, y1: 76 }, minAlpha: 0.72 },
      { img: marketStall, groundY: 112, roofBox: { x0: 364, y0: 48, x1: 468, y1: 86 }, minAlpha: 0.72 },
      { img: matShop, groundY: 112, roofBox: { x0: 548, y0: 28, x1: 668, y1: 78 }, minAlpha: 0.72 },
      { img: gearSmith, groundY: 112, roofBox: { x0: 760, y0: 24, x1: 872, y1: 76 }, minAlpha: 0.72 },
      { img: innTavern, groundY: 336, roofBox: { x0: 732, y0: 248, x1: 868, y1: 298 }, minAlpha: 0.72 },
      { img: ranchBarn, groundY: 496, roofBox: { x0: 58, y0: 400, x1: 166, y1: 458 }, minAlpha: 0.72 },
      { img: boathouse, groundY: 496, roofBox: { x0: 916, y0: 430, x1: 1036, y1: 472 }, minAlpha: 0.72 }
    );

    // Scenic Moored Wooden Rowboat & Pier Harbor Details on Danau Selatan
    const boatY = 35.8 * TILE_SIZE;
    const dockBoat = this.add
      .image(65 * TILE_SIZE, boatY, 'dock_boat')
      .setScale(getBuildingRenderScale('dock_boat'))
      .setDepth(calcYDepth(boatY + 6));
    this.decorSprites.push(dockBoat);
    this.tweens.add({
      targets: dockBoat,
      y: boatY + 2,
      angle: 1.8,
      duration: 1900,
      yoyo: true,
      repeat: -1,
      ease: 'Sine.easeInOut'
    });

    ensureHdHarborDetailTextures(this);
    const hdPierProps: Array<{ x: number; y: number; key: string; frame?: number; scale: number; bob?: boolean; flat?: boolean }> = [
      { x: 56 * TILE_SIZE + 6, y: 37 * TILE_SIZE + 2, key: 'town_props', frame: 2, scale: TOWN_PROP_HD_RENDER_SCALE * 0.7 },
      { x: 61 * TILE_SIZE + 14, y: 35 * TILE_SIZE + 2, key: 'town_props', frame: 2, scale: TOWN_PROP_HD_RENDER_SCALE * 0.7 },
      { x: 61 * TILE_SIZE + 14, y: 41 * TILE_SIZE + 8, key: 'town_props', frame: 2, scale: TOWN_PROP_HD_RENDER_SCALE * 0.7 },
      { x: 62 * TILE_SIZE + 12, y: 36 * TILE_SIZE + 10, key: 'hd_pier_bollard', scale: 0.32 },
      { x: 56 * TILE_SIZE + 6, y: 39 * TILE_SIZE + 12, key: 'hd_pier_bollard', scale: 0.32 },
      { x: 58 * TILE_SIZE + 2, y: 37 * TILE_SIZE + 4, key: 'town_props', frame: 9, scale: TOWN_PROP_HD_RENDER_SCALE * 0.56 },
      { x: 58 * TILE_SIZE + 12, y: 35 * TILE_SIZE + 8, key: 'hd_lotus_pad', scale: 0.36, bob: true, flat: true },
      { x: 69 * TILE_SIZE + 4, y: 35 * TILE_SIZE + 8, key: 'hd_lake_reeds', scale: 0.42 },
      { x: 70 * TILE_SIZE + 2, y: 38 * TILE_SIZE + 6, key: 'hd_twin_pads', scale: 0.38, bob: true, flat: true },
      { x: 58 * TILE_SIZE + 8, y: 41 * TILE_SIZE + 10, key: 'hd_lotus_pad', scale: 0.34, bob: true, flat: true },
      { x: 68 * TILE_SIZE + 8, y: 41 * TILE_SIZE + 12, key: 'hd_lake_reeds', scale: 0.42 }
    ];
    for (const p of hdPierProps) {
      const d =
        p.frame !== undefined
          ? this.add.sprite(p.x, p.y, p.key, p.frame)
          : this.add.image(p.x, p.y, p.key);
      d.setScale(p.scale).setDepth(p.flat ? DEPTH_SOIL + 0.6 : calcYDepth(p.y + 6));
      this.decorSprites.push(d);
      if (p.bob) {
        this.tweens.add({
          targets: d,
          y: p.y + 1.2,
          duration: 1650 + (p.x % 400),
          yoyo: true,
          repeat: -1,
          ease: 'Sine.easeInOut'
        });
      }
    }

    const signs: [number, number, string][] = [
      [8, 1.3, 'Rumah & Bengkel'],
      [13, 5.9, 'Shipping Bin'],
      [26, 2.3, 'Toko Benih Mira'],
      [38, 1.4, 'Toko Bahan Bram'],
      [51, 1.3, 'Verdant Armory (Garrick)'],
      [50, 15.1, 'Verdant Inn (Sera)'],
      [7, 24.4, 'Verdant Ranch (Hana)'],
      [38, 13.0, 'Alun-Alun Kota'],
      [31, 30.2, 'Taman Api Unggun'],
      [61, 26.2, 'Dermaga Nelayan Finn'],
      [71, 6.8, 'Reruntuhan Verdant'],
      [68, 22.4, 'Hutan & Pegunungan →']
    ];
    this.renderZoneSignposts(signs);
  }

  private renderWildForestDecor(): void {
    const cabin = this.add
      .image(12 * TILE_SIZE, 9 * TILE_SIZE + 4, 'ranger_cabin')
      .setScale(getBuildingRenderScale('ranger_cabin'))
      .setDepth(calcYDepth(172));
    const cavernArch = this.add
      .image(39 * TILE_SIZE + 8, 14 * TILE_SIZE + 12, 'dungeon_arch')
      .setScale(getBuildingRenderScale('dungeon_arch') * 0.68)
      .setDepth(calcYDepth(15 * TILE_SIZE + 8));
    this.decorSprites.push(cabin, cavernArch);
    const cabinSh = this.add
      .image(12 * TILE_SIZE, 11 * TILE_SIZE - 1, 'shadow_oval')
      .setScale(3.0, 1.25)
      .setAlpha(0.28)
      .setDepth(DEPTH_SHADOW);
    this.envShadows.push({ img: cabinSh, baseX: cabinSh.x, baseY: cabinSh.y, scaleX: 3.0, scaleY: 1.25 });
    this.canopyStructures.push({
      img: cabin,
      groundY: 172,
      roofBox: { x0: 144, y0: 96, x1: 240, y1: 148 },
      minAlpha: 0.72
    });
    this.renderZoneSignposts([
      [4.2, 13.0, '← Lembah Verdant'],
      [12, 6.0, 'Pos Penjaga Kael'],
      [22.5, 2.2, '↑ Pegunungan Kristal'],
      [29, 13.0, 'Sungai Rimba (Mancing)'],
      [37.2, 12.2, 'Sarang Rimba Kuno →']
    ]);
  }

  private renderHighlandPeaksDecor(): void {
    const camp = this.add
      .image(12 * TILE_SIZE, 12 * TILE_SIZE + 4, 'mountain_camp')
      .setScale(getBuildingRenderScale('mountain_camp'))
      .setDepth(calcYDepth(220));
    this.decorSprites.push(camp);
    const campSh = this.add
      .image(12 * TILE_SIZE, 14 * TILE_SIZE - 1, 'shadow_oval')
      .setScale(3.0, 1.25)
      .setAlpha(0.28)
      .setDepth(DEPTH_SHADOW);
    this.envShadows.push({ img: campSh, baseX: campSh.x, baseY: campSh.y, scaleX: 3.0, scaleY: 1.25 });
    this.canopyStructures.push({
      img: camp,
      groundY: 220,
      roofBox: { x0: 144, y0: 144, x1: 240, y1: 196 },
      minAlpha: 0.72
    });
    this.renderZoneSignposts([
      [20.5, 24.4, '↓ Hutan Rimba'],
      [12, 9.0, 'Pos Tambang Torin'],
      [31, 22.8, 'Sungai Gletser (Mancing)'],
      [31.5, 4.2, 'Mata Air Panas Alami'],
      [7, 3.8, 'Puncak Kristal (Barat)']
    ]);
  }

  private renderZoneSignposts(signs: [number, number, string][]): void {
    for (const [tx, ty, text] of signs) {
      const lbl = this.add
        .text(tx * TILE_SIZE + 8, ty * TILE_SIZE, text, {
          fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
          fontSize: '7px',
          fontStyle: 'bold',
          color: '#fff6e5',
          backgroundColor: '#241812e0',
          stroke: '#120b07',
          strokeThickness: 1.5,
          padding: { x: 4, y: 2 }
        })
        .setResolution(6)
        .setOrigin(0.5)
        .setDepth(DEPTH_SIGN);
      this.decorSprites.push(lbl);
    }
  }

  private spawnRainDrops(): void {
    for (let i = 0; i < 70; i++) {
      const r = this.add
        .rectangle(
          Math.random() * this.zoneDef.cols * TILE_SIZE,
          Math.random() * this.zoneDef.rows * TILE_SIZE,
          1,
          5,
          0x90cdf4,
          0.65
        )
        .setDepth(DEPTH_RAIN);
      this.rainDrops.push(r);
    }
  }

  private refreshFarmVisuals(): void {
    if (this.zoneDef?.id !== 'farm' || !this.zoneDef.farmOrigin) return;
    ensureHdFarmSoilTextures(this);
    const ox = this.zoneDef.farmOrigin.tx;
    const oy = this.zoneDef.farmOrigin.ty;

    for (const tile of gameStore.state.farmTiles) {
      const key = `${tile.x},${tile.y}`;
      const wx = (ox + tile.x) * TILE_SIZE + 8;
      const wy = (oy + tile.y) * TILE_SIZE + 8;

      let soilImg = this.farmTileSprites.get(key);
      if (!tile.tilled) {
        if (soilImg) {
          soilImg.destroy();
          this.farmTileSprites.delete(key);
        }
      } else {
        const texKey = tile.watered ? 'hd_soil_watered' : 'hd_soil_tilled';
        if (!soilImg) {
          soilImg = this.add
            .image(wx, wy, texKey)
            .setScale(TILE_SIZE / 64)
            .setDepth(DEPTH_SOIL);
          this.farmTileSprites.set(key, soilImg);
        } else {
          soilImg.setTexture(texKey);
        }
        soilImg.setTint(tile.fertilized ? 0xfff5b8 : 0xffffff);
      }

      let cropSp = this.cropSprites.get(key);
      if (tile.cropId) {
        const crop = CROPS[tile.cropId];
        const ratio = tile.cropDaysGrown / crop.growthDays;
        const stage = tile.readyToHarvest ? 3 : ratio >= 0.6 ? 2 : ratio > 0 ? 1 : 0;
        const frame = crop.spriteRow * 4 + stage;
        if (!cropSp) {
          cropSp = this.add.sprite(wx, wy - 4, 'crops', frame).setDepth(calcYDepth(wy + 6));
          this.cropSprites.set(key, cropSp);
        } else {
          cropSp.setFrame(frame);
        }
        cropSp.setTint(tile.readyToHarvest ? 0xffffcc : 0xffffff);
      } else if (cropSp) {
        cropSp.destroy();
        this.cropSprites.delete(key);
      }
    }
  }

  private syncWorldDrops(): void {
    for (const d of this.dropSprites) d.sprite.destroy();
    this.dropSprites = [];
    for (const drop of gameStore.state.worldDrops) {
      if (drop.zone !== this.zoneDef.id) continue;
      const sp = this.add
        .sprite(drop.x, drop.y, 'objects', 13)
        .setScale(OBJECT_HD_BASE_SCALE * 0.55)
        .setDepth(calcYDepth(drop.y + 5));
      this.dropSprites.push({ id: drop.id, sprite: sp });
    }
  }

  override update(_time: number, deltaMs: number): void {
    const dtSec = Math.min(0.1, deltaMs / 1000);
    const isPaused = uiBridge.activeModal !== null || this.transitionBusy;

    // 1. Time System (1 real min = 1 game hour, pauses in menus!)
    const timeEvents = advanceInGameTime(gameStore.state, dtSec, isPaused);
    if (timeEvents.shippingPaidGold > 0) {
      soundManager.playSfx('coin');
      worldEvents.emit('toast', {
        text: `Shipping Bin cair (08:00): +${timeEvents.shippingPaidGold} Gold!`,
        tone: 'success'
      });
    }
    if (timeEvents.lateNightWarning) {
      soundManager.playSfx('alert');
      worldEvents.emit('toast', {
        text: 'Sudah pukul 23:00! Segera tidur di rumah sebelum pukul 02:00.',
        tone: 'warn'
      });
    }
    if (timeEvents.exhaustionFainted) {
      this.handleFaint('Kelelahan melewati pukul 02:00 malam!');
      return;
    }

    // Smooth water shimmer breathing across composite water surfaces
    if (this.renderedTerrain?.waterShimmerImage) {
      this.renderedTerrain.waterShimmerImage.setAlpha(0.26 + 0.24 * Math.sin(_time * 0.0022));
    }

    // Update 24-hour sky lighting, dusk/night mood & rain wind slant
    const atmos = computeAtmosphereSnapshot(
      gameStore.state.time.minutesOfDay,
      gameStore.state.time.weather,
      this.zoneDef.id
    );
    this.nightOverlay.setFillStyle(atmos.skyColor, atmos.skyAlpha).setAlpha(1);

    // Rain animation reacting to wind velocity
    const rainDriftX = -(18 + atmos.wind.speedX * 1.15);
    for (const r of this.rainDrops) {
      r.y += 145 * dtSec;
      r.x += rainDriftX * dtSec;
      if (r.y > this.zoneDef.rows * TILE_SIZE) r.y = 0;
      if (r.x < 0) r.x = this.zoneDef.cols * TILE_SIZE;
    }

    // Cooldowns tick
    this.attackCooldownMs = Math.max(0, this.attackCooldownMs - deltaMs);
    this.comboResetMs = Math.max(0, this.comboResetMs - deltaMs);
    if (this.comboResetMs === 0) this.comboIndex = 0;
    this.dashCooldownMs = Math.max(0, this.dashCooldownMs - deltaMs);
    this.iframeMs = Math.max(0, this.iframeMs - deltaMs);
    this.portalLockMs = Math.max(0, this.portalLockMs - deltaMs);

    for (let s = 0; s < 4; s++) {
      if (uiBridge.skillCooldowns[s] > 0) {
        uiBridge.skillCooldowns[s] = Math.max(0, uiBridge.skillCooldowns[s] - dtSec);
      }
    }

    if (this.openingCutscene?.active) {
      this.ambient.update(
        deltaMs,
        this.zoneDef.id,
        gameStore.state.time.weather,
        gameStore.state.time.minutesOfDay,
        atmos
      );
      if (this.zoneDef.id === 'farm') {
        this.townLife.update(
          deltaMs,
          this.player.x,
          this.player.y,
          gameStore.state.time.minutesOfDay,
          this.zoneDef,
          this.activeStaticSolids,
          gameStore.state.time.weather,
          false,
          atmos
        );
      }
      this.updateOpeningCutscene(dtSec, deltaMs);
      this.updateShadowsAndLighting(atmos);
      this.updateDepthAndCanopyFade(deltaMs);
    this.updateShadowsAndLighting(atmos);
      worldEvents.emit('hud_refresh');
      return;
    }

    if (isPaused) {
      this.updateShadowsAndLighting(atmos);
      worldEvents.emit('hud_refresh');
      return;
    }

    if (this.isCharging) {
      this.chargeElapsedMs += deltaMs;
    }

    // 2. Movement & Dash + Living World Ambient FX + Town Life + Depth/Canopy Occlusion
    this.ambient.update(
      deltaMs,
      this.zoneDef.id,
      gameStore.state.time.weather,
      gameStore.state.time.minutesOfDay,
      atmos
    );
    this.updateMovement(dtSec, deltaMs);
    this.updateFishingSession(deltaMs);
    if (this.hasTownLife(this.zoneDef.id)) {
      this.townLife.update(
        deltaMs,
        this.player.x,
        this.player.y,
        gameStore.state.time.minutesOfDay,
        this.zoneDef,
        this.activeStaticSolids,
        gameStore.state.time.weather,
        Boolean(gameStore.state.story?.introShown),
        atmos
      );
    }
    this.hunting.update(
      deltaMs,
      this.player.x,
      this.player.y,
      this.zoneDef,
      this.activeStaticSolids,
      atmos
    );
    this.updateDepthAndCanopyFade(deltaMs);
    this.updateShadowsAndLighting(atmos);

    // 3. Tile cursor & nearby prompt
    this.updateTargetingAndPrompts();

    // 4. Pick up world drops
    this.checkWorldDropPickups();

    // 5. Portal auto-warp
    this.checkPortalEntry();

    // 6. Combat & Monsters (+ Wild Game arrows/projectiles)
    this.combat.update(
      deltaMs,
      this.player.x,
      this.player.y,
      this.zoneDef,
      (atk, elem) => this.handlePlayerDamaged(atk, elem),
      (px, py) => isFootBoxBlocked(px, py, MONSTER_FOOT_BOX, this.zoneDef, this.activeStaticSolids),
      atmos,
      (px, py, dmg) =>
        this.hunting.handlePointHit(px, py, dmg, this.isBowEquipped(), this.zoneDef, this.player.x, this.player.y)
    );

    worldEvents.emit('hud_refresh');
  }

  private updateMovement(dtSec: number, deltaMs: number): void {
    let ix = 0;
    let iy = 0;
    if (this.cursors.left.isDown || this.keys.A.isDown) ix -= 1;
    if (this.cursors.right.isDown || this.keys.D.isDown) ix += 1;
    if (this.cursors.up.isDown || this.keys.W.isDown) iy -= 1;
    if (this.cursors.down.isDown || this.keys.S.isDown) iy += 1;

    this.footDustMs = Math.max(0, this.footDustMs - deltaMs);

    if (this.dashTimerMs > 0) {
      this.dashTimerMs -= deltaMs;
      const dashSpeed = 235 * dtSec;
      this.moveWithCollision(this.dashDirX * dashSpeed, this.dashDirY * dashSpeed);
      if (this.footDustMs <= 0) {
        this.footDustMs = 45;
        this.spawnStepDust(this.player.x, this.player.y + 12, 0x90cdf4);
      }
      gameStore.state.playerPos = { x: this.player.x, y: this.player.y };
      return;
    }

    const maxSpeed = 104;
    let targetVx = 0;
    let targetVy = 0;
    if (ix !== 0 || iy !== 0) {
      if (this.fishingSession) {
        this.cancelFishingSession();
      }
      const len = Math.hypot(ix, iy);
      targetVx = (ix / len) * maxSpeed;
      targetVy = (iy / len) * maxSpeed;

      // Facing hysteresis: avoid rapid direction jitter unless changing axis strongly
      if (Math.abs(ix) > Math.abs(iy) + 0.1) {
        this.facing = ix < 0 ? 'left' : 'right';
      } else if (Math.abs(iy) > Math.abs(ix) + 0.1) {
        this.facing = iy < 0 ? 'up' : 'down';
      } else if (ix !== 0 && this.facing !== 'up' && this.facing !== 'down') {
        this.facing = ix < 0 ? 'left' : 'right';
      } else if (iy !== 0 && this.facing !== 'left' && this.facing !== 'right') {
        this.facing = iy < 0 ? 'up' : 'down';
      }
    }

    const accelX =
      targetVx === 0
        ? 1450
        : Math.sign(targetVx) !== Math.sign(this.playerVelX) && Math.abs(this.playerVelX) > 4
          ? 2200
          : 1350;
    const accelY =
      targetVy === 0
        ? 1450
        : Math.sign(targetVy) !== Math.sign(this.playerVelY) && Math.abs(this.playerVelY) > 4
          ? 2200
          : 1350;
    this.playerVelX += Math.max(-accelX * dtSec, Math.min(accelX * dtSec, targetVx - this.playerVelX));
    this.playerVelY += Math.max(-accelY * dtSec, Math.min(accelY * dtSec, targetVy - this.playerVelY));

    const curSpeed = Math.hypot(this.playerVelX, this.playerVelY);
    if (curSpeed > 4) {
      const prevX = this.player.x;
      const prevY = this.player.y;
      this.moveWithCollision(this.playerVelX * dtSec, this.playerVelY * dtSec);
      const actualMoved = Math.hypot(this.player.x - prevX, this.player.y - prevY);
      if (Math.abs(this.player.x - prevX) < 0.05 && Math.abs(targetVx) > 0) this.playerVelX *= 0.4;
      if (Math.abs(this.player.y - prevY) < 0.05 && Math.abs(targetVy) > 0) this.playerVelY *= 0.4;

      if (this.attackCooldownMs <= 0) {
        this.player.anims.play(`player_walk_${this.facing}`, true);
        this.player.anims.timeScale = Math.max(0.88, Math.min(1.12, (actualMoved / Math.max(0.001, dtSec)) / 98));
      }

      if (this.footDustMs <= 0 && actualMoved > 0.35 && isOutdoorZone(this.zoneDef.id)) {
        this.footDustMs = 260;
        const dustTint = this.zoneDef.id === 'highland_peaks' ? 0xf0f9ff : 0xe2e8f0;
        this.spawnStepDust(this.player.x, this.player.y + 12, dustTint);
      }

      this.walkExpAccum += actualMoved;
      if (this.walkExpAccum >= 95) {
        this.walkExpAccum = 0;
        gainSkillExp(gameStore.state.player, 'walking', 2);
      }
    } else {
      this.playerVelX = 0;
      this.playerVelY = 0;
      if (this.attackCooldownMs <= 0 && !this.fishingSession) {
        this.player.anims.timeScale = 1;
        this.player.anims.play(`player_idle_${this.facing}`, true);
      }
    }

    gameStore.state.playerPos = { x: this.player.x, y: this.player.y };
  }

  private spawnStepDust(x: number, y: number, tint = 0xe2e8f0): void {
    const dust = this.add.circle(x + (Math.random() - 0.5) * 4, y, 1.4, tint, 0.42).setDepth(DEPTH_SHADOW + 1);
    this.tweens.add({
      targets: dust,
      y: dust.y - 3,
      scale: 1.7,
      alpha: 0,
      duration: 260,
      onComplete: () => dust.destroy()
    });
  }

  private startOpeningCutscene(): void {
    if (this.zoneDef.id !== 'farm') {
      this.loadZone('farm', 8, 9);
    }
    this.isCharging = false;
    this.chargeElapsedMs = 0;
    this.dashTimerMs = 0;
    this.playerVelX = 0;
    this.playerVelY = 0;
    this.cameras.main.panEffect.reset();
    this.cameras.main.stopFollow();

    // Place hero at farmhouse doorway & welcoming party just east along the yard lane
    this.player.setPosition(7 * TILE_SIZE, 7 * TILE_SIZE + 8);
    this.facing = 'down';
    this.player.anims.play('player_idle_down');
    this.cameras.main.centerOn(155, 146);

    this.townLife.setCutsceneMode(true);
    this.townLife.placeCutsceneNpc('rowan', 14.5 * TILE_SIZE + 8, 9 * TILE_SIZE + 4, -1);
    this.townLife.placeCutsceneNpc('mira', 16 * TILE_SIZE + 8, 9 * TILE_SIZE + 14, -1);
    this.townLife.placeCutsceneNpc('pip', 17.5 * TILE_SIZE + 8, 8.6 * TILE_SIZE + 8, -1);

    this.openingCutscene = { active: true, beat: -1, beatElapsedMs: 0, heroSaluted: false };
    this.enterCutsceneBeat(0);
  }

  private enterCutsceneBeat(beat: number): void {
    if (!this.openingCutscene) return;
    this.openingCutscene.beat = beat;
    this.openingCutscene.beatElapsedMs = 0;
    this.openingCutscene.heroSaluted = false;
    const heroName = getHeroName(gameStore.state);
    this.cameras.main.panEffect.reset();

    if (beat === 0) {
      soundManager.playSfx('coin', 0.2);
      this.townLife.chimeAnimalBubble('cat_oren', 'Meong~ ♥');
      this.townLife.speakCutsceneNpc('rowan', 'Selamat pulang!', 2400);
      uiBridge.cutsceneCaption = {
        beatIndex: 1,
        totalBeats: 5,
        sceneTitle: 'Prolog Kedatangan · Halaman Rumah Cedric',
        speakerName: 'Kakek Rowan',
        speakerRole: 'Sesepuh Lembah Verdant',
        speakerAvatar: 'assets/art/avatar_rowan.jpg',
        text: `"Selamat pulang ke Lembah Verdant, ${heroName}! Pondok dan kebun kakekmu Cedric tetap menantimu dengan hangat."`
      };
    } else if (beat === 1) {
      soundManager.playSfx('coin', 0.2);
      this.cameras.main.pan(176, 196, 950, 'Sine.easeInOut');
      this.townLife.speakCutsceneNpc('mira', 'Kebunmu siap ditanami!', 2600);
      uiBridge.cutsceneCaption = {
        beatIndex: 2,
        totalBeats: 5,
        sceneTitle: 'Prolog Kedatangan · Ladang Warisan',
        speakerName: 'Mira',
        speakerRole: 'Pemilik Toko Benih',
        speakerAvatar: 'assets/art/avatar_mira.jpg',
        text: `"Aku bawakan bibit Turnip pertamamu! Cangkul tanahnya dengan [2], tanam [4], siram [3], lalu jual panen di Shipping Bin samping rumah!"`
      };
    } else if (beat === 2) {
      soundManager.playSfx('coin', 0.2);
      this.cameras.main.pan(445, 152, 1650, 'Sine.easeInOut');
      this.townLife.speakCutsceneNpc('pip', 'Ayo lihat kota, Kak!', 2600);
      uiBridge.cutsceneCaption = {
        beatIndex: 3,
        totalBeats: 5,
        sceneTitle: 'Prolog Kedatangan · Alun-Alun Kota',
        speakerName: 'Pip',
        speakerRole: 'Penjelajah Cilik',
        speakerAvatar: 'assets/art/avatar_pip.jpg',
        text: `"Alun-Alun Kota makin hidup, Kak ${heroName}! Ada Toko Bahan Paman Bram, Armory Paman Garrick, Verdant Inn Kak Sera, hingga Peternakan di selatan!"`
      };
    } else if (beat === 3) {
      soundManager.playSfx('coin', 0.2);
      this.cameras.main.pan(164, 152, 1100, 'Sine.easeInOut');
      this.townLife.speakCutsceneNpc('rowan', 'Tempa Verdant Blade!', 2600);
      uiBridge.cutsceneCaption = {
        beatIndex: 4,
        totalBeats: 5,
        sceneTitle: 'Prolog Kedatangan · Sumpah Penjaga',
        speakerName: 'Kakek Rowan',
        speakerRole: 'Sesepuh Lembah Verdant',
        speakerAvatar: 'assets/art/avatar_rowan.jpg',
        text: `"Bila kebunmu mulai tumbuh dan pedang Verdant Blade sudah kau tempa lebih kuat di dalam rumah... datanglah ke timur dan bantu kami tenangkan Reruntuhan Verdant!"`
      };
    } else {
      soundManager.playSfx('levelup', 0.25);
      this.cameras.main.startFollow(this.player, true, 0.18, 0.18);
      this.townLife.speakCutsceneNpc('mira', 'Sampai jumpa di kota!', 2200);
      uiBridge.cutsceneCaption = {
        beatIndex: 5,
        totalBeats: 5,
        sceneTitle: 'Prolog Kedatangan · Hari Pertama',
        speakerName: heroName,
        speakerRole: 'Pewaris Kebun & Verdant Blade',
        speakerAvatar: 'assets/art/avatar_player.jpg',
        text: `Kakek Rowan, Mira, dan Pip kembali menuju alun-alun. Hari pertamamu di Lembah Verdant resmi dimulai!`
      };
    }

    uiBridge.activeModal = 'cutscene';
    worldEvents.emit('hud_refresh');
  }

  private moveHeroCutscene(targetX: number, targetY: number, speed: number, dtSec: number, endFacing: 'up' | 'down' | 'left' | 'right'): boolean {
    const dx = targetX - this.player.x;
    const dy = targetY - this.player.y;
    const dist = Math.hypot(dx, dy);
    if (dist <= 2) {
      this.player.setPosition(targetX, targetY);
      this.facing = endFacing;
      if (this.attackCooldownMs <= 0) this.player.anims.play(`player_idle_${endFacing}`, true);
      return true;
    }
    const step = Math.min(dist, speed * dtSec);
    this.player.x += (dx / dist) * step;
    this.player.y += (dy / dist) * step;
    const dir = Math.abs(dx) >= Math.abs(dy) ? (dx < 0 ? 'left' : 'right') : dy < 0 ? 'up' : 'down';
    this.facing = dir;
    this.player.anims.play(`player_walk_${dir}`, true);
    return false;
  }

  private updateOpeningCutscene(dtSec: number, deltaMs: number): void {
    const cs = this.openingCutscene;
    if (!cs || !cs.active) return;
    cs.beatElapsedMs += deltaMs;

    if (cs.beat === 0) {
      this.moveHeroCutscene(8 * TILE_SIZE + 8, 9 * TILE_SIZE + 8, 55, dtSec, 'right');
      const rDone = this.townLife.moveCutsceneNpc('rowan', 10.6 * TILE_SIZE + 8, 9 * TILE_SIZE + 4, 38, dtSec);
      if (rDone) this.townLife.poseCutsceneNpc('rowan', -1, cs.beatElapsedMs > 1800 && cs.beatElapsedMs < 2700);
      const mDone = this.townLife.moveCutsceneNpc('mira', 11.8 * TILE_SIZE + 8, 9 * TILE_SIZE + 14, 40, dtSec);
      if (mDone) this.townLife.poseCutsceneNpc('mira', -1);
      const pDone = this.townLife.moveCutsceneNpc('pip', 12.6 * TILE_SIZE + 8, 8.6 * TILE_SIZE + 8, 50, dtSec);
      if (pDone) this.townLife.poseCutsceneNpc('pip', -1);
      if (cs.beatElapsedMs >= 4200) this.enterCutsceneBeat(1);
    } else if (cs.beat === 1) {
      this.moveHeroCutscene(9 * TILE_SIZE, 10 * TILE_SIZE + 2, 42, dtSec, 'down');
      const mDone = this.townLife.moveCutsceneNpc('mira', 11 * TILE_SIZE + 8, 10 * TILE_SIZE + 4, 34, dtSec);
      if (mDone) this.townLife.poseCutsceneNpc('mira', -1);
      this.townLife.poseCutsceneNpc('rowan', -1);
      if (cs.beatElapsedMs >= 4500) this.enterCutsceneBeat(2);
    } else if (cs.beat === 2) {
      this.moveHeroCutscene(9 * TILE_SIZE, 9 * TILE_SIZE + 10, 40, dtSec, 'right');
      const pDone = this.townLife.moveCutsceneNpc('pip', 19.5 * TILE_SIZE + 8, 9.2 * TILE_SIZE + 8, 72, dtSec);
      if (pDone) this.townLife.poseCutsceneNpc('pip', -1, true);
      if (cs.beatElapsedMs >= 4600) this.enterCutsceneBeat(3);
    } else if (cs.beat === 3) {
      const hDone = this.moveHeroCutscene(8 * TILE_SIZE + 8, 9 * TILE_SIZE + 8, 45, dtSec, 'right');
      if (hDone && !cs.heroSaluted) {
        cs.heroSaluted = true;
        this.attackCooldownMs = 320;
        this.player.anims.play('player_atk_right');
      }
      if (this.attackCooldownMs <= 0 && hDone) {
        this.player.anims.play('player_idle_right', true);
      }
      this.townLife.poseCutsceneNpc('rowan', -1, cs.beatElapsedMs < 2400);
      const pBack = this.townLife.moveCutsceneNpc('pip', 13.5 * TILE_SIZE + 8, 8.8 * TILE_SIZE + 8, 65, dtSec);
      if (pBack) this.townLife.poseCutsceneNpc('pip', -1);
      if (cs.beatElapsedMs >= 4400) this.enterCutsceneBeat(4);
    } else if (cs.beat === 4) {
      this.moveHeroCutscene(8 * TILE_SIZE + 8, 9 * TILE_SIZE + 8, 40, dtSec, 'down');
      this.townLife.moveCutsceneNpc('rowan', 20 * TILE_SIZE, 9 * TILE_SIZE + 4, 48, dtSec);
      this.townLife.moveCutsceneNpc('mira', 21 * TILE_SIZE + 8, 9 * TILE_SIZE + 12, 50, dtSec);
      this.townLife.moveCutsceneNpc('pip', 22 * TILE_SIZE + 8, 8.8 * TILE_SIZE + 8, 62, dtSec);
      if (cs.beatElapsedMs >= 2800) {
        this.finishOpeningCutscene(false);
      }
    }
  }

  private advanceCutsceneBeat(): void {
    const cs = this.openingCutscene;
    if (!cs || !cs.active) return;
    if (cs.beat < 4) {
      this.enterCutsceneBeat(cs.beat + 1);
    } else {
      this.finishOpeningCutscene(false);
    }
  }

  private finishOpeningCutscene(skipped: boolean): void {
    if (!this.openingCutscene && uiBridge.activeModal !== 'cutscene') return;
    this.cameras.main.panEffect.reset();
    const spawnX = 8 * TILE_SIZE + 8;
    const spawnY = 9 * TILE_SIZE + 8;
    this.player.setPosition(spawnX, spawnY);
    this.facing = 'down';
    this.player.anims.play('player_idle_down');
    gameStore.state.playerPos = { x: spawnX, y: spawnY };
    this.cameras.main.startFollow(this.player, true, 0.18, 0.18);

    if (skipped) {
      this.townLife.restoreDefaultNpcSpots();
    }
    this.townLife.setCutsceneMode(false);

    const { story } = ensureStoryAndRelations(gameStore.state);
    story.introShown = true;
    this.openingCutscene = null;
    uiBridge.cutsceneCaption = null;
    uiBridge.activeModal = null;

    const heroName = getHeroName(gameStore.state);
    worldEvents.emit('toast', {
      text: skipped
        ? `Scene dilewati! Kendali penuh di tanganmu, ${heroName}.`
        : `Selamat berpetualang, ${heroName}! Bab 1: Akar Kehidupan dimulai.`,
      tone: 'success'
    });
    worldEvents.emit('hud_refresh');
    (document.querySelector('canvas') as HTMLElement | null)?.focus?.();
  }

  private rebuildStaticSolids(): void {
    this.activeStaticSolids = buildZoneStaticSolids(
      this.zoneDef,
      this.resourceNodes.map((n) => n.def),
      gameStore.state.openedChests
    );
  }

  private hasTownLife(zoneId: ZoneId): boolean {
    return zoneId === 'farm' || zoneId === 'inn' || zoneId === 'wild_forest' || zoneId === 'highland_peaks';
  }

  private moveWithCollision(dx: number, dy: number): void {
    const curFoot = getFootBox(this.player.x, this.player.y, PLAYER_FOOT_BOX);
    const npcSolids = this.hasTownLife(this.zoneDef.id)
      ? this.townLife.getNpcSolidRects().filter((r) => !boxesOverlap(curFoot, r))
      : [];
    const solids = npcSolids.length > 0 ? [...this.activeStaticSolids, ...npcSolids] : this.activeStaticSolids;
    const next = sweepMoveWithCollision(
      this.player.x,
      this.player.y,
      dx,
      dy,
      PLAYER_FOOT_BOX,
      this.zoneDef,
      solids,
      true
    );
    this.player.x = next.x;
    this.player.y = next.y;
  }

  private updateShadowsAndLighting(atmos: AtmosphereSnapshot): void {
    if (this.playerShadow && this.player) {
      this.playerShadow.setPosition(
        this.player.x + atmos.sunShadow.offsetX * 0.45,
        this.player.y + 13 + atmos.sunShadow.offsetY * 0.5
      );
      this.playerShadow.setScale(0.58 * atmos.sunShadow.scaleX, 0.58);
      this.playerShadow.setAlpha(atmos.sunShadow.alpha);
    }

    if (this.heroLightGlow && this.player) {
      this.heroLightGlow.setPosition(this.player.x, this.player.y + 2);
      const breathe = 0.92 + Math.sin(this.time.now * 0.004) * 0.08;
      this.heroLightGlow.setAlpha(atmos.heroLightIntensity * 0.36 * breathe);
    }

    for (const s of this.envShadows) {
      s.img.setPosition(s.baseX + atmos.sunShadow.offsetX * 0.95, s.baseY + atmos.sunShadow.offsetY * 0.65);
      s.img.setScale(s.scaleX * atmos.sunShadow.scaleX, s.scaleY);
      s.img.setAlpha(atmos.sunShadow.alpha * 0.85);
    }

    for (const node of this.resourceNodes) {
      if (node.def.kind === 'tree' || node.def.kind === 'pine_tree' || !node.shadow) continue;
      const rx = node.def.tx * TILE_SIZE + 8;
      const ry = node.def.ty * TILE_SIZE + 15;
      node.shadow.setPosition(rx + atmos.sunShadow.offsetX * 0.55, ry + atmos.sunShadow.offsetY * 0.45);
      node.shadow.setScale(0.62 * atmos.sunShadow.scaleX, 0.52);
      node.shadow.setAlpha(atmos.sunShadow.alpha);
    }
  }

  private updateDepthAndCanopyFade(deltaMs: number): void {
    const playerFootY = this.player.y + PLAYER_FOOT_BOX.bottomOffset;
    this.player.setDepth(calcYDepth(playerFootY));

    const smooth = Math.min(1, deltaMs * 0.015);
    for (const node of this.resourceNodes) {
      if (node.def.kind !== 'tree' && node.def.kind !== 'pine_tree') continue;
      const treeX = node.def.tx * TILE_SIZE + 8;
      const treeY = node.def.ty * TILE_SIZE + 12;
      const occluded = isEntityOccludedByTree(this.player.x, this.player.y, playerFootY, treeX, treeY);
      const targetAlpha = occluded ? 0.56 : 1;
      node.sprite.setAlpha(node.sprite.alpha + (targetAlpha - node.sprite.alpha) * smooth);
    }

    const playerVisualBox: Rect = {
      x0: this.player.x - 9,
      y0: this.player.y - 14,
      x1: this.player.x + 9,
      y1: playerFootY
    };

    for (const bush of this.ambient.bushes) {
      const occluded =
        playerFootY < bush.y &&
        boxesOverlap(playerVisualBox, {
          x0: bush.x - 12,
          y0: bush.y - 18,
          x1: bush.x + 12,
          y1: bush.y - 2
        });
      const targetAlpha = occluded ? 0.68 : 1;
      bush.setAlpha(bush.alpha + (targetAlpha - bush.alpha) * smooth);
    }

    for (const s of this.canopyStructures) {
      const occluded = playerFootY < s.groundY && boxesOverlap(playerVisualBox, s.roofBox);
      const targetAlpha = occluded ? s.minAlpha : 1;
      s.img.setAlpha(s.img.alpha + (targetAlpha - s.img.alpha) * smooth);
    }
  }

  private facingVector(): { x: number; y: number } {
    if (this.facing === 'up') return { x: 0, y: -1 };
    if (this.facing === 'down') return { x: 0, y: 1 };
    if (this.facing === 'left') return { x: -1, y: 0 };
    return { x: 1, y: 0 };
  }

  private faceTowardPointer(ptr: Phaser.Input.Pointer): void {
    const worldPt = this.cameras.main.getWorldPoint(ptr.x, ptr.y);
    const dx = worldPt.x - this.player.x;
    const dy = worldPt.y - this.player.y;
    if (Math.abs(dx) >= Math.abs(dy)) {
      this.facing = dx < 0 ? 'left' : 'right';
    } else {
      this.facing = dy < 0 ? 'up' : 'down';
    }
  }

  private getTargetWorldTile(): { tx: number; ty: number } {
    const vec = this.facingVector();
    return {
      tx: Math.floor((this.player.x + vec.x * 14) / TILE_SIZE),
      ty: Math.floor((this.player.y + 6 + vec.y * 14) / TILE_SIZE)
    };
  }

  private updateTargetingAndPrompts(): void {
    const { tx, ty } = this.getTargetWorldTile();
    const slot = gameStore.getSelectedQuickbarSlot();
    const item = slot ? ITEMS[slot.itemId] : undefined;

    if (this.fishingSession) {
      this.tileCursor.setVisible(false);
      uiBridge.nearbyPrompt =
        this.fishingSession.phase === 'bite'
          ? '🎣 IKAN MENYAMBAR! Tekan [J] / [F] / Klik untuk Tarik!'
          : '🎣 Menunggu kail ditarik... (Berjalan untuk membatalkan)';
      return;
    }

    // Farm tile highlight
    if (this.zoneDef.id === 'farm' && this.zoneDef.farmOrigin && (item?.category === 'tool' || item?.category === 'seed')) {
      const fx = tx - this.zoneDef.farmOrigin.tx;
      const fy = ty - this.zoneDef.farmOrigin.ty;
      const tile = getFarmTile(gameStore.state, fx, fy);
      if (tile) {
        this.tileCursor.setPosition(tx * TILE_SIZE + 8, ty * TILE_SIZE + 8).setVisible(true);
        const charged = this.isCharging && this.chargeElapsedMs >= 380;
        this.tileCursor.setStrokeStyle(1, charged ? 0x4fd1c5 : 0xfef08a, 0.95);
        const cropTxt = tile.cropId
          ? `${CROPS[tile.cropId].name} Lv.${tile.cropLevel} (${Math.floor(tile.cropDaysGrown)}/${CROPS[tile.cropId].growthDays}h)`
          : tile.tilled
            ? 'Tanah Tercangkul'
            : 'Tanah Kebun';
        uiBridge.nearbyPrompt = `${cropTxt} | Kesuburan: ${tile.soilHealth}%`;
        return;
      }
    }
    this.tileCursor.setVisible(false);

    // Check harvestable crop nearby
    if (this.zoneDef.id === 'farm' && this.zoneDef.farmOrigin) {
      const fx = tx - this.zoneDef.farmOrigin.tx;
      const fy = ty - this.zoneDef.farmOrigin.ty;
      const tile = getFarmTile(gameStore.state, fx, fy);
      if (tile?.readyToHarvest && tile.cropId) {
        uiBridge.nearbyPrompt = `[F] Panen ${CROPS[tile.cropId].name} (Lv.${tile.cropLevel})`;
        return;
      }
    }

    // Check town & outpost NPCs + animals nearby
    if (this.hasTownLife(this.zoneDef.id)) {
      const npcReach = this.zoneDef.id === 'inn' ? 48 : 28;
      const nearNpc = this.townLife.findNearbyNpc(this.player.x, this.player.y, npcReach);
      if (nearNpc) {
        uiBridge.nearbyPrompt = `[F] Bicara dengan ${nearNpc.name}`;
        return;
      }
      const nearAnimal = this.townLife.findNearbyAnimal(this.player.x, this.player.y);
      if (nearAnimal) {
        uiBridge.nearbyPrompt = nearAnimal.label;
        return;
      }
    }

    // Check interactable nearby
    const near = this.findNearestInteractable();
    if (near) {
      uiBridge.nearbyPrompt = near.label;
      return;
    }

    // Check portal nearby
    const nearPortal = this.zoneDef.portals.find(
      (p) => Phaser.Math.Distance.Between(this.player.x, this.player.y, p.tx * TILE_SIZE + 8, p.ty * TILE_SIZE + 8) < 22
    );
    if (nearPortal) {
      const locked = nearPortal.requiresRoomClear && !this.combat.isRoomCleared(this.zoneDef);
      uiBridge.nearbyPrompt = locked ? 'Hancurkan semua Monster Gate dulu!' : `Portal: ${nearPortal.label}`;
      return;
    }

    const fishWater = findTargetFishingTile(this.zoneDef, this.player.x, this.player.y, this.facing);
    if (fishWater) {
      if (item?.toolTier?.toolType === 'fishing_rod') {
        uiBridge.nearbyPrompt = '[J] / [F] / Klik · Lempar Pancing (Tanpa Umpan)';
        return;
      }
      if (gameStore.state.inventory.some((s) => s.itemId === 'fishing_rod')) {
        uiBridge.nearbyPrompt = '[F] Mancing di Sungai/Danau (Tanpa Umpan)';
        return;
      }
      if (!gameStore.state.story?.finnRodGiven) {
        uiBridge.nearbyPrompt = 'Temui Finn di Dermaga Danau Selatan untuk Joran Gratis!';
        return;
      }
    }

    uiBridge.nearbyPrompt = null;
  }

  private findNearestInteractable(): InteractableDef | undefined {
    for (const entry of this.interactSprites) {
      const d = Phaser.Math.Distance.Between(this.player.x, this.player.y, entry.sprite.x, entry.sprite.y);
      if (d <= 24) return entry.def;
    }
    return undefined;
  }

  private tryDash(): void {
    if (uiBridge.activeModal || this.dashCooldownMs > 0 || this.dashTimerMs > 0) return;
    let ix = 0;
    let iy = 0;
    if (this.cursors.left.isDown || this.keys.A.isDown) ix -= 1;
    if (this.cursors.right.isDown || this.keys.D.isDown) ix += 1;
    if (this.cursors.up.isDown || this.keys.W.isDown) iy -= 1;
    if (this.cursors.down.isDown || this.keys.S.isDown) iy += 1;
    if (ix !== 0 || iy !== 0) {
      const len = Math.hypot(ix, iy);
      this.dashDirX = ix / len;
      this.dashDirY = iy / len;
    } else {
      const f = this.facingVector();
      this.dashDirX = f.x;
      this.dashDirY = f.y;
    }
    this.dashTimerMs = 155;
    this.dashCooldownMs = 680;
    this.iframeMs = 340;
    soundManager.playSfx('dash', 0.35);

    // Ghost trail
    const ghost = this.add
      .sprite(this.player.x, this.player.y, this.player.texture.key, this.player.frame.name)
      .setScale(PLAYER_RENDER_SCALE)
      .setAlpha(0.45)
      .setTint(0x63b3ed)
      .setDepth(calcYDepth(this.player.y + 13) - 1);
    this.tweens.add({ targets: ghost, alpha: 0, duration: 220, onComplete: () => ghost.destroy() });
  }

  private executePrimaryAction(isCharged: boolean): void {
    if (this.fishingSession) {
      this.handleFishingAction();
      return;
    }
    if (this.attackCooldownMs > 0) return;
    const slot = gameStore.getSelectedQuickbarSlot();
    const item = slot ? ITEMS[slot.itemId] : undefined;

    // 1. Consumables
    if (item?.category === 'consumable' && slot) {
      const res = gameStore.consumeSlot(slot.slotId);
      if (res.ok) {
        soundManager.playSfx('heal');
        worldEvents.emit('toast', { text: res.message, tone: 'success' });
      }
      return;
    }

    // 1b. Baitless Fishing Rod anywhere near river/lake water
    if (item?.toolTier?.toolType === 'fishing_rod') {
      this.startFishingCast();
      return;
    }

    // 2. Farming Tools / Seeds on Farm
    if (this.zoneDef.id === 'farm' && this.zoneDef.farmOrigin && (item?.category === 'tool' || item?.category === 'seed')) {
      const { tx, ty } = this.getTargetWorldTile();
      const fx = tx - this.zoneDef.farmOrigin.tx;
      const fy = ty - this.zoneDef.farmOrigin.ty;
      if (getFarmTile(gameStore.state, fx, fy)) {
        this.performFarmAction(fx, fy, slot!, item, isCharged);
        return;
      }
    }

    // 3. Weapon Combat / Resource Gathering
    this.performWeaponAttack(isCharged);
  }

  private performFarmAction(
    fx: number,
    fy: number,
    slot: { slotId: string; itemId: string },
    item: (typeof ITEMS)[string],
    isCharged: boolean
  ): void {
    const farmTx = (this.zoneDef.farmOrigin?.tx ?? 0) + fx;
    const farmTy = (this.zoneDef.farmOrigin?.ty ?? 0) + fy;
    const targetWx = farmTx * TILE_SIZE + 8;
    const targetWy = farmTy * TILE_SIZE + 8;

    if (item.category === 'seed') {
      this.player.anims.play(`player_plant_${this.facing}`);
      this.attackCooldownMs = 310;
      this.spawnHeldItemBadge(item.itemId, 280);
      const res = plantSeedOnTile(gameStore.state, fx, fy, item.itemId);
      if (res.ok) {
        gameStore.consumeOneFromSlot(slot.slotId);
        soundManager.playSfx('hoe', 0.35);
        this.spawnFarmActionParticles(targetWx, targetWy, 'seed');
        this.refreshFarmVisuals();
        this.runStoryCheck();
      } else if (res.message) {
        worldEvents.emit('toast', { text: res.message, tone: 'warn' });
      }
      return;
    }

    if (item.toolTier) {
      const area = isCharged ? item.toolTier.chargeRadius : 'single';
      const coords = getAreaCoords(fx, fy, this.facing, area);
      const rpCost = area === 'single' ? item.toolTier.rpCost : item.toolTier.rpCost * 2;

      if (item.toolTier.toolType === 'hoe') {
        this.player.anims.play(`player_hoe_${this.facing}`);
        this.attackCooldownMs = 320;
        this.spawnHeldItemBadge(item.itemId, 280);
        const res = useHoeOnTiles(gameStore.state, coords, rpCost);
        if (res.changed > 0) {
          soundManager.playSfx('hoe');
          for (const c of coords) {
            this.spawnFarmActionParticles(
              ((this.zoneDef.farmOrigin?.tx ?? 0) + c.x) * TILE_SIZE + 8,
              ((this.zoneDef.farmOrigin?.ty ?? 0) + c.y) * TILE_SIZE + 8,
              'hoe'
            );
          }
          this.refreshFarmVisuals();
        }
        if (res.fainted) this.handleFaint('Kehabisan RP & HP saat mencangkul!');
      } else if (item.toolTier.toolType === 'watering_can') {
        this.player.anims.play(`player_water_${this.facing}`);
        this.attackCooldownMs = 350;
        this.spawnHeldItemBadge(item.itemId, 320);
        const res = useWateringCanOnTiles(gameStore.state, coords, rpCost);
        if (res.changed > 0) {
          soundManager.playSfx('water');
          for (const c of coords) {
            this.spawnFarmActionParticles(
              ((this.zoneDef.farmOrigin?.tx ?? 0) + c.x) * TILE_SIZE + 8,
              ((this.zoneDef.farmOrigin?.ty ?? 0) + c.y) * TILE_SIZE + 8,
              'water'
            );
          }
          this.refreshFarmVisuals();
        }
        if (res.fainted) this.handleFaint('Kehabisan RP & HP saat menyiram!');
      } else if (item.toolTier.toolType === 'fertilizer') {
        this.player.anims.play(`player_plant_${this.facing}`);
        this.attackCooldownMs = 300;
        this.spawnHeldItemBadge(item.itemId, 280);
        const res = applyFertilizerOnTile(gameStore.state, fx, fy);
        if (res.ok) {
          gameStore.consumeOneFromSlot(slot.slotId);
          soundManager.playSfx('harvest', 0.35);
          this.spawnFarmActionParticles(targetWx, targetWy, 'fertilizer');
          worldEvents.emit('toast', { text: res.message!, tone: 'success' });
          this.refreshFarmVisuals();
        } else if (res.message) {
          worldEvents.emit('toast', { text: res.message, tone: 'warn' });
        }
      }
    }
  }

  private performWeaponAttack(isCharged: boolean): void {
    const weaponSlot = gameStore.state.inventory.find(
      (s) => s.slotId === gameStore.state.player.equippedGear.weaponSlotId
    );
    const baseWeapon = weaponSlot ? ITEMS[weaponSlot.itemId] : ITEMS.broad_short_sword;
    const profile = baseWeapon.weaponProfile!;
    const derived = getDerivedStats(gameStore.state);

    this.player.anims.play(`player_atk_${this.facing}`);
    this.attackCooldownMs = profile.attackCooldownMs;
    this.comboIndex = (this.comboIndex + 1) % profile.comboHits;
    this.comboResetMs = 750;

    const vec = this.facingVector();
    const angleRad = Math.atan2(vec.y, vec.x);

    // Try hitting resource nodes (trees / ores)
    this.tryHitResourceNode(this.player.x + vec.x * 18, this.player.y + vec.y * 18);

    const skillMap: Record<string, SkillId> = {
      short_sword: 'short_sword',
      long_sword: 'long_sword',
      spear: 'spear',
      dual_blades: 'dual_blades',
      staff: 'magic',
      bow: 'hunting'
    };
    const skillId = skillMap[profile.weaponClass] ?? 'short_sword';

    if (profile.weaponClass === 'bow') {
      soundManager.playSfx('dash', 0.42);
      this.spawnHeldItemBadge(baseWeapon.itemId, 220);
      const speed = isCharged ? 235 : 195;
      const dmg = Math.round(derived.atk * (isCharged ? 1.75 : 1.0));
      this.combat.spawnProjectile(
        this.player.x,
        this.player.y,
        vec.x * speed,
        vec.y * speed,
        true,
        dmg,
        derived.element,
        true
      );
      gainSkillExp(gameStore.state.player, 'hunting', 2);
      return;
    }

    if (profile.isRanged) {
      soundManager.playSfx('magic');
      const speed = isCharged ? 185 : 150;
      const dmg = Math.round(derived.matk * (isCharged ? 1.8 : 1.0));
      const elem: ElementType = derived.element === 'neutral' ? 'wind' : derived.element;
      this.combat.spawnProjectile(this.player.x, this.player.y, vec.x * speed, vec.y * speed, true, dmg, elem);
      gainSkillExp(gameStore.state.player, 'magic', 4);
      return;
    }

    soundManager.playSfx('slash');
    const fxSprite = this.add
      .sprite(this.player.x + vec.x * 15, this.player.y + vec.y * 15, 'fx', this.comboIndex % 3)
      .setRotation(angleRad)
      .setDepth(DEPTH_AIR_FX);
    if (isCharged) fxSprite.setScale(1.4).setTint(0x4fd1c5);
    this.time.delayedCall(120, () => fxSprite.destroy());

    const comboMult = isCharged ? 1.75 : 1 + this.comboIndex * 0.14;
    const combatHits = this.combat.playerMeleeSweep(
      this.player.x,
      this.player.y,
      angleRad,
      isCharged ? profile.rangePx + 10 : profile.rangePx,
      isCharged ? Math.max(150, profile.arcDegrees) : profile.arcDegrees,
      derived.atk,
      comboMult,
      derived.element,
      skillId,
      this.zoneDef
    );
    const huntHits = this.hunting.handleMeleeSweep(
      this.player.x,
      this.player.y,
      angleRad,
      isCharged ? profile.rangePx + 10 : profile.rangePx,
      isCharged ? Math.max(150, profile.arcDegrees) : profile.arcDegrees,
      derived.atk,
      comboMult,
      skillId,
      this.zoneDef
    );
    if (combatHits + huntHits === 0 && isCharged) {
      // Gentle feedback without spam
    }
  }

  private tryHitResourceNode(hx: number, hy: number): void {
    for (let i = this.resourceNodes.length - 1; i >= 0; i--) {
      const node = this.resourceNodes[i];
      const wx = node.def.tx * TILE_SIZE + 8;
      const wy = node.def.ty * TILE_SIZE + 8;
      if (Phaser.Math.Distance.Between(hx, hy, wx, wy) <= 22) {
        node.hp -= 1;
        soundManager.playSfx('hoe', 0.4);
        this.tweens.add({ targets: node.sprite, x: wx + 2, duration: 50, yoyo: true });
        if (node.hp <= 0) {
          this.tweens.killTweensOf(node.sprite);
          const isTree = node.def.kind === 'tree' || node.def.kind === 'pine_tree';
          if (isTree) {
            this.ambient.removeSwayingTree(node.sprite);
          } else {
            node.shadow?.destroy();
          }
          node.sprite.destroy();
          this.resourceNodes.splice(i, 1);
          this.rebuildStaticSolids();
          const dropId =
            node.def.kind === 'pine_tree'
              ? Math.random() < 0.42
                ? 'pine_resin'
                : 'wood'
              : node.def.kind === 'tree'
                ? 'wood'
                : node.def.kind === 'cobalt_rock'
                  ? Math.random() < 0.78
                    ? 'cobalt_ore'
                    : 'ancient_amber'
                  : node.def.kind === 'fire_crystal'
                    ? 'fire_crystal'
                    : Math.random() < 0.72
                      ? 'iron_ore'
                      : 'stone';
          const qty = isTree ? 2 : 1;
          const skill: SkillId = isTree ? 'logging' : 'mining';
          gainSkillExp(gameStore.state.player, skill, 10);
          const res = gameStore.addOrDropItem(this.zoneDef.id, wx, wy, dropId, qty, 1);
          this.syncWorldDrops();
          worldEvents.emit('toast', {
            text: res.dropped ? 'Tas Penuh! Material jatuh di tanah.' : `+${qty} ${ITEMS[dropId].name}`,
            tone: res.dropped ? 'warn' : 'success'
          });
        }
        break;
      }
    }
  }

  private triggerActiveSkill(slotIdx: number): void {
    if (uiBridge.activeModal) return;
    const skillId = gameStore.state.player.equippedActiveSkills[slotIdx];
    if (!skillId) return;
    if (uiBridge.skillCooldowns[slotIdx] > 0) {
      worldEvents.emit('toast', { text: 'Skill masih cooldown!', tone: 'warn' });
      return;
    }

    const def = ACTIVE_SKILLS[skillId];
    const rpRes = spendRpOrHp(gameStore.state.player, def.rpCost);
    if (rpRes.lowRp) soundManager.playSfx('alert');
    uiBridge.skillCooldowns[slotIdx] = def.cooldownSec;

    const derived = getDerivedStats(gameStore.state);
    const vec = this.facingVector();
    const ang = Math.atan2(vec.y, vec.x);

    if (skillId === 'heal') {
      soundManager.playSfx('heal');
      const healAmt = Math.round(40 + derived.matk * def.powerMultiplier);
      gameStore.state.player.hp = Math.min(derived.maxHp, gameStore.state.player.hp + healAmt);
      const ring = this.add.sprite(this.player.x, this.player.y, 'fx', 4).setDepth(DEPTH_AIR_FX);
      this.tweens.add({ targets: ring, scale: 1.5, alpha: 0, duration: 350, onComplete: () => ring.destroy() });
      gainSkillExp(gameStore.state.player, 'magic', 8);
      worldEvents.emit('toast', { text: `Rune Heal: +${healAmt} HP`, tone: 'success' });
    } else if (skillId === 'fireball') {
      soundManager.playSfx('magic');
      this.combat.spawnProjectile(
        this.player.x,
        this.player.y,
        vec.x * 165,
        vec.y * 165,
        true,
        Math.round(derived.matk * def.powerMultiplier),
        'fire'
      );
      gainSkillExp(gameStore.state.player, 'magic', 8);
    } else if (skillId === 'dash_slash') {
      soundManager.playSfx('slash');
      this.iframeMs = 300;
      this.moveWithCollision(vec.x * 28, vec.y * 28);
      this.combat.playerMeleeSweep(
        this.player.x,
        this.player.y,
        ang,
        46,
        130,
        derived.atk,
        def.powerMultiplier,
        'wind',
        'short_sword',
        this.zoneDef
      );
    } else if (skillId === 'whirlwind') {
      soundManager.playSfx('slash');
      const fx = this.add.sprite(this.player.x, this.player.y, 'fx', 2).setScale(1.7).setDepth(DEPTH_AIR_FX);
      this.tweens.add({ targets: fx, angle: 360, alpha: 0, duration: 300, onComplete: () => fx.destroy() });
      this.combat.playerMeleeSweep(
        this.player.x,
        this.player.y,
        ang,
        46,
        360,
        derived.atk,
        def.powerMultiplier,
        derived.element,
        'long_sword',
        this.zoneDef
      );
    } else if (skillId === 'earth_spike') {
      soundManager.playSfx('forge');
      const fx = this.add.sprite(this.player.x + vec.x * 20, this.player.y + vec.y * 20, 'fx', 5).setScale(1.8).setDepth(DEPTH_AIR_FX);
      this.tweens.add({ targets: fx, alpha: 0, duration: 380, onComplete: () => fx.destroy() });
      this.combat.playerMeleeSweep(
        this.player.x + vec.x * 16,
        this.player.y + vec.y * 16,
        ang,
        54,
        360,
        Math.max(derived.atk, derived.matk),
        def.powerMultiplier,
        'earth',
        'magic',
        this.zoneDef
      );
    }

    if (rpRes.fainted) {
      this.handleFaint('Kehabisan RP & HP saat menggunakan Skill!');
    }
  }

  private handleInteract(): void {
    if (uiBridge.activeModal || this.transitionBusy) return;
    if (this.fishingSession) {
      this.handleFishingAction();
      return;
    }

    // 1. Harvest ready crop in front of player
    if (this.zoneDef.id === 'farm' && this.zoneDef.farmOrigin) {
      const { tx, ty } = this.getTargetWorldTile();
      const fx = tx - this.zoneDef.farmOrigin.tx;
      const fy = ty - this.zoneDef.farmOrigin.ty;
      const res = harvestTile(gameStore.state, fx, fy, (id, q, lv) =>
        !gameStore.addOrDropItem('farm', this.player.x, this.player.y, id, q, lv).dropped
      );
      if (res.harvested && res.itemId) {
        soundManager.playSfx('harvest');
        this.refreshFarmVisuals();
        this.syncWorldDrops();
        worldEvents.emit('toast', {
          text: res.overflowed
            ? 'Tas Penuh! Hasil panen jatuh di tanah.'
            : `Panen ${ITEMS[res.itemId].name} (Lv.${res.level})!`,
          tone: res.overflowed ? 'warn' : 'success'
        });
        return;
      }
    }

    // 2. Town & Outpost NPCs + Animals interaction
    if (this.hasTownLife(this.zoneDef.id)) {
      const npcReach = this.zoneDef.id === 'inn' ? 48 : 28;
      const nearNpc = this.townLife.findNearbyNpc(this.player.x, this.player.y, npcReach);
      if (nearNpc) {
        const prevChap = ensureStoryAndRelations(gameStore.state).story.chapter;
        const res = talkToNpc(gameStore.state, nearNpc.id, (id, q, lv) =>
          gameStore.addItem(id, q, lv)
        );
        soundManager.playSfx('coin', 0.2);
        uiBridge.activeNpcId = nearNpc.id;
        uiBridge.dialogueLineIndex = 0;
        uiBridge.giftReactionText = null;
        const nextChap = ensureStoryAndRelations(gameStore.state).story.chapter;
        for (const msg of res.storyAnnouncements) {
          soundManager.playSfx('levelup');
          worldEvents.emit('toast', { text: msg, tone: 'success' });
        }
        if (nextChap > prevChap && nextChap >= 2) {
          uiBridge.pendingStoryEvent = getChapterStoryEvent(
            nextChap as 2 | 3 | 4 | 5,
            getHeroName(gameStore.state)
          );
        }
        worldEvents.emit('open_modal', 'dialogue');
        return;
      }
      const nearAnimal = this.townLife.findNearbyAnimal(this.player.x, this.player.y);
      if (nearAnimal) {
        this.townLife.petAnimal(nearAnimal, gameStore.state, (id, q, lv) =>
          gameStore.addItem(id, q, lv)
        );
        return;
      }
    }

    // 3. Interactables
    const near = this.findNearestInteractable();
    if (near) {
      if (near.kind === 'chest' && near.chestLoot) {
        if (!gameStore.state.openedChests.includes(near.id)) {
          gameStore.state.openedChests.push(near.id);
          soundManager.playSfx('levelup');
          const names: string[] = [];
          for (const loot of near.chestLoot) {
            gameStore.addOrDropItem(this.zoneDef.id, this.player.x, this.player.y, loot.itemId, loot.qty, 1);
            names.push(`${ITEMS[loot.itemId].name} x${loot.qty}`);
          }
          this.loadZone(this.zoneDef.id, Math.floor(this.player.x / TILE_SIZE), Math.floor(this.player.y / TILE_SIZE));
          worldEvents.emit('toast', { text: `Peti Harta dibuka: ${names.join(', ')}!`, tone: 'success' });
        }
        return;
      }
      if (near.kind === 'notice_board') {
        this.runStoryCheck();
        worldEvents.emit('open_modal', 'notice_board');
        return;
      }
      if (near.kind === 'shop') {
        if (near.id === 'finn_dock_shop') {
          const sp = triggerNpcSpecial(gameStore.state, 'finn', (id, q, lv) => gameStore.addItem(id, q, lv));
          if (sp.message.includes('GRATIS')) {
            soundManager.playSfx('levelup');
            worldEvents.emit('toast', { text: sp.message, tone: 'success' });
          }
        }
        uiBridge.activeShopId = near.shopId ?? 'seed_shop';
        worldEvents.emit('open_modal', 'shop');
        return;
      }
      worldEvents.emit('open_modal', near.kind === 'shipping_bin' ? 'shipping' : near.kind);
      return;
    }

    // 4. River & Lake Baitless Fishing via [F] anywhere near water
    const fishTarget = findTargetFishingTile(this.zoneDef, this.player.x, this.player.y, this.facing);
    if (fishTarget) {
      if (gameStore.state.inventory.some((s) => s.itemId === 'fishing_rod')) {
        this.startFishingCast();
      } else {
        worldEvents.emit('toast', {
          text: 'Kamu belum punya alat pancing! Temui Finn di Dermaga Danau Selatan untuk Joran Gratis!',
          tone: 'warn'
        });
      }
    }
  }

  private runStoryCheck(): void {
    const prevChap = ensureStoryAndRelations(gameStore.state).story.chapter;
    const msgs = evaluateStoryProgress(gameStore.state, (id, q, lv) =>
      gameStore.addItem(id, q, lv)
    );
    const nextChap = ensureStoryAndRelations(gameStore.state).story.chapter;
    for (const m of msgs) {
      soundManager.playSfx('levelup');
      worldEvents.emit('toast', { text: m, tone: 'success' });
    }
    if (nextChap > prevChap && nextChap >= 2) {
      const ev = getChapterStoryEvent(nextChap as 2 | 3 | 4 | 5, getHeroName(gameStore.state));
      if (uiBridge.activeModal && uiBridge.activeModal !== 'story_event') {
        uiBridge.pendingStoryEvent = ev;
      } else {
        worldEvents.emit('story_event', ev);
      }
    }
    worldEvents.emit('hud_refresh');
  }

  private checkWorldDropPickups(): void {
    for (let i = gameStore.state.worldDrops.length - 1; i >= 0; i--) {
      const drop = gameStore.state.worldDrops[i];
      if (drop.zone !== this.zoneDef.id) continue;
      if (Phaser.Math.Distance.Between(this.player.x, this.player.y, drop.x, drop.y) <= 14) {
        const ok = gameStore.addItem(drop.itemId, drop.quantity, drop.level, drop.weaponInstanceId);
        if (ok) {
          gameStore.state.worldDrops.splice(i, 1);
          soundManager.playSfx('coin', 0.3);
          this.syncWorldDrops();
        }
      }
    }
  }

  private checkPortalEntry(): void {
    if (this.portalLockMs > 0 || this.transitionBusy) return;
    for (const p of this.zoneDef.portals) {
      const px = p.tx * TILE_SIZE + 8;
      const py = p.ty * TILE_SIZE + 8;
      if (Phaser.Math.Distance.Between(this.player.x, this.player.y, px, py) <= 10) {
        if (p.requiresRoomClear && !this.combat.isRoomCleared(this.zoneDef)) {
          this.portalLockMs = 600;
          soundManager.playSfx('alert');
          worldEvents.emit('toast', { text: 'Hancurkan semua Monster Gate terlebih dahulu!', tone: 'warn' });
          return;
        }
        this.transitionBusy = true;
        this.cameras.main.fadeOut(120, 10, 15, 25);
        this.cameras.main.once('camerafadeoutcomplete', () => {
          this.loadZone(p.targetZone, p.spawnTx, p.spawnTy);
          this.cameras.main.fadeIn(120, 10, 15, 25);
          this.transitionBusy = false;
        });
        return;
      }
    }
  }

  private handlePlayerDamaged(rawAtk: number, _elem: ElementType): void {
    if (this.iframeMs > 0 || this.transitionBusy) return;
    this.iframeMs = 550;
    const derived = getDerivedStats(gameStore.state);
    const dmg = calculateMonsterHitDamage(rawAtk, derived.def);
    gameStore.state.player.hp = Math.max(0, gameStore.state.player.hp - dmg);
    gainSkillExp(gameStore.state.player, 'resistance', 5);
    soundManager.playSfx('hit', 0.5);

    this.combat.showFloatingNumber(this.player.x, this.player.y - 14, `-${dmg}`, '#fc8181');
    this.player.setTint(0xf56565);
    this.time.delayedCall(150, () => this.player?.clearTint());

    if (gameStore.state.player.hp <= 0) {
      this.handleFaint('HP habis dikalahkan monster!');
    }
  }

  private performSleep(fainted: boolean): void {
    if (this.transitionBusy) return;
    this.transitionBusy = true;
    this.cameras.main.fadeOut(220, 8, 12, 20);
    this.cameras.main.once('camerafadeoutcomplete', () => {
      const res = transitionToNextDay(gameStore.state, { fainted });
      gameStore.saveGame();
      this.loadZone('house', 5, 9);
      this.cameras.main.fadeIn(220, 8, 12, 20);
      this.transitionBusy = false;

      if (fainted) {
        worldEvents.emit('toast', {
          text: `Pingsan! Terbangun pukul 08:00 (Biaya Klinik -${res.clinicFeeGold}G).`,
          tone: 'danger'
        });
      } else {
        soundManager.playSfx('heal');
        worldEvents.emit('toast', {
          text: `Hari ke-${res.day} (${res.weather === 'rainy' ? 'Hujan - kebun tersiram otomatis!' : 'Pagi cerah'}) | Auto-Save tersimpan.`,
          tone: 'success'
        });
      }
      if (res.shippingPaidGold > 0) {
        soundManager.playSfx('coin');
        worldEvents.emit('toast', {
          text: `Shipping Bin cair: +${res.shippingPaidGold} Gold!`,
          tone: 'success'
        });
      }
    });
  }

  private handleFaint(reason: string): void {
    soundManager.playSfx('alert');
    worldEvents.emit('toast', { text: reason, tone: 'danger' });
    this.performSleep(true);
  }

  private isBowEquipped(): boolean {
    const slot = gameStore.state.inventory.find(
      (s) => s.slotId === gameStore.state.player.equippedGear.weaponSlotId
    );
    return (slot ? ITEMS[slot.itemId]?.weaponProfile?.weaponClass : undefined) === 'bow';
  }

  private startFishingCast(): void {
    const target = findTargetFishingTile(this.zoneDef, this.player.x, this.player.y, this.facing);
    if (!target) {
      worldEvents.emit('toast', {
        text: 'Hadapkan karakter ke arah sungai atau danau untuk memancing!',
        tone: 'warn'
      });
      return;
    }

    const res = spendRpOrHp(gameStore.state.player, 2);
    if (res.fainted) {
      this.handleFaint('Kehabisan RP & HP saat memancing!');
      return;
    }

    this.cancelFishingSession();
    this.attackCooldownMs = 210;
    const castFacing = this.facing;
    this.player.anims.play(`player_fish_cast_${castFacing}`);
    this.spawnHeldItemBadge('fishing_rod', 240);
    soundManager.playSfx('cast', 0.45);

    const bx = target.tx * TILE_SIZE + 8;
    const by = target.ty * TILE_SIZE + 8;
    const ripple = this.add.circle(bx, by, 4, 0x90cdf4, 0.25).setStrokeStyle(1, 0xe2e8f0, 0.7).setDepth(DEPTH_SOIL + 1);
    const bobber = this.add.circle(bx, by, 2.5, 0xf56565, 1).setStrokeStyle(1, 0xffffff, 1).setDepth(DEPTH_AIR_FX);
    const lineGfx = this.add.graphics().setDepth(DEPTH_AIR_FX - 1);

    const fishingLv = gameStore.state.player.skillLevels.fishing?.level ?? 1;
    const session = {
      phase: 'waiting' as const,
      timerMs: rollBiteDelayMs(fishingLv),
      expireMs: 2600,
      targetTx: target.tx,
      targetTy: target.ty,
      bobber,
      ripple,
      lineGfx
    };
    this.fishingSession = session;
    this.player.once(Phaser.Animations.Events.ANIMATION_COMPLETE, (anim: Phaser.Animations.Animation) => {
      if (anim.key.startsWith('player_fish_cast_') && this.fishingSession === session && this.player?.scene) {
        this.player.anims.play(`player_fish_wait_${this.facing}`, true);
      }
    });
    this.drawFishingLine();
    worldEvents.emit('hud_refresh');
  }

  private drawFishingLine(): void {
    const fs = this.fishingSession;
    if (!fs) return;
    const tip = getFishingRodTipOffset(this.facing, Number(this.player.frame?.name ?? 0));
    const rodX = this.player.x + tip.x;
    const rodY = this.player.y + tip.y;
    fs.lineGfx.clear();
    fs.lineGfx.lineStyle(1, 0xe2e8f0, 0.78);
    fs.lineGfx.lineBetween(rodX, rodY, fs.bobber.x, fs.bobber.y);
  }

  private updateFishingSession(deltaMs: number): void {
    const fs = this.fishingSession;
    if (!fs) return;
    this.drawFishingLine();
    const bx = fs.targetTx * TILE_SIZE + 8;
    const by = fs.targetTy * TILE_SIZE + 8;

    if (fs.phase === 'waiting') {
      fs.timerMs -= deltaMs;
      const gentleBob = Math.sin(this.time.now * 0.008) * 1.1;
      fs.bobber.setPosition(bx, by + gentleBob);
      fs.ripple.setScale(0.95 + Math.sin(this.time.now * 0.006) * 0.2);

      if (fs.timerMs <= 0) {
        fs.phase = 'bite';
        soundManager.playSfx('splash', 0.55);
        fs.bobber.setFillStyle(0xfef08a, 1);
        fs.ripple.setStrokeStyle(1.4, 0xfef08a, 0.95).setScale(1.65);
        fs.bubble = this.add
          .text(bx, by - 14, '! TARIK !', {
            fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
            fontSize: '7px',
            fontStyle: 'bold',
            color: '#fef08a',
            stroke: '#1a100b',
            strokeThickness: 2.5
          })
          .setResolution(6)
          .setOrigin(0.5)
          .setDepth(DEPTH_SPEECH_BUBBLE);
        worldEvents.emit('hud_refresh');
      }
      return;
    }

    // Phase === 'bite'
    fs.expireMs -= deltaMs;
    const splashBob = Math.sin(this.time.now * 0.035) * 2.2;
    fs.bobber.setPosition(bx, by + splashBob);
    fs.ripple.setScale(1.25 + ((this.time.now * 0.006) % 1) * 0.9);
    if (fs.bubble) fs.bubble.setPosition(bx, by - 14 + splashBob * 0.5);

    if (fs.expireMs <= 0) {
      this.cancelFishingSession();
      worldEvents.emit('toast', {
        text: 'Ikannya lepas! Lempar kail lagi kapan saja (tanpa umpan).',
        tone: 'warn'
      });
    }
  }

  private handleFishingAction(): void {
    const fs = this.fishingSession;
    if (!fs) return;
    if (fs.phase === 'waiting') {
      worldEvents.emit('toast', {
        text: 'Tunggu pelampung menyambar dan muncul tanda "! TARIK !" terlebih dahulu.',
        tone: 'warn'
      });
      return;
    }

    const bobberX = fs.bobber.x;
    const bobberY = fs.bobber.y;
    this.cancelFishingSession();
    this.attackCooldownMs = 360;
    this.player.anims.play(`player_fish_pull_${this.facing}`);

    const st = gameStore.state;
    const fishingLv = st.player.skillLevels.fishing?.level ?? 1;
    const caught = pickCaughtFish({
      zoneId: this.zoneDef.id,
      weather: st.time.weather,
      minutesOfDay: st.time.minutesOfDay,
      fishingLevel: fishingLv
    });
    const rec = recordFishCatch(st, caught.itemId, caught.expGain);
    const dropRes = gameStore.addOrDropItem(this.zoneDef.id, this.player.x, this.player.y, caught.itemId, 1, 1);
    const itemName = ITEMS[caught.itemId]?.name ?? caught.itemId;

    this.spawnCaughtFishVisual(bobberX, bobberY, caught.itemId);
    soundManager.playSfx(rec.isNewSpecies || rec.leveledUp ? 'levelup' : 'coin', 0.5);
    this.combat.showFloatingNumber(this.player.x, this.player.y - 16, `+1 ${itemName}!`, '#63b3ed');
    worldEvents.emit('toast', {
      text: `${rec.isNewSpecies ? 'Spesies Baru! ' : ''}Memancing ${itemName}${dropRes.dropped ? ' (di tanah)' : ''}! (+${caught.expGain} Fishing EXP)`,
      tone: 'success'
    });
    if (rec.leveledUp) {
      worldEvents.emit('toast', {
        text: `Skill Fishing naik ke Lv.${st.player.skillLevels.fishing.level}!`,
        tone: 'success'
      });
    }
    this.syncWorldDrops();
    worldEvents.emit('hud_refresh');
  }

  private cancelFishingSession(): void {
    if (!this.fishingSession) return;
    this.fishingSession.bobber.destroy();
    this.fishingSession.ripple.destroy();
    this.fishingSession.lineGfx.destroy();
    this.fishingSession.bubble?.destroy();
    this.fishingSession = null;
  }

  private spawnHeldItemBadge(itemId: string, durationMs = 280): void {
    const def = ITEMS[itemId];
    if (!def) return;
    const frame = def.iconRow * ICON_HD_COLS + def.iconCol;
    const vec = this.facingVector();
    const ox = vec.x !== 0 ? vec.x * 11 : 9;
    const oy = vec.y < 0 ? -13 : vec.y > 0 ? 5 : -8;
    const badge = this.add
      .sprite(this.player.x + ox, this.player.y + oy, 'icons', frame)
      .setScale(0.66 * ICON_WORLD_BASE_SCALE)
      .setDepth(DEPTH_SPEECH_BUBBLE);
    this.tweens.add({
      targets: badge,
      y: badge.y - 6,
      alpha: 0,
      duration: durationMs,
      onComplete: () => badge.destroy()
    });
  }

  private spawnFarmActionParticles(wx: number, wy: number, kind: 'hoe' | 'water' | 'seed' | 'fertilizer'): void {
    const count = kind === 'water' ? 6 : 5;
    const colors =
      kind === 'hoe'
        ? [0x975a16, 0xb7791f, 0x744210]
        : kind === 'water'
          ? [0x63b3ed, 0x90cdf4, 0xe6fffa]
          : kind === 'fertilizer'
            ? [0x68d391, 0xfef08a, 0x48bb78]
            : [0xfef08a, 0xf6e05e, 0x9ae6b4];

    for (let i = 0; i < count; i++) {
      const ang = (Math.PI * 2 * i) / count + Math.random() * 0.6;
      const dist = kind === 'seed' ? 4 + Math.random() * 4 : 5 + Math.random() * 5;
      const startY = kind === 'water' || kind === 'seed' ? wy - 8 : wy;
      const dot = this.add
        .rectangle(wx + (Math.random() - 0.5) * 6, startY, kind === 'seed' ? 2 : 2.5, kind === 'water' ? 3 : 2, colors[i % colors.length], 0.92)
        .setDepth(DEPTH_AIR_FX + 1);
      this.tweens.add({
        targets: dot,
        x: wx + Math.cos(ang) * dist,
        y: wy + (kind === 'hoe' ? -Math.abs(Math.sin(ang)) * 6 : Math.sin(ang) * 4),
        alpha: 0,
        duration: kind === 'water' ? 340 : 300,
        ease: 'Quad.easeOut',
        onComplete: () => dot.destroy()
      });
    }
  }

  private spawnCaughtFishVisual(fromX: number, fromY: number, itemId: string): void {
    const def = ITEMS[itemId];
    if (!def) return;
    const frame = def.iconRow * ICON_HD_COLS + def.iconCol;
    const fish = this.add
      .sprite(fromX, fromY, 'icons', frame)
      .setScale(0.85 * ICON_WORLD_BASE_SCALE)
      .setDepth(DEPTH_SPEECH_BUBBLE + 1);
    const destX = this.player.x;
    const destY = this.player.y - 16;
    this.tweens.add({
      targets: fish,
      x: destX,
      y: { value: destY - 12, duration: 220, yoyo: false, ease: 'Sine.easeOut' },
      angle: 360,
      duration: 420,
      ease: 'Cubic.easeOut',
      onComplete: () => {
        this.tweens.add({
          targets: fish,
          y: destY,
          alpha: 0,
          duration: 180,
          onComplete: () => fish.destroy()
        });
      }
    });
  }
}
