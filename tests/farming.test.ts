import { describe, expect, it } from 'vitest';
import {
  advanceFarmDay,
  applyFertilizerOnTile,
  getAreaCoords,
  getFarmTile,
  harvestTile,
  plantSeedOnTile,
  useHoeOnTiles,
  useWateringCanOnTiles
} from '../src/systems/FarmingSystem';
import { createNewGameState } from '../src/systems/GameState';

describe('Farming System', () => {
  it('supports tilling, planting, watering, growing, and harvesting Turnip', () => {
    const state = createNewGameState();

    const hoeRes = useHoeOnTiles(state, [{ x: 0, y: 0 }], 3);
    expect(hoeRes.changed).toBe(1);
    expect(getFarmTile(state, 0, 0)?.tilled).toBe(true);

    const plantRes = plantSeedOnTile(state, 0, 0, 'turnip_seed');
    expect(plantRes.ok).toBe(true);

    const waterRes = useWateringCanOnTiles(state, [{ x: 0, y: 0 }], 2);
    expect(waterRes.changed).toBe(1);
    expect(getFarmTile(state, 0, 0)?.watered).toBe(true);

    // Day 1 -> Day 2 (Spring: Turnip takes 2 watered days)
    advanceFarmDay(state.farmTiles, 'spring', 'sunny');
    expect(getFarmTile(state, 0, 0)?.readyToHarvest).toBe(false);
    expect(getFarmTile(state, 0, 0)?.watered).toBe(false);

    // Water again & advance with rainy next day
    useWateringCanOnTiles(state, [{ x: 0, y: 0 }], 2);
    advanceFarmDay(state.farmTiles, 'spring', 'rainy');

    const tile = getFarmTile(state, 0, 0)!;
    expect(tile.readyToHarvest).toBe(true);
    expect(tile.watered).toBe(true); // Rainy day auto-waters!

    let harvestedItem = '';
    const hRes = harvestTile(state, 0, 0, (id) => {
      harvestedItem = id;
      return true;
    });
    expect(hRes.harvested).toBe(true);
    expect(harvestedItem).toBe('turnip');
    expect(tile.soilHealth).toBeLessThan(100);
  });

  it('supports charged tool area coordinates and fertilizer soil recovery + crop level boost', () => {
    const state = createNewGameState();
    const area3x3 = getAreaCoords(2, 2, 'down', 'area3x3');
    expect(area3x3).toHaveLength(9);

    useHoeOnTiles(state, area3x3, 6);
    plantSeedOnTile(state, 2, 2, 'strawberry_seed');
    const tile = getFarmTile(state, 2, 2)!;
    tile.soilHealth = 40;

    const fertRes = applyFertilizerOnTile(state, 2, 2);
    expect(fertRes.ok).toBe(true);
    expect(tile.soilHealth).toBe(75);
    expect(tile.cropLevel).toBe(2);
  });

  it('handles regrowable Strawberry without clearing the plant', () => {
    const state = createNewGameState();
    useHoeOnTiles(state, [{ x: 1, y: 1 }], 3);
    plantSeedOnTile(state, 1, 1, 'strawberry_seed');
    const tile = getFarmTile(state, 1, 1)!;
    tile.readyToHarvest = true;
    tile.cropDaysGrown = 4;

    const hRes = harvestTile(state, 1, 1, () => true);
    expect(hRes.harvested).toBe(true);
    expect(tile.cropId).toBe('strawberry');
    expect(tile.readyToHarvest).toBe(false);
    expect(tile.cropDaysGrown).toBe(2); // 4 - 2 regrowDays
  });
});
