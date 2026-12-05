import Phaser from 'phaser';
import { ZoneId } from '../types/game';

export type SfxKey =
  | 'hoe'
  | 'water'
  | 'harvest'
  | 'slash'
  | 'hit'
  | 'magic'
  | 'heal'
  | 'dash'
  | 'forge'
  | 'coin'
  | 'levelup'
  | 'alert'
  | 'cast'
  | 'splash';

export type BgmKey = 'bgm_title' | 'bgm_farm' | 'bgm_inn' | 'bgm_wilds' | 'bgm_dungeon' | 'bgm_boss';

export function getBgmKeyForZone(zone: ZoneId): BgmKey {
  if (zone === 'inn') return 'bgm_inn';
  if (zone === 'farm' || zone === 'house') return 'bgm_farm';
  if (zone === 'wild_forest' || zone === 'highland_peaks') return 'bgm_wilds';
  if (zone === 'dungeon_boss' || zone === 'forest_dungeon_boss') return 'bgm_boss';
  return 'bgm_dungeon';
}

class SoundManagerImpl {
  private scene: Phaser.Scene | null = null;
  private currentBgmKey: string | null = null;
  private currentBgm: Phaser.Sound.BaseSound | null = null;
  public muted = false;

  public bind(scene: Phaser.Scene): void {
    this.scene = scene;
  }

  public toggleMute(): boolean {
    this.muted = !this.muted;
    if (this.scene?.sound) {
      this.scene.sound.mute = this.muted;
    }
    return this.muted;
  }

  public playBgmForZone(zone: ZoneId): void {
    this.playBgm(getBgmKeyForZone(zone));
  }

  /** Plays a looping BGM track, swapping out the previous one (waits for browser audio unlock if needed). */
  public playBgm(target: BgmKey, volume = 0.35): void {
    if (!this.scene?.sound) return;

    if (this.currentBgmKey === target && this.currentBgm?.isPlaying) return;

    if (this.currentBgm) {
      this.currentBgm.stop();
      this.currentBgm.destroy();
      this.currentBgm = null;
    }

    this.currentBgmKey = target;
    if (this.scene.cache.audio.exists(target)) {
      const bgm = this.scene.sound.add(target, { loop: true, volume });
      this.currentBgm = bgm;
      const start = () => {
        try {
          if (this.currentBgm === bgm && !bgm.isPlaying) bgm.play();
        } catch {
          // Ignore locked audio context until user interacts
        }
      };
      if (this.scene.sound.locked) {
        this.scene.sound.once(Phaser.Sound.Events.UNLOCKED, start);
      } else {
        start();
      }
    }
  }

  public playSfx(key: SfxKey, volume = 0.45): void {
    if (!this.scene?.sound || this.muted) return;
    const audioKey = `sfx_${key}`;
    if (this.scene.cache.audio.exists(audioKey)) {
      try {
        this.scene.sound.play(audioKey, { volume });
      } catch {
        // Ignore locked audio context until user interacts
      }
    }
  }
}

export const soundManager = new SoundManagerImpl();
