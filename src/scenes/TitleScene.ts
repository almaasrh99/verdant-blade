import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { gameStore } from '../systems/GameState';
import { uiBridge } from '../world/WorldEvents';

interface MenuEntry {
  label: string;
  onSelect: () => void;
  bg: Phaser.GameObjects.Image;
  text: Phaser.GameObjects.Text;
  y: number;
}

interface FloatingPetal {
  obj: Phaser.GameObjects.Ellipse;
  vx: number;
  vy: number;
  spin: number;
  phase: number;
}

export class TitleScene extends Phaser.Scene {
  private runeCircle: Phaser.GameObjects.Image | null = null;
  private menuEntries: MenuEntry[] = [];
  private selectedIndex = 0;
  private cursorLeft: Phaser.GameObjects.Triangle | null = null;
  private cursorRight: Phaser.GameObjects.Triangle | null = null;
  private petals: FloatingPetal[] = [];
  private guideOverlay: Phaser.GameObjects.Container | null = null;
  private elapsed = 0;

  constructor() {
    super('TitleScene');
  }

  create(): void {
    const w = this.cameras.main.width;
    const h = this.cameras.main.height;
    const s = w / 960;
    soundManager.bind(this);
    soundManager.playBgm('bgm_title', 0.42);

    this.menuEntries = [];
    this.petals = [];
    this.guideOverlay = null;
    this.elapsed = 0;

    this.ensureTitleTextures();

    // 1. Hand-Painted Watercolor Sunlit Town Square Backdrop (gentle Ken Burns breathing motion)
    const bgKey = this.textures.exists('title_bg_hd') ? 'title_bg_hd' : 'title_bg';
    if (this.textures.exists(bgKey)) {
      const bg = this.add.image(w / 2, h / 2, bgKey).setDisplaySize(w * 1.03, h * 1.03);
      this.tweens.add({
        targets: bg,
        scaleX: bg.scaleX * 1.028,
        scaleY: bg.scaleY * 1.028,
        duration: 15000,
        yoyo: true,
        repeat: -1,
        ease: 'Sine.easeInOut'
      });
    } else {
      this.add.rectangle(w / 2, h / 2, w, h, 0x1a3026);
    }

    // Subtle sunlit sky aura + clean translucent bottom caption bar
    if (this.textures.exists('light_radial')) {
      this.add
        .image(w * 0.5, h * 0.28, 'light_radial')
        .setTint(0xfff6d6)
        .setScale(10 * s, 6.2 * s)
        .setAlpha(0.24)
        .setBlendMode(Phaser.BlendModes.ADD);
    }

    // 2. Subtle Rotating Arcane Rune Magic Circle behind Logo & Clouds (Rune Factory Frontier homage)
    this.runeCircle = this.add
      .image(w * 0.5, h * 0.34, 'title_rune_circle')
      .setScale(0.74 * s)
      .setAlpha(0.26)
      .setBlendMode(Phaser.BlendModes.ADD);

    // 3. Full-Body Watercolor Hero (Left) & Mira (Right) Framing — Rune Factory 4 Special style!
    this.buildCharacterShowcase(w, h, s);

    // 4. Official Ornate "Verdant Blade" Crest Logo centered over sunlit sky
    if (this.textures.exists('title_logo_hd')) {
      const logoTex = this.textures.get('title_logo_hd').getSourceImage();
      const logoScale = (w * 0.44) / Math.max(1, logoTex.width);
      const logo = this.add
        .image(w * 0.5, h * 0.255, 'title_logo_hd')
        .setScale(logoScale)
        .setAlpha(0);
      this.tweens.add({
        targets: logo,
        alpha: 1,
        duration: 650,
        ease: 'Quad.easeOut'
      });
      this.tweens.add({
        targets: logo,
        y: h * 0.255 - 4 * s,
        duration: 3200,
        yoyo: true,
        repeat: -1,
        ease: 'Sine.easeInOut'
      });
    }

    // 5. RF4 Special Glossy Emerald-Jade Capsule Menu Buttons centered in the open plaza
    const hasSave = gameStore.hasSave();
    const specs: Array<{ label: string; onSelect: () => void }> = [];
    if (hasSave) {
      specs.push({
        label: 'Lanjutkan Petualangan',
        onSelect: () => {
          soundManager.playSfx('coin');
          gameStore.loadGame();
          this.startWorld();
        }
      });
    }
    specs.push({
      label: 'Mulai Baru (New Game)',
      onSelect: () => {
        soundManager.playSfx('coin');
        gameStore.resetNewGame();
        this.startWorld();
      }
    });
    specs.push({
      label: 'Panduan & Kontrol',
      onSelect: () => {
        soundManager.playSfx('coin');
        this.toggleGuideOverlay(w, h, s);
      }
    });

    const menuStartY = hasSave ? h * 0.60 : h * 0.64;
    const menuGapY = 52 * s;
    specs.forEach((spec, idx) => {
      const y = menuStartY + idx * menuGapY;
      const bg = this.add
        .image(w / 2, y, 'title_btn_idle')
        .setScale(0.75 * s)
        .setInteractive({ useHandCursor: true });
      const text = this.add
        .text(w / 2, y - 1 * s, spec.label, {
          fontFamily: "Georgia, 'Palatino Linotype', 'Trebuchet MS', serif",
          fontSize: `${Math.round(16.5 * s)}px`,
          fontStyle: 'bold',
          color: '#fffef5',
          stroke: '#123320',
          strokeThickness: 3.5 * s
        })
        .setOrigin(0.5);

      const entry: MenuEntry = { label: spec.label, onSelect: spec.onSelect, bg, text, y };
      this.menuEntries.push(entry);

      bg.on('pointerover', () => {
        if (this.guideOverlay?.visible) return;
        this.setSelectedIndex(idx, true);
      });
      bg.on('pointerdown', () => {
        if (this.guideOverlay?.visible) return;
        this.setSelectedIndex(idx, false);
        spec.onSelect();
      });
    });

    // Golden RF4 Selector Triangles flanking active menu capsule
    this.cursorLeft = this.add
      .triangle(0, 0, 0, -8 * s, 14 * s, 0, 0, 8 * s, 0xffe27a)
      .setStrokeStyle(2 * s, 0x5c360e);
    this.cursorRight = this.add
      .triangle(0, 0, 0, -8 * s, -14 * s, 0, 0, 8 * s, 0xffe27a)
      .setStrokeStyle(2 * s, 0x5c360e);

    this.selectedIndex = 0;
    this.setSelectedIndex(0, false);

    // Keyboard navigation (Up/Down/W/S + Enter/Space + Esc for guide)
    const kb = this.input.keyboard;
    if (kb) {
      kb.on('keydown-UP', () => this.moveSelection(-1));
      kb.on('keydown-W', () => this.moveSelection(-1));
      kb.on('keydown-DOWN', () => this.moveSelection(1));
      kb.on('keydown-S', () => this.moveSelection(1));
      kb.on('keydown-ENTER', () => this.activateSelected());
      kb.on('keydown-SPACE', () => this.activateSelected());
      kb.on('keydown-ESC', () => {
        if (this.guideOverlay?.visible) this.guideOverlay.setVisible(false);
      });
    }

    // 6. Drifting Cherry-Blossom Petals & Sunlit Sparkles
    this.spawnFloatingPetals(w, h, s);

    // 7. Delicate Translucent Footer Bar
    this.add.rectangle(w / 2, h - 18 * s, w, 34 * s, 0x101c15, 0.48);
    this.add
      .text(
        w / 2,
        h - 18 * s,
        'Project Verdant Blade  •  2.5D HD Farming Action-RPG  •  [↑/↓] Pilih Menu  •  [Enter / Klik] Mulai',
        {
          fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
          fontSize: `${Math.round(12 * s)}px`,
          fontStyle: 'bold',
          color: '#f8f2df',
          stroke: '#0e1b13',
          strokeThickness: 2.5 * s
        }
      )
      .setOrigin(0.5);
  }

  override update(_time: number, deltaMs: number): void {
    const dt = Math.min(0.05, deltaMs / 1000);
    this.elapsed += dt;
    const w = this.cameras.main.width;
    const h = this.cameras.main.height;
    const s = w / 960;

    if (this.runeCircle) {
      this.runeCircle.rotation += dt * 0.1;
      this.runeCircle.setAlpha(0.22 + 0.06 * Math.sin(this.elapsed * 1.4));
    }

    // Gentle pulsing cursor triangles on active menu button
    const active = this.menuEntries[this.selectedIndex];
    if (active && this.cursorLeft && this.cursorRight) {
      const nudge = Math.sin(this.elapsed * 5.2) * 3.5 * s;
      const halfBtn = 146 * s;
      this.cursorLeft.setPosition(w / 2 - halfBtn - nudge, active.y);
      this.cursorRight.setPosition(w / 2 + halfBtn + nudge, active.y);
    }

    // Floating cherry-blossom petals & golden sunlit motes
    for (const p of this.petals) {
      p.obj.x += (p.vx + Math.sin(this.elapsed * 1.7 + p.phase) * 14 * s) * dt;
      p.obj.y += p.vy * dt;
      p.obj.rotation += p.spin * dt;
      if (p.obj.y > h + 20 * s) {
        p.obj.y = -18 * s;
        p.obj.x = Math.random() * w;
      }
      if (p.obj.x > w + 24 * s) p.obj.x = -20 * s;
      if (p.obj.x < -24 * s) p.obj.x = w + 20 * s;
    }
  }

  private buildCharacterShowcase(w: number, h: number, s: number): void {
    // Left: Hero Watercolor Full-Body Key Art
    if (this.textures.exists('title_hero_art')) {
      const heroTex = this.textures.get('title_hero_art').getSourceImage();
      const heroScale = (h * 0.89) / Math.max(1, heroTex.height);
      const heroX = w * 0.165;
      const heroY = h * 0.56;

      // Ground contact shadow beneath Hero's boots
      this.add.ellipse(heroX + 8 * s, h * 0.96, 128 * s, 26 * s, 0x1e2c1c, 0.28);

      const hero = this.add
        .image(heroX - 24 * s, heroY, 'title_hero_art')
        .setScale(heroScale)
        .setAlpha(0);
      this.tweens.add({
        targets: hero,
        x: heroX,
        alpha: 1,
        duration: 700,
        ease: 'Cubic.easeOut'
      });
      this.tweens.add({
        targets: hero,
        y: heroY - 3.5 * s,
        duration: 3000,
        yoyo: true,
        repeat: -1,
        ease: 'Sine.easeInOut'
      });
    }

    // Right: Mira Watercolor Full-Body Key Art
    if (this.textures.exists('title_mira_art')) {
      const miraTex = this.textures.get('title_mira_art').getSourceImage();
      const miraScale = (h * 0.87) / Math.max(1, miraTex.height);
      const miraX = w * 0.84;
      const miraY = h * 0.555;

      // Ground contact shadow beneath Mira's boots
      this.add.ellipse(miraX + 6 * s, h * 0.955, 118 * s, 24 * s, 0x1e2c1c, 0.28);

      const mira = this.add
        .image(miraX + 24 * s, miraY, 'title_mira_art')
        .setScale(miraScale)
        .setAlpha(0);
      this.tweens.add({
        targets: mira,
        x: miraX,
        alpha: 1,
        duration: 750,
        ease: 'Cubic.easeOut'
      });
      this.tweens.add({
        targets: mira,
        y: miraY - 3.5 * s,
        duration: 3300,
        delay: 400,
        yoyo: true,
        repeat: -1,
        ease: 'Sine.easeInOut'
      });
    }
  }

  private spawnFloatingPetals(w: number, h: number, s: number): void {
    const colors = [0xffb7d5, 0xffd1e6, 0xfff0b3, 0xb8f5c8, 0xffffff];
    for (let i = 0; i < 26; i++) {
      const isMote = i % 3 === 0;
      const pw = (isMote ? 3.5 : 7.5 + (i % 4)) * s;
      const ph = (isMote ? 3.5 : 4.5 + (i % 3)) * s;
      const obj = this.add
        .ellipse(
          Math.random() * w,
          Math.random() * h,
          pw,
          ph,
          colors[i % colors.length],
          isMote ? 0.68 : 0.78
        )
        .setRotation(Math.random() * Math.PI);
      this.petals.push({
        obj,
        vx: (isMote ? 7 : 15 + (i % 5) * 4) * s,
        vy: (isMote ? 12 : 22 + (i % 4) * 6) * s,
        spin: (i % 2 === 0 ? 1 : -1) * (0.8 + (i % 3) * 0.4),
        phase: Math.random() * Math.PI * 2
      });
    }
  }

  private moveSelection(delta: number): void {
    if (this.guideOverlay?.visible || this.menuEntries.length === 0) return;
    const next = (this.selectedIndex + delta + this.menuEntries.length) % this.menuEntries.length;
    this.setSelectedIndex(next, true);
  }

  private setSelectedIndex(idx: number, playTone: boolean): void {
    const changed = idx !== this.selectedIndex;
    this.selectedIndex = idx;
    this.menuEntries.forEach((entry, i) => {
      const isSel = i === idx;
      entry.bg.setTexture(isSel ? 'title_btn_hover' : 'title_btn_idle');
      entry.text.setColor(isSel ? '#fffef0' : '#e6f5ea');
    });
    if (playTone && changed) {
      soundManager.playSfx('harvest');
    }
  }

  private activateSelected(): void {
    if (this.guideOverlay?.visible) {
      this.guideOverlay.setVisible(false);
      return;
    }
    const entry = this.menuEntries[this.selectedIndex];
    entry?.onSelect();
  }

  private toggleGuideOverlay(w: number, h: number, s: number): void {
    if (this.guideOverlay) {
      this.guideOverlay.setVisible(!this.guideOverlay.visible);
      return;
    }
    const container = this.add.container(w / 2, h / 2).setDepth(50);
    const dim = this.add.rectangle(0, 0, w, h, 0x0b1610, 0.62).setInteractive();
    const panel = this.add
      .rectangle(0, 0, 560 * s, 300 * s, 0x1c2c22, 0.96)
      .setStrokeStyle(3 * s, 0xe7c272);
    const inner = this.add
      .rectangle(0, 0, 546 * s, 286 * s, 0x000000, 0)
      .setStrokeStyle(1 * s, 0x86c996, 0.55);

    const title = this.add
      .text(0, -112 * s, 'PANDUAN KONTROL LEMBAH VERDANT', {
        fontFamily: "Georgia, 'Trebuchet MS', serif",
        fontSize: `${Math.round(20 * s)}px`,
        fontStyle: 'bold',
        color: '#ffe599',
        stroke: '#0d1a13',
        strokeThickness: 3 * s
      })
      .setOrigin(0.5);

    const lines = [
      'WASD / Arrow Keys      : Gerak Karakter',
      'Klik Kiri / J          : Serang, Cangkul, Siram, Memancing (Tahan = Charge)',
      'Space                  : Dash Cepat / Hindar Serangan Boss',
      'F                      : Interaksi NPC, Toko, Panen, & Peti Harta',
      '1 – 9 / Scroll         : Ganti Item & Peralatan di Hotbar',
      'Q / E / R / T          : Aktifkan Skill Rune & Sihir Tempur',
      'Tab / Esc              : Buka Tas, Crafting, Peta, & Jurnal Misi'
    ].join('\n');

    const body = this.add
      .text(0, -4 * s, lines, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', system-ui, sans-serif",
        fontSize: `${Math.round(13.5 * s)}px`,
        color: '#eff8f0',
        lineSpacing: 9 * s
      })
      .setOrigin(0.5);

    const closeBtn = this.add
      .image(0, 108 * s, 'title_btn_hover')
      .setScale(0.52 * s)
      .setInteractive({ useHandCursor: true });
    const closeTxt = this.add
      .text(0, 107 * s, 'Tutup [Esc]', {
        fontFamily: "Georgia, 'Trebuchet MS', serif",
        fontSize: `${Math.round(14 * s)}px`,
        fontStyle: 'bold',
        color: '#fffdf2',
        stroke: '#163624',
        strokeThickness: 2.5 * s
      })
      .setOrigin(0.5);

    closeBtn.on('pointerdown', () => container.setVisible(false));
    dim.on('pointerdown', () => container.setVisible(false));

    container.add([dim, panel, inner, title, body, closeBtn, closeTxt]);
    this.guideOverlay = container;
  }

  /** Generates crisp Rune Factory-style procedural textures for the subtle rune circle & glossy emerald capsules. */
  private ensureTitleTextures(): void {
    // 1. Rotating Arcane Rune Circle (512x512)
    if (!this.textures.exists('title_rune_circle')) {
      const tex = this.textures.createCanvas('title_rune_circle', 512, 512);
      if (tex) {
        const ctx = tex.getContext();
        const cx = 256;
        const cy = 256;
        ctx.clearRect(0, 0, 512, 512);
        ctx.strokeStyle = 'rgba(255, 232, 165, 0.85)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.arc(cx, cy, 224, 0, Math.PI * 2);
        ctx.stroke();

        ctx.strokeStyle = 'rgba(130, 238, 170, 0.72)';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(cx, cy, 194, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(cx, cy, 146, 0, Math.PI * 2);
        ctx.stroke();

        for (let i = 0; i < 24; i++) {
          const a = (i / 24) * Math.PI * 2;
          ctx.save();
          ctx.translate(cx + Math.cos(a) * 209, cy + Math.sin(a) * 209);
          ctx.rotate(a + Math.PI / 2);
          ctx.strokeStyle = i % 2 === 0 ? 'rgba(255, 238, 175, 0.85)' : 'rgba(130, 238, 170, 0.8)';
          ctx.lineWidth = 2.2;
          ctx.beginPath();
          ctx.moveTo(-5, -6);
          ctx.lineTo(0, 6);
          ctx.lineTo(5, -6);
          ctx.moveTo(0, -8);
          ctx.lineTo(0, 8);
          ctx.stroke();
          ctx.restore();
        }

        ctx.strokeStyle = 'rgba(255, 236, 178, 0.55)';
        ctx.lineWidth = 2;
        for (const offset of [0, Math.PI / 6]) {
          ctx.beginPath();
          for (let i = 0; i <= 6; i++) {
            const a = offset + (i / 6) * Math.PI * 2;
            const px = cx + Math.cos(a) * 188;
            const py = cy + Math.sin(a) * 188;
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.stroke();
        }

        tex.refresh();
        this.textures.get('title_rune_circle').setFilter(Phaser.Textures.FilterMode.LINEAR);
      }
    }

    // 2. Glossy Emerald-Jade Capsule Buttons (RF4 Special style)
    const makeCapsule = (key: string, topCol: string, midCol: string, botCol: string, rimCol: string) => {
      if (this.textures.exists(key)) return;
      const tex = this.textures.createCanvas(key, 360, 56);
      if (!tex) return;
      const ctx = tex.getContext();
      ctx.clearRect(0, 0, 360, 56);

      // Soft drop shadow
      ctx.fillStyle = 'rgba(10, 26, 18, 0.42)';
      ctx.beginPath();
      ctx.roundRect(8, 10, 344, 42, 21);
      ctx.fill();

      // Main emerald gradient capsule
      const g = ctx.createLinearGradient(0, 6, 0, 48);
      g.addColorStop(0, topCol);
      g.addColorStop(0.52, midCol);
      g.addColorStop(1, botCol);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.roundRect(6, 6, 348, 42, 21);
      ctx.fill();

      // Top glass specular shine band
      const shine = ctx.createLinearGradient(0, 8, 0, 27);
      shine.addColorStop(0, 'rgba(255, 255, 255, 0.58)');
      shine.addColorStop(1, 'rgba(255, 255, 255, 0.04)');
      ctx.fillStyle = shine;
      ctx.beginPath();
      ctx.roundRect(14, 9, 332, 18, 12);
      ctx.fill();

      // Delicate golden bevel border
      ctx.strokeStyle = rimCol;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.roundRect(6.5, 6.5, 347, 41, 20.5);
      ctx.stroke();

      tex.refresh();
      this.textures.get(key).setFilter(Phaser.Textures.FilterMode.LINEAR);
    };

    makeCapsule('title_btn_idle', '#5cc689', '#2b8a57', '#1a5e3b', '#e8cd8e');
    makeCapsule('title_btn_hover', '#8be59f', '#3eb06b', '#1f7446', '#fff2a8');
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
