import Phaser from 'phaser';
import { getVillageAnimalSheetConfig, getWildPreySheetConfig } from '../systems/AnimalVisuals';
import { getBuildingImagePath, getWorldPropSheetConfig, HD_BUILDING_IDS } from '../systems/BuildingVisuals';
import { getIconSheetConfig } from '../systems/IconVisuals';
import { getBossSheetConfig, getMonsterSheetConfig } from '../systems/MonsterVisuals';
import {
  ALL_NPC_IDS,
  getNpcSheetConfig,
  isHdNpc,
  usesUniformNpcAnims
} from '../systems/NpcVisuals';
import {
  PLAYER_ACTION_ANIM_SPECS,
  PLAYER_FRAME_SIZE,
  PLAYER_SHEET_COLS,
  PLAYER_WALK_HD_COLS,
  PLAYER_WALK_HD_FPS,
  PLAYER_WALK_HD_FRAMES
} from '../systems/PlayerActionVisuals';

export class BootScene extends Phaser.Scene {
  constructor() {
    super('BootScene');
  }

  preload(): void {
    const w = this.cameras.main.width;
    const h = this.cameras.main.height;
    const s = w / 960;
    const barBg = this.add.rectangle(w / 2, h / 2, 260 * s, 14 * s, 0x1e293b);
    const barFill = this.add.rectangle(w / 2 - 126 * s, h / 2, 4 * s, 8 * s, 0x48bb78).setOrigin(0, 0.5);
    this.add
      .text(w / 2, h / 2 - 24 * s, 'Memuat Project Verdant Blade...', {
        fontFamily: 'Courier New',
        fontSize: `${Math.round(14 * s)}px`,
        color: '#e2e8f0'
      })
      .setOrigin(0.5);

    this.load.on('progress', (p: number) => {
      barFill.width = Math.max(4 * s, Math.floor(252 * s * p));
    });
    this.load.once('complete', () => {
      barBg.destroy();
    });

    // Generated illustrations, HD Title Screen art, & backdrops
    this.load.image('title_bg', 'assets/art/title_bg.jpg');
    this.load.image('title_bg_hd', 'assets/art/title_bg_hd.jpg');
    this.load.image('title_hero_art', 'assets/art/title_hero_art.png');
    this.load.image('title_mira_art', 'assets/art/title_mira_art.png');
    this.load.image('title_logo_hd', 'assets/art/title_logo_hd.png');
    this.load.image('bg_dungeon', 'assets/art/bg_dungeon.jpg');

    // Dedicated native-resolution buildings & archways
    this.load.image('farmhouse_ext', getBuildingImagePath('farmhouse_ext'));
    this.load.image('shop_stall', getBuildingImagePath('shop_stall'));
    this.load.image('material_shop', getBuildingImagePath('material_shop'));
    this.load.image('gear_smith', getBuildingImagePath('gear_smith'));
    this.load.image('inn_tavern', getBuildingImagePath('inn_tavern'));
    this.load.image('ranch_barn', getBuildingImagePath('ranch_barn'));
    this.load.image('dungeon_arch', getBuildingImagePath('dungeon_arch'));
    this.load.image('ranger_cabin', getBuildingImagePath('ranger_cabin'));
    this.load.image('mountain_camp', getBuildingImagePath('mountain_camp'));
    this.load.image('fisherman_dock', getBuildingImagePath('fisherman_dock'));
    this.load.image('dock_boat', getBuildingImagePath('dock_boat'));

    // 2.5D HD tilesets + 96x96 HD prototype player sheets (world-scaled to 32x32)
    const tilesetCfg = getWorldPropSheetConfig('tileset');
    this.load.spritesheet('tileset', tilesetCfg.path, {
      frameWidth: tilesetCfg.frameSize,
      frameHeight: tilesetCfg.frameSize
    });
    this.load.spritesheet('player', 'assets/sprites/player_hd.png', {
      frameWidth: PLAYER_FRAME_SIZE,
      frameHeight: PLAYER_FRAME_SIZE
    });
    this.load.spritesheet('player_walk', 'assets/sprites/player_hd_walk.png', {
      frameWidth: PLAYER_FRAME_SIZE,
      frameHeight: PLAYER_FRAME_SIZE
    });
    for (const npcKey of ALL_NPC_IDS) {
      const cfg = getNpcSheetConfig(npcKey);
      this.load.spritesheet(`npc_${npcKey}`, cfg.path, {
        frameWidth: cfg.frameSize,
        frameHeight: cfg.frameSize
      });
    }
    const animalCfg = getVillageAnimalSheetConfig();
    this.load.spritesheet('animals', animalCfg.path, {
      frameWidth: animalCfg.frameSize,
      frameHeight: animalCfg.frameSize
    });
    const preyCfg = getWildPreySheetConfig();
    this.load.spritesheet('prey', preyCfg.path, {
      frameWidth: preyCfg.frameSize,
      frameHeight: preyCfg.frameSize
    });
    const townPropsCfg = getWorldPropSheetConfig('town_props');
    this.load.spritesheet('town_props', townPropsCfg.path, {
      frameWidth: townPropsCfg.frameSize,
      frameHeight: townPropsCfg.frameSize
    });
    this.load.spritesheet('interior_props', 'assets/sprites/interior_props.png', {
      frameWidth: 32,
      frameHeight: 32
    });
    this.load.spritesheet('crops', 'assets/sprites/crops.png', { frameWidth: 16, frameHeight: 24 });
    const monCfg = getMonsterSheetConfig();
    this.load.spritesheet('monsters', monCfg.path, {
      frameWidth: monCfg.frameSize,
      frameHeight: monCfg.frameSize
    });
    const bossCfg = getBossSheetConfig();
    this.load.spritesheet('boss', bossCfg.path, {
      frameWidth: bossCfg.frameSize,
      frameHeight: bossCfg.frameSize
    });
    const treesCfg = getWorldPropSheetConfig('trees');
    this.load.spritesheet('trees', treesCfg.path, {
      frameWidth: treesCfg.frameSize,
      frameHeight: treesCfg.frameSize
    });
    const objectsCfg = getWorldPropSheetConfig('objects');
    this.load.spritesheet('objects', objectsCfg.path, {
      frameWidth: objectsCfg.frameSize,
      frameHeight: objectsCfg.frameSize
    });
    const iconCfg = getIconSheetConfig();
    this.load.spritesheet('icons', iconCfg.path, {
      frameWidth: iconCfg.frameSize,
      frameHeight: iconCfg.frameSize
    });
    this.load.spritesheet('fx', 'assets/sprites/fx.png', { frameWidth: 24, frameHeight: 24 });

    // Chiptune BGM & SFX
    this.load.audio('bgm_title', 'assets/audio/bgm_title.wav');
    this.load.audio('bgm_farm', 'assets/audio/bgm_farm.wav');
    this.load.audio('bgm_inn', 'assets/audio/bgm_inn.wav');
    this.load.audio('bgm_wilds', 'assets/audio/bgm_wilds.wav');
    this.load.audio('bgm_dungeon', 'assets/audio/bgm_dungeon.wav');
    this.load.audio('bgm_boss', 'assets/audio/bgm_boss.wav');

    for (const sfx of [
      'hoe',
      'water',
      'harvest',
      'slash',
      'hit',
      'magic',
      'heal',
      'dash',
      'forge',
      'coin',
      'levelup',
      'alert',
      'cast',
      'splash'
    ]) {
      this.load.audio(`sfx_${sfx}`, `assets/audio/sfx_${sfx}.wav`);
    }
  }

  create(): void {
    this.applyTextureFilterModes();
    this.createAtmosphereTextures();
    this.createPlayerAnims();
    this.createUniformNpcAnims();
    if (!usesUniformNpcAnims('mira')) {
      this.anims.create({
        key: 'mira_idle',
        frames: [
          { key: 'npc_mira', frame: 0 },
          { key: 'npc_mira', frame: 2 },
          { key: 'npc_mira', frame: 3 },
          { key: 'npc_mira', frame: 0 }
        ],
        frameRate: 1.8,
        repeat: -1
      });
    }
    this.scene.start('TitleScene');
  }

  /** Keep legacy pixel tiles/props crisp with NEAREST while HD 256x256 sprites & text render smooth LINEAR. */
  private applyTextureFilterModes(): void {
    const pixelKeys = [
      'interior_props',
      'crops',
      'fx',
      ...ALL_NPC_IDS.filter((id) => !isHdNpc(id)).map((id) => `npc_${id}`)
    ];
    for (const key of pixelKeys) {
      if (this.textures.exists(key)) {
        this.textures.get(key).setFilter(Phaser.Textures.FilterMode.NEAREST);
      }
    }
    const smoothKeys = [
      'title_bg_hd',
      'title_hero_art',
      'title_mira_art',
      'title_logo_hd',
      'player',
      'player_walk',
      'animals',
      'prey',
      'monsters',
      'boss',
      'icons',
      'tileset',
      'town_props',
      'trees',
      'objects',
      ...HD_BUILDING_IDS,
      ...ALL_NPC_IDS.filter((id) => isHdNpc(id)).map((id) => `npc_${id}`)
    ];
    for (const key of smoothKeys) {
      if (this.textures.exists(key)) {
        this.textures.get(key).setFilter(Phaser.Textures.FilterMode.LINEAR);
      }
    }
  }

  private createAtmosphereTextures(): void {
    if (!this.textures.exists('light_radial')) {
      const tex = this.textures.createCanvas('light_radial', 64, 64);
      if (tex) {
        const ctx = tex.getContext();
        const grad = ctx.createRadialGradient(32, 32, 1, 32, 32, 31);
        grad.addColorStop(0, 'rgba(255,255,255,1)');
        grad.addColorStop(0.32, 'rgba(255,255,255,0.62)');
        grad.addColorStop(0.68, 'rgba(255,255,255,0.2)');
        grad.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, 64, 64);
        tex.refresh();
      }
    }

    if (!this.textures.exists('shadow_oval')) {
      const tex = this.textures.createCanvas('shadow_oval', 32, 16);
      if (tex) {
        const ctx = tex.getContext();
        ctx.save();
        ctx.translate(16, 8);
        ctx.scale(1, 0.48);
        const grad = ctx.createRadialGradient(0, 0, 1, 0, 0, 15.5);
        grad.addColorStop(0, 'rgba(8,10,18,0.92)');
        grad.addColorStop(0.58, 'rgba(8,10,18,0.58)');
        grad.addColorStop(1, 'rgba(8,10,18,0)');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(0, 0, 15.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
        tex.refresh();
      }
    }

    const cloudSpecs: Array<{
      key: string;
      w: number;
      h: number;
      puffs: Array<[number, number, number]>;
    }> = [
      {
        key: 'cloud_puff_0',
        w: 112,
        h: 52,
        puffs: [
          [32, 29, 20],
          [56, 23, 25],
          [79, 29, 21],
          [54, 34, 18]
        ]
      },
      {
        key: 'cloud_puff_1',
        w: 144,
        h: 60,
        puffs: [
          [36, 34, 22],
          [64, 26, 27],
          [94, 28, 25],
          [114, 36, 19],
          [74, 37, 22]
        ]
      }
    ];

    for (const spec of cloudSpecs) {
      if (this.textures.exists(spec.key)) continue;
      const tex = this.textures.createCanvas(spec.key, spec.w, spec.h);
      if (!tex) continue;
      const ctx = tex.getContext();
      for (const [px, py, r] of spec.puffs) {
        ctx.save();
        ctx.translate(px, py);
        ctx.scale(1.15, 0.72);
        const grad = ctx.createRadialGradient(0, 0, 2, 0, 0, r);
        grad.addColorStop(0, 'rgba(255,255,255,0.88)');
        grad.addColorStop(0.52, 'rgba(255,255,255,0.5)');
        grad.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(0, 0, r, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
      tex.refresh();
    }

    if (!this.textures.exists('fish_shadow')) {
      const tex = this.textures.createCanvas('fish_shadow', 18, 9);
      if (tex) {
        const ctx = tex.getContext();
        ctx.clearRect(0, 0, 18, 9);
        // Subtle outer soft shadow silhouette
        ctx.fillStyle = 'rgba(6, 22, 42, 0.58)';
        ctx.beginPath();
        ctx.ellipse(10, 4.5, 5.5, 2.5, 0, 0, Math.PI * 2);
        ctx.fill();
        // Forked tail fin on left
        ctx.beginPath();
        ctx.moveTo(6, 4.5);
        ctx.lineTo(1.5, 1.5);
        ctx.lineTo(3, 4.5);
        ctx.lineTo(1.5, 7.5);
        ctx.closePath();
        ctx.fill();
        // Deeper spine core
        ctx.fillStyle = 'rgba(3, 12, 26, 0.85)';
        ctx.beginPath();
        ctx.ellipse(10.5, 4.5, 3.6, 1.35, 0, 0, Math.PI * 2);
        ctx.fill();
        tex.refresh();
      }
    }
  }

  private createUniformNpcAnims(): void {
    const dirs: ('down' | 'up' | 'left' | 'right')[] = ['down', 'up', 'left', 'right'];
    for (const npcKey of ALL_NPC_IDS) {
      if (!usesUniformNpcAnims(npcKey)) continue;
      const tex = `npc_${npcKey}`;
      dirs.forEach((dir, row) => {
        const base = row * 4;
        this.anims.create({
          key: `${tex}_idle_${dir}`,
          frames: [{ key: tex, frame: base }],
          frameRate: 2,
          repeat: -1
        });
        this.anims.create({
          key: `${tex}_walk_${dir}`,
          frames: [
            { key: tex, frame: base + 1 },
            { key: tex, frame: base },
            { key: tex, frame: base + 2 },
            { key: tex, frame: base }
          ],
          frameRate: 6.5,
          repeat: -1
        });
      });
    }
  }

  private createPlayerAnims(): void {
    const dirs: ('down' | 'up' | 'left' | 'right')[] = ['down', 'up', 'left', 'right'];
    dirs.forEach((dir, row) => {
      const base = row * PLAYER_SHEET_COLS;
      const walkBase = row * PLAYER_WALK_HD_COLS;
      for (const [animName, spec] of Object.entries(PLAYER_ACTION_ANIM_SPECS)) {
        if (animName === 'walk') {
          this.anims.create({
            key: `player_walk_${dir}`,
            frames: PLAYER_WALK_HD_FRAMES.map((col) => ({ key: 'player_walk', frame: walkBase + col })),
            frameRate: PLAYER_WALK_HD_FPS,
            repeat: -1
          });
          continue;
        }
        this.anims.create({
          key: `player_${animName}_${dir}`,
          frames: spec.cols.map((col) => ({ key: 'player', frame: base + col })),
          frameRate: spec.frameRate,
          repeat: spec.repeat
        });
      }
    });
  }
}
