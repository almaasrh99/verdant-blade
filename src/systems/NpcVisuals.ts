import { NpcId } from '../types/game';

export const NPC_HD_FRAME_SIZE = 256;
export const NPC_LEGACY_FRAME_SIZE = 32;
export const NPC_HD_RENDER_SCALE = NPC_LEGACY_FRAME_SIZE / NPC_HD_FRAME_SIZE;

export const ALL_NPC_IDS: readonly NpcId[] = [
  'mira',
  'bram',
  'garrick',
  'sera',
  'hana',
  'elara',
  'pip',
  'rowan',
  'finn',
  'kael',
  'torin'
];

/** NPCs upgraded to 96x96 (384x384, 4x4) HD spritesheets matching player_hd.png art style & tone. */
export const HD_NPC_IDS: ReadonlySet<NpcId> = new Set<NpcId>(['mira', 'bram', 'garrick']);

export function isHdNpc(id: NpcId): boolean {
  return HD_NPC_IDS.has(id);
}

export function getNpcSheetConfig(id: NpcId): { path: string; frameSize: number } {
  return isHdNpc(id)
    ? { path: `assets/sprites/npc_${id}_hd.png`, frameSize: NPC_HD_FRAME_SIZE }
    : { path: `assets/sprites/npc_${id}.png`, frameSize: NPC_LEGACY_FRAME_SIZE };
}

export function getNpcRenderScale(id: NpcId): number {
  return isHdNpc(id) ? NPC_HD_RENDER_SCALE : 1;
}

export function usesUniformNpcAnims(id: NpcId): boolean {
  return id !== 'mira' || isHdNpc('mira');
}
