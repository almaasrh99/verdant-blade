import { NpcId, Weather, ZoneId } from '../types/game';

export const INN_SHELTERING_NPCS: ReadonlySet<NpcId> = new Set(['mira', 'bram', 'garrick', 'elara', 'pip']);

export const DEFAULT_OUTDOOR_SPOTS: Record<NpcId, { tx: number; ty: number; name: string; zone?: ZoneId }> = {
  mira: { tx: 20, ty: 7, name: 'Mira (Benih)' },
  bram: { tx: 28, ty: 7, name: 'Bram (Bahan)' },
  garrick: { tx: 37, ty: 7, name: 'Garrick (Armory)' },
  sera: { tx: 36, ty: 14, name: 'Sera (Inn)' },
  hana: { tx: 10, ty: 26, name: 'Hana (Ranch)' },
  elara: { tx: 22, ty: 15, name: 'Elara (Tabib)' },
  pip: { tx: 25, ty: 23, name: 'Pip' },
  rowan: { tx: 45, ty: 11, name: 'Kakek Rowan' },
  finn: { tx: 44, ty: 28, name: 'Finn (Dermaga)' },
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

/** Territorial non-overlapping outdoor routes across Farm, Ranch, NW/NE Plaza, Lake Pier & Forest. */
export const OUTDOOR_NPC_ROUTES: Record<OutdoorNpcId, NpcRouteConfig> = {
  mira: {
    label: 'Mira (Benih)',
    texture: 'npc_mira',
    homeRow: -1,
    speed: 25,
    day: [[19.5, 6.8], [22.8, 7.2], [20.5, 11.2], [18.5, 12.8]],
    evening: [[22.5, 12.8], [18.4, 10.6], [20.2, 6.8]]
  },
  bram: {
    label: 'Bram (Bahan)',
    texture: 'npc_bram',
    homeRow: 0,
    speed: 26,
    day: [[27.5, 6.8], [31.2, 7.4], [29.8, 8.8], [26.0, 8.2]],
    evening: [[31.2, 15.8], [36.2, 16.0], [28.2, 7.2]]
  },
  garrick: {
    label: 'Garrick (Armory)',
    texture: 'npc_garrick',
    homeRow: 0,
    speed: 24,
    day: [[36.5, 6.8], [39.5, 7.6], [40.8, 10.4], [35.0, 9.0]],
    evening: [[39.8, 12.4], [38.0, 16.2], [35.4, 9.2]]
  },
  hana: {
    label: 'Hana (Ranch)',
    texture: 'npc_hana',
    homeRow: 0,
    speed: 27,
    day: [[11.0, 25.0], [7.2, 26.2], [12.8, 28.0], [4.8, 26.0]],
    evening: [[11.2, 22.8], [16.4, 19.6], [14.2, 21.8], [11.0, 25.0]]
  },
  elara: {
    label: 'Elara (Tabib)',
    texture: 'npc_elara',
    homeRow: 0,
    speed: 25,
    day: [[21.2, 12.6], [19.5, 16.4], [24.2, 16.8], [23.8, 14.2]],
    evening: [[36.5, 25.2], [40.0, 28.4], [38.2, 26.8], [21.2, 12.6]]
  },
  pip: {
    label: 'Pip',
    texture: 'npc_pip',
    homeRow: 0,
    speed: 35,
    day: [[16.8, 11.2], [17.0, 20.4], [11.5, 23.0], [25.0, 23.2], [37.5, 24.5], [32.0, 17.0]],
    evening: [[25.5, 23.4], [28.8, 26.5], [18.5, 20.4], [16.5, 12.0]]
  },
  rowan: {
    label: 'Kakek Rowan',
    texture: 'npc_rowan',
    homeRow: 0,
    speed: 21,
    day: [[44.5, 10.2], [47.5, 12.4], [43.2, 16.2], [40.2, 14.0]],
    evening: [[27.6, 24.2], [31.5, 25.0], [38.5, 23.5], [44.5, 10.2]]
  },
  finn: {
    label: 'Finn (Dermaga)',
    texture: 'npc_finn',
    homeRow: 0,
    speed: 19,
    day: [[44.0, 28.1], [44.8, 28.1], [41.8, 28.1], [41.5, 25.0]],
    evening: [[41.5, 25.0], [43.5, 28.1], [45.6, 24.4]]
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
