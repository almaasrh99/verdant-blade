import Phaser from 'phaser';
import { soundManager } from '../audio/SoundManager';
import { ITEMS } from '../data/items';
import { MONSTERS } from '../data/monsters';
import { OBJECT_HD_BASE_SCALE, TILESET_HD_RENDER_SCALE } from '../systems/BuildingVisuals';
import { calculatePlayerHitDamage } from '../systems/CombatMath';
import { gameStore } from '../systems/GameState';
import {
  BOSS_COL_HURT_FLASH,
  BOSS_COL_IDLE,
  BOSS_COL_MELEE_STRIKE,
  BOSS_COL_PHASE2_ROAR,
  BOSS_COL_RANGED_CAST,
  BOSS_COL_TELEGRAPH,
  BOSS_COL_WALK_A,
  BOSS_HD_COLS,
  getBossHpBarOffsetY,
  getBossRenderScale,
  getBossShadowOffsetY,
  getMonsterHpBarOffsetY,
  getMonsterRenderScale,
  getMonsterShadowOffsetY,
  MONSTER_COL_ATTACK,
  MONSTER_COL_HURT,
  MONSTER_COL_IDLE,
  MONSTER_COL_MOVE_A,
  MONSTER_COL_TELEGRAPH,
  MONSTER_HD_COLS
} from '../systems/MonsterVisuals';
import { gainSkillExp, getDerivedStats, grantCharacterExp } from '../systems/SkillSystem';
import { ElementType, MonsterData, SkillId, StatusEffect } from '../types/game';
import { AtmosphereSnapshot } from './AtmosphereMath';
import { worldEvents, uiBridge } from './WorldEvents';
import {
  calcYDepth,
  DEPTH_AIR_FX,
  DEPTH_AMBIENT_FX,
  DEPTH_FLOAT_TEXT,
  DEPTH_SHADOW,
  DEPTH_TELEGRAPH
} from './WorldPhysics';
import { MonsterGateDef, TILE_SIZE, ZoneDef } from './ZoneDefinitions';

export interface ActiveMonster {
  id: string;
  data: MonsterData;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Image;
  hpBarBg: Phaser.GameObjects.Rectangle;
  hpBarFill: Phaser.GameObjects.Rectangle;
  telegraphRing: Phaser.GameObjects.Arc;
  hp: number;
  maxHp: number;
  x: number;
  y: number;
  vx: number;
  vy: number;
  state: 'idle' | 'chase' | 'telegraph' | 'cooldown';
  stateTimerMs: number;
  attackCooldownMs: number;
  attackAnimMs: number;
  attackAnimCol: number;
  phase2RoarMs: number;
  hurtFlashMs: number;
  phase: 1 | 2;
  summonedPhase2Minions: boolean;
  burnTimerMs: number;
  poisonTimerMs: number;
  statusTickMs: number;
  sourceGateId?: string;
}

export interface ActiveGate {
  def: MonsterGateDef;
  sprite: Phaser.GameObjects.Sprite;
  shadow: Phaser.GameObjects.Image;
  hpBarBg: Phaser.GameObjects.Rectangle;
  hpBarFill: Phaser.GameObjects.Rectangle;
  hp: number;
  maxHp: number;
  spawnTimerMs: number;
  destroyed: boolean;
}

interface Projectile {
  sprite: Phaser.GameObjects.Arc | Phaser.GameObjects.Rectangle;
  x: number;
  y: number;
  vx: number;
  vy: number;
  fromPlayer: boolean;
  damage: number;
  element: ElementType;
  lifeMs: number;
}

export class CombatController {
  private scene: Phaser.Scene;
  public monsters: ActiveMonster[] = [];
  public gates: ActiveGate[] = [];
  private projectiles: Projectile[] = [];
  private monsterCounter = 1;
  private barrierSprites: Phaser.GameObjects.Image[] = [];

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  public clearAll(): void {
    for (const m of this.monsters) {
      m.sprite.destroy();
      m.shadow.destroy();
      m.hpBarBg.destroy();
      m.hpBarFill.destroy();
      m.telegraphRing.destroy();
    }
    for (const g of this.gates) {
      g.sprite.destroy();
      g.shadow.destroy();
      g.hpBarBg.destroy();
      g.hpBarFill.destroy();
    }
    for (const p of this.projectiles) p.sprite.destroy();
    for (const b of this.barrierSprites) b.destroy();
    this.monsters = [];
    this.gates = [];
    this.projectiles = [];
    this.barrierSprites = [];
    uiBridge.bossHud = null;
  }

  public setupZone(zone: ZoneDef, isRoomAlreadyCleared: boolean): void {
    this.clearAll();
    if (zone.monsterGates.length > 0 && !isRoomAlreadyCleared) {
      for (const gateDef of zone.monsterGates) {
        const gx = gateDef.tx * TILE_SIZE + TILE_SIZE / 2;
        const gy = gateDef.ty * TILE_SIZE + TILE_SIZE / 2;
        const sprite = this.scene.add
          .sprite(gx, gy, 'objects', 3)
          .setScale(OBJECT_HD_BASE_SCALE * 0.85)
          .setDepth(calcYDepth(gy + 12));
        const shadow = this.scene.add
          .image(gx, gy + 12, 'shadow_oval')
          .setScale(0.82, 0.55)
          .setAlpha(0.32)
          .setDepth(DEPTH_SHADOW);
        const hpBarBg = this.scene.add.rectangle(gx, gy - 16, 26, 4, 0x1a202c).setDepth(DEPTH_AMBIENT_FX);
        const hpBarFill = this.scene.add.rectangle(gx - 12, gy - 16, 24, 2, 0x9f7aea).setOrigin(0, 0.5).setDepth(DEPTH_AMBIENT_FX + 1);
        const gate: ActiveGate = {
          def: gateDef,
          sprite,
          shadow,
          hpBarBg,
          hpBarFill,
          hp: gateDef.hp,
          maxHp: gateDef.hp,
          spawnTimerMs: 700,
          destroyed: false
        };
        this.gates.push(gate);
        this.spawnFromGate(gate);
      }
      this.renderBarriers(zone);
    }

    if (zone.hasBoss && !isRoomAlreadyCleared) {
      this.spawnBoss(14 * TILE_SIZE, 9 * TILE_SIZE, zone.bossMonsterId);
    }
  }

  private renderBarriers(zone: ZoneDef): void {
    for (const p of zone.portals) {
      if (p.requiresRoomClear) {
        const img = this.scene.add
          .image(p.tx * TILE_SIZE + 8, p.ty * TILE_SIZE + 8, 'tileset', 19)
          .setScale(TILESET_HD_RENDER_SCALE)
          .setDepth(4);
        this.barrierSprites.push(img);
      }
    }
  }

  public isRoomCleared(zone: ZoneDef): boolean {
    if (gameStore.state.clearedRooms.includes(zone.id)) return true;
    const gatesDone = this.gates.every((g) => g.destroyed);
    const bossDone = !zone.hasBoss || !this.monsters.some((m) => m.data.isBoss);
    return gatesDone && bossDone;
  }

  private spawnFromGate(gate: ActiveGate): void {
    if (gate.destroyed) return;
    const aliveFromGate = this.monsters.filter((m) => m.sourceGateId === gate.def.id).length;
    if (aliveFromGate >= gate.def.maxAlive) return;

    const pool = gate.def.monsterPool;
    const mId = pool[Math.floor(Math.random() * pool.length)];
    const mData = MONSTERS[mId];
    if (!mData) return;

    const angle = Math.random() * Math.PI * 2;
    const mx = gate.sprite.x + Math.cos(angle) * 20;
    const my = gate.sprite.y + Math.sin(angle) * 20;
    this.createMonster(mData, mx, my, gate.def.id);
  }

  private spawnBoss(x: number, y: number, bossId = 'elder_bramble_warden'): void {
    const bossData = MONSTERS[bossId] ?? MONSTERS.elder_bramble_warden;
    const boss = this.createMonster(bossData, x, y);
    uiBridge.bossHud = {
      name: bossData.name,
      hp: boss.hp,
      maxHp: boss.maxHp,
      phase: 1
    };
    worldEvents.emit('hud_refresh');
  }

  private createMonster(data: MonsterData, x: number, y: number, gateId?: string): ActiveMonster {
    const tex = data.isBoss ? 'boss' : 'monsters';
    const cols = data.isBoss ? BOSS_HD_COLS : MONSTER_HD_COLS;
    const frame = data.spriteRow * cols;
    const shOffsetY = data.isBoss ? getBossShadowOffsetY(data.monsterId) : getMonsterShadowOffsetY(data.monsterId);
    const shScale = data.isBoss ? 1.55 : data.monsterId === 'moss_treant' ? 0.88 : 0.62;
    const shadow = this.scene.add
      .image(x, y + shOffsetY, 'shadow_oval')
      .setScale(shScale, data.isBoss ? 0.88 : 0.56)
      .setAlpha(0.32)
      .setDepth(DEPTH_SHADOW);
    const sprite = this.scene.add
      .sprite(x, y, tex, frame)
      .setScale(data.isBoss ? getBossRenderScale(data.monsterId) : getMonsterRenderScale(data.monsterId))
      .setDepth(calcYDepth(y + shOffsetY));
    const barW = data.isBoss ? 48 : 20;
    const yOff = data.isBoss ? getBossHpBarOffsetY(data.monsterId) : getMonsterHpBarOffsetY(data.monsterId);
    const hpBarBg = this.scene.add.rectangle(x, y - yOff, barW, 4, 0x1a202c).setDepth(DEPTH_AMBIENT_FX);
    const hpBarFill = this.scene.add
      .rectangle(x - barW / 2 + 1, y - yOff, barW - 2, 2, 0xe53e3e)
      .setOrigin(0, 0.5)
      .setDepth(DEPTH_AMBIENT_FX + 1);
    const telegraphRing = this.scene.add
      .circle(x, y, data.isBoss ? 34 : 14, 0xf6ad55, 0)
      .setStrokeStyle(2, 0xf56565, 0)
      .setDepth(DEPTH_TELEGRAPH);

    const m: ActiveMonster = {
      id: `mon_${this.monsterCounter++}`,
      data,
      sprite,
      shadow,
      hpBarBg,
      hpBarFill,
      telegraphRing,
      hp: data.maxHp,
      maxHp: data.maxHp,
      x,
      y,
      vx: 0,
      vy: 0,
      state: 'idle',
      stateTimerMs: 0,
      attackCooldownMs: 600,
      attackAnimMs: 0,
      attackAnimCol: MONSTER_COL_ATTACK,
      phase2RoarMs: 0,
      hurtFlashMs: 0,
      phase: 1,
      summonedPhase2Minions: false,
      burnTimerMs: 0,
      poisonTimerMs: 0,
      statusTickMs: 0,
      sourceGateId: gateId
    };
    this.monsters.push(m);
    return m;
  }

  public update(
    deltaMs: number,
    playerX: number,
    playerY: number,
    zone: ZoneDef,
    onPlayerHit: (rawAtk: number, element: ElementType) => void,
    isSolidAt: (px: number, py: number) => boolean,
    atmos?: AtmosphereSnapshot,
    extraPlayerProjectileHitTest?: (
      px: number,
      py: number,
      damage: number,
      element: ElementType
    ) => boolean
  ): void {
    // 1. Update Monster Gates
    for (const gate of this.gates) {
      if (gate.destroyed) continue;
      gate.sprite.rotation += deltaMs * 0.0018;
      gate.spawnTimerMs -= deltaMs;
      if (gate.spawnTimerMs <= 0) {
        gate.spawnTimerMs = 4600;
        this.spawnFromGate(gate);
      }
    }

    // 2. Update Monsters & Boss
    for (let i = this.monsters.length - 1; i >= 0; i--) {
      const m = this.monsters[i];
      const rowBase = m.data.isBoss ? m.data.spriteRow * BOSS_HD_COLS : m.data.spriteRow * MONSTER_HD_COLS;
      if (m.hurtFlashMs > 0) {
        m.hurtFlashMs -= deltaMs;
        if (m.hurtFlashMs <= 0) {
          const baseF = m.data.isBoss
            ? rowBase + (m.phase === 2 ? BOSS_COL_PHASE2_ROAR : BOSS_COL_IDLE)
            : rowBase + MONSTER_COL_IDLE;
          m.sprite.setFrame(baseF);
        }
      }
      if (m.attackAnimMs > 0) {
        m.attackAnimMs = Math.max(0, m.attackAnimMs - deltaMs);
      }
      if (m.phase2RoarMs > 0) {
        m.phase2RoarMs = Math.max(0, m.phase2RoarMs - deltaMs);
      }

      // Status effect ticks (burn/poison)
      if (m.burnTimerMs > 0 || m.poisonTimerMs > 0) {
        m.burnTimerMs = Math.max(0, m.burnTimerMs - deltaMs);
        m.poisonTimerMs = Math.max(0, m.poisonTimerMs - deltaMs);
        m.statusTickMs += deltaMs;
        if (m.statusTickMs >= 900) {
          m.statusTickMs = 0;
          const dot = Math.max(2, Math.round(m.maxHp * 0.04));
          this.applyDamageToMonster(m, dot, false, 'normal', null, zone, playerX, playerY);
          if (m.hp <= 0) continue;
        }
      }

      // Boss Phase 2 transition (< 50% HP)
      if (m.data.isBoss && m.phase === 1 && m.hp <= m.maxHp * 0.5) {
        m.phase = 2;
        m.phase2RoarMs = 750;
        m.sprite.setFrame(rowBase + BOSS_COL_PHASE2_ROAR);
        m.sprite.setTint(0xffb4a2);
        soundManager.playSfx('alert');
        worldEvents.emit('toast', {
          text: `BOSS PHASE 2: ${m.data.name} Mengamuk!`,
          tone: 'danger'
        });
        if (!m.summonedPhase2Minions) {
          m.summonedPhase2Minions = true;
          const minionData = m.data.monsterId === 'shadowfang_alpha' ? MONSTERS.thorn_wolf : MONSTERS.ember_wisp;
          this.createMonster(minionData, m.x - 42, m.y + 18);
          this.createMonster(minionData, m.x + 42, m.y + 18);
        }
      }

      const dx = playerX - m.x;
      const dy = playerY - m.y;
      const dist = Math.hypot(dx, dy);

      m.attackCooldownMs = Math.max(0, m.attackCooldownMs - deltaMs);

      if (Math.abs(dx) > 2) {
        m.sprite.setFlipX(dx > 0);
      }

      if (m.data.isBoss && m.phase2RoarMs > 0) {
        if (m.hurtFlashMs <= 0) {
          m.sprite.setFrame(rowBase + BOSS_COL_PHASE2_ROAR);
        }
      } else if (m.state === 'telegraph') {
        m.stateTimerMs -= deltaMs;
        m.telegraphRing.setFillStyle(0xf56565, 0.25);
        m.telegraphRing.setStrokeStyle(2, 0xfef08a, 0.9);
        if (!m.data.isBoss) {
          m.sprite.setFrame(rowBase + MONSTER_COL_TELEGRAPH);
        } else {
          m.sprite.setFrame(rowBase + BOSS_COL_TELEGRAPH);
        }
        if (m.stateTimerMs <= 0) {
          m.telegraphRing.setFillStyle(0xf6ad55, 0);
          m.telegraphRing.setStrokeStyle(2, 0xf56565, 0);
          this.executeMonsterAttack(m, playerX, playerY, onPlayerHit);
          m.attackAnimMs = m.data.isBoss ? 360 : 280;
          m.attackAnimCol = m.data.isBoss
            ? dist <= 62
              ? BOSS_COL_MELEE_STRIKE
              : BOSS_COL_RANGED_CAST
            : MONSTER_COL_ATTACK;
          if (m.hurtFlashMs <= 0) {
            m.sprite.setFrame(rowBase + m.attackAnimCol);
          }
          m.state = 'cooldown';
          m.attackCooldownMs = m.data.isBoss && m.phase === 2 ? m.data.attackCooldownMs * 0.68 : m.data.attackCooldownMs;
        }
      } else {
        if (dist <= m.data.attackRange && m.attackCooldownMs <= 0 && m.attackAnimMs <= 0) {
          m.state = 'telegraph';
          m.stateTimerMs = m.data.isBoss && m.phase === 2 ? m.data.telegraphMs * 0.78 : m.data.telegraphMs;
        } else if (m.attackAnimMs > 0) {
          if (m.hurtFlashMs <= 0) {
            m.sprite.setFrame(rowBase + m.attackAnimCol);
          }
        } else if (dist < 220) {
          m.state = 'chase';
          const speed = (m.data.isBoss && m.phase === 2 ? m.data.speed * 1.35 : m.data.speed) * (deltaMs / 1000);
          if (dist > 8) {
            const nx = m.x + (dx / dist) * speed;
            const ny = m.y + (dy / dist) * speed;
            if (!isSolidAt(nx, m.y)) m.x = nx;
            if (!isSolidAt(m.x, ny)) m.y = ny;
          }
          if (m.hurtFlashMs <= 0) {
            if (m.data.isBoss) {
              const stepMs = m.phase === 2 ? 155 : 210;
              m.sprite.setFrame(rowBase + BOSS_COL_WALK_A + (Math.floor(this.scene.time.now / stepMs) % 2));
            } else {
              m.sprite.setFrame(rowBase + MONSTER_COL_MOVE_A + (Math.floor(this.scene.time.now / 200) % 2));
            }
          }
        } else {
          m.state = 'idle';
          if (m.hurtFlashMs <= 0) {
            m.sprite.setFrame(
              rowBase + (m.data.isBoss && m.phase === 2 ? BOSS_COL_PHASE2_ROAR : BOSS_COL_IDLE)
            );
          }
        }
      }

      // Sync visuals, ground shadows & Y-sorted depth
      const yOff = m.data.isBoss ? getBossHpBarOffsetY(m.data.monsterId) : getMonsterHpBarOffsetY(m.data.monsterId);
      const footOff = m.data.isBoss ? getBossShadowOffsetY(m.data.monsterId) : getMonsterShadowOffsetY(m.data.monsterId);
      const barW = m.data.isBoss ? 48 : 20;
      const shScale = m.data.isBoss ? 1.55 : m.data.monsterId === 'moss_treant' ? 0.88 : 0.62;
      m.sprite.setPosition(m.x, m.y);
      m.sprite.setDepth(calcYDepth(m.y + footOff));
      m.shadow.setPosition(
        m.x + (atmos?.sunShadow.offsetX ?? 0) * 0.4,
        m.y + footOff + (atmos?.sunShadow.offsetY ?? 0.5) * 0.5
      );
      m.shadow.setScale(shScale * (atmos?.sunShadow.scaleX ?? 1), m.data.isBoss ? 0.88 : 0.56);
      m.shadow.setAlpha(atmos?.sunShadow.alpha ?? 0.32);
      m.telegraphRing.setPosition(m.x, m.y);
      m.hpBarBg.setPosition(m.x, m.y - yOff);
      m.hpBarFill.setPosition(m.x - barW / 2, m.y - yOff);
      m.hpBarFill.width = Math.max(0, Math.round(barW * (m.hp / m.maxHp)));

      if (m.data.isBoss && uiBridge.bossHud) {
        uiBridge.bossHud.hp = m.hp;
        uiBridge.bossHud.phase = m.phase;
      }
    }

    // 3. Update Projectiles
    for (let i = this.projectiles.length - 1; i >= 0; i--) {
      const p = this.projectiles[i];
      p.lifeMs -= deltaMs;
      p.x += p.vx * (deltaMs / 1000);
      p.y += p.vy * (deltaMs / 1000);
      p.sprite.setPosition(p.x, p.y);

      let remove = p.lifeMs <= 0 || isSolidAt(p.x, p.y);
      if (!remove && p.fromPlayer) {
        // Hit gates
        for (const g of this.gates) {
          if (!g.destroyed && Phaser.Math.Distance.Between(p.x, p.y, g.sprite.x, g.sprite.y) < 16) {
            this.damageGate(g, p.damage, zone);
            remove = true;
            break;
          }
        }
        // Hit monsters
        if (!remove) {
          for (const m of this.monsters) {
            const hitR = m.data.isBoss ? 24 : 13;
            if (Phaser.Math.Distance.Between(p.x, p.y, m.x, m.y) < hitR) {
              const derived = getDerivedStats(gameStore.state);
              const res = calculatePlayerHitDamage({
                basePower: p.damage,
                targetDef: m.data.def,
                critChance: derived.crit,
                attackElement: p.element,
                targetElement: m.data.element,
                targetWeakness: m.data.weakness,
                statusEffects: derived.statusEffects
              });
              this.applyDamageToMonster(m, res.damage, res.isCrit, res.affinity, res.appliedStatus, zone, p.x, p.y);
              remove = true;
              break;
            }
          }
        }
        // Optional hit check against wild game / external targets
        if (!remove && extraPlayerProjectileHitTest?.(p.x, p.y, p.damage, p.element)) {
          remove = true;
        }
      } else if (!remove && !p.fromPlayer) {
        if (Phaser.Math.Distance.Between(p.x, p.y, playerX, playerY) < 12) {
          onPlayerHit(p.damage, p.element);
          remove = true;
        }
      }

      if (remove) {
        p.sprite.destroy();
        this.projectiles.splice(i, 1);
      }
    }
  }

  private executeMonsterAttack(
    m: ActiveMonster,
    playerX: number,
    playerY: number,
    onPlayerHit: (rawAtk: number, element: ElementType) => void
  ): void {
    const dist = Phaser.Math.Distance.Between(m.x, m.y, playerX, playerY);

    if (m.data.isBoss) {
      soundManager.playSfx('hit', 0.4);
      // Boss radial shockwave + projectiles
      if (dist <= 62) {
        onPlayerHit(m.data.atk, m.data.element);
      }
      const isWolf = m.data.monsterId === 'shadowfang_alpha';
      const count = m.phase === 2 ? (isWolf ? 8 : 6) : isWolf ? 4 : 3;
      const baseAngle = Math.atan2(playerY - m.y, playerX - m.x);
      const boltElem: ElementType = isWolf ? (m.phase === 2 ? 'wind' : 'earth') : m.phase === 2 ? 'fire' : 'earth';
      const boltSpeed = isWolf ? 132 : 115;
      for (let k = 0; k < count; k++) {
        const ang = m.phase === 2 ? (Math.PI * 2 * k) / count + baseAngle : baseAngle + (k - (count - 1) / 2) * 0.34;
        this.spawnProjectile(
          m.x,
          m.y,
          Math.cos(ang) * boltSpeed,
          Math.sin(ang) * boltSpeed,
          false,
          Math.round(m.data.atk * 0.85),
          boltElem
        );
      }
      return;
    }

    if (m.data.attackRange > 50) {
      const ang = Math.atan2(playerY - m.y, playerX - m.x);
      this.spawnProjectile(m.x, m.y, Math.cos(ang) * 125, Math.sin(ang) * 125, false, m.data.atk, m.data.element);
    } else if (dist <= m.data.attackRange + 8) {
      onPlayerHit(m.data.atk, m.data.element);
    }
  }

  public spawnProjectile(
    x: number,
    y: number,
    vx: number,
    vy: number,
    fromPlayer: boolean,
    damage: number,
    element: ElementType,
    isArrow = false
  ): void {
    const colorMap: Record<ElementType, number> = {
      neutral: isArrow ? 0xfef08a : 0xe2e8f0,
      fire: 0xf56565,
      water: 0x4299e1,
      earth: 0x68d391,
      wind: 0x81e6d9
    };
    const sprite = isArrow
      ? this.scene.add.rectangle(x, y, 8, 2.5, colorMap[element]).setRotation(Math.atan2(vy, vx)).setDepth(DEPTH_AIR_FX)
      : this.scene.add.circle(x, y, fromPlayer ? 4 : 3.5, colorMap[element]).setDepth(DEPTH_AIR_FX);
    this.projectiles.push({
      sprite,
      x,
      y,
      vx,
      vy,
      fromPlayer,
      damage,
      element,
      lifeMs: 1400
    });
  }

  public playerMeleeSweep(
    px: number,
    py: number,
    angleRad: number,
    range: number,
    arcDeg: number,
    basePower: number,
    comboMult: number,
    element: ElementType,
    weaponSkillId: SkillId,
    zone: ZoneDef
  ): number {
    let hits = 0;
    const derived = getDerivedStats(gameStore.state);
    const halfArc = Phaser.Math.DegToRad(arcDeg / 2);

    // Hit Monster Gates
    for (const g of this.gates) {
      if (g.destroyed) continue;
      const dist = Phaser.Math.Distance.Between(px, py, g.sprite.x, g.sprite.y);
      if (dist <= range + 12) {
        this.damageGate(g, Math.round(basePower * comboMult), zone);
        hits++;
      }
    }

    // Hit Monsters
    for (let i = this.monsters.length - 1; i >= 0; i--) {
      const m = this.monsters[i];
      const dist = Phaser.Math.Distance.Between(px, py, m.x, m.y);
      const radiusBonus = m.data.isBoss ? 22 : 10;
      if (dist > range + radiusBonus) continue;

      const angToM = Math.atan2(m.y - py, m.x - px);
      const diff = Math.abs(Phaser.Math.Angle.Wrap(angToM - angleRad));
      if (diff <= halfArc || dist < 18) {
        const res = calculatePlayerHitDamage({
          basePower,
          targetDef: m.data.def,
          critChance: derived.crit,
          attackElement: element,
          targetElement: m.data.element,
          targetWeakness: m.data.weakness,
          comboMultiplier: comboMult,
          statusEffects: derived.statusEffects
        });
        this.applyDamageToMonster(m, res.damage, res.isCrit, res.affinity, res.appliedStatus, zone, px, py);
        hits++;
      }
    }

    if (hits > 0) {
      soundManager.playSfx('hit');
      gainSkillExp(gameStore.state.player, weaponSkillId, 6 * hits);
    }
    return hits;
  }

  private damageGate(gate: ActiveGate, dmg: number, zone: ZoneDef): void {
    gate.hp = Math.max(0, gate.hp - dmg);
    gate.hpBarFill.width = Math.max(0, Math.round(24 * (gate.hp / gate.maxHp)));
    this.showFloatingNumber(gate.sprite.x, gate.sprite.y - 12, `${dmg}`, '#d6bcfa');
    if (gate.hp <= 0 && !gate.destroyed) {
      gate.destroyed = true;
      gate.sprite.destroy();
      gate.shadow.destroy();
      gate.hpBarBg.destroy();
      gate.hpBarFill.destroy();
      soundManager.playSfx('forge');
      worldEvents.emit('toast', { text: 'Monster Gate hancur!', tone: 'success' });
      this.checkRoomCleared(zone);
    }
  }

  private applyDamageToMonster(
    m: ActiveMonster,
    damage: number,
    isCrit: boolean,
    affinity: 'weak' | 'resist' | 'normal',
    status: StatusEffect | null,
    zone: ZoneDef,
    srcX: number,
    srcY: number
  ): void {
    m.hp = Math.max(0, m.hp - damage);
    m.hurtFlashMs = 140;
    const hurtFrame = m.data.isBoss
      ? m.data.spriteRow * BOSS_HD_COLS + BOSS_COL_HURT_FLASH
      : m.data.spriteRow * MONSTER_HD_COLS + MONSTER_COL_HURT;
    m.sprite.setFrame(hurtFrame);

    if (status === 'burn') m.burnTimerMs = 4000;
    if (status === 'poison') m.poisonTimerMs = 5000;

    // Knockback (less on boss)
    const ang = Math.atan2(m.y - srcY, m.x - srcX);
    const kb = m.data.isBoss ? 4 : 10;
    m.x += Math.cos(ang) * kb;
    m.y += Math.sin(ang) * kb;

    const color = isCrit ? '#f6e05e' : affinity === 'weak' ? '#4fd1c5' : affinity === 'resist' ? '#a0aec0' : '#ffffff';
    const suffix = isCrit ? '!' : affinity === 'weak' ? ' WEAK' : '';
    this.showFloatingNumber(m.x, m.y - 14, `${damage}${suffix}`, color);

    if (m.hp <= 0) {
      this.handleMonsterDeath(m, zone);
    }
  }

  private handleMonsterDeath(m: ActiveMonster, zone: ZoneDef): void {
    const idx = this.monsters.indexOf(m);
    if (idx >= 0) this.monsters.splice(idx, 1);

    m.sprite.destroy();
    m.shadow.destroy();
    m.hpBarBg.destroy();
    m.hpBarFill.destroy();
    m.telegraphRing.destroy();

    if (m.data.isBoss) {
      uiBridge.bossHud = null;
      gameStore.state.quests.bossDefeatedCount += 1;
      soundManager.playSfx('levelup');
      const exitLabel = zone.id === 'forest_dungeon_boss' ? 'Hutan Rimba' : 'kebun';
      worldEvents.emit('toast', {
        text: `MENANG! ${m.data.name} dikalahkan! Portal kembali ke ${exitLabel} terbuka.`,
        tone: 'success'
      });
    }

    const leveledUp = grantCharacterExp(gameStore.state.player, m.data.expReward);
    if (leveledUp) {
      soundManager.playSfx('levelup');
      worldEvents.emit('toast', {
        text: `Level Up! Karakter naik ke Lv.${gameStore.state.player.level}!`,
        tone: 'success'
      });
    }

    // Bestiary tracking
    if (!gameStore.state.bestiary[m.data.monsterId]) {
      gameStore.state.bestiary[m.data.monsterId] = {
        monsterId: m.data.monsterId,
        defeatedCount: 0,
        discoveredDrops: []
      };
    }
    const bEntry = gameStore.state.bestiary[m.data.monsterId];
    bEntry.defeatedCount += 1;

    // Loot table
    for (const entry of m.data.lootTable) {
      if (Math.random() <= entry.dropRate) {
        const minQ = entry.minQty ?? 1;
        const maxQ = entry.maxQty ?? 1;
        const qty = minQ + Math.floor(Math.random() * (maxQ - minQ + 1));
        if (!bEntry.discoveredDrops.includes(entry.itemId)) {
          bEntry.discoveredDrops.push(entry.itemId);
        }
        const res = gameStore.addOrDropItem(zone.id, m.x, m.y, entry.itemId, qty, 1);
        if (res.dropped) {
          worldEvents.emit('toast', { text: 'Tas Penuh! Drop tetap di tanah.', tone: 'warn' });
        } else {
          const item = ITEMS[entry.itemId];
          if (item) {
            this.showFloatingNumber(m.x, m.y - 24, `+${qty} ${item.name}`, '#9ae6b4');
          }
        }
      }
    }

    this.checkRoomCleared(zone);
    worldEvents.emit('hud_refresh');
  }

  private checkRoomCleared(zone: ZoneDef): void {
    if (this.isRoomCleared(zone)) {
      if (!gameStore.state.clearedRooms.includes(zone.id)) {
        gameStore.state.clearedRooms.push(zone.id);
      }
      for (const b of this.barrierSprites) b.destroy();
      this.barrierSprites = [];
      if (zone.monsterGates.length > 0) {
        worldEvents.emit('toast', { text: 'Ruangan dibersihkan! Portal lanjut terbuka.', tone: 'success' });
      }
      worldEvents.emit('story_check');
    }
  }

  public showFloatingNumber(x: number, y: number, text: string, color: string): void {
    const txt = this.scene.add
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
    this.scene.tweens.add({
      targets: txt,
      y: y - 16,
      alpha: 0,
      duration: 650,
      onComplete: () => txt.destroy()
    });
  }
}
