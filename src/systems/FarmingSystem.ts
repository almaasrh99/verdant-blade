import { CROPS } from '../data/crops';
import { ITEMS } from '../data/items';
import { FarmTileState, SaveState, Season, Weather } from '../types/game';
import { spendRpOrHp } from './CombatMath';
import { gainSkillExp } from './SkillSystem';

export const FARM_GRID_COLS = 10;
export const FARM_GRID_ROWS = 6;

export function createInitialFarmTiles(
  cols: number = FARM_GRID_COLS,
  rows: number = FARM_GRID_ROWS
): FarmTileState[] {
  const tiles: FarmTileState[] = [];
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      tiles.push({
        x,
        y,
        tilled: false,
        watered: false,
        soilHealth: 100,
        fertilized: false,
        cropId: null,
        cropDaysGrown: 0,
        cropLevel: 1,
        readyToHarvest: false
      });
    }
  }
  return tiles;
}

export function getFarmTile(state: SaveState, x: number, y: number): FarmTileState | undefined {
  return state.farmTiles.find((t) => t.x === x && t.y === y);
}

export function getAreaCoords(
  cx: number,
  cy: number,
  facing: 'up' | 'down' | 'left' | 'right',
  radius: 'single' | 'line3' | 'area3x3'
): { x: number; y: number }[] {
  if (radius === 'single') return [{ x: cx, y: cy }];
  if (radius === 'line3') {
    const dx = facing === 'left' ? -1 : facing === 'right' ? 1 : 0;
    const dy = facing === 'up' ? -1 : facing === 'down' ? 1 : 0;
    return [
      { x: cx, y: cy },
      { x: cx + dx, y: cy + dy },
      { x: cx + dx * 2, y: cy + dy * 2 }
    ];
  }
  const coords: { x: number; y: number }[] = [];
  for (let oy = -1; oy <= 1; oy++) {
    for (let ox = -1; ox <= 1; ox++) {
      coords.push({ x: cx + ox, y: cy + oy });
    }
  }
  return coords;
}

export function useHoeOnTiles(
  state: SaveState,
  coords: { x: number; y: number }[],
  rpCost: number
): { changed: number; fainted: boolean } {
  let changed = 0;
  for (const pos of coords) {
    const tile = getFarmTile(state, pos.x, pos.y);
    if (tile && !tile.tilled && !tile.cropId) {
      tile.tilled = true;
      if (state.time.weather === 'rainy') {
        tile.watered = true;
      }
      changed++;
    }
  }
  if (changed === 0) return { changed: 0, fainted: false };
  const res = spendRpOrHp(state.player, rpCost);
  gainSkillExp(state.player, 'farming', 4 * changed);
  return { changed, fainted: res.fainted };
}

export function useWateringCanOnTiles(
  state: SaveState,
  coords: { x: number; y: number }[],
  rpCost: number
): { changed: number; fainted: boolean } {
  let changed = 0;
  for (const pos of coords) {
    const tile = getFarmTile(state, pos.x, pos.y);
    if (tile && tile.tilled && !tile.watered) {
      tile.watered = true;
      changed++;
    }
  }
  if (changed === 0) return { changed: 0, fainted: false };
  const res = spendRpOrHp(state.player, rpCost);
  gainSkillExp(state.player, 'farming', 3 * changed);
  return { changed, fainted: res.fainted };
}

export function plantSeedOnTile(
  state: SaveState,
  x: number,
  y: number,
  seedItemId: string
): { ok: boolean; message?: string } {
  const tile = getFarmTile(state, x, y);
  const seedItem = ITEMS[seedItemId];
  if (!tile || !seedItem?.seedCropId) return { ok: false };
  if (!tile.tilled) return { ok: false, message: 'Cangkul tanah dulu sebelum menanam!' };
  if (tile.cropId) return { ok: false, message: 'Tile sudah ditanami.' };

  const crop = CROPS[seedItem.seedCropId];
  tile.cropId = crop.cropId;
  tile.cropDaysGrown = 0;
  tile.readyToHarvest = false;
  tile.cropLevel = tile.soilHealth >= 85 && tile.fertilized ? 2 : 1;
  gainSkillExp(state.player, 'farming', 5);
  return { ok: true };
}

export function applyFertilizerOnTile(
  state: SaveState,
  x: number,
  y: number
): { ok: boolean; message?: string } {
  const tile = getFarmTile(state, x, y);
  if (!tile || !tile.tilled) return { ok: false, message: 'Pupuk hanya untuk tanah yang dicangkul.' };
  tile.soilHealth = Math.min(100, tile.soilHealth + 35);
  tile.fertilized = true;
  if (tile.cropId && tile.cropLevel < 10) {
    tile.cropLevel = Math.min(10, tile.cropLevel + 1);
  }
  spendRpOrHp(state.player, 1);
  gainSkillExp(state.player, 'farming', 4);
  return { ok: true, message: `Kesuburan tanah pulih (${tile.soilHealth}%)!` };
}

export function harvestTile(
  state: SaveState,
  x: number,
  y: number,
  addOrDropFn: (itemId: string, qty: number, level: number) => boolean
): { harvested: boolean; itemId?: string; level?: number; overflowed?: boolean } {
  const tile = getFarmTile(state, x, y);
  if (!tile || !tile.cropId || !tile.readyToHarvest) return { harvested: false };

  const crop = CROPS[tile.cropId];
  const level = Math.max(1, Math.min(10, tile.cropLevel));
  const added = addOrDropFn(crop.harvestItemId, 1, level);

  tile.soilHealth = Math.max(10, tile.soilHealth - crop.soilDrain);
  tile.fertilized = false;

  if (crop.regrowDays > 0) {
    tile.readyToHarvest = false;
    tile.cropDaysGrown = Math.max(0, crop.growthDays - crop.regrowDays);
  } else {
    tile.cropId = null;
    tile.cropDaysGrown = 0;
    tile.cropLevel = 1;
    tile.readyToHarvest = false;
  }

  gainSkillExp(state.player, 'farming', 10);
  return { harvested: true, itemId: crop.harvestItemId, level, overflowed: !added };
}

export function advanceFarmDay(
  tiles: FarmTileState[],
  season: Season,
  newWeather: Weather
): void {
  const isRainingNextDay = newWeather === 'rainy';

  for (const tile of tiles) {
    if (tile.cropId) {
      const crop = CROPS[tile.cropId];
      if (tile.watered && !tile.readyToHarvest) {
        const inPreferredSeason = crop.preferredSeasons.includes(season);
        const healthMod = tile.soilHealth < 30 ? 0.5 : 1.0;
        const seasonMod = inPreferredSeason ? 1.0 : 0.5;
        tile.cropDaysGrown += seasonMod * healthMod;

        if (tile.fertilized && tile.soilHealth >= 75 && tile.cropLevel < 10) {
          tile.cropLevel = Math.min(10, tile.cropLevel + 1);
          tile.fertilized = false;
        }
        if (tile.cropDaysGrown >= crop.growthDays) {
          tile.cropDaysGrown = crop.growthDays;
          tile.readyToHarvest = true;
        }
      }
    } else {
      // Resting soil recovers Soil Health naturally
      tile.soilHealth = Math.min(100, tile.soilHealth + 8);
    }

    tile.watered = isRainingNextDay && tile.tilled;
  }
}
