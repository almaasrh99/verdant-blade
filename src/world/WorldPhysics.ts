import { InteractableDef, ResourceNodeDef, TILE_SIZE, ZoneDef } from './ZoneDefinitions';

export const DEPTH_TERRAIN = 0;
export const DEPTH_SOIL = 1;
export const DEPTH_SHADOW = 2;
export const DEPTH_TELEGRAPH = 3;
export const DEPTH_CLOUD_SHADOW = 5;
export const DEPTH_CURSOR = 15;
export const DEPTH_AIR_FX = 750;
export const DEPTH_AMBIENT_FX = 950;
export const DEPTH_NAMETAG = 1400;
export const DEPTH_SIGN = 1500;
export const DEPTH_FLOAT_TEXT = 2000;
export const DEPTH_SPEECH_BUBBLE = 2200;
export const DEPTH_RAIN = 2500;
export const DEPTH_CLOUDS = 2650;
export const DEPTH_NIGHT = 3000;
export const DEPTH_LIGHT_ADD = 3050;

export interface Rect {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export interface SolidRect extends Rect {
  kind: 'tree' | 'rock' | 'prop' | 'interactable' | 'bush' | 'npc';
}

export interface FootBoxSpec {
  halfW: number;
  topOffset: number;
  bottomOffset: number;
}

/** 32x32 top-down RPG sprites centered at (x, y) have boots at y+6.5..y+14. */
export const PLAYER_FOOT_BOX: FootBoxSpec = {
  halfW: 4.5,
  topOffset: 6.5,
  bottomOffset: 13.5
};

export const NPC_FOOT_BOX: FootBoxSpec = {
  halfW: 4.5,
  topOffset: 7,
  bottomOffset: 14
};

export const ANIMAL_FOOT_BOX: FootBoxSpec = {
  halfW: 4,
  topOffset: 2,
  bottomOffset: 9
};

export const MONSTER_FOOT_BOX: FootBoxSpec = {
  halfW: 4.5,
  topOffset: 4,
  bottomOffset: 12
};

/** Single source of truth for decorative bushes across the redesigned 76x48 Verdant Town. */
export const FARM_BUSH_SPOTS: readonly [number, number][] = [
  [3.5, 7.2],
  [12.0, 5.2],
  [20.2, 6.2],
  [20.2, 18.5],
  [22.5, 28.0],
  [34.5, 27.5],
  [42.5, 27.5],
  [51.5, 28.5],
  [58.5, 14.0],
  [63.5, 7.6],
  [68.5, 7.6],
  [64.5, 22.0],
  [18.5, 45.2],
  [44.0, 45.2]
];

const SOLID_INTERACTABLE_KINDS = new Set<InteractableDef['kind']>([
  'shipping_bin',
  'forge',
  'cooking',
  'bed',
  'chest'
]);

/** Maps a world ground-contact Y coordinate to the entity Y-sort depth band (100..2000). */
export function calcYDepth(groundY: number): number {
  return 100 + Math.round(groundY * 10) / 10;
}

export function boxesOverlap(a: Rect, b: Rect): boolean {
  return a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
}

export function getFootBox(x: number, y: number, spec: FootBoxSpec): Rect {
  return {
    x0: x - spec.halfW,
    y0: y + spec.topOffset,
    x1: x + spec.halfW,
    y1: y + spec.bottomOffset
  };
}

/**
 * Builds the active solid trunk, rock, bush, prop, and station hitboxes for a zone.
 * Tree colliders strictly wrap the wooden trunk base so actors can pass behind the canopy.
 */
export function buildZoneStaticSolids(
  zone: ZoneDef,
  activeResourceNodes: readonly ResourceNodeDef[],
  openedChests: readonly string[]
): SolidRect[] {
  const solids: SolidRect[] = [];

  for (const node of activeResourceNodes) {
    if (node.kind === 'tree' || node.kind === 'pine_tree') {
      solids.push({
        x0: node.tx * TILE_SIZE + 2,
        y0: node.ty * TILE_SIZE + 6,
        x1: node.tx * TILE_SIZE + 14,
        y1: node.ty * TILE_SIZE + 15,
        kind: 'tree'
      });
    } else {
      solids.push({
        x0: node.tx * TILE_SIZE + 2,
        y0: node.ty * TILE_SIZE + 4,
        x1: node.tx * TILE_SIZE + 14,
        y1: node.ty * TILE_SIZE + 15,
        kind: 'rock'
      });
    }
  }

  for (const prop of zone.townProps ?? []) {
    if (!prop.solid) continue;
    const widthTiles = prop.kind === 'fountain' ? 2 : 1;
    solids.push({
      x0: prop.tx * TILE_SIZE + 1,
      y0: prop.ty * TILE_SIZE + 4,
      x1: (prop.tx + widthTiles) * TILE_SIZE - 1,
      y1: prop.ty * TILE_SIZE + 15,
      kind: 'prop'
    });
  }

  for (const prop of zone.interiorProps ?? []) {
    if (!prop.solid) continue;
    const cx = prop.tx * TILE_SIZE + 8;
    const cy = prop.ty * TILE_SIZE + 8;
    const isBarSegment = prop.frame === 12 || prop.frame === 13;
    const halfW = isBarSegment ? 15 : prop.frame === 7 || prop.frame === 15 ? 7 : 12;
    solids.push({
      x0: cx - halfW,
      y0: cy - 3,
      x1: cx + halfW,
      y1: cy + 12,
      kind: 'prop'
    });
  }

  for (const inter of zone.interactables) {
    if (!SOLID_INTERACTABLE_KINDS.has(inter.kind)) continue;
    if (inter.kind === 'chest' && openedChests.includes(inter.id)) continue;
    const cx = inter.tx * TILE_SIZE + 8;
    const cy = inter.ty * TILE_SIZE + 8;
    const isIndoorStation =
      inter.kind === 'forge' || inter.kind === 'cooking' || inter.kind === 'bed';
    if (isIndoorStation) {
      solids.push({
        x0: cx - 12,
        y0: cy - 3,
        x1: cx + 12,
        y1: cy + 12,
        kind: 'interactable'
      });
    } else {
      solids.push({
        x0: inter.tx * TILE_SIZE + 2,
        y0: inter.ty * TILE_SIZE + 4,
        x1: inter.tx * TILE_SIZE + 14,
        y1: inter.ty * TILE_SIZE + 15,
        kind: 'interactable'
      });
    }
  }

  if (zone.id === 'farm') {
    for (const [bx, by] of FARM_BUSH_SPOTS) {
      const cx = bx * TILE_SIZE;
      const cy = by * TILE_SIZE;
      solids.push({
        x0: cx - 8,
        y0: cy - 5,
        x1: cx + 8,
        y1: cy + 2,
        kind: 'bush'
      });
    }
  }

  return solids;
}

/** Tests whether an actor's foot bounding box at (x, y) intersects map borders, solid tiles, or solid props. */
export function isFootBoxBlocked(
  x: number,
  y: number,
  spec: FootBoxSpec,
  zone: ZoneDef,
  solids: readonly Rect[]
): boolean {
  const box = getFootBox(x, y, spec);
  const mapW = zone.cols * TILE_SIZE;
  const mapH = zone.rows * TILE_SIZE;
  if (box.x0 < 0 || box.y0 < 0 || box.x1 > mapW || box.y1 > mapH) return true;

  const minTx = Math.floor(box.x0 / TILE_SIZE);
  const maxTx = Math.floor((box.x1 - 0.001) / TILE_SIZE);
  const minTy = Math.floor(box.y0 / TILE_SIZE);
  const maxTy = Math.floor((box.y1 - 0.001) / TILE_SIZE);

  for (let ty = minTy; ty <= maxTy; ty++) {
    for (let tx = minTx; tx <= maxTx; tx++) {
      if (tx < 0 || ty < 0 || tx >= zone.cols || ty >= zone.rows) return true;
      if (zone.solidTiles.has(zone.tiles[ty][tx])) return true;
    }
  }

  for (const s of solids) {
    if (boxesOverlap(box, s)) return true;
  }

  return false;
}

function stepAxisWithCornerSlide(
  cx: number,
  cy: number,
  delta: number,
  isHorizontal: boolean,
  allowSlide: boolean,
  spec: FootBoxSpec,
  zone: ZoneDef,
  solids: readonly Rect[]
): { x: number; y: number } {
  const tx = isHorizontal ? cx + delta : cx;
  const ty = isHorizontal ? cy : cy + delta;
  if (!isFootBoxBlocked(tx, ty, spec, zone, solids)) {
    return { x: tx, y: ty };
  }
  if (allowSlide) {
    for (const nudge of [-2.5, 2.5, -5, 5]) {
      const sx = isHorizontal ? tx : cx + nudge;
      const sy = isHorizontal ? cy + nudge : ty;
      if (!isFootBoxBlocked(sx, sy, spec, zone, solids)) {
        const shift = Math.sign(nudge) * Math.min(Math.abs(delta), Math.abs(nudge));
        return isHorizontal ? { x: cx, y: cy + shift } : { x: cx + shift, y: cy };
      }
    }
  }
  return { x: cx, y: cy };
}

/**
 * Sweeps movement in <= 3px substeps with axis separation and subtle corner sliding
 * so high-speed dashes never tunnel through trunks/walls and walking near corners stays smooth.
 */
export function sweepMoveWithCollision(
  startX: number,
  startY: number,
  dx: number,
  dy: number,
  spec: FootBoxSpec,
  zone: ZoneDef,
  solids: readonly Rect[],
  allowCornerSlide = true
): { x: number; y: number } {
  let cx = startX;
  let cy = startY;
  const maxDelta = Math.max(Math.abs(dx), Math.abs(dy));
  if (maxDelta < 0.0001) return { x: cx, y: cy };

  const steps = Math.max(1, Math.ceil(maxDelta / 3));
  const sx = dx / steps;
  const sy = dy / steps;

  for (let i = 0; i < steps; i++) {
    if (sx !== 0) {
      const resX = stepAxisWithCornerSlide(
        cx,
        cy,
        sx,
        true,
        allowCornerSlide && Math.abs(sy) <= Math.abs(sx) * 0.45,
        spec,
        zone,
        solids
      );
      cx = resX.x;
      cy = resX.y;
    }

    if (sy !== 0) {
      const resY = stepAxisWithCornerSlide(
        cx,
        cy,
        sy,
        false,
        allowCornerSlide && Math.abs(sx) <= Math.abs(sy) * 0.45,
        spec,
        zone,
        solids
      );
      cx = resY.x;
      cy = resY.y;
    }
  }

  return { x: cx, y: cy };
}

/** True when an actor stands north of a tree trunk base and visually overlaps the tree's foliage crown. */
export function isEntityOccludedByTree(
  entityX: number,
  entityY: number,
  entityFootY: number,
  treeWorldX: number,
  treeWorldY: number
): boolean {
  if (entityFootY >= treeWorldY) return false;
  const entityBox: Rect = {
    x0: entityX - 9,
    y0: entityY - 14,
    x1: entityX + 9,
    y1: entityFootY
  };
  const canopyBox: Rect = {
    x0: treeWorldX - 18,
    y0: treeWorldY - 45,
    x1: treeWorldX + 18,
    y1: treeWorldY - 2
  };
  return boxesOverlap(entityBox, canopyBox);
}
