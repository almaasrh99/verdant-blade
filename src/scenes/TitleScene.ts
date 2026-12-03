import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { gameStore } from '../systems/GameState';
import { uiBridge } from '../world/WorldEvents';

export class TitleScene extends Phaser.Scene {
  constructor() {
    super('TitleScene');
  }

  create(): void {
    const w = this.cameras.main.width;
    const h = this.cameras.main.height;
    soundManager.bind(this);

    // Full-screen 16-bit pixel art landscape backdrop
    if (this.textures.exists('title_bg')) {
      this.add.image(w / 2, h / 2, 'title_bg').setDisplaySize(w, h);
      this.add.rectangle(w / 2, h / 2, w, h, 0x09101a, 0.28);
    } else {
      this.add.rectangle(w / 2, h / 2, w, h, 0x111a24);
    }

    // Top carved timber title banner + compact bottom action card so scenery shines
    const bannerW = Math.min(720, w - 48);
    this.add
      .rectangle(w / 2, 114, bannerW, 138, 0x221711, 0.9)
      .setStrokeStyle(3, 0xd6a868);
    this.add
      .rectangle(w / 2, 114, bannerW - 10, 128, 0x000000, 0)
      .setStrokeStyle(1, 0x7c542b, 0.75);

    this.add
      .text(w / 2, 82, 'PROJECT VERDANT BLADE', {
        fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
        fontSize: '40px',
        fontStyle: 'bold',
        color: '#a8ec8c',
        stroke: '#180f0a',
        strokeThickness: 6
      })
      .setOrigin(0.5);

    this.add
      .text(w / 2, 126, 'Farming Simulation × 2D Pixel Action-RPG', {
        fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
        fontSize: '16px',
        fontStyle: 'bold',
        color: '#f7e5c6',
        stroke: '#180f0a',
        strokeThickness: 2
      })
      .setOrigin(0.5);

    this.add
      .text(w / 2, 154, 'Warisi Kebun & Pedang Kuno · Bangkitkan Kota · Tenangkan Reruntuhan Timur', {
        fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
        fontSize: '13px',
        fontStyle: 'bold',
        color: '#f2c97d',
        stroke: '#180f0a',
        strokeThickness: 2
      })
      .setOrigin(0.5);

    const hasSave = gameStore.hasSave();
    const cardH = hasSave ? 154 : 92;
    const cardY = h - 138;
    this.add
      .rectangle(w / 2, cardY, 348, cardH, 0x221711, 0.9)
      .setStrokeStyle(3, 0xd6a868);
    this.add
      .rectangle(w / 2, cardY, 338, cardH - 10, 0x000000, 0)
      .setStrokeStyle(1, 0x7c542b, 0.7);

    this.makeButton(w / 2, hasSave ? cardY - 29 : cardY, 'MULAI BARU (NEW GAME)', 0x366939, () => {
      soundManager.playSfx('coin');
      gameStore.resetNewGame();
      this.startWorld();
    });

    if (hasSave) {
      this.makeButton(w / 2, cardY + 29, 'LANJUTKAN (LOAD SAVE)', 0x335d82, () => {
        soundManager.playSfx('coin');
        gameStore.loadGame();
        this.startWorld();
      });
    }

    this.add
      .rectangle(w / 2, h - 22, w, 38, 0x1a110b, 0.92)
      .setStrokeStyle(1, 0x7c542b, 0.8);
    this.add
      .text(
        w / 2,
        h - 22,
        'Kontrol: WASD/Arrow Gerak | Klik Kiri / J Aksi & Serang (Tahan=Charge) | Space Dash | F Interaksi/Panen | Q/E/R/T Skill | Tab Menu',
        {
          fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
          fontSize: '12px',
          fontStyle: 'bold',
          color: '#f2dec0'
        }
      )
      .setOrigin(0.5);
  }

  private makeButton(
    x: number,
    y: number,
    label: string,
    color: number,
    onClick: () => void
  ): void {
    const bg = this.add
      .rectangle(x, y, 292, 44, color)
      .setStrokeStyle(2, 0xe6bf7b)
      .setInteractive({ useHandCursor: true });
    this.add
      .text(x, y, label, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
        fontSize: '15px',
        fontStyle: 'bold',
        color: '#fff6e5',
        stroke: '#180f0a',
        strokeThickness: 2
      })
      .setOrigin(0.5);

    bg.on('pointerover', () => {
      bg.setFillStyle(color, 0.85);
      bg.setStrokeStyle(2, 0xffe4a8);
    });
    bg.on('pointerout', () => {
      bg.setFillStyle(color, 1);
      bg.setStrokeStyle(2, 0xe6bf7b);
    });
    bg.on('pointerdown', onClick);
  }

  private startWorld(): void {
    uiBridge.activeModal = null;
    uiBridge.storyEvent = null;
    uiBridge.pendingStoryEvent = null;
    uiBridge.prologuePage = 0;
    uiBridge.cutsceneCaption = null;
    this.scene.start('WorldScene');
    this.scene.launch('UIScene');
  }
}
