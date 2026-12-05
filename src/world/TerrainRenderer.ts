import Phaser from 'phaser';
import { T, TILE_SIZE, ZoneDef } from './ZoneDefinitions';
import { DEPTH_TERRAIN } from './WorldPhysics';

const PX_PER_TILE = 32; // 2x HD terrain canvas resolution
const TILESET_COLS = 8;
const SRC_TILE_PX = 256;

const WATER_TILES: ReadonlySet<number> = new Set([T.WATER, T.WATER_F1, T.WATER_F2]);
const PIER_OR_BRIDGE: ReadonlySet<number> = new Set([T.PIER_PLANK, T.BRIDGE]);

export interface RenderedZoneTerrain {
  baseImage: Phaser.GameObjects.Image;
  waterShimmerImage: Phaser.GameObjects.Image | null;
  destroy: () => void;
}

/**
 * Helper: checks whether a tile is a water tile (including under bridges/piers so water flows continuously underneath).
 */
export function isWaterOrOverWater(zone: ZoneDef, tx: number, ty: number): boolean {
  if (tx < 0 || ty < 0 || tx >= zone.cols || ty >= zone.rows) return false;
  const tid = zone.tiles[ty][tx];
  return WATER_TILES.has(tid) || PIER_OR_BRIDGE.has(tid);
}

/**
 * Helper: builds a scaled CanvasPattern from a specific tile index in tileset_hd.png
 * so seamless ground textures repeat smoothly across world space (macroTiles x macroTiles) with ZERO grid seams.
 */
function createMacroPattern(
  ctx: CanvasRenderingContext2D,
  sourceImg: HTMLImageElement | HTMLCanvasElement,
  tileId: number,
  macroTiles: number
): CanvasPattern | null {
  const size = Math.round(macroTiles * PX_PER_TILE);
  const tmp = document.createElement('canvas');
  tmp.width = size;
  tmp.height = size;
  const tctx = tmp.getContext('2d');
  if (!tctx) return null;
  const sx = (tileId % TILESET_COLS) * SRC_TILE_PX;
  const sy = Math.floor(tileId / TILESET_COLS) * SRC_TILE_PX;
  tctx.imageSmoothingEnabled = true;
  tctx.drawImage(sourceImg, sx, sy, SRC_TILE_PX, SRC_TILE_PX, 0, 0, size, size);
  return ctx.createPattern(tmp, 'repeat');
}

function drawTileExact(
  ctx: CanvasRenderingContext2D,
  sourceImg: HTMLImageElement | HTMLCanvasElement,
  tileId: number,
  tx: number,
  ty: number,
  pad = 0
): void {
  const sx = (tileId % TILESET_COLS) * SRC_TILE_PX;
  const sy = Math.floor(tileId / TILESET_COLS) * SRC_TILE_PX;
  ctx.drawImage(
    sourceImg,
    sx,
    sy,
    SRC_TILE_PX,
    SRC_TILE_PX,
    tx * PX_PER_TILE - pad,
    ty * PX_PER_TILE - pad,
    PX_PER_TILE + pad * 2,
    PX_PER_TILE + pad * 2
  );
}

/**
 * Draws a set of matching tiles with organic rounded/feathered edges using a world-space seamless CanvasPattern.
 */
function paintOrganicMaskLayer(
  ctx: CanvasRenderingContext2D,
  zone: ZoneDef,
  predicate: (tid: number, tx: number, ty: number) => boolean,
  pattern: CanvasPattern | null,
  cornerRadius: number,
  featherPx: number,
  edgeStrokeColor?: string,
  edgeStrokeWidth = 0
): void {
  if (!pattern) return;
  const { cols, rows } = zone;
  let any = false;
  for (let y = 0; y < rows && !any; y++) {
    for (let x = 0; x < cols; x++) {
      if (predicate(zone.tiles[y][x], x, y)) {
        any = true;
        break;
      }
    }
  }
  if (!any) return;

  const maskCanvas = document.createElement('canvas');
  maskCanvas.width = cols * PX_PER_TILE;
  maskCanvas.height = rows * PX_PER_TILE;
  const mctx = maskCanvas.getContext('2d');
  if (!mctx) return;

  // 1. Build crisp rounded silhouette mask
  mctx.fillStyle = '#ffffff';
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      if (!predicate(zone.tiles[y][x], x, y)) continue;
      const nUp = y > 0 && predicate(zone.tiles[y - 1][x], x, y - 1);
      const nDn = y < rows - 1 && predicate(zone.tiles[y + 1][x], x, y + 1);
      const nLt = x > 0 && predicate(zone.tiles[y][x - 1], x - 1, y);
      const nRt = x < cols - 1 && predicate(zone.tiles[y][x + 1], x + 1, y);

      const px = x * PX_PER_TILE;
      const py = y * PX_PER_TILE;
      const s = PX_PER_TILE;
      const rTL = !nUp && !nLt ? cornerRadius : 0;
      const rTR = !nUp && !nRt ? cornerRadius : 0;
      const rBR = !nDn && !nRt ? cornerRadius : 0;
      const rBL = !nDn && !nLt ? cornerRadius : 0;

      mctx.beginPath();
      mctx.moveTo(px + rTL, py);
      mctx.lineTo(px + s - rTR, py);
      if (rTR > 0) mctx.quadraticCurveTo(px + s, py, px + s, py + rTR);
      mctx.lineTo(px + s, py + s - rBR);
      if (rBR > 0) mctx.quadraticCurveTo(px + s, py + s, px + s - rBR, py + s);
      mctx.lineTo(px + rBL, py + s);
      if (rBL > 0) mctx.quadraticCurveTo(px, py + s, px, py + s - rBL);
      mctx.lineTo(px, py + rTL);
      if (rTL > 0) mctx.quadraticCurveTo(px, py, px + rTL, py);
      mctx.closePath();
      mctx.fill();
    }
  }

  // 2. Apply gentle organic feathering when requested
  const fillCanvas = document.createElement('canvas');
  fillCanvas.width = maskCanvas.width;
  fillCanvas.height = maskCanvas.height;
  const fctx = fillCanvas.getContext('2d');
  if (!fctx) return;

  if (featherPx > 0) {
    fctx.filter = `blur(${featherPx}px)`;
    fctx.drawImage(maskCanvas, 0, 0);
    fctx.filter = 'none';
  } else {
    fctx.drawImage(maskCanvas, 0, 0);
  }
  fctx.globalCompositeOperation = 'source-in';
  fctx.fillStyle = pattern;
  fctx.fillRect(0, 0, fillCanvas.width, fillCanvas.height);

  // Optional soft rim/bevel stroke under the layer
  if (edgeStrokeColor && edgeStrokeWidth > 0) {
    ctx.save();
    ctx.filter = `blur(${Math.max(1, edgeStrokeWidth * 0.6)}px)`;
    ctx.globalAlpha = 0.42;
    const rimCanvas = document.createElement('canvas');
    rimCanvas.width = maskCanvas.width;
    rimCanvas.height = maskCanvas.height;
    const rctx = rimCanvas.getContext('2d');
    if (rctx) {
      rctx.drawImage(maskCanvas, 0, 0);
      rctx.globalCompositeOperation = 'source-in';
      rctx.fillStyle = edgeStrokeColor;
      rctx.fillRect(0, 0, rimCanvas.width, rimCanvas.height);
      ctx.drawImage(rimCanvas, 0, edgeStrokeWidth * 0.45);
    }
    ctx.restore();
  }

  ctx.drawImage(fillCanvas, 0, 0);
}

/**
 * Renders 2.5D earthen shoreline banks, overhanging grass lips, continuous seamless water,
 * gentle shore foam, and a companion animated water shimmer canvas.
 */
function paintWaterAndShorelines(
  ctx: CanvasRenderingContext2D,
  zone: ZoneDef,
  waterPat1: CanvasPattern | null,
  waterPat2: CanvasPattern | null
): HTMLCanvasElement | null {
  const { cols, rows } = zone;
  let hasWater = false;
  for (let y = 0; y < rows && !hasWater; y++) {
    for (let x = 0; x < cols; x++) {
      if (isWaterOrOverWater(zone, x, y)) {
        hasWater = true;
        break;
      }
    }
  }
  if (!hasWater || !waterPat1) return null;

  const cw = cols * PX_PER_TILE;
  const ch = rows * PX_PER_TILE;

  // Build rounded water body mask
  const maskCanvas = document.createElement('canvas');
  maskCanvas.width = cw;
  maskCanvas.height = ch;
  const mctx = maskCanvas.getContext('2d');
  if (!mctx) return null;

  mctx.fillStyle = '#ffffff';
  const r = 11;
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      if (!isWaterOrOverWater(zone, x, y)) continue;
      const nUp = isWaterOrOverWater(zone, x, y - 1);
      const nDn = isWaterOrOverWater(zone, x, y + 1);
      const nLt = isWaterOrOverWater(zone, x - 1, y);
      const nRt = isWaterOrOverWater(zone, x + 1, y);
      const px = x * PX_PER_TILE;
      const py = y * PX_PER_TILE;
      const s = PX_PER_TILE;
      const rTL = !nUp && !nLt ? r : 0;
      const rTR = !nUp && !nRt ? r : 0;
      const rBR = !nDn && !nRt ? r : 0;
      const rBL = !nDn && !nLt ? r : 0;

      mctx.beginPath();
      mctx.moveTo(px + rTL, py);
      mctx.lineTo(px + s - rTR, py);
      if (rTR > 0) mctx.quadraticCurveTo(px + s, py, px + s, py + rTR);
      mctx.lineTo(px + s, py + s - rBR);
      if (rBR > 0) mctx.quadraticCurveTo(px + s, py + s, px + s - rBR, py + s);
      mctx.lineTo(px + rBL, py + s);
      if (rBL > 0) mctx.quadraticCurveTo(px, py + s, px, py + s - rBL);
      mctx.lineTo(px, py + rTL);
      if (rTL > 0) mctx.quadraticCurveTo(px, py, px + rTL, py);
      mctx.closePath();
      mctx.fill();
    }
  }

  // 1. Paint continuous macro seamless water inside mask
  const waterLayer = document.createElement('canvas');
  waterLayer.width = cw;
  waterLayer.height = ch;
  const wctx = waterLayer.getContext('2d');
  if (!wctx) return null;

  wctx.drawImage(maskCanvas, 0, 0);
  wctx.globalCompositeOperation = 'source-in';
  wctx.fillStyle = waterPat1;
  wctx.fillRect(0, 0, cw, ch);

  // Deepen water slightly near center & add subtle soft foam along shoreline edges
  wctx.globalCompositeOperation = 'source-atop';
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      if (!isWaterOrOverWater(zone, x, y)) continue;
      const nUp = isWaterOrOverWater(zone, x, y - 1);
      const nDn = isWaterOrOverWater(zone, x, y + 1);
      const nLt = isWaterOrOverWater(zone, x - 1, y);
      const nRt = isWaterOrOverWater(zone, x + 1, y);
      const px = x * PX_PER_TILE;
      const py = y * PX_PER_TILE;
      const s = PX_PER_TILE;

      // 2.5D earthen cliff bank along North shoreline (Reference Image 1 style!)
      if (!nUp) {
        // Soft water shadow under bank
        const shGrad = wctx.createLinearGradient(0, py + 7, 0, py + 17);
        shGrad.addColorStop(0, 'rgba(12, 42, 66, 0.45)');
        shGrad.addColorStop(1, 'rgba(12, 42, 66, 0)');
        wctx.fillStyle = shGrad;
        wctx.fillRect(px, py + 7, s, 10);

        // Translucent shoreline foam ripple
        wctx.fillStyle = 'rgba(225, 248, 255, 0.45)';
        wctx.fillRect(px + 2, py + 9, s - 4, 2);

        // Layered earthy bank wall
        const bankGrad = wctx.createLinearGradient(0, py, 0, py + 9);
        bankGrad.addColorStop(0, '#8d6b47');
        bankGrad.addColorStop(0.55, '#6e4f32');
        bankGrad.addColorStop(1, '#4c3521');
        wctx.fillStyle = bankGrad;
        wctx.fillRect(px, py, s, 9);

        // Subtle stone/soil striations on bank wall
        wctx.fillStyle = 'rgba(42, 26, 14, 0.25)';
        wctx.fillRect(px + 4, py + 4, 8, 2);
        wctx.fillRect(px + 18, py + 5, 9, 2);

        // Lush overhanging grass lip along top of north bank
        wctx.fillStyle = '#4f8c2b';
        wctx.fillRect(px, py, s, 3);
        wctx.fillStyle = '#3b6d20';
        for (let gx = 0; gx < s; gx += 8) {
          wctx.beginPath();
          wctx.arc(px + gx + 4, py + 3, 3.2, 0, Math.PI);
          wctx.fill();
        }
      }

      // Soft grassy earthen rim on West/East/South edges
      if (!nLt) {
        wctx.fillStyle = 'rgba(225, 248, 255, 0.32)';
        wctx.fillRect(px + 4, py, 2.5, s);
        wctx.fillStyle = '#6e4f32';
        wctx.fillRect(px, py, 4, s);
        wctx.fillStyle = '#4c862a';
        wctx.fillRect(px, py, 2.5, s);
      }
      if (!nRt) {
        wctx.fillStyle = 'rgba(225, 248, 255, 0.32)';
        wctx.fillRect(px + s - 6.5, py, 2.5, s);
        wctx.fillStyle = '#6e4f32';
        wctx.fillRect(px + s - 4, py, 4, s);
        wctx.fillStyle = '#4c862a';
        wctx.fillRect(px + s - 2.5, py, 2.5, s);
      }
      if (!nDn) {
        wctx.fillStyle = 'rgba(225, 248, 255, 0.35)';
        wctx.fillRect(px, py + s - 6, s, 2.5);
        wctx.fillStyle = '#5e432a';
        wctx.fillRect(px, py + s - 3.5, s, 3.5);
        wctx.fillStyle = '#477e28';
        wctx.fillRect(px, py + s - 2, s, 2);
      }
    }
  }

  ctx.drawImage(waterLayer, 0, 0);

  // 2. Build companion Water Shimmer Canvas (WATER_F2 masked strictly to open water interior)
  if (!waterPat2) return null;
  const shimmer = document.createElement('canvas');
  shimmer.width = cw;
  shimmer.height = ch;
  const sctx = shimmer.getContext('2d');
  if (!sctx) return null;
  sctx.fillStyle = '#ffffff';
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      if (!WATER_TILES.has(zone.tiles[y][x])) continue;
      const padTop = !isWaterOrOverWater(zone, x, y - 1) ? 9 : 0;
      const padBot = !isWaterOrOverWater(zone, x, y + 1) ? 4 : 0;
      const padLt = !isWaterOrOverWater(zone, x - 1, y) ? 4 : 0;
      const padRt = !isWaterOrOverWater(zone, x + 1, y) ? 4 : 0;
      sctx.fillRect(
        x * PX_PER_TILE + padLt,
        y * PX_PER_TILE + padTop,
        PX_PER_TILE - padLt - padRt,
        PX_PER_TILE - padTop - padBot
      );
    }
  }
  sctx.globalCompositeOperation = 'source-in';
  sctx.fillStyle = waterPat2;
  sctx.fillRect(0, 0, cw, ch);
  return shimmer;
}

/**
 * Renders Grand T-Piers (PIER_PLANK) and Bridges (BRIDGE) cleanly above the water with
 * cast water shadows, submerged wooden support pilings, continuous macro timber boards, and trim rails.
 */
function paintPiersAndBridges(
  ctx: CanvasRenderingContext2D,
  zone: ZoneDef,
  pierPat: CanvasPattern | null,
  woodPat: CanvasPattern | null
): void {
  const { cols, rows } = zone;
  const s = PX_PER_TILE;

  // 1. Cast shadows & submerged support pilings under pier/bridge tiles
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const tid = zone.tiles[y][x];
      if (!PIER_OR_BRIDGE.has(tid)) continue;
      const px = x * s;
      const py = y * s;
      const nDn = y < rows - 1 && PIER_OR_BRIDGE.has(zone.tiles[y + 1][x]);
      const nRt = x < cols - 1 && PIER_OR_BRIDGE.has(zone.tiles[y][x + 1]);

      // Soft water shadow underneath south & east edge
      if (!nDn) {
        ctx.fillStyle = 'rgba(10, 32, 52, 0.38)';
        ctx.fillRect(px + 2, py + s, s - 2, 10);
        // Dark timber pilings descending into the lake
        ctx.fillStyle = '#3b2618';
        ctx.fillRect(px + 4, py + s - 2, 5, 11);
        ctx.fillRect(px + s - 9, py + s - 2, 5, 11);
        ctx.fillStyle = '#5c3c26';
        ctx.fillRect(px + 5, py + s - 2, 2, 9);
        ctx.fillRect(px + s - 8, py + s - 2, 2, 9);
        // Subtle water ripple ring around each piling base
        ctx.strokeStyle = 'rgba(220, 246, 255, 0.45)';
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.ellipse(px + 6.5, py + s + 8.5, 5, 1.8, 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.ellipse(px + s - 6.5, py + s + 8.5, 5, 1.8, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      if (!nRt) {
        ctx.fillStyle = 'rgba(10, 32, 52, 0.28)';
        ctx.fillRect(px + s, py + 3, 5, s - 2);
      }
    }
  }

  // 2. Continuous macro timber plank deck
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const tid = zone.tiles[y][x];
      if (!PIER_OR_BRIDGE.has(tid)) continue;
      const px = x * s;
      const py = y * s;
      const pat = tid === T.PIER_PLANK ? pierPat : woodPat;
      if (pat) {
        ctx.fillStyle = pat;
        ctx.fillRect(px, py, s, s);
      }

      const nUp = y > 0 && PIER_OR_BRIDGE.has(zone.tiles[y - 1][x]);
      const nDn = y < rows - 1 && PIER_OR_BRIDGE.has(zone.tiles[y + 1][x]);
      const nLt = x > 0 && PIER_OR_BRIDGE.has(zone.tiles[y][x - 1]);
      const nRt = x < cols - 1 && PIER_OR_BRIDGE.has(zone.tiles[y][x + 1]);

      // Architectural timber deck framing beams along open edges
      ctx.fillStyle = tid === T.BRIDGE ? '#5a3920' : '#4a3525';
      if (!nUp && isWaterOrOverWater(zone, x, y - 1)) ctx.fillRect(px, py, s, 3);
      if (!nDn && isWaterOrOverWater(zone, x, y + 1)) ctx.fillRect(px, py + s - 3, s, 3);
      if (!nLt && isWaterOrOverWater(zone, x - 1, y)) {
        ctx.fillRect(px, py, tid === T.BRIDGE ? 5 : 3, s);
        if (tid === T.BRIDGE) {
          ctx.fillStyle = '#8b5e34';
          ctx.fillRect(px + 1, py, 2.5, s);
        }
      }
      if (!nRt && isWaterOrOverWater(zone, x + 1, y)) {
        ctx.fillStyle = tid === T.BRIDGE ? '#5a3920' : '#4a3525';
        ctx.fillRect(px + s - (tid === T.BRIDGE ? 5 : 3), py, tid === T.BRIDGE ? 5 : 3, s);
        if (tid === T.BRIDGE) {
          ctx.fillStyle = '#8b5e34';
          ctx.fillRect(px + s - 3.5, py, 2.5, s);
        }
      }
    }
  }
}

/**
 * Renders an entire ZoneDef's terrain into a seamless 2x HD CanvasTexture (1 draw call!)
 * with world-space macro tiling, feathered biome transitions, 2.5D earthen shorelines,
 * and continuous timber piers/bridges.
 */
export function buildZoneTerrainLayer(scene: Phaser.Scene, zone: ZoneDef): RenderedZoneTerrain {
  const texKey = `terrain_composite_${zone.id}`;
  const shimmerKey = `terrain_shimmer_${zone.id}`;
  if (scene.textures.exists(texKey)) scene.textures.remove(texKey);
  if (scene.textures.exists(shimmerKey)) scene.textures.remove(shimmerKey);

  const tilesetImg = scene.textures.get('tileset').getSourceImage() as HTMLImageElement | HTMLCanvasElement;
  const cw = zone.cols * PX_PER_TILE;
  const ch = zone.rows * PX_PER_TILE;

  const canvasTex = scene.textures.createCanvas(texKey, cw, ch);
  const ctx = canvasTex!.getContext();
  ctx.imageSmoothingEnabled = true;

  // Create continuous seamless world-space macro patterns (3x3 tiles = 48x48 world px per texture repeat!)
  const pat = (tid: number, macroTiles = 3.0) => createMacroPattern(ctx, tilesetImg, tid, macroTiles);

  const grassPat = pat(T.GRASS_A, 3.5);
  const grassFlowerPat = pat(T.GRASS_FLOWER, 3.0);
  const forestGrassPat = pat(T.FOREST_GRASS, 3.2);
  const forestLeavesPat = pat(T.FOREST_LEAVES, 2.8);
  const forestPathPat = pat(T.FOREST_PATH, 2.5);
  const dirtPat = pat(T.DIRT_PATH, 3.0);
  const farmEdgePat = pat(T.FARM_EDGE, 2.5);
  const plazaPat = pat(T.PLAZA_TILE, 2.6);
  const waterPat1 = pat(T.WATER_F1, 3.8);
  const waterPat2 = pat(T.WATER_F2, 3.8);
  const pierPat = pat(T.PIER_PLANK, 2.5);
  const woodPat = pat(T.WOOD_FLOOR, 2.5);
  const woodWarmPat = pat(T.WOOD_PLANK_WARM, 2.5);
  const parquetPat = pat(T.INN_PARQUET, 2.5);
  const mountainGrassPat = pat(T.MOUNTAIN_GRASS, 3.2);
  const mountainRockPat = pat(T.MOUNTAIN_ROCK, 3.0);
  const snowPat = pat(T.SNOW_GROUND, 3.5);
  const dungFloorPat = pat(T.DUNGEON_FLOOR, 2.5);
  const dungMossPat = pat(T.DUNGEON_MOSS, 2.5);
  const fDungFloorPat = pat(T.FOREST_DUNG_FLOOR, 2.5);
  const fDungMossPat = pat(T.FOREST_DUNG_MOSS, 2.5);
  const soilUntilledPat = pat(T.SOIL_UNTILLED, 2.5);

  // Layer 0: Seamless Base Ground Fill depending on zone type
  const baseFill =
    zone.id === 'farm'
      ? grassPat
      : zone.id === 'wild_forest'
        ? forestGrassPat
        : zone.id === 'highland_peaks'
          ? mountainGrassPat
          : zone.id === 'house'
            ? woodPat
            : zone.id === 'inn'
              ? parquetPat
              : zone.id.startsWith('forest_dungeon')
                ? fDungFloorPat
                : dungFloorPat;
  if (baseFill) {
    ctx.fillStyle = baseFill;
    ctx.fillRect(0, 0, cw, ch);
  }

  // Layer 1: Organic Feathered Biome Patches (zero sharp 90° edges!)
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.GRASS_A || t === T.GRASS_B, grassPat, 10, 4);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.GRASS_FLOWER, grassFlowerPat, 14, 7);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.FOREST_GRASS, forestGrassPat, 14, 7);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.FOREST_LEAVES, forestLeavesPat, 14, 6);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.MOUNTAIN_GRASS, mountainGrassPat, 12, 5);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.MOUNTAIN_ROCK, mountainRockPat, 12, 5);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.SNOW_GROUND, snowPat, 14, 6);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.DUNGEON_FLOOR, dungFloorPat, 6, 2);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.DUNGEON_MOSS, dungMossPat, 12, 5);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.FOREST_DUNG_FLOOR, fDungFloorPat, 8, 3);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.FOREST_DUNG_MOSS, fDungMossPat, 12, 5);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.WOOD_FLOOR, woodPat, 2, 0);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.WOOD_PLANK_WARM, woodWarmPat, 4, 2);
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.INN_PARQUET, parquetPat, 2, 0);

  // Layer 2: Organic Rounded Dirt Paths, Forest Trails & Farm Plot Untilled Garden Earth
  paintOrganicMaskLayer(ctx, zone, (t) => t === T.FARM_EDGE, farmEdgePat, 12, 5);
  paintOrganicMaskLayer(
    ctx,
    zone,
    (t) => t === T.DIRT_PATH,
    dirtPat,
    12,
    4,
    '#5e4a2c',
    3
  );
  paintOrganicMaskLayer(
    ctx,
    zone,
    (t) => t === T.FOREST_PATH,
    forestPathPat,
    12,
    5,
    '#3d3221',
    3
  );
  paintOrganicMaskLayer(
    ctx,
    zone,
    (t) => t === T.SOIL_UNTILLED || t === T.SOIL_TILLED || t === T.SOIL_WATERED,
    soilUntilledPat,
    12,
    5,
    '#6b5134',
    3
  );

  // Layer 3: Architectural Cobblestone Plaza with clean bevel & curb shadow
  paintOrganicMaskLayer(
    ctx,
    zone,
    (t) => t === T.PLAZA_TILE || t === T.STONE_CURB,
    plazaPat,
    10,
    1,
    '#2c343d',
    4
  );

  // Layer 4: Continuous Seamless Water & 2.5D Earthen Shoreline Banks
  const shimmerCanvas = paintWaterAndShorelines(ctx, zone, waterPat1, waterPat2);

  // Layer 5: Timber Piers & Bridges floating cleanly over water
  paintPiersAndBridges(ctx, zone, pierPat, woodPat);

  // Layer 6: Exact 1x1 Structured Tiles (Walls, Curbs, Fences, Hedges, Portals, Indoor Fixtures)
  const EXACT_TILES = new Set<number>([
    T.STONE_WALL,
    T.DUNGEON_WALL,
    T.FOREST_DUNG_WALL,
    T.MOUNTAIN_CLIFF,
    T.HOT_SPRING,
    T.BOSS_FLOOR,
    T.FENCE,
    T.HEDGE,
    T.PORTAL,
    T.FOREST_PORTAL,
    T.PURPLE_PORTAL,
    T.BARRIER,
    T.PEAK_STAIRS,
    T.CARPET,
    T.RUG_EMERALD_GOLD,
    T.WOVEN_RUG,
    T.DOORMAT_COZY,
    T.KITCHEN_TILE,
    T.WALL_TOP_TRIM,
    T.WALL_WAINSCOT,
    T.WALL_WINDOW_SUN,
    T.WALL_HEARTH_STONE,
    T.HEARTH_SLAB,
    T.WALL_PARTITION
  ]);

  for (let y = 0; y < zone.rows; y++) {
    for (let x = 0; x < zone.cols; x++) {
      const tid = zone.tiles[y][x];
      if (tid === T.STONE_CURB) {
        // Subtle architectural stone border trim on plaza edges
        ctx.fillStyle = 'rgba(65, 76, 88, 0.35)';
        ctx.fillRect(x * PX_PER_TILE, y * PX_PER_TILE, PX_PER_TILE, PX_PER_TILE);
        ctx.strokeStyle = 'rgba(220, 228, 236, 0.45)';
        ctx.lineWidth = 2;
        ctx.strokeRect(x * PX_PER_TILE + 2, y * PX_PER_TILE + 2, PX_PER_TILE - 4, PX_PER_TILE - 4);
        continue;
      }
      if (!EXACT_TILES.has(tid)) continue;
      if (tid === T.FENCE || tid === T.HEDGE) {
        // Soft ground shadow beneath hedges and wooden fences
        ctx.fillStyle = 'rgba(18, 32, 16, 0.28)';
        ctx.fillRect(x * PX_PER_TILE + 2, y * PX_PER_TILE + PX_PER_TILE - 5, PX_PER_TILE - 4, 7);
      }
      drawTileExact(ctx, tilesetImg, tid, x, y);
    }
  }

  canvasTex!.refresh();
  scene.textures.get(texKey).setFilter(Phaser.Textures.FilterMode.LINEAR);

  const baseImage = scene.add
    .image(0, 0, texKey)
    .setOrigin(0, 0)
    .setScale(TILE_SIZE / PX_PER_TILE)
    .setDepth(DEPTH_TERRAIN);

  let waterShimmerImage: Phaser.GameObjects.Image | null = null;
  if (shimmerCanvas) {
    const shTex = scene.textures.createCanvas(shimmerKey, cw, ch);
    shTex!.getContext().drawImage(shimmerCanvas, 0, 0);
    shTex!.refresh();
    scene.textures.get(shimmerKey).setFilter(Phaser.Textures.FilterMode.LINEAR);
    waterShimmerImage = scene.add
      .image(0, 0, shimmerKey)
      .setOrigin(0, 0)
      .setScale(TILE_SIZE / PX_PER_TILE)
      .setAlpha(0)
      .setDepth(DEPTH_TERRAIN + 0.15);
  }

  return {
    baseImage,
    waterShimmerImage,
    destroy: () => {
      baseImage.destroy();
      waterShimmerImage?.destroy();
      if (scene.textures.exists(texKey)) scene.textures.remove(texKey);
      if (scene.textures.exists(shimmerKey)) scene.textures.remove(shimmerKey);
    }
  };
}

/**
 * Generates smooth 2.5D HD harbor decor textures (lotus lilypads, twin lilypads, reeds, mooring bollards)
 * so Danau Selatan matches the 2.5D HD rowboat & boathouse with zero jarring 16px pixel blocks.
 */
export function ensureHdHarborDetailTextures(scene: Phaser.Scene): void {
  const make = (key: string, w: number, h: number, draw: (ctx: CanvasRenderingContext2D) => void) => {
    if (scene.textures.exists(key)) return;
    const tex = scene.textures.createCanvas(key, w, h);
    if (!tex) return;
    const ctx = tex.getContext();
    ctx.clearRect(0, 0, w, h);
    draw(ctx);
    tex.refresh();
    scene.textures.get(key).setFilter(Phaser.Textures.FilterMode.LINEAR);
  };

  // 1. Mooring wooden bollard with coiled rope
  make('hd_pier_bollard', 64, 64, (ctx) => {
    ctx.fillStyle = 'rgba(15, 25, 35, 0.35)';
    ctx.beginPath();
    ctx.ellipse(32, 50, 14, 6, 0, 0, Math.PI * 2);
    ctx.fill();
    // Wooden post
    const g = ctx.createLinearGradient(20, 0, 44, 0);
    g.addColorStop(0, '#5a3a22');
    g.addColorStop(0.5, '#8c5e38');
    g.addColorStop(1, '#472c18');
    ctx.fillStyle = g;
    ctx.strokeStyle = '#26170d';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.roundRect(22, 18, 20, 32, 6);
    ctx.fill();
    ctx.stroke();
    // Top cap
    ctx.fillStyle = '#a8764b';
    ctx.beginPath();
    ctx.ellipse(32, 19, 10, 4.5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Rope coils
    ctx.strokeStyle = '#d4b47c';
    ctx.lineWidth = 4;
    for (const ry of [31, 37, 43]) {
      ctx.beginPath();
      ctx.ellipse(32, ry, 11.5, 3.2, 0, 0, Math.PI);
      ctx.stroke();
    }
  });

  // 2. Pink Lotus Lilypad
  make('hd_lotus_pad', 64, 64, (ctx) => {
    ctx.fillStyle = 'rgba(12, 46, 62, 0.32)';
    ctx.beginPath();
    ctx.ellipse(32, 38, 22, 13, 0, 0, Math.PI * 2);
    ctx.fill();
    // Lilypad leaf with notch
    const lg = ctx.createRadialGradient(28, 30, 4, 32, 34, 24);
    lg.addColorStop(0, '#6bb847');
    lg.addColorStop(1, '#2f6b24');
    ctx.fillStyle = lg;
    ctx.strokeStyle = '#1b4014';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(32, 34);
    ctx.arc(32, 34, 21, 0.35, Math.PI * 2 - 0.15);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Pink lotus flower petals
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      ctx.save();
      ctx.translate(31 + Math.cos(a) * 5, 29 + Math.sin(a) * 3.5);
      ctx.rotate(a);
      ctx.fillStyle = i % 2 === 0 ? '#f8a5c2' : '#f78fb3';
      ctx.strokeStyle = '#8e3a59';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.ellipse(0, 0, 6.5, 3.2, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
    ctx.fillStyle = '#ffe066';
    ctx.beginPath();
    ctx.arc(31, 29, 3.2, 0, Math.PI * 2);
    ctx.fill();
  });

  // 3. Twin Green Lilypads
  make('hd_twin_pads', 64, 64, (ctx) => {
    const drawPad = (cx: number, cy: number, rad: number, notch: number) => {
      ctx.fillStyle = 'rgba(12, 46, 62, 0.28)';
      ctx.beginPath();
      ctx.ellipse(cx, cy + 3, rad, rad * 0.65, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#4e9c35';
      ctx.strokeStyle = '#1f4716';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, rad, notch + 0.35, notch + Math.PI * 2 - 0.2);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    };
    drawPad(23, 30, 15, 0.2);
    drawPad(43, 38, 12, 2.5);
  });

  // 4. Lake Cattail Reeds
  make('hd_lake_reeds', 64, 64, (ctx) => {
    ctx.strokeStyle = '#2d6322';
    ctx.lineWidth = 3.2;
    ctx.lineCap = 'round';
    const stalks: Array<[number, number, number, number]> = [
      [20, 54, 16, 18],
      [28, 56, 26, 12],
      [36, 55, 40, 15],
      [44, 54, 50, 22]
    ];
    for (const [x0, y0, x1, y1] of stalks) {
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.quadraticCurveTo((x0 + x1) / 2 - 3, (y0 + y1) / 2, x1, y1);
      ctx.stroke();
    }
    // Cattail heads
    ctx.fillStyle = '#5c381f';
    ctx.strokeStyle = '#2b190d';
    ctx.lineWidth = 1.6;
    for (const [cx, cy] of [[26, 17], [39, 20]]) {
      ctx.beginPath();
      ctx.roundRect(cx - 3.5, cy - 8, 7, 15, 3.5);
      ctx.fill();
      ctx.stroke();
    }
  });
}

/**
 * Builds crisp rounded 2.5D HD tilled & watered farm soil mound textures from tileset_hd.png
 * so every hoed or watered plot stands out clearly on top of the light untilled garden earth.
 */
export function ensureHdFarmSoilTextures(scene: Phaser.Scene): void {
  const tilesetImg = scene.textures.get('tileset').getSourceImage() as HTMLImageElement | HTMLCanvasElement;
  const makeSoil = (key: string, tileId: number, rimColor: string, innerShade: string) => {
    if (scene.textures.exists(key)) return;
    const tex = scene.textures.createCanvas(key, 64, 64);
    if (!tex) return;
    const ctx = tex.getContext();
    ctx.clearRect(0, 0, 64, 64);

    // Subtle soft ground shadow behind raised mound
    ctx.fillStyle = 'rgba(38, 22, 10, 0.34)';
    ctx.beginPath();
    ctx.roundRect(3, 5, 58, 56, 11);
    ctx.fill();

    // Rounded clipped furrowed HD soil texture
    ctx.save();
    ctx.beginPath();
    ctx.roundRect(4, 4, 56, 56, 10);
    ctx.clip();
    const sx = (tileId % TILESET_COLS) * SRC_TILE_PX;
    const sy = Math.floor(tileId / TILESET_COLS) * SRC_TILE_PX;
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(tilesetImg, sx, sy, SRC_TILE_PX, SRC_TILE_PX, 2, 2, 60, 60);
    // Subtle top-left bevel highlight & bottom inner shadow for 2.5D mound depth
    const grad = ctx.createLinearGradient(0, 4, 0, 60);
    grad.addColorStop(0, 'rgba(255, 240, 210, 0.14)');
    grad.addColorStop(0.6, 'rgba(0, 0, 0, 0)');
    grad.addColorStop(1, innerShade);
    ctx.fillStyle = grad;
    ctx.fillRect(4, 4, 56, 56);
    ctx.restore();

    // Crisp organic soil border rim
    ctx.strokeStyle = rimColor;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.roundRect(4.5, 4.5, 55, 55, 10);
    ctx.stroke();

    tex.refresh();
    scene.textures.get(key).setFilter(Phaser.Textures.FilterMode.LINEAR);
  };

  makeSoil('hd_soil_tilled', T.SOIL_TILLED, '#3e2514', 'rgba(28, 14, 6, 0.28)');
  makeSoil('hd_soil_watered', T.SOIL_WATERED, '#23140b', 'rgba(10, 18, 28, 0.36)');
}
