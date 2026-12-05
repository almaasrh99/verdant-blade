export type BuildingTextureId =
  | 'farmhouse_ext'
  | 'ranch_barn'
  | 'inn_tavern'
  | 'gear_smith'
  | 'material_shop'
  | 'shop_stall'
  | 'ranger_cabin'
  | 'fisherman_dock'
  | 'dungeon_arch'
  | 'mountain_camp'
  | 'dock_boat';

export type HdBuildingTextureId =
  | 'farmhouse_ext'
  | 'ranch_barn'
  | 'inn_tavern'
  | 'gear_smith'
  | 'material_shop'
  | 'shop_stall'
  | 'ranger_cabin'
  | 'fisherman_dock'
  | 'dungeon_arch'
  | 'mountain_camp'
  | 'dock_boat';

export const HD_BUILDING_IDS: readonly HdBuildingTextureId[] = [
  'farmhouse_ext',
  'ranch_barn',
  'inn_tavern',
  'gear_smith',
  'material_shop',
  'shop_stall',
  'ranger_cabin',
  'fisherman_dock',
  'dungeon_arch',
  'mountain_camp',
  'dock_boat',
] as const;

interface HdBuildingSpec {
  readonly hdWidth: number;
  readonly targetWorldWidth: number;
}

const HD_BUILDING_SPECS: Record<HdBuildingTextureId, HdBuildingSpec> = {
  farmhouse_ext: { hdWidth: 533, targetWorldWidth: 112 },
  ranch_barn: { hdWidth: 532, targetWorldWidth: 108 },
  inn_tavern: { hdWidth: 775, targetWorldWidth: 136 },
  gear_smith: { hdWidth: 628, targetWorldWidth: 112 },
  material_shop: { hdWidth: 753, targetWorldWidth: 122 },
  shop_stall: { hdWidth: 779, targetWorldWidth: 104 },
  ranger_cabin: { hdWidth: 755, targetWorldWidth: 126 },
  fisherman_dock: { hdWidth: 752, targetWorldWidth: 122 },
  dungeon_arch: { hdWidth: 818, targetWorldWidth: 96 },
  mountain_camp: { hdWidth: 756, targetWorldWidth: 120 },
  dock_boat: { hdWidth: 661, targetWorldWidth: 50 },
};

/**
 * Returns true if the given building texture key has been upgraded to 2.5D HD.
 */
export function isHdBuilding(id: BuildingTextureId): id is HdBuildingTextureId {
  return (HD_BUILDING_IDS as readonly string[]).includes(id);
}

/**
 * Resolves the asset path for a building or exterior structure texture.
 */
export function getBuildingImagePath(id: BuildingTextureId): string {
  return isHdBuilding(id)
    ? `assets/sprites/${id}_hd.png`
    : `assets/sprites/${id}.png`;
}

/**
 * Returns the uniform Phaser render scale for a building so its 2.5D HD sprite
 * matches the existing world doorway, shadow, and canopy roof footprints.
 */
export function getBuildingRenderScale(id: BuildingTextureId): number {
  if (!isHdBuilding(id)) return 1;
  const spec = HD_BUILDING_SPECS[id];
  return spec.targetWorldWidth / spec.hdWidth;
}

export const TOWN_PROP_HD_FRAME_SIZE = 256;
export const TOWN_PROP_HD_RENDER_SCALE = 48 / TOWN_PROP_HD_FRAME_SIZE;

export const TREE_HD_FRAME_SIZE = 256;
export const TREE_HD_RENDER_SCALE = 56 / TREE_HD_FRAME_SIZE;

export const OBJECT_HD_FRAME_SIZE = 256;
export const OBJECT_HD_BASE_SCALE = 32 / OBJECT_HD_FRAME_SIZE;

export const TILESET_HD_FRAME_SIZE = 256;
export const TILESET_HD_RENDER_SCALE = 16 / TILESET_HD_FRAME_SIZE;

export type WorldPropSheetKey = 'town_props' | 'trees' | 'objects' | 'tileset';

export interface WorldPropSheetConfig {
  readonly path: string;
  readonly frameSize: number;
}

/**
 * Resolves the 2.5D HD spritesheet path and frame size for world props, trees, objects, and tileset.
 */
export function getWorldPropSheetConfig(key: WorldPropSheetKey): WorldPropSheetConfig {
  switch (key) {
    case 'town_props':
      return { path: 'assets/sprites/town_props_hd.png', frameSize: TOWN_PROP_HD_FRAME_SIZE };
    case 'trees':
      return { path: 'assets/sprites/trees_sheet_hd.png', frameSize: TREE_HD_FRAME_SIZE };
    case 'objects':
      return { path: 'assets/sprites/objects_hd.png', frameSize: OBJECT_HD_FRAME_SIZE };
    case 'tileset':
      return { path: 'assets/sprites/tileset_hd.png?v=3', frameSize: TILESET_HD_FRAME_SIZE };
  }
}
