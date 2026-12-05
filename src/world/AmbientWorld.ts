import Phaser from 'phaser';
import { TREE_HD_RENDER_SCALE } from '../systems/BuildingVisuals';
import { computeRiverFishSpots, isFishableWaterTile } from '../systems/FishingSystem';
import { Weather, ZoneId } from '../types/game';
import { AtmosphereSnapshot, computeAtmosphereSnapshot, isOutdoorZone } from './AtmosphereMath';
import {
  calcYDepth,
  DEPTH_AMBIENT_FX,
  DEPTH_CLOUD_SHADOW,
  DEPTH_CLOUDS,
  DEPTH_LIGHT_ADD,
  DEPTH_SHADOW,
  DEPTH_SOIL,
  FARM_BUSH_SPOTS
} from './WorldPhysics';
import { T, TILE_SIZE, ZoneDef } from './ZoneDefinitions';

interface Butterfly {
  rect: Phaser.GameObjects.Rectangle;
  baseX: number;
  baseY: number;
  phase: number;
  speed: number;
}

interface Firefly {
  dot: Phaser.GameObjects.Arc;
  glow?: Phaser.GameObjects.Image;
  baseX: number;
  baseY: number;
  phase: number;
  outdoorOnly: boolean;
}

interface DriftingCloud {
  shadow: Phaser.GameObjects.Image;
  wisp: Phaser.GameObjects.Image;
  x: number;
  y: number;
  speedMul: number;
  baseScale: number;
}

interface SwayingTree {
  sprite: Phaser.GameObjects.Sprite;
  shadow?: Phaser.GameObjects.Image;
  baseX: number;
  baseY: number;
  phaseOffset: number;
}

interface LightPool {
  halo: Phaser.GameObjects.Image;
  core?: Phaser.GameObjects.Image;
  baseAlpha: number;
  pulsePhase: number;
  kind: 'lantern' | 'window' | 'campfire' | 'hearth' | 'rune';
}

interface MoonGlint {
  dot: Phaser.GameObjects.Image;
  phase: number;
  baseScale: number;
}

interface SwimmingFishShadow {
  sprite: Phaser.GameObjects.Image;
  homeX: number;
  homeY: number;
  angleRad: number;
  speed: number;
  phase: number;
  baseScale: number;
  turnTimerMs: number;
  rippleTimerMs: number;
}

export class AmbientWorldController {
  private scene: Phaser.Scene;
  private objects: Phaser.GameObjects.GameObject[] = [];
  public bushes: Phaser.GameObjects.Sprite[] = [];
  private waterTiles: Phaser.GameObjects.Image[] = [];
  private fireplaces: Phaser.GameObjects.Sprite[] = [];
  private swayingTrees: SwayingTree[] = [];
  private clouds: DriftingCloud[] = [];
  private windowSunbeams: Phaser.GameObjects.Polygon[] = [];
  private lightPools: LightPool[] = [];
  private butterflies: Butterfly[] = [];
  private fireflies: Firefly[] = [];
  private moonGlints: MoonGlint[] = [];
  private fishShadows: SwimmingFishShadow[] = [];
  private activeZone: ZoneDef | null = null;
  private campfirePos: { x: number; y: number } | null = null;
  private hotSpringSpots: Array<{ x: number; y: number }> = [];
  private currentZoneCols = 56;
  private currentZoneRows = 36;
  private waterFrameIdx = 0;
  private waterTimerMs = 0;
  private fireplaceTimerMs = 0;
  private fireplaceFrame = 0;
  private smokeTimerMs = 0;
  private emberTimerMs = 0;
  private leafTimerMs = 0;
  private windStreakTimerMs = 0;
  private rippleTimerMs = 0;
  private elapsedSec = 0;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  public clear(): void {
    for (const obj of this.objects) obj.destroy();
    this.objects = [];
    this.bushes = [];
    this.waterTiles = [];
    this.fireplaces = [];
    this.swayingTrees = [];
    this.clouds = [];
    this.windowSunbeams = [];
    this.lightPools = [];
    this.butterflies = [];
    this.fireflies = [];
    this.moonGlints = [];
    this.fishShadows = [];
    this.activeZone = null;
    this.campfirePos = null;
    this.hotSpringSpots = [];
  }

  public registerFireplace(sp: Phaser.GameObjects.Sprite): void {
    this.fireplaces.push(sp);
  }

  public registerWaterTile(img: Phaser.GameObjects.Image): void {
    this.waterTiles.push(img);
  }

  public addSwayingTree(sprite: Phaser.GameObjects.Sprite, phaseOffset: number, shadow?: Phaser.GameObjects.Image): void {
    this.swayingTrees.push({
      sprite,
      shadow,
      baseX: sprite.x,
      baseY: sprite.y,
      phaseOffset
    });
  }

  public removeSwayingTree(sprite: Phaser.GameObjects.Sprite): void {
    const idx = this.swayingTrees.findIndex((t) => t.sprite === sprite);
    if (idx !== -1) {
      this.swayingTrees[idx].shadow?.destroy();
      this.swayingTrees.splice(idx, 1);
    }
  }

  private addAdditiveLight(
    x: number,
    y: number,
    color: number,
    radiusScale: number,
    baseAlpha: number,
    pulsePhase: number,
    kind: LightPool['kind'],
    coreColor?: number
  ): void {
    const halo = this.scene.add
      .image(x, y, 'light_radial')
      .setTint(color)
      .setScale(radiusScale)
      .setAlpha(0)
      .setBlendMode(Phaser.BlendModes.ADD)
      .setDepth(DEPTH_LIGHT_ADD);
    this.objects.push(halo);

    let core: Phaser.GameObjects.Image | undefined;
    if (coreColor !== undefined) {
      core = this.scene.add
        .image(x, y, 'light_radial')
        .setTint(coreColor)
        .setScale(radiusScale * 0.42)
        .setAlpha(0)
        .setBlendMode(Phaser.BlendModes.ADD)
        .setDepth(DEPTH_LIGHT_ADD + 1);
      this.objects.push(core);
    }

    this.lightPools.push({ halo, core, baseAlpha, pulsePhase, kind });
  }

  public setupZoneLife(zone: ZoneDef, weather: Weather): void {
    this.smokeTimerMs = 200;
    this.emberTimerMs = 280;
    this.leafTimerMs = 500;
    this.windStreakTimerMs = 450;
    this.rippleTimerMs = 300;
    this.currentZoneCols = zone.cols;
    this.currentZoneRows = zone.rows;
    this.activeZone = zone;

    const mapW = zone.cols * TILE_SIZE;
    const mapH = zone.rows * TILE_SIZE;

    if (isOutdoorZone(zone.id)) {
      this.spawnRiverFishShadows(zone);
    }

    if (zone.id === 'farm') {
      // Decorative flowering bushes + soft ground shadows
      for (const [bx, by] of FARM_BUSH_SPOTS) {
        const px = bx * TILE_SIZE;
        const py = by * TILE_SIZE;
        const bushShadow = this.scene.add
          .image(px, py + 1, 'shadow_oval')
          .setScale(0.68, 0.45)
          .setAlpha(0.28)
          .setDepth(DEPTH_SHADOW);
        this.objects.push(bushShadow);

        const bush = this.scene.add
          .sprite(px, py, 'trees', 2)
          .setOrigin(0.5, 0.85)
          .setScale(TREE_HD_RENDER_SCALE * 0.75)
          .setDepth(calcYDepth(py));
        this.objects.push(bush);
        this.bushes.push(bush);
      }

      this.spawnClouds(mapW, mapH, 7);
      this.spawnZoneLights(zone, [
        [6.5 * TILE_SIZE + 8, 5.5 * TILE_SIZE + 8, 1.05], // Farmhouse left window
        [9.5 * TILE_SIZE + 8, 5.5 * TILE_SIZE + 8, 0.95], // Farmhouse right window
        [26 * TILE_SIZE, 6 * TILE_SIZE + 2, 1.0], // Mira Seed Stall lanterns
        [38 * TILE_SIZE, 5.5 * TILE_SIZE + 4, 1.1], // Bram Material Shop
        [51 * TILE_SIZE, 5.5 * TILE_SIZE + 4, 1.2], // Garrick Forge Shop
        [48 * TILE_SIZE + 8, 19 * TILE_SIZE + 8, 1.25], // Verdant Inn left window
        [52 * TILE_SIZE + 8, 19 * TILE_SIZE + 8, 1.25], // Verdant Inn right window
        [7 * TILE_SIZE, 29 * TILE_SIZE + 10, 1.05], // Ranch Barn lantern
        [59.5 * TILE_SIZE + 8, 29 * TILE_SIZE + 12, 1.0], // Finn Boathouse window
        [63 * TILE_SIZE + 4, 29 * TILE_SIZE + 6, 1.15] // Finn Boathouse hanging lantern
      ]);

      // Warm Pier Harbor Lantern Posts along the Grand T-Pier
      this.addAdditiveLight(56 * TILE_SIZE + 4, 37 * TILE_SIZE + 2, 0xffa94d, 1.5, 0.56, 0.8, 'lantern', 0xfff0b3);
      this.addAdditiveLight(61 * TILE_SIZE + 8, 35 * TILE_SIZE + 2, 0xffa94d, 1.6, 0.62, 2.1, 'lantern', 0xfff0b3);
      this.addAdditiveLight(61 * TILE_SIZE + 8, 41 * TILE_SIZE + 12, 0xffa94d, 1.5, 0.54, 3.4, 'lantern', 0xfff0b3);

      // Dungeon Portal mysterious Rune aura
      this.addAdditiveLight(71 * TILE_SIZE + 8, 10 * TILE_SIZE + 12, 0x38d9a9, 1.55, 0.44, 1.7, 'rune', 0x9ae6b4);

      // Night lakeside moonlight sparkles
      const moonSpots: Array<[number, number, number]> = [
        [58 * TILE_SIZE + 8, 35 * TILE_SIZE + 8, 0.36],
        [66 * TILE_SIZE + 12, 36 * TILE_SIZE + 6, 0.44],
        [59 * TILE_SIZE + 4, 41 * TILE_SIZE + 6, 0.4],
        [68 * TILE_SIZE + 8, 39 * TILE_SIZE + 8, 0.42],
        [65 * TILE_SIZE + 4, 42 * TILE_SIZE + 4, 0.42],
        [48 * TILE_SIZE + 8, 42 * TILE_SIZE + 8, 0.34]
      ];
      moonSpots.forEach(([mx, my, sc], i) => {
        const dot = this.scene.add
          .image(mx, my, 'light_radial')
          .setTint(0x90cdf4)
          .setScale(sc)
          .setAlpha(0)
          .setBlendMode(Phaser.BlendModes.ADD)
          .setDepth(DEPTH_LIGHT_ADD);
        this.objects.push(dot);
        this.moonGlints.push({ dot, phase: i * 1.15, baseScale: sc });
      });

      this.spawnOutdoorFireflies([
        [10, 16], [15, 18], [23, 16], [28, 22], [31, 31],
        [34, 34], [43, 30], [48, 34], [58, 34], [65, 39],
        [61, 16], [65, 12], [68, 10], [60, 7], [66, 22],
        [10, 35], [16, 37], [24, 45], [38, 15], [50, 22]
      ]);

      // Daytime Butterflies
      if (weather !== 'rainy') {
        this.spawnButterflies([
          [9, 15], [15, 17], [25, 19], [31, 30], [44, 31], [58, 35], [64, 16]
        ]);
      }
    } else if (zone.id === 'wild_forest') {
      this.spawnClouds(mapW, mapH, 6);
      this.spawnZoneLights(zone, [[11.5 * TILE_SIZE + 8, 9.8 * TILE_SIZE + 8, 1.15]]);
      // Forest Cavern entrance rune glow
      this.addAdditiveLight(39 * TILE_SIZE + 8, 14.5 * TILE_SIZE + 8, 0x38d9a9, 1.5, 0.45, 1.4, 'rune', 0x9ae6b4);
      this.spawnOutdoorFireflies([
        [8, 12], [14, 16], [19, 11], [24, 14], [29, 11], [34, 16],
        [13, 22], [21, 23], [31, 22], [36, 13], [10, 25], [28, 7]
      ]);
      if (weather !== 'rainy') {
        this.spawnButterflies([[14, 14], [20, 13], [28, 15], [34, 13]]);
      }
    } else if (zone.id === 'highland_peaks') {
      this.spawnClouds(mapW, mapH, 7);
      this.spawnZoneLights(zone, [[11.5 * TILE_SIZE + 8, 12.8 * TILE_SIZE + 8, 1.1]]);
      // Steaming Hot Spring shimmer & crystal thermal mist anchors
      const springSpots: Array<[number, number, number]> = [
        [30 * TILE_SIZE + 4, 6 * TILE_SIZE + 6, 0.42],
        [32 * TILE_SIZE + 8, 6 * TILE_SIZE + 12, 0.46],
        [31 * TILE_SIZE + 6, 7 * TILE_SIZE + 8, 0.38],
        [33 * TILE_SIZE + 2, 7 * TILE_SIZE + 4, 0.4]
      ];
      springSpots.forEach(([sx, sy, sc], i) => {
        this.hotSpringSpots.push({ x: sx, y: sy });
        const dot = this.scene.add
          .image(sx, sy, 'light_radial')
          .setTint(0x81e6d9)
          .setScale(sc)
          .setAlpha(0)
          .setBlendMode(Phaser.BlendModes.ADD)
          .setDepth(DEPTH_LIGHT_ADD);
        this.objects.push(dot);
        this.moonGlints.push({ dot, phase: i * 1.1, baseScale: sc });
      });
      this.spawnOutdoorFireflies([
        [10, 7], [15, 6], [22, 7], [26, 13], [32, 14], [17, 22], [25, 21]
      ]);
    } else if (zone.id === 'house' || zone.id === 'inn') {
      // Soft architectural shadow along interior wainscot wall & sunlit window cones
      const wallShadow = this.scene.add
        .rectangle(mapW / 2, 2 * TILE_SIZE + 3, (zone.cols - 2) * TILE_SIZE, 6, 0x0f0804, 0.28)
        .setDepth(DEPTH_AMBIENT_FX - 900);
      this.objects.push(wallShadow);

      for (const beam of zone.windowSunbeams ?? []) {
        const bx = beam.tx * TILE_SIZE + 8;
        const by = beam.ty * TILE_SIZE + 8;
        const sunCone = this.scene.add
          .polygon(bx, by, [0, 0, 22, 0, 36, 48, 8, 48], 0xfef08a, 0.14)
          .setDepth(DEPTH_AMBIENT_FX);
        this.objects.push(sunCone);
        this.windowSunbeams.push(sunCone);
      }

      const warmPoints: [number, number, number, number][] =
        zone.id === 'house'
          ? [
              [4 * TILE_SIZE + 8, 3 * TILE_SIZE + 12, 1.55, 0xff9f40],
              [16 * TILE_SIZE + 8, 3 * TILE_SIZE + 12, 1.25, 0xfbd38d],
              [5 * TILE_SIZE + 4, 8 * TILE_SIZE + 10, 1.0, 0xfef08a]
            ]
          : [
              [5.5 * TILE_SIZE + 8, 2.6 * TILE_SIZE + 12, 2.1, 0xff9636],
              [11 * TILE_SIZE + 8, 2.6 * TILE_SIZE + 12, 1.2, 0xfbd38d],
              [8.6 * TILE_SIZE + 8, 6 * TILE_SIZE, 1.35, 0xffe49c],
              [4 * TILE_SIZE + 8, 9.5 * TILE_SIZE + 8, 1.1, 0xffc069],
              [13.5 * TILE_SIZE + 8, 9.5 * TILE_SIZE + 8, 1.1, 0xffc069],
              [22 * TILE_SIZE + 8, 4.5 * TILE_SIZE, 1.15, 0xffc069]
            ];

      warmPoints.forEach(([gx, gy, sc, col], i) => {
        this.addAdditiveLight(gx, gy, col, sc, 0.34, i * 0.8, 'hearth');
      });

      // Floating warm ambient dust motes indoors
      for (let i = 0; i < 8; i++) {
        const dx = (3 + ((i * 5) % (zone.cols - 5))) * TILE_SIZE;
        const dy = (3 + ((i * 3) % (zone.rows - 5))) * TILE_SIZE;
        const speck = this.scene.add.circle(dx, dy, 1.1, 0xfef08a, 0.42).setDepth(DEPTH_AMBIENT_FX);
        this.objects.push(speck);
        this.fireflies.push({ dot: speck, baseX: dx, baseY: dy, phase: i * 1.1, outdoorOnly: false });
      }
    } else {
      // Dungeon rune fireflies + mysterious ambient pools
      const isForestDungeon = zone.id.startsWith('forest_dungeon_');
      for (let i = 0; i < 12; i++) {
        const fx = (4 + ((i * 5) % Math.max(8, zone.cols - 7))) * TILE_SIZE;
        const fy = (4 + ((i * 3) % Math.max(6, zone.rows - 7))) * TILE_SIZE;
        const col = isForestDungeon ? (i % 2 === 0 ? 0x68d391 : 0xfef08a) : 0x4fd1c5;
        const dot = this.scene.add.circle(fx, fy, 1.4, col, 0.72).setDepth(DEPTH_LIGHT_ADD + 1);
        const glow = this.scene.add
          .image(fx, fy, 'light_radial')
          .setTint(col)
          .setScale(0.28)
          .setAlpha(0.24)
          .setBlendMode(Phaser.BlendModes.ADD)
          .setDepth(DEPTH_LIGHT_ADD);
        this.objects.push(dot, glow);
        this.fireflies.push({ dot, glow, baseX: fx, baseY: fy, phase: i * 0.9, outdoorOnly: false });
      }
    }
  }

  private spawnClouds(mapW: number, mapH: number, count: number): void {
    const cloudDefs: Array<[number, number, number, number, string]> = [
      [0.1, 0.15, 1.0, 1.55, 'cloud_puff_1'],
      [0.32, 0.32, 0.86, 1.4, 'cloud_puff_0'],
      [0.55, 0.2, 1.12, 1.7, 'cloud_puff_1'],
      [0.78, 0.48, 0.94, 1.5, 'cloud_puff_0'],
      [0.24, 0.68, 1.05, 1.65, 'cloud_puff_1'],
      [0.62, 0.76, 0.82, 1.38, 'cloud_puff_0'],
      [0.9, 0.28, 0.98, 1.45, 'cloud_puff_1']
    ];
    for (let i = 0; i < Math.min(count, cloudDefs.length); i++) {
      const [rx, ry, speedMul, baseScale, key] = cloudDefs[i];
      const cx = rx * mapW;
      const cy = ry * mapH;
      const shadow = this.scene.add
        .image(cx, cy, key)
        .setTint(0x091324)
        .setScale(baseScale)
        .setAlpha(0.14)
        .setDepth(DEPTH_CLOUD_SHADOW);
      const wisp = this.scene.add
        .image(cx - 24, cy - 52, key)
        .setTint(0xffffff)
        .setScale(baseScale * 0.92)
        .setAlpha(0.12)
        .setDepth(DEPTH_CLOUDS);
      this.objects.push(shadow, wisp);
      this.clouds.push({ shadow, wisp, x: cx, y: cy, speedMul, baseScale });
    }
  }

  private spawnZoneLights(zone: ZoneDef, windowLights: Array<[number, number, number]>): void {
    for (const prop of zone.townProps ?? []) {
      const px = prop.tx * TILE_SIZE + 8;
      const py = prop.ty * TILE_SIZE + 8;
      if (prop.kind === 'lantern') {
        this.addAdditiveLight(px, py - 8, 0xffa94d, 1.55, 0.56, prop.tx * 0.6 + prop.ty, 'lantern', 0xfff0b3);
      } else if (prop.kind === 'campfire') {
        this.campfirePos = { x: px, y: py - 2 };
        this.addAdditiveLight(px, py - 2, 0xff8432, 2.05, 0.72, 0.4, 'campfire', 0xffe49c);
      }
    }
    windowLights.forEach(([wx, wy, sc], i) => {
      this.addAdditiveLight(wx, wy, 0xffc069, sc, 0.46, i * 0.85, 'window');
    });
  }

  private spawnOutdoorFireflies(spots: Array<[number, number]>): void {
    spots.forEach(([ftx, fty], i) => {
      const fx = ftx * TILE_SIZE + 8;
      const fy = fty * TILE_SIZE + 8;
      const color = i % 3 === 0 ? 0xfef08a : 0xa7f3d0;
      const dot = this.scene.add.circle(fx, fy, 1.3, color, 0).setDepth(DEPTH_LIGHT_ADD + 2);
      const glow = this.scene.add
        .image(fx, fy, 'light_radial')
        .setTint(color)
        .setScale(0.28)
        .setAlpha(0)
        .setBlendMode(Phaser.BlendModes.ADD)
        .setDepth(DEPTH_LIGHT_ADD + 1);
      this.objects.push(dot, glow);
      this.fireflies.push({ dot, glow, baseX: fx, baseY: fy, phase: i * 0.95, outdoorOnly: true });
    });
  }

  private spawnButterflies(spots: Array<[number, number]>): void {
    const colors = [0xfef08a, 0xf687b3, 0x90cdf4, 0xfbd38d];
    spots.forEach(([btx, bty], i) => {
      const bx = btx * TILE_SIZE;
      const by = bty * TILE_SIZE;
      const rect = this.scene.add.rectangle(bx, by, 2, 2, colors[i % colors.length]).setDepth(DEPTH_AMBIENT_FX);
      this.objects.push(rect);
      this.butterflies.push({
        rect,
        baseX: bx,
        baseY: by,
        phase: i * 1.4,
        speed: 1.4 + (i % 2) * 0.4
      });
    });
  }

  private spawnRiverFishShadows(zone: ZoneDef): void {
    const spots = computeRiverFishSpots(zone, zone.id === 'farm' ? 16 : 8);
    spots.forEach((spot, i) => {
      const wx = spot.tx * TILE_SIZE + 8;
      const wy = spot.ty * TILE_SIZE + 8;
      const baseScale = i % 4 === 0 ? 0.96 : i % 2 === 0 ? 0.78 : 0.66;
      const baseAngle =
        spot.axis === 'v'
          ? i % 2 === 0
            ? Math.PI / 2
            : -Math.PI / 2
          : spot.axis === 'h'
            ? i % 2 === 0
              ? 0
              : Math.PI
            : (i * 1.3) % (Math.PI * 2);

      const sp = this.scene.add
        .image(wx, wy, 'fish_shadow')
        .setScale(baseScale)
        .setAlpha(0.56)
        .setRotation(baseAngle)
        .setDepth(DEPTH_SOIL + 0.35);
      this.objects.push(sp);
      this.fishShadows.push({
        sprite: sp,
        homeX: wx,
        homeY: wy,
        angleRad: baseAngle,
        speed: 11 + (i % 3) * 4,
        phase: i * 0.9,
        baseScale,
        turnTimerMs: 1400 + (i % 4) * 650,
        rippleTimerMs: 1200 + (i % 5) * 700
      });
    });
  }

  public update(
    deltaMs: number,
    zoneId: ZoneId,
    weather: Weather,
    minutesOfDay = 480,
    atmosOverride?: AtmosphereSnapshot
  ): void {
    const dtSec = deltaMs / 1000;
    this.elapsedSec += dtSec;
    const atmos = atmosOverride ?? computeAtmosphereSnapshot(minutesOfDay, weather, zoneId);

    // 1. Water shimmer animation
    if (this.waterTiles.length > 0) {
      this.waterTimerMs += deltaMs;
      if (this.waterTimerMs >= 420) {
        this.waterTimerMs = 0;
        const frames = [T.WATER, T.WATER_F1, T.WATER_F2];
        this.waterFrameIdx = (this.waterFrameIdx + 1) % frames.length;
        const frame = frames[this.waterFrameIdx];
        for (const wt of this.waterTiles) wt.setFrame(frame);
      }
    }

    // 1b. Fireplace crackling frames indoors
    if (this.fireplaces.length > 0) {
      this.fireplaceTimerMs += deltaMs;
      if (this.fireplaceTimerMs >= 240) {
        this.fireplaceTimerMs = 0;
        this.fireplaceFrame = this.fireplaceFrame === 0 ? 1 : 0;
        for (const fp of this.fireplaces) fp.setFrame(this.fireplaceFrame);
      }
    }

    // 1c. Additive Light Pools (lanterns, campfires, glowing cottage windows, indoor hearths, dungeon runes)
    for (const lp of this.lightPools) {
      const flicker =
        lp.kind === 'campfire'
          ? 0.88 + Math.sin(this.elapsedSec * 9.5 + lp.pulsePhase) * 0.12 + Math.cos(this.elapsedSec * 15.2) * 0.05
          : lp.kind === 'rune'
            ? 0.78 + Math.sin(this.elapsedSec * 2.4 + lp.pulsePhase) * 0.22
            : 0.92 + Math.sin(this.elapsedSec * 3.8 + lp.pulsePhase) * 0.08;

      const intensity =
        lp.kind === 'rune'
          ? Math.max(0.55, atmos.lanternIntensity)
          : lp.kind === 'hearth'
            ? Math.max(0.55, atmos.lanternIntensity)
            : lp.kind === 'campfire'
              ? 0.32 + atmos.lanternIntensity * 0.68
              : atmos.lanternIntensity;

      lp.halo.setAlpha(lp.baseAlpha * intensity * flicker);
      lp.core?.setAlpha(Math.min(0.85, lp.baseAlpha * 1.15) * intensity * flicker);
    }

    // Indoors sunlit window cones only glow bright during clear/windy daytime
    const sunBeamAlpha =
      zoneId === 'house' || zoneId === 'inn'
        ? weather === 'rainy'
          ? 0.03
          : Math.max(0.02, 0.16 * (1 - atmos.lanternIntensity * 0.85)) *
            (0.85 + Math.sin(this.elapsedSec * 2.2) * 0.15)
        : 0;
    for (const beam of this.windowSunbeams) {
      beam.setAlpha(sunBeamAlpha);
    }

    // 2. Outdoor Wind Waves, Drifting Clouds, Breeze Ribbons, Chimney Smoke & Campfire Sparks
    if (isOutdoorZone(zoneId)) {
      const mapW = this.currentZoneCols * TILE_SIZE;
      const mapH = this.currentZoneRows * TILE_SIZE;

      // Rolling West -> East wind wave through valley treetops + directional sun shadow
      for (const tree of this.swayingTrees) {
        const windWave =
          Math.sin(this.elapsedSec * (1.25 + atmos.wind.gustFreq * 1.1) - tree.baseX * 0.014 + tree.phaseOffset) +
          Math.sin(this.elapsedSec * 3.8 + tree.phaseOffset) * 0.22;
        const swayDeg = windWave * atmos.wind.treeSwayDeg;
        tree.sprite.setAngle(swayDeg);
        if (tree.shadow) {
          tree.shadow.setPosition(
            tree.baseX + atmos.sunShadow.offsetX * 1.45 + swayDeg * 0.25,
            tree.baseY + atmos.sunShadow.offsetY * 1.2 + 2
          );
          tree.shadow.setScale(1.38 * atmos.sunShadow.scaleX, 1.05);
          tree.shadow.setAlpha(atmos.sunShadow.alpha * tree.sprite.alpha);
        }
      }

      // Drifting clouds & ground shadows driven cleanly by wind profile + gentle breeze gust
      const gustMul = 1 + Math.sin(this.elapsedSec * 0.55) * 0.18;
      for (const c of this.clouds) {
        c.x += atmos.wind.speedX * c.speedMul * gustMul * dtSec;
        c.y += atmos.wind.speedY * c.speedMul * 0.35 * dtSec;
        if (c.x > mapW + 115) c.x = -115;
        if (c.y > mapH + 65) c.y = -55;

        c.shadow.setPosition(c.x + atmos.sunShadow.offsetX * 1.6, c.y);
        c.shadow.setAlpha(atmos.cloudShadowAlpha);

        c.wisp.setPosition(c.x - 26, c.y - 48);
        c.wisp.setTint(atmos.cloudWispColor);
        c.wisp.setAlpha(atmos.cloudWispAlpha);
      }

      // Lake / hot spring reflections
      for (const mg of this.moonGlints) {
        const twinkle = Math.max(0, Math.sin(this.elapsedSec * 2.1 + mg.phase));
        const vis = zoneId === 'highland_peaks' ? Math.max(0.35, atmos.starVisibility) : atmos.starVisibility;
        mg.dot.setAlpha(vis * twinkle * 0.52);
        mg.dot.setScale(mg.baseScale * (0.85 + twinkle * 0.35));
      }

      // Chimney smoke & hot spring thermal mist
      this.smokeTimerMs -= deltaMs;
      if (this.smokeTimerMs <= 0) {
        this.smokeTimerMs = 880;
        const smokeSources: Array<[number, number]> =
          zoneId === 'farm'
            ? [
                [7 * TILE_SIZE + 31, 4 * TILE_SIZE - 34],
                [36 * TILE_SIZE - 20, 4 * TILE_SIZE - 35]
              ]
            : zoneId === 'wild_forest'
              ? [[12 * TILE_SIZE + 14, 7 * TILE_SIZE - 8]]
              : this.hotSpringSpots.slice(0, 2).map((s) => [s.x, s.y]);
        for (const [cx, cy] of smokeSources) {
          const puff = this.scene.add.circle(cx, cy, 2.8, 0xe2e8f0, 0.52).setDepth(DEPTH_AMBIENT_FX);
          this.scene.tweens.add({
            targets: puff,
            x: puff.x + 8 + atmos.wind.speedX * 0.75 + Math.random() * 6,
            y: puff.y - 24,
            scale: 2.1,
            alpha: 0,
            duration: 1850,
            onComplete: () => puff.destroy()
          });
        }
      }

      // Rising warm campfire sparks (stronger & brighter visually at dusk/night)
      if (this.campfirePos) {
        this.emberTimerMs -= deltaMs;
        if (this.emberTimerMs <= 0) {
          this.emberTimerMs = 260 + Math.random() * 220;
          const sx = this.campfirePos.x + (Math.random() - 0.5) * 8;
          const sy = this.campfirePos.y + 1;
          const spark = this.scene.add
            .circle(sx, sy, 1.1, Math.random() < 0.5 ? 0xfef08a : 0xf6ad55, 0.85)
            .setDepth(DEPTH_LIGHT_ADD + 2);
          this.scene.tweens.add({
            targets: spark,
            x: sx + atmos.wind.speedX * 0.25 + (Math.random() - 0.5) * 6,
            y: sy - (16 + Math.random() * 14),
            alpha: 0,
            duration: 950 + Math.random() * 450,
            onComplete: () => spark.destroy()
          });
        }
      }

      // Wind breeze ribbons sweeping across camera view
      this.windStreakTimerMs -= deltaMs;
      if (this.windStreakTimerMs <= 0 && atmos.wind.ribbonRate > 0) {
        this.windStreakTimerMs = (weather === 'windy' ? 320 : 1250) + Math.random() * 450;
        const cam = this.scene.cameras.main;
        const viewW = cam.worldView.width || 320;
        const viewH = cam.worldView.height || 200;
        const wx = (cam.worldView.x || 0) - 24;
        const wy = (cam.worldView.y || 0) + 12 + Math.random() * (viewH - 24);
        const len = weather === 'windy' ? 22 + Math.random() * 16 : 14 + Math.random() * 10;
        const streakColor = atmos.starVisibility > 0.4 ? 0xbee3f8 : 0xf7fafc;
        const streak = this.scene.add
          .rectangle(wx, wy, len, 1, streakColor, 0)
          .setOrigin(0, 0.5)
          .setDepth(DEPTH_CLOUDS + 10);
        const peakAlpha = weather === 'windy' ? 0.34 : 0.2;
        const travelX = viewW + 64;
        this.scene.tweens.add({
          targets: streak,
          x: wx + travelX,
          y: wy + atmos.wind.speedY * 2.2,
          alpha: { from: 0.04, to: peakAlpha },
          duration: weather === 'windy' ? 1200 : 1850,
          ease: 'Sine.easeInOut',
          onUpdate: (tw) => {
            if (tw.progress > 0.72) streak.setAlpha(peakAlpha * Math.max(0, (1 - tw.progress) / 0.28));
          },
          onComplete: () => streak.destroy()
        });
      }

      // Blowing petals / leaves / alpine snowflakes riding live wind speed
      if (weather !== 'rainy') {
        this.leafTimerMs -= deltaMs;
        if (this.leafTimerMs <= 0) {
          this.leafTimerMs = weather === 'windy' ? 380 : 1050;
          const sx = (2 + Math.random() * Math.max(20, this.currentZoneCols - 6)) * TILE_SIZE;
          const sy = (2 + Math.random() * Math.max(14, this.currentZoneRows - 6)) * TILE_SIZE;
          const leafColor =
            zoneId === 'highland_peaks'
              ? Math.random() < 0.65
                ? 0xf0f9ff
                : 0xbee3f8
              : zoneId === 'wild_forest'
                ? Math.random() < 0.35
                  ? 0xfbd38d
                  : 0x48bb78
                : Math.random() < 0.36
                  ? 0xf687b3
                  : Math.random() < 0.25
                    ? 0xfef08a
                    : 0x68d391;
          const leaf = this.scene.add.rectangle(sx, sy, 2, 1.5, leafColor, 0.85).setDepth(DEPTH_AMBIENT_FX);
          this.scene.tweens.add({
            targets: leaf,
            x: sx + atmos.wind.speedX * 1.9 + 14 + Math.random() * 14,
            y: sy + 18 + atmos.wind.speedY * 1.4 + Math.random() * 10,
            angle: 180,
            alpha: 0,
            duration: weather === 'windy' ? 1750 : 2350,
            onComplete: () => leaf.destroy()
          });
        }
      }

      // Subtle breeze ripples across water tiles
      this.rippleTimerMs -= deltaMs;
      if (this.rippleTimerMs <= 0 && this.waterTiles.length > 0) {
        this.rippleTimerMs = weather === 'windy' ? 320 : 640;
        const wt = this.waterTiles[Math.floor(Math.random() * this.waterTiles.length)];
        const glint = this.scene.add
          .rectangle(wt.x - 3, wt.y + (Math.random() - 0.5) * 6, 5, 1, 0xe6fffa, 0.45)
          .setDepth(DEPTH_SOIL_GLINT);
        this.scene.tweens.add({
          targets: glint,
          x: glint.x + 6,
          alpha: 0,
          duration: 550,
          onComplete: () => glint.destroy()
        });
      }

      // Swimming Fish Shadows in rivers & lakes (visual fishing spot indicator)
      if (this.activeZone && this.fishShadows.length > 0) {
        const fishAlphaBase = 0.52 * (1 - atmos.lanternIntensity * 0.38);
        for (const f of this.fishShadows) {
          f.turnTimerMs -= deltaMs;
          f.rippleTimerMs -= deltaMs;
          const swimWiggle = Math.sin(this.elapsedSec * 7.5 + f.phase) * 0.16;
          const nextAng = f.angleRad + swimWiggle * dtSec * 3.5;
          const step = f.speed * dtSec;
          const candX = f.sprite.x + Math.cos(nextAng) * step;
          const candY = f.sprite.y + Math.sin(nextAng) * step;
          const tx = Math.floor(candX / TILE_SIZE);
          const ty = Math.floor(candY / TILE_SIZE);
          const padTx = Math.floor((candX + Math.cos(f.angleRad) * 6) / TILE_SIZE);
          const padTy = Math.floor((candY + Math.sin(f.angleRad) * 6) / TILE_SIZE);
          const distFromHome = Math.hypot(candX - f.homeX, candY - f.homeY);

          if (
            isFishableWaterTile(this.activeZone, tx, ty) &&
            isFishableWaterTile(this.activeZone, padTx, padTy) &&
            distFromHome <= 42
          ) {
            f.sprite.setPosition(candX, candY);
          } else {
            f.angleRad += Math.PI * (0.75 + Math.random() * 0.5);
            f.turnTimerMs = 1500;
          }

          if (f.turnTimerMs <= 0) {
            f.turnTimerMs = 1600 + Math.random() * 1800;
            f.angleRad += (Math.random() - 0.5) * 1.1;
          }

          f.sprite.setRotation(f.angleRad + Math.sin(this.elapsedSec * 8.5 + f.phase) * 0.11);
          f.sprite.setScale(
            f.baseScale,
            f.baseScale * (0.88 + Math.sin(this.elapsedSec * 10 + f.phase) * 0.12)
          );
          f.sprite.setAlpha(fishAlphaBase + Math.sin(this.elapsedSec * 2.5 + f.phase) * 0.08);

          if (f.rippleTimerMs <= 0) {
            f.rippleTimerMs = 2600 + Math.random() * 2400;
            const ring = this.scene.add
              .circle(f.sprite.x, f.sprite.y, 2, 0xcffafe, 0)
              .setStrokeStyle(0.8, 0xe6fffa, 0.65)
              .setDepth(DEPTH_SOIL_GLINT);
            this.scene.tweens.add({
              targets: ring,
              scale: 3.1,
              alpha: 0,
              duration: 950,
              ease: 'Sine.easeOut',
              onComplete: () => ring.destroy()
            });
          }
        }
      }
    } else if (zoneId === 'house' || zoneId === 'inn') {
      // Simmering soup pot steam indoors
      this.smokeTimerMs -= deltaMs;
      if (this.smokeTimerMs <= 0) {
        this.smokeTimerMs = 820;
        const steamX = (zoneId === 'house' ? 16 : 11) * TILE_SIZE + 4;
        const steamY = (zoneId === 'house' ? 3 : 2.5) * TILE_SIZE;
        const steam = this.scene.add
          .circle(steamX, steamY, 2, 0xf7fafc, 0.48)
          .setDepth(DEPTH_AMBIENT_FX);
        this.scene.tweens.add({
          targets: steam,
          y: steam.y - 14,
          scale: 1.7,
          alpha: 0,
          duration: 1200,
          onComplete: () => steam.destroy()
        });
      }
    }

    // 3. Butterflies fluttering (settle down once twilight settles)
    const butterflyVis = Math.max(0, 1 - atmos.fireflyActivity * 1.25);
    for (const b of this.butterflies) {
      const t = this.elapsedSec * b.speed + b.phase;
      b.rect.setPosition(
        b.baseX + Math.sin(t) * 16 + Math.cos(t * 0.5) * 8,
        b.baseY + Math.cos(t * 1.3) * 10
      );
      b.rect.scaleX = Math.sin(this.elapsedSec * 16 + b.phase) > 0 ? 1 : 0.4;
      b.rect.setAlpha(butterflyVis);
    }

    // 4. Fireflies (dungeon cyan spirits, indoor warm dust motes, & night outdoor fireflies)
    for (const f of this.fireflies) {
      const t = this.elapsedSec + f.phase;
      f.dot.setPosition(f.baseX + Math.sin(t * 0.95) * 11, f.baseY + Math.cos(t * 1.15) * 8);
      const pulse = 0.42 + 0.48 * Math.sin(t * 2.3 + f.phase);
      const act = f.outdoorOnly ? atmos.fireflyActivity : 1;
      const alpha = Math.max(0, pulse * act);
      f.dot.setAlpha(alpha);
      if (f.glow) {
        f.glow.setPosition(f.dot.x, f.dot.y);
        f.glow.setAlpha(alpha * 0.72);
      }
    }
  }
}

const DEPTH_SOIL_GLINT = 2;
