import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { ITEMS } from '../data/items';
import {
  getWildPreyHpBarOffsetY,
  getWildPreyRenderScale,
  getWildPreyShadowOffsetY
} from '../systems/AnimalVisuals';
import { gameStore } from '../systems/GameState';
import {
  calculateHuntHitDamage,
  PREY_ZONE_SPAWNS,
  recordPreyCapture,
  WILD_PREY_SPECS,
  WildPreySpec
} from '../systems/HuntingSystem';
import { gainSkillExp } from '../systems/SkillSystem';
import { SkillId } from '../types/game';
import { AtmosphereSnapshot } from './AtmosphereMath';
import { worldEvents } from './WorldEvents';
import {
  ANIMAL_FOOT_BOX,
  calcYDepth,
  DEPTH_FLOAT_TEXT,
  DEPTH_SHADOW,
  DEPTH_SPEECH_BUBBLE,
  isFootBoxBlocked,
  SolidRect,
  sweepMoveWithCollision
} from './WorldPhysics';
import { TILE_SIZE, ZoneDef } from './ZoneDefinitions';

interface ActivePrey {
  spec: WildPreySpec;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Image;
  hpBarBg: Phaser.GameObjects.Rectangle;
  hpBarFill: Phaser.GameObjects.Rectangle;
  homeTx: number;
  homeTy: number;
  x: number;
  y: number;
  hp: number;
  targetX: number;
  targetY: number;
  pauseMs: number;
  fleeMs: number;
  spookCooldownMs: number;
  hurtFlashMs: number;
}

interface RespawnTicket {
  spec: WildPreySpec;
  tx: number;
  ty: number;
  timerMs: number;
}

export class HuntingController {
  private scene: Phaser.Scene;
  public preys: ActivePrey[] = [];
  private respawns: RespawnTicket[] = [];

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  public clear(): void {
    for (const p of this.preys) {
      p.sprite.destroy();
      p.shadow.destroy();
      p.hpBarBg.destroy();
      p.hpBarFill.destroy();
    }
    this.preys = [];
    this.respawns = [];
  }

  public setupZone(zone: ZoneDef, solids: readonly SolidRect[]): void {
    this.clear();
    const list = PREY_ZONE_SPAWNS[zone.id];
    if (!list) return;
    for (const entry of list) {
      this.spawnPrey(WILD_PREY_SPECS[entry.preyId], entry.tx, entry.ty, zone, solids);
    }
  }

  private findSafeSpawnPos(
    tx: number,
    ty: number,
    zone: ZoneDef,
    solids: readonly SolidRect[]
  ): { x: number; y: number } {
    const baseX = tx * TILE_SIZE + 8;
    const baseY = ty * TILE_SIZE + 8;
    const offsets = [0, 12, -12, 22, -22];
    for (const oy of offsets) {
      for (const ox of offsets) {
        const cx = baseX + ox;
        const cy = baseY + oy;
        if (!isFootBoxBlocked(cx, cy, ANIMAL_FOOT_BOX, zone, solids)) {
          return { x: cx, y: cy };
        }
      }
    }
    return { x: baseX, y: baseY };
  }

  private spawnPrey(
    spec: WildPreySpec,
    tx: number,
    ty: number,
    zone: ZoneDef,
    solids: readonly SolidRect[]
  ): void {
    const pos = this.findSafeSpawnPos(tx, ty, zone, solids);
    const shOffsetY = getWildPreyShadowOffsetY(spec.preyId);
    const hpOffsetY = getWildPreyHpBarOffsetY(spec.preyId);
    const shScale = spec.preyId === 'wild_rabbit' ? 0.44 : spec.preyId === 'wild_boar' ? 0.84 : 0.82;
    const shadow = this.scene.add
      .image(pos.x, pos.y + shOffsetY, 'shadow_oval')
      .setScale(shScale)
      .setAlpha(0.32)
      .setDepth(DEPTH_SHADOW);

    const sprite = this.scene.add
      .sprite(pos.x, pos.y, 'prey', spec.spriteRow * 4)
      .setScale(getWildPreyRenderScale(spec.preyId))
      .setDepth(calcYDepth(pos.y + shOffsetY));

    const hpBarBg = this.scene.add
      .rectangle(pos.x, pos.y - hpOffsetY, 20, 3, 0x1a202c, 0.85)
      .setDepth(DEPTH_FLOAT_TEXT - 20)
      .setVisible(false);
    const hpBarFill = this.scene.add
      .rectangle(pos.x - 10, pos.y - hpOffsetY, 20, 3, 0xf6ad55, 1)
      .setOrigin(0, 0.5)
      .setDepth(DEPTH_FLOAT_TEXT - 19)
      .setVisible(false);

    this.preys.push({
      spec,
      sprite,
      shadow,
      hpBarBg,
      hpBarFill,
      homeTx: tx,
      homeTy: ty,
      x: pos.x,
      y: pos.y,
      hp: spec.maxHp,
      targetX: pos.x,
      targetY: pos.y,
      pauseMs: 800 + Math.random() * 1400,
      fleeMs: 0,
      spookCooldownMs: 0,
      hurtFlashMs: 0
    });
  }

  public update(
    deltaMs: number,
    playerX: number,
    playerY: number,
    zone: ZoneDef,
    solids: readonly SolidRect[],
    atmos?: AtmosphereSnapshot
  ): void {
    // Handle gentle outdoor quarry respawn
    for (let i = this.respawns.length - 1; i >= 0; i--) {
      this.respawns[i].timerMs -= deltaMs;
      if (this.respawns[i].timerMs <= 0) {
        const ticket = this.respawns.splice(i, 1)[0];
        this.spawnPrey(ticket.spec, ticket.tx, ticket.ty, zone, solids);
      }
    }

    const dt = deltaMs / 1000;
    const sun = atmos?.sunShadow ?? { offsetX: 3, offsetY: 2, scaleX: 1, scaleY: 1, alpha: 0.32 };

    for (const p of this.preys) {
      if (p.spookCooldownMs > 0) p.spookCooldownMs = Math.max(0, p.spookCooldownMs - deltaMs);
      if (p.hurtFlashMs > 0) {
        p.hurtFlashMs -= deltaMs;
        if (p.hurtFlashMs <= 0) {
          p.sprite.setFrame(p.spec.spriteRow * 4);
        }
      }

      const distToPlayer = Phaser.Math.Distance.Between(p.x, p.y, playerX, playerY);
      if (distToPlayer <= p.spec.spookRadius && p.fleeMs <= 0) {
        p.fleeMs = 2100;
        if (p.spookCooldownMs <= 0) {
          p.spookCooldownMs = 4500;
          this.showAlert(p.x, p.y - 16, '!');
        }
      }

      let vx = 0;
      let vy = 0;

      if (p.fleeMs > 0) {
        p.fleeMs = Math.max(0, p.fleeMs - deltaMs);
        const awayAng = Math.atan2(p.y - playerY, p.x - playerX);
        vx = Math.cos(awayAng) * p.spec.fleeSpeed;
        vy = Math.sin(awayAng) * p.spec.fleeSpeed;
      } else if (p.pauseMs > 0) {
        p.pauseMs -= deltaMs;
        if (p.pauseMs <= 0) {
          const ang = Math.random() * Math.PI * 2;
          const rad = 22 + Math.random() * 44;
          p.targetX = p.homeTx * TILE_SIZE + 8 + Math.cos(ang) * rad;
          p.targetY = p.homeTy * TILE_SIZE + 8 + Math.sin(ang) * rad;
        }
      } else {
        const dx = p.targetX - p.x;
        const dy = p.targetY - p.y;
        const d = Math.hypot(dx, dy);
        if (d < 4) {
          p.pauseMs = 1500 + Math.random() * 2000;
        } else {
          vx = (dx / d) * p.spec.walkSpeed;
          vy = (dy / d) * p.spec.walkSpeed;
        }
      }

      if (vx !== 0 || vy !== 0) {
        const next = sweepMoveWithCollision(
          p.x,
          p.y,
          vx * dt,
          vy * dt,
          ANIMAL_FOOT_BOX,
          zone,
          solids,
          true
        );
        if (Math.hypot(next.x - p.x, next.y - p.y) < 0.08) {
          // Bumped into obstacle during wander/flee: pick new pause/angle
          p.pauseMs = p.fleeMs > 0 ? 0 : 700;
          if (p.fleeMs > 0) {
            p.targetX = p.homeTx * TILE_SIZE + 8;
            p.targetY = p.homeTy * TILE_SIZE + 8;
            p.fleeMs = 0;
          }
        } else {
          p.x = next.x;
          p.y = next.y;
        }
        p.sprite.setFlipX(vx < -1.5);
        if (p.hurtFlashMs <= 0) {
          const animIdx = (Math.floor(this.scene.time.now / (p.fleeMs > 0 ? 110 : 210)) % 2) + 1;
          p.sprite.setFrame(p.spec.spriteRow * 4 + animIdx);
        }
      } else if (p.hurtFlashMs <= 0) {
        p.sprite.setFrame(p.spec.spriteRow * 4);
      }

      const footY = getWildPreyShadowOffsetY(p.spec.preyId);
      const hpOffsetY = getWildPreyHpBarOffsetY(p.spec.preyId);
      p.sprite.setPosition(p.x, p.y).setDepth(calcYDepth(p.y + footY));
      p.shadow
        .setPosition(p.x + sun.offsetX * 0.65, p.y + footY + sun.offsetY * 0.45)
        .setAlpha(sun.alpha * 0.9);
      if (p.hp < p.spec.maxHp) {
        p.hpBarBg.setPosition(p.x, p.y - hpOffsetY).setVisible(true);
        p.hpBarFill
          .setPosition(p.x - 10, p.y - hpOffsetY)
          .setVisible(true)
          .setSize(Math.max(1, Math.round(20 * (p.hp / p.spec.maxHp))), 3);
      }
    }
  }

  public handlePointHit(
    px: number,
    py: number,
    rawAtk: number,
    isBow: boolean,
    zone: ZoneDef,
    srcX: number,
    srcY: number
  ): boolean {
    for (let i = this.preys.length - 1; i >= 0; i--) {
      const p = this.preys[i];
      if (Phaser.Math.Distance.Between(px, py, p.x, p.y) <= 15) {
        this.applyHit(p, rawAtk, isBow, isBow ? 'long_sword' : 'short_sword', zone, srcX, srcY);
        return true;
      }
    }
    return false;
  }

  public handleMeleeSweep(
    px: number,
    py: number,
    angleRad: number,
    range: number,
    arcDeg: number,
    basePower: number,
    comboMult: number,
    weaponSkillId: SkillId,
    zone: ZoneDef
  ): number {
    let hits = 0;
    const halfArc = Phaser.Math.DegToRad(arcDeg / 2);
    for (let i = this.preys.length - 1; i >= 0; i--) {
      const p = this.preys[i];
      const dist = Phaser.Math.Distance.Between(px, py, p.x, p.y);
      if (dist > range + 10) continue;
      const angToP = Math.atan2(p.y - py, p.x - px);
      const diff = Math.abs(Phaser.Math.Angle.Wrap(angToP - angleRad));
      if (diff <= halfArc || dist < 18) {
        this.applyHit(p, Math.round(basePower * comboMult), false, weaponSkillId, zone, px, py);
        hits++;
      }
    }
    if (hits > 0) {
      soundManager.playSfx('hit', 0.55);
      gainSkillExp(gameStore.state.player, weaponSkillId, 4 * hits);
    }
    return hits;
  }

  private applyHit(
    p: ActivePrey,
    baseDamage: number,
    isBowShot: boolean,
    _skillId: SkillId,
    zone: ZoneDef,
    srcX: number,
    srcY: number
  ): void {
    const huntingLv = gameStore.state.player.skillLevels.hunting?.level ?? 1;
    const critChance = 8 + Math.min(25, huntingLv * 2);
    const isCrit = Math.random() * 100 < critChance;
    // Hunter's Bow deals +35% bonus hunter precision vs wild game
    const dmg = calculateHuntHitDamage(baseDamage, huntingLv, isBowShot, isCrit);

    p.hp = Math.max(0, p.hp - dmg);
    p.hurtFlashMs = 140;
    p.fleeMs = 2600;
    p.sprite.setFrame(p.spec.spriteRow * 4 + 3);

    const ang = Math.atan2(p.y - srcY, p.x - srcX);
    p.x += Math.cos(ang) * 7;
    p.y += Math.sin(ang) * 7;

    this.showFloatingText(p.x, p.y - 14, `${dmg}${isCrit ? '!' : ''}`, isCrit ? '#f6e05e' : '#fef08a');

    if (p.hp <= 0) {
      this.handlePreyCaptured(p, zone);
    }
  }

  private handlePreyCaptured(p: ActivePrey, zone: ZoneDef): void {
    const idx = this.preys.indexOf(p);
    if (idx >= 0) this.preys.splice(idx, 1);

    p.sprite.destroy();
    p.shadow.destroy();
    p.hpBarBg.destroy();
    p.hpBarFill.destroy();

    soundManager.playSfx('harvest', 0.45);

    const huntingRes = recordPreyCapture(gameStore.state, p.spec.preyId);

    const drops: string[] = [];
    for (const entry of p.spec.lootTable) {
      if (Math.random() <= entry.dropRate) {
        const minQ = entry.minQty ?? 1;
        const maxQ = entry.maxQty ?? 1;
        const qty = minQ + Math.floor(Math.random() * (maxQ - minQ + 1));
        const res = gameStore.addOrDropItem(zone.id, p.x, p.y, entry.itemId, qty, 1);
        const itemName = ITEMS[entry.itemId]?.name ?? entry.itemId;
        drops.push(`${qty}x ${itemName}${res.dropped ? ' (di tanah)' : ''}`);
        this.showFloatingText(p.x, p.y - 24, `+${qty} ${itemName}`, '#9ae6b4');
      }
    }

    if (drops.length > 0) {
      worldEvents.emit('toast', {
        text: `Berburu ${p.spec.name}: +${drops.join(', ')} (+${p.spec.huntingExp} Hunting EXP)`,
        tone: 'success'
      });
    }
    if (huntingRes.huntingLeveledUp) {
      soundManager.playSfx('levelup', 0.5);
      worldEvents.emit('toast', {
        text: `Skill Hunting naik ke Lv.${huntingRes.newHuntingLevel}!`,
        tone: 'success'
      });
    }
    if (huntingRes.charLeveledUp) {
      soundManager.playSfx('levelup', 0.5);
    }

    // Schedule gentle wilderness respawn after ~18s
    this.respawns.push({
      spec: p.spec,
      tx: p.homeTx,
      ty: p.homeTy,
      timerMs: 18000
    });
    worldEvents.emit('hud_refresh');
  }

  private showAlert(x: number, y: number, text: string): void {
    const t = this.scene.add
      .text(x, y, text, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
        fontSize: '8px',
        fontStyle: 'bold',
        color: '#f6e05e',
        stroke: '#1a100b',
        strokeThickness: 2.5
      })
      .setResolution(6)
      .setOrigin(0.5)
      .setDepth(DEPTH_SPEECH_BUBBLE);
    this.scene.tweens.add({ targets: t, y: y - 10, alpha: 0, duration: 550, onComplete: () => t.destroy() });
  }

  private showFloatingText(x: number, y: number, text: string, color: string): void {
    const t = this.scene.add
      .text(x, y, text, {
        fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
        fontSize: '8px',
        fontStyle: 'bold',
        color,
        stroke: '#1a100b',
        strokeThickness: 2.5
      })
      .setResolution(6)
      .setOrigin(0.5)
      .setDepth(DEPTH_FLOAT_TEXT);
    this.scene.tweens.add({ targets: t, y: y - 16, alpha: 0, duration: 750, onComplete: () => t.destroy() });
  }
}
