import { CropData } from '../types/game';

export const CROPS: Record<string, CropData> = {
  turnip: {
    cropId: 'turnip',
    name: 'Turnip',
    seedItemId: 'turnip_seed',
    harvestItemId: 'turnip',
    growthDays: 2,
    regrowDays: 0,
    preferredSeasons: ['spring', 'autumn'],
    soilDrain: 12,
    spriteRow: 0
  },
  strawberry: {
    cropId: 'strawberry',
    name: 'Strawberry',
    seedItemId: 'strawberry_seed',
    harvestItemId: 'strawberry',
    growthDays: 4,
    regrowDays: 2,
    preferredSeasons: ['spring'],
    soilDrain: 18,
    spriteRow: 1
  },
  moonblossom: {
    cropId: 'moonblossom',
    name: 'Moonblossom',
    seedItemId: 'moonblossom_seed',
    harvestItemId: 'moonblossom',
    growthDays: 3,
    regrowDays: 0,
    preferredSeasons: ['spring', 'winter'],
    soilDrain: 16,
    spriteRow: 2
  },
  pumpkin: {
    cropId: 'pumpkin',
    name: 'Pumpkin',
    seedItemId: 'pumpkin_seed',
    harvestItemId: 'pumpkin',
    growthDays: 4,
    regrowDays: 0,
    preferredSeasons: ['summer', 'autumn'],
    soilDrain: 24,
    spriteRow: 3
  },
  fire_pepper: {
    cropId: 'fire_pepper',
    name: 'Fire Pepper',
    seedItemId: 'fire_pepper_seed',
    harvestItemId: 'fire_pepper',
    growthDays: 4,
    regrowDays: 2,
    preferredSeasons: ['summer'],
    soilDrain: 22,
    spriteRow: 4
  }
};
