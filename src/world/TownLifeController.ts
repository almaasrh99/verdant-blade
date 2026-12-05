import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { ITEMS } from '../data/items';
import {
  getVillageAnimalRenderScale,
  getVillageAnimalShadowOffsetY
} from '../systems/AnimalVisuals';
import { TOWN_PROP_HD_RENDER_SCALE } from '../systems/BuildingVisuals';
import { getNpcRenderScale, usesUniformNpcAnims } from '../systems/NpcVisuals';
import { gainSkillExp } from '../systems/SkillSystem';
import { NpcId, SaveState, Weather, ZoneId } from '../types/game';
import { AtmosphereSnapshot, computeAtmosphereSnapshot } from './AtmosphereMath';
import {
  computeNpcSeparationVector,
  DEFAULT_OUTDOOR_SPOTS,
  FOREST_NPC_ROUTE,
  INN_SHELTERING_WAYPOINTS,
  isNpcShelteringInInn,
  MOUNTAIN_NPC_ROUTE,
  OUTDOOR_NPC_ROUTES,
  OutdoorNpcId,
  ShelteringNpcId
} from './TownSchedule';
import { NpcRadarPoint, uiBridge, worldEvents } from './WorldEvents';

export { isNpcShelteringInInn };
import {
  ANIMAL_FOOT_BOX,
  boxesOverlap,
  calcYDepth,
  DEPTH_AIR_FX,
  DEPTH_AMBIENT_FX,
  DEPTH_NAMETAG,
  DEPTH_SHADOW,
  DEPTH_SPEECH_BUBBLE,
  getFootBox,
  isFootBoxBlocked,
  NPC_FOOT_BOX,
  PLAYER_FOOT_BOX,
  SolidRect,
  sweepMoveWithCollision
} from './WorldPhysics';
import { TILE_SIZE, ZoneDef } from './ZoneDefinitions';

interface Waypoint {
  x: number;
  y: number;
}

interface TownNpcEntity {
  id: NpcId;
  name: string;
  texture:
    | 'npc_mira'
    | 'npc_bram'
    | 'npc_garrick'
    | 'npc_sera'
    | 'npc_hana'
    | 'npc_elara'
    | 'npc_pip'
    | 'npc_rowan'
    | 'npc_finn'
    | 'npc_kael'
    | 'npc_torin';
  homeRow: number; // -1 for Mira sprite sheet
  facingDir: 'down' | 'up' | 'left' | 'right';
  speed: number;
  vx: number;
  vy: number;
  jitterX: number;
  jitterY: number;
  faceLockMs: number;
  avoidSign: 1 | -1;
  walkPhase: number;
  greetingPauseMs: number;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Image;
  nameTag: Phaser.GameObjects.Text;
  bubble?: Phaser.GameObjects.Text;
  dayWaypoints: Waypoint[];
  eveningWaypoints: Waypoint[];
  usingEveningRoute: boolean;
  wpIndex: number;
  pauseMs: number;
  stuckMs: number;
  socialCooldownMs: number;
  greetingCooldownMs: number;
  animalAdmireCooldownMs: number;
  idleDir: number;
}

interface TownAnimalEntity {
  id: string;
  kind: 'cat' | 'chicken_white' | 'chicken_brown' | 'bird' | 'cow' | 'sheep';
  label: string;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Image;
  homeX: number;
  homeY: number;
  targetX: number;
  targetY: number;
  pauseMs: number;
  row: number;
  flyingMs: number;
  pettedToday: boolean;
}

interface PropShadowRef {
  img: Phaser.GameObjects.Image;
  baseX: number;
  baseY: number;
  scaleX: number;
  scaleY: number;
}

interface FountainRef {
  sprite: Phaser.GameObjects.Sprite;
}

const PAIR_DIALOGUES: Record<string, [string, string]> = {
  'bram|garrick': ['Garrick, stok Iron Ore baru datang!', 'Mantap Bram! Siap untuk tempa pedang!'],
  'mira|bram': ['Bram, ada panen lobak berlebih pagi ini?', 'Tentu Mira! Nanti kukirim sekalian ke Inn.'],
  'hana|sera': ['Sera, ini susu & telur segar pagi ini!', 'Wah terima kasih Hana! Cheese Fondue pasti laris!'],
  'elara|mira': ['Bunga Moonblossom sedang indah mekarnya.', 'Benar Elara, wangi tamanmu sampai ke kiosku!'],
  'garrick|pip': ['Paman Garrick! Boleh lihat perisai barumu?', 'Haha, berlatih yang rajin ya petualang kecil!'],
  'elara|pip': ['Pip, jangan berlarian sampai mengganggu burung ya!', 'Hehe iya Kak Elara, mereka lucu sih!'],
  'hana|pip': ['Domba-domba menyukai kunjunganmu, Pip!', 'Mereka empuk banget kayak awan, Kak Hana!'],
  'elara|rowan': ['Aliran Rune di mata air kota stabil hari ini.', 'Syukurlah, pertanda baik bagi seluruh Lembah Verdant.'],
  'garrick|sera': ['Seharian menempa bikin haus, Sera!', 'Duduklah, sup panas dan teh herbal siap!'],
  'hana|mira': ['Benih lobakmu cepat tumbuh, ayamku suka!', 'Senang mendengarnya! Jaga ternak kita sehat terus ya!'],
  'bram|rowan': ['Bagaimana keadaan hutan timur, Kakek?', 'Damai pagi ini, meski kabut reruntuhan tetap harus diwaspadai.'],
  'mira|sera': ['Hangatnya perapian Inn paling nikmat saat di luar hujan begini!', 'Benar Mira! Mari cicipi kue beri yang baru matang!'],
  'bram|sera': ['Sera, sepoci teh hangat lagi untuk meja pojok!', 'Siap Bram! Masih ada sup lobak panas juga kalau mau!'],
  'elara|sera': ['Aroma kayu cedar dan masakanmu menenangkan seluruh warga.', 'Terima kasih Elara, Verdant Inn selalu terbuka untuk berteduh!'],
  'pip|sera': ['Kak Sera! Api perapiannya besar dan hangat banget!', 'Hati-hati ya Pip, jangan terlalu dekat tungkunya nanti bajumu hangat berlebih!'],
  'elara|finn': ['Air Danau Selatan bening sekali hari ini, Finn.', 'Betul Elara! Bayangan ikan-ikan karper terlihat jelas berenang di bawah dermaga!'],
  'finn|pip': ['Wah Finn! Perahumu keren banget! Boleh lihat ikan besarnya?', 'Haha, ayo bawa Joran Bambumu dan lempar kail dari ujung dermaga ini, Pip!']
};

export class TownLifeController {
  private scene: Phaser.Scene;
  public npcs: TownNpcEntity[] = [];
  public animals: TownAnimalEntity[] = [];
  private propObjects: Phaser.GameObjects.GameObject[] = [];
  private propShadows: PropShadowRef[] = [];
  private fountains: FountainRef[] = [];
  private lanternGlows: Phaser.GameObjects.Arc[] = [];
  private fireGlows: Phaser.GameObjects.Arc[] = [];
  private fountainTimerMs = 0;
  private fountainFrame = 0;
  private globalSocialCooldownMs = 3000;
  private lookTimerMs = 0;
  private cutsceneMode = false;
  private lastShelterSig = '';

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  public clear(): void {
    for (const n of this.npcs) {
      n.sprite.destroy();
      n.shadow.destroy();
      n.nameTag.destroy();
      n.bubble?.destroy();
    }
    for (const a of this.animals) {
      a.sprite.destroy();
      a.shadow.destroy();
    }
    for (const o of this.propObjects) o.destroy();
    for (const s of this.propShadows) s.img.destroy();
    this.npcs = [];
    this.animals = [];
    this.propObjects = [];
    this.propShadows = [];
    this.fountains = [];
    this.lanternGlows = [];
    this.fireGlows = [];
  }

  public syncNpcRadar(
    zoneId: ZoneId,
    weather: Weather,
    minutesOfDay: number,
    introShown = true
  ): void {
    const out: Partial<Record<NpcId, NpcRadarPoint>> = {};
    const ids: NpcId[] = ['mira', 'bram', 'garrick', 'sera', 'hana', 'elara', 'pip', 'rowan', 'finn', 'kael', 'torin'];
    for (const id of ids) {
      const live = this.npcs.find((n) => n.id === id);
      if (live) {
        out[id] = {
          id,
          name: live.name,
          zone: zoneId,
          tx: Math.round(live.sprite.x / TILE_SIZE),
          ty: Math.round(live.sprite.y / TILE_SIZE)
        };
      } else if (isNpcShelteringInInn(id, weather, minutesOfDay, introShown)) {
        out[id] = {
          id,
          name: DEFAULT_OUTDOOR_SPOTS[id].name,
          zone: 'inn',
          tx: 36,
          ty: 13
        };
      } else {
        out[id] = {
          id,
          name: DEFAULT_OUTDOOR_SPOTS[id].name,
          zone: DEFAULT_OUTDOOR_SPOTS[id].zone ?? 'farm',
          tx: DEFAULT_OUTDOOR_SPOTS[id].tx,
          ty: DEFAULT_OUTDOOR_SPOTS[id].ty
        };
      }
    }
    uiBridge.npcLocations = out;
  }

  public setupTown(
    zone: ZoneDef,
    weather: Weather,
    minutesOfDay = 360,
    introShown = true
  ): void {
    this.clear();
    this.lastShelterSig = `${zone.id}:${weather}:${minutesOfDay >= 19 * 60}:${introShown}`;
    const pt = (tx: number, ty: number): Waypoint => ({ x: tx * TILE_SIZE + 8, y: ty * TILE_SIZE + 8 });

    if (zone.id === 'inn') {
      // Verdant Innkeeper Sera welcomes guests warmly behind the tavern bar counter
      this.spawnNpc(
        'sera',
        'Sera (Inn)',
        'npc_sera',
        -1,
        18,
        [pt(7.8, 4.5), pt(9.3, 4.5), pt(8.5, 4.5)],
        [pt(8.8, 4.5), pt(7.6, 4.5), pt(9.4, 4.5)]
      );

      // On rainy days or after 19:00, villagers gather warmly inside Verdant Inn around the hearth & feast tables
      for (const npcId of Object.keys(INN_SHELTERING_WAYPOINTS) as ShelteringNpcId[]) {
        if (!isNpcShelteringInInn(npcId, weather, minutesOfDay, introShown)) continue;
        const cfg = INN_SHELTERING_WAYPOINTS[npcId];
        this.spawnNpc(
          npcId,
          cfg.label,
          cfg.texture,
          cfg.homeRow,
          cfg.speed,
          cfg.day.map(([x, y]) => pt(x, y)),
          cfg.evening.map(([x, y]) => pt(x, y))
        );
      }
      this.syncNpcRadar(zone.id, weather, minutesOfDay, introShown);
      return;
    }

    if (zone.id !== 'farm' && zone.id !== 'wild_forest' && zone.id !== 'highland_peaks') {
      this.syncNpcRadar(zone.id, weather, minutesOfDay, introShown);
      return;
    }

    // 1. Town, Forest & Mountain Architecture Props
    this.spawnZoneProps(zone);

    if (zone.id === 'wild_forest') {
      this.spawnNpc(
        'kael',
        FOREST_NPC_ROUTE.label,
        FOREST_NPC_ROUTE.texture,
        FOREST_NPC_ROUTE.homeRow,
        FOREST_NPC_ROUTE.speed,
        FOREST_NPC_ROUTE.day.map(([x, y]) => pt(x, y)),
        FOREST_NPC_ROUTE.evening.map(([x, y]) => pt(x, y))
      );
      if (weather !== 'rainy') {
        this.spawnAnimal('bird_wf_1', 'bird', 'Burung Rimba', 3, 19 * TILE_SIZE, 13 * TILE_SIZE);
        this.spawnAnimal('bird_wf_2', 'bird', 'Burung Rimba', 3, 30 * TILE_SIZE, 14 * TILE_SIZE);
      }
      this.syncNpcRadar(zone.id, weather, minutesOfDay, introShown);
      return;
    }

    if (zone.id === 'highland_peaks') {
      this.spawnNpc(
        'torin',
        MOUNTAIN_NPC_ROUTE.label,
        MOUNTAIN_NPC_ROUTE.texture,
        MOUNTAIN_NPC_ROUTE.homeRow,
        MOUNTAIN_NPC_ROUTE.speed,
        MOUNTAIN_NPC_ROUTE.day.map(([x, y]) => pt(x, y)),
        MOUNTAIN_NPC_ROUTE.evening.map(([x, y]) => pt(x, y))
      );
      this.spawnAnimal('sheep_hp_1', 'sheep', 'Domba Salju [F]', 5, 24 * TILE_SIZE, 22 * TILE_SIZE);
      if (weather !== 'rainy') {
        this.spawnAnimal('bird_hp_1', 'bird', 'Burung Puncak', 3, 18 * TILE_SIZE, 17 * TILE_SIZE);
      }
      this.syncNpcRadar(zone.id, weather, minutesOfDay, introShown);
      return;
    }

    // 2. Living Citizens (Outdoor town plaza, ranch & forest — sheltering villagers head inside Verdant Inn!)
    for (const npcId of Object.keys(OUTDOOR_NPC_ROUTES) as OutdoorNpcId[]) {
      if (isNpcShelteringInInn(npcId, weather, minutesOfDay, introShown)) continue;
      const cfg = OUTDOOR_NPC_ROUTES[npcId];
      this.spawnNpc(
        npcId,
        cfg.label,
        cfg.texture,
        cfg.homeRow,
        cfg.speed,
        cfg.day.map(([x, y]) => pt(x, y)),
        cfg.evening.map(([x, y]) => pt(x, y))
      );
    }

    // 3. Living Farm, Ranch & Wild Animals (Cat, Chickens, Cows, Sheep, & Fair-Weather Songbirds)
    this.spawnAnimal('cat_oren', 'cat', 'Oren (Kucing) [F]', 0, 11 * TILE_SIZE, 9 * TILE_SIZE);
    this.spawnAnimal('chicken_1', 'chicken_white', 'Ayam Putih [F]', 1, 2 * TILE_SIZE + 8, 15 * TILE_SIZE + 8);
    this.spawnAnimal('chicken_2', 'chicken_brown', 'Ayam Coklat [F]', 2, 3 * TILE_SIZE + 8, 17 * TILE_SIZE + 8);
    this.spawnAnimal('chicken_3', 'chicken_white', 'Ayam Ranch [F]', 1, 8 * TILE_SIZE + 8, 32 * TILE_SIZE + 8);
    this.spawnAnimal('cow_1', 'cow', 'Sapi Perah Bella [F]', 4, 7 * TILE_SIZE + 8, 35 * TILE_SIZE + 8);
    this.spawnAnimal('cow_2', 'cow', 'Sapi Perah Luna [F]', 4, 15 * TILE_SIZE, 34 * TILE_SIZE + 4);
    this.spawnAnimal('sheep_1', 'sheep', 'Domba Mochi [F]', 5, 10 * TILE_SIZE, 37 * TILE_SIZE);
    this.spawnAnimal('sheep_2', 'sheep', 'Domba Cloud [F]', 5, 17 * TILE_SIZE, 36 * TILE_SIZE + 4);
    if (weather !== 'rainy') {
      this.spawnAnimal('bird_1', 'bird', 'Burung Pipit', 3, 36 * TILE_SIZE, 10 * TILE_SIZE);
      this.spawnAnimal('bird_2', 'bird', 'Burung Pipit', 3, 34 * TILE_SIZE, 36 * TILE_SIZE);
      this.spawnAnimal('bird_3', 'bird', 'Burung Pipit', 3, 56 * TILE_SIZE, 33 * TILE_SIZE);
      this.spawnAnimal('bird_4', 'bird', 'Burung Pipit', 3, 63 * TILE_SIZE, 12 * TILE_SIZE);
    }

    this.syncNpcRadar(zone.id, weather, minutesOfDay, introShown);
  }

  private spawnZoneProps(zone: ZoneDef): void {
    const frameMap: Record<string, number> = {
      fountain: 0,
      lantern: 2,
      bench: 3,
      notice_board: 4,
      well: 5,
      anvil_rack: 6,
      planter: 7,
      herb_stand: 8,
      market_crates: 9,
      hay_bale: 10,
      campfire: 11
    };

    for (const prop of zone.townProps ?? []) {
      const px = prop.tx * TILE_SIZE + 8;
      const py = prop.ty * TILE_SIZE + 8;
      const offsetX = 0;
      const baseGroundY =
        prop.kind === 'fountain' || prop.kind === 'notice_board' || prop.kind === 'well'
          ? prop.ty * TILE_SIZE + 15
          : prop.ty * TILE_SIZE + 14;
      const sp = this.scene.add
        .sprite(px + offsetX, py, 'town_props', frameMap[prop.kind] ?? 0)
        .setScale(TOWN_PROP_HD_RENDER_SCALE)
        .setDepth(calcYDepth(baseGroundY));
      this.propObjects.push(sp);

      if (prop.kind === 'fountain') {
        this.fountains.push({ sprite: sp });
        const sh = this.scene.add.image(px + offsetX, py + 11, 'shadow_oval').setScale(1.35, 0.85).setAlpha(0.3).setDepth(DEPTH_SHADOW);
        this.propShadows.push({ img: sh, baseX: px + offsetX, baseY: py + 11, scaleX: 1.35, scaleY: 0.85 });
      } else if (prop.kind === 'lantern') {
        const glow = this.scene.add.circle(px, py - 10, 7, 0xffd166, 0).setDepth(DEPTH_AMBIENT_FX);
        this.propObjects.push(glow);
        this.lanternGlows.push(glow);
        const sh = this.scene.add.image(px, py + 10, 'shadow_oval').setScale(0.42, 0.42).setAlpha(0.28).setDepth(DEPTH_SHADOW);
        this.propShadows.push({ img: sh, baseX: px, baseY: py + 10, scaleX: 0.42, scaleY: 0.42 });
      } else if (prop.kind === 'campfire') {
        const fireGlow = this.scene.add.circle(px, py + 2, 16, 0xf6ad55, 0.22).setDepth(DEPTH_AMBIENT_FX);
        this.propObjects.push(fireGlow);
        this.fireGlows.push(fireGlow);
        const sh = this.scene.add.image(px, py + 9, 'shadow_oval').setScale(0.85, 0.55).setAlpha(0.26).setDepth(DEPTH_SHADOW);
        this.propShadows.push({ img: sh, baseX: px, baseY: py + 9, scaleX: 0.85, scaleY: 0.55 });
      } else if (prop.kind !== 'planter') {
        const sxScale = prop.kind === 'well' || prop.kind === 'notice_board' ? 0.92 : 0.78;
        const sh = this.scene.add.image(px, py + 10, 'shadow_oval').setScale(sxScale, 0.55).setAlpha(0.28).setDepth(DEPTH_SHADOW);
        this.propShadows.push({ img: sh, baseX: px, baseY: py + 10, scaleX: sxScale, scaleY: 0.55 });
      }
    }
  }

  private spawnNpc(
    id: NpcId,
    name: string,
    texture: TownNpcEntity['texture'],
    homeRow: number,
    speed: number,
    dayWaypoints: Waypoint[],
    eveningWaypoints: Waypoint[]
  ): void {
    const startWpIdx = this.npcs.length % Math.max(1, dayWaypoints.length);
    const start = dayWaypoints[startWpIdx];
    const frame = 0;
    const shadow = this.scene.add
      .image(start.x, start.y + 13, 'shadow_oval')
      .setScale(0.56, 0.56)
      .setAlpha(0.28)
      .setDepth(DEPTH_SHADOW);
    const baseScale = getNpcRenderScale(id);
    const sprite = this.scene.add
      .sprite(start.x, start.y, texture, frame)
      .setScale(baseScale)
      .setDepth(calcYDepth(start.y + 14));
    if (!usesUniformNpcAnims(id)) {
      sprite.anims.play('mira_idle');
    } else {
      sprite.anims.play(`${texture}_idle_down`);
    }

    const nameTag = this.scene.add
      .text(start.x, start.y - 18, name, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
        fontSize: '6px',
        fontStyle: 'bold',
        color: '#fff6e5',
        backgroundColor: '#241812d4',
        stroke: '#120b07',
        strokeThickness: 1.2,
        padding: { x: 3, y: 1 }
      })
      .setResolution(6)
      .setOrigin(0.5)
      .setDepth(DEPTH_NAMETAG);

    this.npcs.push({
      id,
      name,
      texture,
      homeRow,
      facingDir: 'down',
      speed,
      vx: 0,
      vy: 0,
      jitterX: (Math.random() - 0.5) * 8,
      jitterY: (Math.random() - 0.5) * 6,
      faceLockMs: 0,
      avoidSign: this.npcs.length % 2 === 0 ? 1 : -1,
      walkPhase: this.npcs.length * 1.1,
      greetingPauseMs: 0,
      sprite,
      shadow,
      nameTag,
      dayWaypoints,
      eveningWaypoints,
      usingEveningRoute: false,
      wpIndex: (startWpIdx + 1) % Math.max(1, dayWaypoints.length),
      pauseMs: 450 + this.npcs.length * 320,
      stuckMs: 0,
      socialCooldownMs: 3200 + this.npcs.length * 1400,
      greetingCooldownMs: 3000 + this.npcs.length * 800,
      animalAdmireCooldownMs: 6000,
      idleDir: 0
    });
  }

  public setCutsceneMode(active: boolean): void {
    this.cutsceneMode = active;
  }

  public placeCutsceneNpc(id: NpcId, wx: number, wy: number, faceDir = 0): void {
    const npc = this.npcs.find((n) => n.id === id);
    if (!npc) return;
    npc.sprite.setPosition(wx, wy);
    npc.sprite.setDepth(calcYDepth(wy + 14));
    npc.shadow.setPosition(wx, wy + 13);
    npc.nameTag.setPosition(wx, wy - 18);
    npc.bubble?.setPosition(wx, wy - 28);
    this.playIdlePose(npc, faceDir);
  }

  public moveCutsceneNpc(id: NpcId, targetX: number, targetY: number, speedPxSec: number, dtSec: number): boolean {
    const npc = this.npcs.find((n) => n.id === id);
    if (!npc) return true;
    const dx = targetX - npc.sprite.x;
    const dy = targetY - npc.sprite.y;
    const dist = Math.hypot(dx, dy);
    if (dist <= 2.5) {
      npc.sprite.setPosition(targetX, targetY);
      return true;
    }
    const step = Math.min(dist, speedPxSec * dtSec);
    npc.sprite.x += (dx / dist) * step;
    npc.sprite.y += (dy / dist) * step;
    this.playWalkPose(npc, dx, dy, speedPxSec, dtSec);
    npc.sprite.setDepth(calcYDepth(npc.sprite.y + 14));
    npc.shadow.setPosition(npc.sprite.x, npc.sprite.y + 13);
    npc.nameTag.setPosition(npc.sprite.x, npc.sprite.y - 18);
    if (npc.bubble) npc.bubble.setPosition(npc.sprite.x, npc.sprite.y - 28);
    return false;
  }

  public poseCutsceneNpc(id: NpcId, faceDir: number, wave = false): void {
    const npc = this.npcs.find((n) => n.id === id);
    if (!npc) return;
    const baseScale = getNpcRenderScale(npc.id);
    npc.sprite.setScale(baseScale, baseScale);
    if (wave && usesUniformNpcAnims(npc.id)) {
      npc.sprite.anims.stop();
      npc.sprite.setFrame(3);
    } else {
      this.playIdlePose(npc, faceDir);
    }
  }

  public speakCutsceneNpc(id: NpcId, text: string, durationMs = 2600): void {
    const npc = this.npcs.find((n) => n.id === id);
    if (npc) this.setNpcSpeech(npc, text, durationMs);
  }

  public chimeAnimalBubble(animalId: string, text: string): void {
    const a = this.animals.find((an) => an.id === animalId);
    if (a) this.showBubble(a.sprite.x, a.sprite.y - 14, text, '#f687b3');
  }

  public restoreDefaultNpcSpots(): void {
    for (const npc of this.npcs) {
      npc.bubble?.destroy();
      npc.bubble = undefined;
      const home = npc.dayWaypoints[0];
      if (home) {
        npc.wpIndex = 0;
        npc.pauseMs = 1200;
        npc.stuckMs = 0;
        npc.sprite.setPosition(home.x, home.y);
        npc.sprite.setDepth(calcYDepth(home.y + 14));
        npc.shadow.setPosition(home.x, home.y + 13);
        npc.nameTag.setPosition(home.x, home.y - 18);
        this.playIdlePose(npc, 0);
      }
    }
  }

  public getNpcSolidRects(): SolidRect[] {
    return this.npcs.map((n) => ({
      ...getFootBox(n.sprite.x, n.sprite.y, NPC_FOOT_BOX),
      kind: 'npc'
    }));
  }

  private spawnAnimal(
    id: string,
    kind: TownAnimalEntity['kind'],
    label: string,
    row: number,
    x: number,
    y: number
  ): void {
    const shScale = kind === 'cow' ? 0.92 : kind === 'sheep' ? 0.78 : kind === 'bird' ? 0.34 : 0.52;
    const shOffsetY = getVillageAnimalShadowOffsetY(kind);
    const shadow = this.scene.add
      .image(x, y + shOffsetY, 'shadow_oval')
      .setScale(shScale, shScale)
      .setAlpha(0.28)
      .setDepth(DEPTH_SHADOW);
    const sprite = this.scene.add
      .sprite(x, y, 'animals', row * 4)
      .setScale(getVillageAnimalRenderScale(kind))
      .setDepth(calcYDepth(y + shOffsetY));
    this.animals.push({
      id,
      kind,
      label,
      sprite,
      shadow,
      homeX: x,
      homeY: y,
      targetX: x,
      targetY: y,
      pauseMs: 800 + Math.random() * 1400,
      row,
      flyingMs: 0,
      pettedToday: false
    });
  }

  private playIdlePose(npc: TownNpcEntity, faceDir?: number): void {
    const baseScale = getNpcRenderScale(npc.id);
    npc.sprite.anims.timeScale = 1;
    npc.sprite.setScale(baseScale, baseScale);
    if (!usesUniformNpcAnims(npc.id)) {
      npc.sprite.anims.play('mira_idle', true);
      return;
    }
    if (faceDir !== undefined && faceDir !== 0 && npc.faceLockMs <= 0) {
      npc.facingDir = faceDir < 0 ? 'left' : 'right';
      npc.faceLockMs = 200;
    } else if (faceDir === 0 && npc.faceLockMs <= 0) {
      npc.facingDir = 'down';
    }
    npc.sprite.anims.play(`${npc.texture}_idle_${npc.facingDir}`, true);
  }

  private playWalkPose(npc: TownNpcEntity, dx: number, dy: number, speedPxSec: number, dtSec: number): void {
    const baseScale = getNpcRenderScale(npc.id);
    npc.walkPhase += dtSec * Math.max(4, speedPxSec * 0.34);
    npc.sprite.setScale(baseScale, baseScale * (0.985 + Math.abs(Math.sin(npc.walkPhase)) * 0.035));

    if (!usesUniformNpcAnims(npc.id)) {
      npc.sprite.anims.stop();
      const stepFrame = Math.floor(this.scene.time.now / 195) % 2;
      if (Math.abs(dy) > Math.abs(dx) + 2) {
        npc.sprite.setFrame(stepFrame);
        return;
      }
      const base = dx < 0 ? 4 : 6;
      npc.sprite.setFrame(base + stepFrame);
      return;
    }

    if (npc.faceLockMs <= 0) {
      const nextDir: TownNpcEntity['facingDir'] =
        Math.abs(dx) > Math.abs(dy) * 1.15
          ? dx < 0
            ? 'left'
            : 'right'
          : dy < 0
            ? 'up'
            : 'down';
      if (nextDir !== npc.facingDir) {
        npc.facingDir = nextDir;
        npc.faceLockMs = 220;
      }
    }
    npc.sprite.anims.play(`${npc.texture}_walk_${npc.facingDir}`, true);
    npc.sprite.anims.timeScale = Math.max(0.75, Math.min(1.25, speedPxSec / 26));
  }

  public update(
    deltaMs: number,
    playerX: number,
    playerY: number,
    minutesOfDay: number,
    zone?: ZoneDef,
    staticSolids: readonly SolidRect[] = [],
    weather: Weather = 'sunny',
    introShown = true,
    atmosOverride?: AtmosphereSnapshot
  ): void {
    const atmos = atmosOverride ?? computeAtmosphereSnapshot(minutesOfDay, weather, zone?.id ?? 'farm');
    if (!this.cutsceneMode && zone && (zone.id === 'farm' || zone.id === 'inn')) {
      const nextSig = `${zone.id}:${weather}:${minutesOfDay >= 19 * 60}:${introShown}`;
      if (this.lastShelterSig && nextSig !== this.lastShelterSig) {
        this.setupTown(zone, weather, minutesOfDay, introShown);
        return;
      }
    }

    // 1. Fountain splash animation, lanterns at dusk, campfire warmth & prop directional shadows
    this.fountainTimerMs += deltaMs;
    if (this.fountainTimerMs >= 360) {
      this.fountainTimerMs = 0;
      this.fountainFrame = this.fountainFrame === 0 ? 1 : 0;
      for (const f of this.fountains) f.sprite.setFrame(this.fountainFrame);
    }

    const duskFactor = Math.min(0.65, atmos.lanternIntensity * 0.65);
    for (const lg of this.lanternGlows) lg.setAlpha(duskFactor);
    const flicker = 0.22 + Math.sin(this.scene.time.now * 0.008) * 0.06;
    for (const fg of this.fireGlows) fg.setAlpha(flicker);
    for (const ps of this.propShadows) {
      ps.img.setPosition(ps.baseX + atmos.sunShadow.offsetX, ps.baseY + atmos.sunShadow.offsetY);
      ps.img.setScale(ps.scaleX * atmos.sunShadow.scaleX, ps.scaleY);
      ps.img.setAlpha(atmos.sunShadow.alpha);
    }

    this.lookTimerMs += deltaMs;
    if (this.lookTimerMs >= 2600) {
      this.lookTimerMs = 0;
      for (const n of this.npcs) n.idleDir = Math.random() < 0.5 ? 0 : 1;
    }

    const playerFootRect: SolidRect = {
      ...getFootBox(playerX, playerY, PLAYER_FOOT_BOX),
      kind: 'npc'
    };

    const isEvening = minutesOfDay >= 15 * 60 + 30;
    const personalRadius = zone?.id === 'inn' ? 28 : 38;
    const dtSec = Math.min(0.1, deltaMs / 1000);
    this.globalSocialCooldownMs = Math.max(0, this.globalSocialCooldownMs - deltaMs);

    // 2. Smooth Steering NPC Routines, Personal Spacing, Curved Avoidance & Player Greeting
    for (const npc of this.npcs) {
      npc.socialCooldownMs = Math.max(0, npc.socialCooldownMs - deltaMs);
      npc.greetingCooldownMs = Math.max(0, npc.greetingCooldownMs - deltaMs);
      npc.animalAdmireCooldownMs = Math.max(0, npc.animalAdmireCooldownMs - deltaMs);
      npc.faceLockMs = Math.max(0, npc.faceLockMs - deltaMs);

      if (!this.cutsceneMode) {
        if (npc.usingEveningRoute !== isEvening) {
          npc.usingEveningRoute = isEvening;
          npc.wpIndex = 0;
          npc.pauseMs = 350 + Math.random() * 900;
        }

        const route = isEvening ? npc.eveningWaypoints : npc.dayWaypoints;
        const distPlayer = Phaser.Math.Distance.Between(playerX, playerY, npc.sprite.x, npc.sprite.y);

        if (distPlayer < 24 && npc.greetingCooldownMs <= 0 && !npc.bubble) {
          npc.greetingCooldownMs = 22000 + Math.random() * 9000;
          npc.greetingPauseMs = 950;
          const greet =
            minutesOfDay < 10 * 60
              ? 'Selamat pagi!'
              : minutesOfDay < 16 * 60
                ? 'Halo, semoga harimu cerah!'
                : 'Selamat sore! Mampir ke kota?';
          this.setNpcSpeech(npc, greet, 2000);
        }

        if (npc.greetingPauseMs > 0) {
          npc.greetingPauseMs -= deltaMs;
          npc.vx *= 0.7;
          npc.vy *= 0.7;
          this.playIdlePose(npc, Math.sign(playerX - npc.sprite.x));
        } else if (route.length > 0) {
          if (npc.pauseMs > 0) {
            npc.pauseMs -= deltaMs;
            npc.vx *= 0.7;
            npc.vy *= 0.7;
            this.playIdlePose(npc);
          } else {
            const rawTarget = route[npc.wpIndex % route.length];
            const tx = rawTarget.x + npc.jitterX;
            const ty = rawTarget.y + npc.jitterY;
            const dx = tx - npc.sprite.x;
            const dy = ty - npc.sprite.y;
            const dist = Math.hypot(dx, dy);

            if (dist < 6) {
              npc.wpIndex = this.pickNextOpenWaypoint(npc, route);
              npc.jitterX = zone?.id === 'inn' ? (Math.random() - 0.5) * 6 : (Math.random() - 0.5) * 14;
              npc.jitterY = zone?.id === 'inn' ? (Math.random() - 0.5) * 6 : (Math.random() - 0.5) * 10;
              npc.pauseMs = 1100 + Math.random() * 1900;
              npc.stuckMs = 0;
              this.playIdlePose(npc);
            } else {
              const peers: Array<{ x: number; y: number }> = [];
              for (const other of this.npcs) {
                if (other !== npc) peers.push({ x: other.sprite.x, y: other.sprite.y });
              }
              if (distPlayer < 22) peers.push({ x: playerX, y: playerY });

              const sep = computeNpcSeparationVector(npc.sprite.x, npc.sprite.y, peers, personalRadius);
              const steerX = dx / dist + sep.x * 1.35;
              const steerY = dy / dist + sep.y * 1.35;
              const steerLen = Math.hypot(steerX, steerY) || 1;
              const desVx = (steerX / steerLen) * npc.speed;
              const desVy = (steerY / steerLen) * npc.speed;

              const blend = Math.min(1, dtSec * 6.5);
              npc.vx += (desVx - npc.vx) * blend;
              npc.vy += (desVy - npc.vy) * blend;

              const moveX = npc.vx * dtSec;
              const moveY = npc.vy * dtSec;
              const intendedStep = Math.hypot(moveX, moveY);
              let moved = intendedStep;

              if (zone) {
                const curFoot = getFootBox(npc.sprite.x, npc.sprite.y, NPC_FOOT_BOX);
                const actorBlockers: SolidRect[] = [];
                if (!boxesOverlap(curFoot, playerFootRect)) actorBlockers.push(playerFootRect);
                for (const other of this.npcs) {
                  if (other === npc) continue;
                  const ob = getFootBox(other.sprite.x, other.sprite.y, NPC_FOOT_BOX);
                  if (!boxesOverlap(curFoot, ob)) actorBlockers.push({ ...ob, kind: 'npc' });
                }
                const allSolids = actorBlockers.length > 0 ? [...staticSolids, ...actorBlockers] : staticSolids;
                let next = sweepMoveWithCollision(
                  npc.sprite.x,
                  npc.sprite.y,
                  moveX,
                  moveY,
                  NPC_FOOT_BOX,
                  zone,
                  allSolids,
                  true
                );
                moved = Math.hypot(next.x - npc.sprite.x, next.y - npc.sprite.y);

                // Curved lateral dodge tangent if direct vector collided with an obstacle or peer
                if (intendedStep > 0.05 && moved < intendedStep * 0.35) {
                  const tangentX = (-desVy / Math.max(1, npc.speed)) * npc.avoidSign * npc.speed * dtSec;
                  const tangentY = (desVx / Math.max(1, npc.speed)) * npc.avoidSign * npc.speed * dtSec;
                  next = sweepMoveWithCollision(
                    npc.sprite.x,
                    npc.sprite.y,
                    tangentX,
                    tangentY,
                    NPC_FOOT_BOX,
                    zone,
                    allSolids,
                    true
                  );
                  moved = Math.hypot(next.x - npc.sprite.x, next.y - npc.sprite.y);
                }

                npc.sprite.x = next.x;
                npc.sprite.y = next.y;

                if (intendedStep > 0.05 && moved < intendedStep * 0.22) {
                  npc.stuckMs += deltaMs;
                  if (npc.stuckMs >= 360) {
                    npc.avoidSign = npc.avoidSign === 1 ? -1 : 1;
                    npc.wpIndex = this.pickNextOpenWaypoint(npc, route);
                    npc.jitterX = (Math.random() - 0.5) * 10;
                    npc.jitterY = (Math.random() - 0.5) * 8;
                    npc.pauseMs = 260;
                    npc.stuckMs = 0;
                    npc.vx = 0;
                    npc.vy = 0;
                  }
                } else {
                  npc.stuckMs = 0;
                }
              } else {
                npc.sprite.x += moveX;
                npc.sprite.y += moveY;
              }

              const actualSpeed = moved / Math.max(0.001, dtSec);
              if (actualSpeed > 2) {
                this.playWalkPose(npc, npc.vx || dx, npc.vy || dy, actualSpeed, dtSec);
              } else {
                this.playIdlePose(npc);
              }
            }
          }
        }
      }

      npc.sprite.setDepth(calcYDepth(npc.sprite.y + 14));
      npc.shadow.setPosition(
        npc.sprite.x + atmos.sunShadow.offsetX * 0.45,
        npc.sprite.y + 13 + atmos.sunShadow.offsetY * 0.5
      );
      npc.shadow.setScale(0.56 * atmos.sunShadow.scaleX, 0.56);
      npc.shadow.setAlpha(atmos.sunShadow.alpha);
      npc.nameTag.setPosition(npc.sprite.x, npc.sprite.y - 18);
      if (npc.bubble) {
        npc.bubble.setPosition(npc.sprite.x, npc.sprite.y - 28);
      }
    }

    // 3. Spontaneous Physical Proximity NPC-to-NPC Interactions
    if (!this.cutsceneMode && this.globalSocialCooldownMs <= 0) {
      this.tryProximitySocial();
    }

    // 4. Animals & Livestock (Cat, Chickens, Dairy Cows, Fluffy Sheep, Songbirds)
    for (const a of this.animals) {
      if (a.kind === 'bird') {
        const distPlayer = Phaser.Math.Distance.Between(playerX, playerY, a.sprite.x, a.sprite.y);
        if (distPlayer < 26 && a.flyingMs <= 0) {
          a.flyingMs = 1300;
          let candX = a.homeX + (Math.random() - 0.5) * 90;
          let candY = a.homeY + (Math.random() - 0.5) * 60;
          if (zone) {
            for (let attempt = 0; attempt < 4; attempt++) {
              if (!isFootBoxBlocked(candX, candY, ANIMAL_FOOT_BOX, zone, staticSolids)) break;
              candX = a.homeX + (Math.random() - 0.5) * 90;
              candY = a.homeY + (Math.random() - 0.5) * 60;
            }
            if (isFootBoxBlocked(candX, candY, ANIMAL_FOOT_BOX, zone, staticSolids)) {
              candX = a.homeX;
              candY = a.homeY;
            }
          }
          a.targetX = candX;
          a.targetY = candY;
          this.showBubble(a.sprite.x, a.sprite.y - 12, 'Cuit!', '#90cdf4');
        }
        if (a.flyingMs > 0) {
          a.flyingMs -= deltaMs;
          const dx = a.targetX - a.sprite.x;
          const dy = a.targetY - a.sprite.y;
          const d = Math.hypot(dx, dy);
          if (d > 2) {
            const sp = 55 * (deltaMs / 1000);
            a.sprite.x += (dx / d) * sp;
            a.sprite.y += (dy / d) * sp;
            a.sprite.flipX = dx > 0;
          }
          a.sprite.setFrame(a.row * 4 + 2 + (Math.floor(this.scene.time.now / 110) % 2));
          a.sprite.setDepth(DEPTH_AIR_FX);
          a.shadow.setPosition(a.sprite.x + atmos.sunShadow.offsetX * 0.5, a.sprite.y + 14);
          a.shadow.setScale(0.24, 0.24);
          a.shadow.setAlpha(atmos.sunShadow.alpha * 0.6);
        } else {
          const birdFootY = getVillageAnimalShadowOffsetY('bird');
          a.sprite.setFrame(a.row * 4 + (Math.floor(this.scene.time.now / 500 + a.homeX) % 2));
          a.sprite.setDepth(calcYDepth(a.sprite.y + birdFootY));
          a.shadow.setPosition(
            a.sprite.x + atmos.sunShadow.offsetX * 0.3,
            a.sprite.y + birdFootY + atmos.sunShadow.offsetY * 0.35
          );
          a.shadow.setScale(0.34 * atmos.sunShadow.scaleX, 0.34);
          a.shadow.setAlpha(atmos.sunShadow.alpha);
        }
        continue;
      }

      if (a.pauseMs > 0) {
        a.pauseMs -= deltaMs;
        a.sprite.setFrame(a.row * 4 + (Math.floor(this.scene.time.now / 620 + a.homeX) % 2));
      } else {
        const dx = a.targetX - a.sprite.x;
        const dy = a.targetY - a.sprite.y;
        const d = Math.hypot(dx, dy);
        if (d < 3) {
          a.pauseMs = 1500 + Math.random() * 2200;
          this.pickAnimalTarget(a);
        } else {
          const speedMap: Record<TownAnimalEntity['kind'], number> = {
            cat: 18,
            chicken_white: 14,
            chicken_brown: 14,
            cow: 11,
            sheep: 12,
            bird: 40
          };
          const sp = speedMap[a.kind] * (deltaMs / 1000);
          const moveX = (dx / d) * sp;
          const moveY = (dy / d) * sp;
          if (zone) {
            const next = sweepMoveWithCollision(
              a.sprite.x,
              a.sprite.y,
              moveX,
              moveY,
              ANIMAL_FOOT_BOX,
              zone,
              staticSolids,
              false
            );
            const moved = Math.hypot(next.x - a.sprite.x, next.y - a.sprite.y);
            a.sprite.x = next.x;
            a.sprite.y = next.y;
            if (moved < sp * 0.25) {
              a.pauseMs = 700 + Math.random() * 900;
              this.pickAnimalTarget(a);
            }
          } else {
            a.sprite.x += moveX;
            a.sprite.y += moveY;
          }
          a.sprite.flipX = a.kind === 'cow' || a.kind === 'sheep' ? dx > 0 : dx > 0;
          a.sprite.setFrame(a.row * 4 + 2 + (Math.floor(this.scene.time.now / 240) % 2));
        }
      }
      const footY = getVillageAnimalShadowOffsetY(a.kind);
      a.sprite.setDepth(calcYDepth(a.sprite.y + footY));
      const baseSh = a.kind === 'cow' ? 0.92 : a.kind === 'sheep' ? 0.78 : 0.52;
      a.shadow.setPosition(
        a.sprite.x + atmos.sunShadow.offsetX * 0.4,
        a.sprite.y + footY + atmos.sunShadow.offsetY * 0.45
      );
      a.shadow.setScale(baseSh * atmos.sunShadow.scaleX, baseSh);
      a.shadow.setAlpha(atmos.sunShadow.alpha);
    }

    if (zone) {
      this.syncNpcRadar(zone.id, weather, minutesOfDay, introShown);
    }
  }

  private pickAnimalTarget(a: TownAnimalEntity): void {
    const rad = a.kind === 'cat' ? 46 : a.kind === 'cow' || a.kind === 'sheep' ? 32 : 24;
    a.targetX = a.homeX + (Math.random() - 0.5) * rad * 2;
    a.targetY = a.homeY + (Math.random() - 0.5) * rad * 2;
  }

  private pickNextOpenWaypoint(npc: TownNpcEntity, route: Waypoint[]): number {
    if (route.length <= 1) return 0;
    for (let offset = 1; offset <= route.length; offset++) {
      const idx = (npc.wpIndex + offset) % route.length;
      const wp = route[idx];
      const occupied = this.npcs.some(
        (other) => other !== npc && Phaser.Math.Distance.Between(other.sprite.x, other.sprite.y, wp.x, wp.y) < 30
      );
      if (!occupied) return idx;
    }
    return (npc.wpIndex + 1) % route.length;
  }

  private tryProximitySocial(): void {
    for (let i = 0; i < this.npcs.length; i++) {
      const a = this.npcs[i];
      if (a.socialCooldownMs > 0 || a.bubble) continue;
      for (let j = i + 1; j < this.npcs.length; j++) {
        const b = this.npcs[j];
        if (b.socialCooldownMs > 0 || b.bubble) continue;
        const dist = Phaser.Math.Distance.Between(a.sprite.x, a.sprite.y, b.sprite.x, b.sprite.y);
        if (dist <= 44) {
          // Avoid triggering a third-party crowd pile-up around chatting NPCs
          const crowdNearby = this.npcs.some(
            (c) => c !== a && c !== b && Phaser.Math.Distance.Between(c.sprite.x, c.sprite.y, a.sprite.x, a.sprite.y) < 52
          );
          if (crowdNearby) continue;

          const [first, second] = a.id < b.id ? [a, b] : [b, a];
          const pairKey = `${first.id}|${second.id}`;
          const lines = PAIR_DIALOGUES[pairKey] ?? [
            `Hai ${second.name.split(' ')[0]}, sibuk hari ini?`,
            `Lumayan! Semangat terus ya ${first.name.split(' ')[0]}!`
          ];
          first.pauseMs = Math.max(first.pauseMs, 1950);
          second.pauseMs = Math.max(second.pauseMs, 1950);
          this.playIdlePose(first, Math.sign(second.sprite.x - first.sprite.x));
          this.playIdlePose(second, Math.sign(first.sprite.x - second.sprite.x));

          this.setNpcSpeech(first, lines[0], 1950);
          this.scene.time.delayedCall(1050, () => {
            if (second.sprite.scene) this.setNpcSpeech(second, lines[1], 1950);
          });
          // Disperse gently on distinct next waypoints after chatting
          this.scene.time.delayedCall(2100, () => {
            const rA = first.usingEveningRoute ? first.eveningWaypoints : first.dayWaypoints;
            if (first.sprite.scene && rA.length > 1) {
              first.wpIndex = (first.wpIndex + 1) % rA.length;
              first.pauseMs = 0;
            }
            const rB = second.usingEveningRoute ? second.eveningWaypoints : second.dayWaypoints;
            if (second.sprite.scene && rB.length > 1) {
              second.wpIndex = (second.wpIndex + 1) % rB.length;
              second.pauseMs = 0;
            }
          });

          first.socialCooldownMs = 17000;
          second.socialCooldownMs = 17000;
          this.globalSocialCooldownMs = 6200;
          return;
        }
      }

      // Friendly NPC-to-Animal interaction
      if (a.animalAdmireCooldownMs <= 0 && (a.id === 'hana' || a.id === 'pip')) {
        const pet = this.animals.find(
          (an) =>
            an.kind !== 'bird' &&
            Phaser.Math.Distance.Between(a.sprite.x, a.sprite.y, an.sprite.x, an.sprite.y) <= 36
        );
        if (pet) {
          a.animalAdmireCooldownMs = 18000;
          this.globalSocialCooldownMs = 4500;
          this.setNpcSpeech(a, a.id === 'hana' ? 'Sehat selalu ya manis~ ♥' : 'Lucunyaaa! ♥', 2000);
          return;
        }
      }
    }
  }

  private setNpcSpeech(npc: TownNpcEntity, text: string, durationMs: number): void {
    npc.bubble?.destroy();
    const b = this.scene.add
      .text(npc.sprite.x, npc.sprite.y - 28, text, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
        fontSize: '6px',
        fontStyle: 'bold',
        color: '#2a1a10',
        backgroundColor: '#fbf0d9',
        padding: { x: 4, y: 2 }
      })
      .setResolution(6)
      .setOrigin(0.5)
      .setDepth(DEPTH_SPEECH_BUBBLE);
    npc.bubble = b;
    this.scene.time.delayedCall(durationMs, () => {
      if (npc.bubble === b) npc.bubble = undefined;
      b.destroy();
    });
  }

  public findNearbyNpc(px: number, py: number, maxDist = 28): TownNpcEntity | undefined {
    let best: TownNpcEntity | undefined;
    let bestDist = maxDist;
    for (const n of this.npcs) {
      const d = Phaser.Math.Distance.Between(px, py, n.sprite.x, n.sprite.y);
      if (d <= bestDist) {
        bestDist = d;
        best = n;
      }
    }
    return best;
  }

  public findNearbyAnimal(px: number, py: number): TownAnimalEntity | undefined {
    return this.animals.find(
      (a) => a.kind !== 'bird' && Phaser.Math.Distance.Between(px, py, a.sprite.x, a.sprite.y) <= 24
    );
  }

  public petAnimal(
    animal: TownAnimalEntity,
    state: SaveState,
    addItemFn: (itemId: string, qty: number, level?: number) => boolean
  ): void {
    soundManager.playSfx('harvest', 0.35);
    const soundMap: Record<TownAnimalEntity['kind'], string> = {
      cat: 'Meong~ ♥',
      cow: 'Mooo~ ♥',
      sheep: 'Mbekk~ ♥',
      chicken_white: 'Petok! ♥',
      chicken_brown: 'Petok! ♥',
      bird: 'Cuit! ♥'
    };
    this.showBubble(animal.sprite.x, animal.sprite.y - 14, soundMap[animal.kind], '#f687b3');

    if (!animal.pettedToday) {
      animal.pettedToday = true;
      gainSkillExp(state.player, 'sleeping', 4);
    }

    if (!state.ranchClaimedDay) state.ranchClaimedDay = {};
    const claimedToday = state.ranchClaimedDay[animal.id] === state.time.day;

    const produceMap: Partial<Record<TownAnimalEntity['kind'], string>> = {
      cow: 'fresh_milk',
      sheep: 'soft_wool',
      chicken_white: 'farm_egg',
      chicken_brown: 'farm_egg'
    };
    const dropId = produceMap[animal.kind];

    if (dropId && !claimedToday) {
      if (addItemFn(dropId, 1, 1)) {
        state.ranchClaimedDay[animal.id] = state.time.day;
        soundManager.playSfx('coin', 0.25);
        worldEvents.emit('toast', {
          text: `Merawat ${animal.label.replace(' [F]', '')}: +1 ${ITEMS[dropId].name}!`,
          tone: 'success'
        });
        worldEvents.emit('hud_refresh');
      } else {
        worldEvents.emit('toast', {
          text: `Tas penuh! Kosongkan 1 slot untuk mengambil ${ITEMS[dropId].name}.`,
          tone: 'warn'
        });
      }
    } else if (animal.kind === 'cat') {
      worldEvents.emit('toast', { text: 'Mengelus Kucing Oren! (+4 Survival EXP)', tone: 'success' });
    }
  }

  private showBubble(x: number, y: number, text: string, color: string): void {
    const t = this.scene.add
      .text(x, y, text, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
        fontSize: '7px',
        fontStyle: 'bold',
        color,
        stroke: '#1a100b',
        strokeThickness: 2
      })
      .setResolution(6)
      .setOrigin(0.5)
      .setDepth(DEPTH_SPEECH_BUBBLE);
    this.scene.tweens.add({ targets: t, y: y - 14, alpha: 0, duration: 950, onComplete: () => t.destroy() });
  }
}
