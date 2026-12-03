import { SaveState, ZoneId } from '../types/game';
import { T, TILE_SIZE, ZoneDef } from '../world/ZoneDefinitions';
import { gainSkillExp } from './SkillSystem';

export type FacingDir = 'down' | 'up' | 'left' | 'right';

export const FISHABLE_WATER_TILES: ReadonlySet<number> = new Set([
  T.WATER,
  T.WATER_F1,
  T.WATER_F2
]);

export function isFishableWaterTile(zone: ZoneDef, tx: number, ty: number): boolean {
  if (tx < 0 || ty < 0 || tx >= zone.cols || ty >= zone.rows) return false;
  return FISHABLE_WATER_TILES.has(zone.tiles[ty][tx]);
}

/**
 * Finds a water tile reachable from the player's current pixel position in their facing direction
 * (supports standing on riverbank tiles OR casting straight off wooden bridges across any river).
 */
export function findTargetFishingTile(
  zone: ZoneDef,
  px: number,
  py: number,
  facing: FacingDir
): { tx: number; ty: number; distTiles: number } | null {
  const curTx = Math.floor(px / TILE_SIZE);
  const curTy = Math.floor(py / TILE_SIZE);
  const dirMap: Record<FacingDir, [number, number]> = {
    down: [0, 1],
    up: [0, -1],
    left: [-1, 0],
    right: [1, 0]
  };
  const [dx, dy] = dirMap[facing];

  const candidates: Array<[number, number, number]> = [
    [curTx + dx, curTy + dy, 1],
    [curTx + dx * 2, curTy + dy * 2, 2]
  ];

  // Diagonal-forward tiles near angled lakeshores/docks
  if (dx !== 0) {
    candidates.push([curTx + dx, curTy + 1, 1], [curTx + dx, curTy - 1, 1]);
  } else {
    candidates.push([curTx + 1, curTy + dy, 1], [curTx - 1, curTy + dy, 1]);
  }

  // Fallback adjacent river/lake tiles if player stands right beside water
  const cardinals: Array<[number, number]> = [
    [0, 1],
    [0, -1],
    [-1, 0],
    [1, 0]
  ];
  for (const [cx, cy] of cardinals) {
    candidates.push([curTx + cx, curTy + cy, 1]);
  }

  for (const [tx, ty, distTiles] of candidates) {
    if (isFishableWaterTile(zone, tx, ty)) {
      return { tx, ty, distTiles };
    }
  }
  return null;
}

export interface FishCatchSpec {
  itemId: string;
  weight: number;
  expGain: number;
}

export function getBiomeFishTable(
  zoneId: ZoneId,
  weather: SaveState['time']['weather'],
  minutesOfDay: number,
  fishingLevel: number
): FishCatchSpec[] {
  const isEveningOrNight = minutesOfDay >= 18 * 60 || minutesOfDay < 6 * 60;
  const rainBonus = weather === 'rainy' ? 8 : 0;
  const skillBonus = Math.min(14, Math.max(0, (fishingLevel - 1) * 2));

  if (zoneId === 'wild_forest') {
    return [
      { itemId: 'moss_catfish', weight: 38, expGain: 14 },
      { itemId: 'emerald_perch', weight: 28, expGain: 12 },
      { itemId: 'silver_minnow', weight: 16, expGain: 8 },
      {
        itemId: 'shadow_eel',
        weight: 10 + (isEveningOrNight ? 14 : 0) + rainBonus + skillBonus,
        expGain: 24
      }
    ];
  }

  if (zoneId === 'highland_peaks') {
    return [
      { itemId: 'alpine_trout', weight: 48, expGain: 16 },
      { itemId: 'silver_minnow', weight: 22, expGain: 10 },
      {
        itemId: 'glacier_salmon',
        weight: 18 + rainBonus + skillBonus,
        expGain: 28
      }
    ];
  }

  // Default: Farm / Town South Valley River & Danau Selatan
  return [
    { itemId: 'river_carp', weight: 40, expGain: 11 },
    { itemId: 'silver_minnow', weight: 32, expGain: 8 },
    { itemId: 'emerald_perch', weight: 20, expGain: 13 },
    {
      itemId: 'golden_koi',
      weight: 6 + rainBonus + skillBonus,
      expGain: 26
    }
  ];
}

export function pickCaughtFish(params: {
  zoneId: ZoneId;
  weather: SaveState['time']['weather'];
  minutesOfDay: number;
  fishingLevel: number;
  rng?: () => number;
}): { itemId: string; expGain: number } {
  const rng = params.rng ?? Math.random;
  const table = getBiomeFishTable(
    params.zoneId,
    params.weather,
    params.minutesOfDay,
    params.fishingLevel
  );
  const totalWeight = table.reduce((acc, entry) => acc + Math.max(1, entry.weight), 0);
  let roll = rng() * totalWeight;
  for (const entry of table) {
    roll -= Math.max(1, entry.weight);
    if (roll <= 0) {
      return { itemId: entry.itemId, expGain: entry.expGain };
    }
  }
  const fallback = table[0];
  return { itemId: fallback.itemId, expGain: fallback.expGain };
}

export function rollBiteDelayMs(fishingLevel: number, rng: () => number = Math.random): number {
  const levelReduction = Math.min(750, Math.max(0, (fishingLevel - 1) * 85));
  return Math.round(1350 + rng() * Math.max(500, 1450 - levelReduction));
}

export function recordFishCatch(
  state: SaveState,
  itemId: string,
  expGain: number
): { isNewSpecies: boolean; totalCaught: number; leveledUp: boolean } {
  state.fishingCaught ??= {};
  const prev = state.fishingCaught[itemId] ?? 0;
  const next = prev + 1;
  state.fishingCaught[itemId] = next;
  const res = gainSkillExp(state.player, 'fishing', expGain);
  return {
    isNewSpecies: prev === 0,
    totalCaught: next,
    leveledUp: res.leveledUp
  };
}

export interface FishShadowSpot {
  tx: number;
  ty: number;
  axis: 'h' | 'v' | 'pool';
}

/**
 * Finds spaced water tiles across rivers & lakes suitable for animated underwater fish shadows,
 * giving players a clear visual indicator everywhere they can fish without bait.
 */
export function computeRiverFishSpots(zone: ZoneDef, maxCount = 14): FishShadowSpot[] {
  const rawSpots: FishShadowSpot[] = [];
  for (let ty = 1; ty < zone.rows - 1; ty++) {
    for (let tx = 1; tx < zone.cols - 1; tx++) {
      if (!FISHABLE_WATER_TILES.has(zone.tiles[ty][tx])) continue;
      // Avoid bridge plank borders so fish swim visibly in open water
      const adjLeft = FISHABLE_WATER_TILES.has(zone.tiles[ty][tx - 1]);
      const adjRight = FISHABLE_WATER_TILES.has(zone.tiles[ty][tx + 1]);
      const adjUp = FISHABLE_WATER_TILES.has(zone.tiles[ty - 1][tx]);
      const adjDown = FISHABLE_WATER_TILES.has(zone.tiles[ty + 1][tx]);
      const axis: FishShadowSpot['axis'] =
        adjLeft && adjRight && adjUp && adjDown
          ? 'pool'
          : adjLeft || adjRight
            ? adjUp || adjDown
              ? 'pool'
              : 'h'
            : 'v';
      rawSpots.push({ tx, ty, axis });
    }
  }

  const chosen: FishShadowSpot[] = [];
  for (const spot of rawSpots) {
    const minDist = spot.axis === 'pool' ? 2.4 : 3.4;
    const tooClose = chosen.some(
      (c) => Math.hypot(c.tx - spot.tx, c.ty - spot.ty) < minDist
    );
    if (!tooClose) {
      chosen.push(spot);
      if (chosen.length >= maxCount) break;
    }
  }
  return chosen;
}
