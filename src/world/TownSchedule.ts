import { NpcId, Weather, ZoneId } from '../types/game';

export const INN_SHELTERING_NPCS: ReadonlySet<NpcId> = new Set(['mira', 'bram', 'garrick', 'elara', 'pip']);

export const DEFAULT_OUTDOOR_SPOTS: Record<NpcId, { tx: number; ty: number; name: string; zone?: ZoneId }> = {
  mira: { tx: 26, ty: 8, name: 'Mira (Benih)' },
  bram: { tx: 38, ty: 8, name: 'Bram (Bahan)' },
  garrick: { tx: 51, ty: 8, name: 'Garrick (Armory)' },
  sera: { tx: 50, ty: 21, name: 'Sera (Inn)' },
  hana: { tx: 13, ty: 32, name: 'Hana (Ranch)' },
  elara: { tx: 25, ty: 20, name: 'Elara (Tabib)' },
  pip: { tx: 31, ty: 29, name: 'Pip' },
  rowan: { tx: 61, ty: 10, name: 'Kakek Rowan' },
  finn: { tx: 60, ty: 38, name: 'Finn (Dermaga)' },
  kael: { tx: 13, ty: 12, name: 'Kael (Ranger)', zone: 'wild_forest' },
  torin: { tx: 13, ty: 15, name: 'Torin (Mountaineer)', zone: 'highland_peaks' }
};

export type ShelteringNpcId = 'garrick' | 'bram' | 'mira' | 'elara' | 'pip';
export type OutdoorNpcId = 'mira' | 'bram' | 'garrick' | 'hana' | 'elara' | 'pip' | 'rowan' | 'finn';

export interface NpcRouteConfig {
  label: string;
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
  homeRow: number;
  speed: number;
  day: Array<[number, number]>;
  evening: Array<[number, number]>;
}

/** Territorial non-overlapping outdoor routes across the redesigned 76x48 6-district Verdant Town. */
export const OUTDOOR_NPC_ROUTES: Record<OutdoorNpcId, NpcRouteConfig> = {
  mira: {
    label: 'Mira (Benih)',
    texture: 'npc_mira',
    homeRow: -1,
    speed: 25,
    day: [[25.5, 7.8], [29.2, 8.2], [28.0, 12.2], [23.8, 12.0]],
    evening: [[28.5, 13.5], [24.2, 11.2], [25.8, 7.8]]
  },
  bram: {
    label: 'Bram (Bahan)',
    texture: 'npc_bram',
    homeRow: 0,
    speed: 26,
    day: [[38.0, 7.8], [41.8, 8.2], [41.0, 11.4], [35.5, 11.0]],
    evening: [[41.2, 20.8], [47.5, 22.4], [38.2, 8.2]]
  },
  garrick: {
    label: 'Garrick (Armory)',
    texture: 'npc_garrick',
    homeRow: 0,
    speed: 24,
    day: [[51.0, 7.8], [54.2, 8.4], [55.2, 11.8], [49.0, 11.4]],
    evening: [[54.0, 14.4], [52.0, 22.4], [50.2, 10.6]]
  },
  hana: {
    label: 'Hana (Ranch)',
    texture: 'npc_hana',
    homeRow: 0,
    speed: 27,
    day: [[13.5, 32.0], [8.5, 34.2], [16.5, 36.0], [11.5, 37.2]],
    evening: [[14.0, 27.5], [18.5, 25.0], [14.5, 29.0], [13.5, 32.0]]
  },
  elara: {
    label: 'Elara (Tabib)',
    texture: 'npc_elara',
    homeRow: 0,
    speed: 25,
    day: [[25.0, 20.5], [23.0, 17.4], [29.0, 17.8], [28.2, 21.2]],
    evening: [[38.0, 26.2], [44.0, 25.0], [34.0, 25.2], [25.0, 20.5]]
  },
  pip: {
    label: 'Pip',
    texture: 'npc_pip',
    homeRow: 0,
    speed: 35,
    day: [[18.5, 11.0], [18.5, 24.5], [31.0, 28.5], [38.5, 24.8], [49.0, 24.8], [38.0, 19.5]],
    evening: [[31.5, 30.0], [38.2, 34.5], [26.0, 25.0], [18.5, 11.5]]
  },
  rowan: {
    label: 'Kakek Rowan',
    texture: 'npc_rowan',
    homeRow: 0,
    speed: 21,
    day: [[61.0, 10.2], [65.5, 11.2], [60.2, 16.2], [58.5, 12.2]],
    evening: [[38.5, 29.2], [42.5, 31.0], [54.5, 25.2], [61.0, 10.2]]
  },
  finn: {
    label: 'Finn (Dermaga)',
    texture: 'npc_finn',
    homeRow: 0,
    speed: 19,
    day: [[60.0, 38.0], [62.2, 38.0], [57.2, 38.0], [55.2, 32.0]],
    evening: [[55.2, 32.0], [61.2, 32.0], [59.5, 38.0]]
  }
};

/** Woodland Ranger Kael patrols Hutan Rimba Verdant outside his cabin. */
export const FOREST_NPC_ROUTE: NpcRouteConfig = {
  label: 'Kael (Ranger)',
  texture: 'npc_kael',
  homeRow: 0,
  speed: 24,
  day: [[13.5, 12.2], [18.0, 14.0], [24.0, 14.8], [15.5, 17.5]],
  evening: [[12.8, 12.0], [15.5, 13.8], [11.5, 13.0]]
};

/** Mountaineer Smith Torin tends his alpine mining outpost in Pegunungan Puncak Kristal. */
export const MOUNTAIN_NPC_ROUTE: NpcRouteConfig = {
  label: 'Torin (Mountaineer)',
  texture: 'npc_torin',
  homeRow: 0,
  speed: 22,
  day: [[13.5, 15.2], [17.8, 14.4], [22.0, 13.8], [16.5, 17.6]],
  evening: [[13.5, 15.2], [18.5, 15.2], [12.5, 16.2]]
};

/** Sheltering villagers distributed cleanly across BOTH the West Tavern Lounge & East Reading Wing. */
export const INN_SHELTERING_WAYPOINTS: Record<ShelteringNpcId, NpcRouteConfig> = {
  garrick: {
    label: 'Garrick (Inn)',
    texture: 'npc_garrick',
    homeRow: 0,
    speed: 21,
    day: [[3.6, 5.8], [5.8, 7.6], [3.4, 12.2]],
    evening: [[5.8, 7.6], [3.6, 5.8], [3.4, 12.2]]
  },
  bram: {
    label: 'Bram (Inn)',
    texture: 'npc_bram',
    homeRow: 0,
    speed: 22,
    day: [[6.6, 12.2], [9.2, 12.4], [6.2, 8.2]],
    evening: [[9.2, 12.4], [6.6, 12.2], [6.2, 8.2]]
  },
  mira: {
    label: 'Mira (Inn)',
    texture: 'npc_mira',
    homeRow: -1,
    speed: 22,
    day: [[12.4, 7.8], [15.4, 7.8], [13.2, 12.4]],
    evening: [[15.4, 7.8], [13.2, 12.4], [12.4, 7.8]]
  },
  elara: {
    label: 'Elara (Inn)',
    texture: 'npc_elara',
    homeRow: 0,
    speed: 21,
    day: [[20.0, 6.8], [22.8, 8.2], [19.2, 10.8]],
    evening: [[22.8, 8.2], [19.2, 10.8], [20.0, 6.8]]
  },
  pip: {
    label: 'Pip (Inn)',
    texture: 'npc_pip',
    homeRow: 0,
    speed: 26,
    day: [[16.8, 9.2], [21.5, 11.2], [18.5, 8.5], [11.2, 12.4]],
    evening: [[18.5, 8.5], [21.5, 11.2], [16.8, 9.2], [11.2, 12.4]]
  }
};

/**
 * Computes a smooth personal-space separation steering vector pushing away from peers
 * inside `minRadius` so wandering NPCs curve naturally around one another instead of clumping.
 */
export function computeNpcSeparationVector(
  selfX: number,
  selfY: number,
  peers: ReadonlyArray<{ x: number; y: number }>,
  minRadius: number
): { x: number; y: number } {
  let sx = 0;
  let sy = 0;
  for (const peer of peers) {
    const dx = selfX - peer.x;
    const dy = selfY - peer.y;
    const dist = Math.hypot(dx, dy);
    if (dist > 0.001 && dist < minRadius) {
      const weight = (minRadius - dist) / minRadius;
      sx += (dx / dist) * weight;
      sy += (dy / dist) * weight;
    } else if (dist <= 0.001) {
      sx += 0.6;
      sy += 0.4;
    }
  }
  const len = Math.hypot(sx, sy);
  if (len > 1) {
    return { x: sx / len, y: sy / len };
  }
  return { x: sx, y: sy };
}

export function isNpcShelteringInInn(
  id: NpcId,
  weather: Weather,
  minutesOfDay: number,
  introShown = true
): boolean {
  if (id === 'sera') return true;
  if (!introShown) return false;
  if (!INN_SHELTERING_NPCS.has(id)) return false;
  return weather === 'rainy' || minutesOfDay >= 19 * 60;
}
