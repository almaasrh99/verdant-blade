import { describe, expect, it } from 'vitest';
import {
  ANIMAL_FOOT_BOX,
  buildZoneStaticSolids,
  calcYDepth,
  isEntityOccludedByTree,
  isFootBoxBlocked,
  NPC_FOOT_BOX,
  PLAYER_FOOT_BOX,
  sweepMoveWithCollision
} from '../src/world/WorldPhysics';
import { TILE_SIZE, ZONES } from '../src/world/ZoneDefinitions';

describe('Tree Collisions, Canopy Passage & Dynamic Y-Sorting', () => {
  const farm = ZONES.farm;
  const solids = buildZoneStaticSolids(farm, farm.resourceNodes, []);
  const sampleTree = farm.resourceNodes.find((n) => n.id === 'farm_tree_3')!; // tx: 26, ty: 17

  it('prevents player and NPCs from walking or dashing through tree trunks', () => {
    const trunkCenterX = sampleTree.tx * TILE_SIZE + 8;
    const southStartY = (sampleTree.ty + 1) * TILE_SIZE + 6; // below trunk

    // Attempting to walk directly upward into the tree trunk must stop south of trunk y1
    const afterWalkUp = sweepMoveWithCollision(
      trunkCenterX,
      southStartY,
      0,
      -40,
      PLAYER_FOOT_BOX,
      farm,
      solids,
      false
    );
    expect(afterWalkUp.y + PLAYER_FOOT_BOX.topOffset).toBeGreaterThanOrEqual(sampleTree.ty * TILE_SIZE + 15);

    // High-speed 28px dash_slash must NOT tunnel through the trunk from north either
    const northStartY = (sampleTree.ty - 1) * TILE_SIZE + 6;
    const afterDashDown = sweepMoveWithCollision(
      trunkCenterX,
      northStartY,
      0,
      28,
      PLAYER_FOOT_BOX,
      farm,
      solids,
      false
    );
    expect(afterDashDown.y + PLAYER_FOOT_BOX.bottomOffset).toBeLessThanOrEqual(sampleTree.ty * TILE_SIZE + 6);

    // NPC foot hitbox is equally blocked at trunk coordinates
    expect(
      isFootBoxBlocked(trunkCenterX, sampleTree.ty * TILE_SIZE, NPC_FOOT_BOX, farm, solids)
    ).toBe(true);
  });

  it('allows walking smoothly behind the tree canopy with occlusion detection and proper Y-sort', () => {
    const startX = (sampleTree.tx - 2) * TILE_SIZE + 8;
    const behindRowY = (sampleTree.ty - 1) * TILE_SIZE + 8; // center of tile directly behind tree canopy
    const treeWorldX = sampleTree.tx * TILE_SIZE + 8;
    const treeWorldY = sampleTree.ty * TILE_SIZE + 12;

    // Horizontal pass behind the tree foliage does not snag on the trunk below
    const passed = sweepMoveWithCollision(
      startX,
      behindRowY,
      4 * TILE_SIZE,
      0,
      PLAYER_FOOT_BOX,
      farm,
      solids,
      true
    );
    expect(passed.x).toBeGreaterThan((sampleTree.tx + 1) * TILE_SIZE);

    // Standing behind the tree triggers canopy occlusion & sorts depth strictly behind tree
    const behindFootY = behindRowY + PLAYER_FOOT_BOX.bottomOffset;
    expect(isEntityOccludedByTree(treeWorldX, behindRowY, behindFootY, treeWorldX, treeWorldY)).toBe(true);
    expect(calcYDepth(behindFootY)).toBeLessThan(calcYDepth(treeWorldY));

    // Standing in front of the trunk disables canopy occlusion & sorts depth in front of tree
    const frontY = (sampleTree.ty + 1) * TILE_SIZE + 4;
    const frontFootY = frontY + PLAYER_FOOT_BOX.bottomOffset;
    expect(isEntityOccludedByTree(treeWorldX, frontY, frontFootY, treeWorldX, treeWorldY)).toBe(false);
    expect(calcYDepth(frontFootY)).toBeGreaterThan(calcYDepth(treeWorldY));
  });

  it('clears tree collision after chopping down the tree and blocks animals at fences/fountain', () => {
    const remainingNodes = farm.resourceNodes.filter((n) => n.id !== sampleTree.id);
    const clearedSolids = buildZoneStaticSolids(farm, remainingNodes, []);
    const treeX = sampleTree.tx * TILE_SIZE + 8;
    const treeY = sampleTree.ty * TILE_SIZE;

    expect(isFootBoxBlocked(treeX, treeY, PLAYER_FOOT_BOX, farm, clearedSolids)).toBe(false);

    // Fence at ty = 13 (farmOrigin.ty - 1) blocks animals, fountain blocks NPCs, while south boulevard bridge path stays open
    const fountain = farm.townProps!.find((p) => p.kind === 'fountain')!;
    expect(isFootBoxBlocked(8 * TILE_SIZE + 8, 13 * TILE_SIZE, ANIMAL_FOOT_BOX, farm, solids)).toBe(true);
    expect(isFootBoxBlocked(fountain.tx * TILE_SIZE + 8, fountain.ty * TILE_SIZE, NPC_FOOT_BOX, farm, solids)).toBe(true);
    expect(isFootBoxBlocked(38 * TILE_SIZE + 8, 42 * TILE_SIZE, PLAYER_FOOT_BOX, farm, solids)).toBe(false);

    // Slight corner brush past a tree trunk edge slides smoothly instead of dead-stopping
    const trunkLeftEdgeX = sampleTree.tx * TILE_SIZE + 2;
    const slid = sweepMoveWithCollision(
      trunkLeftEdgeX - 2,
      (sampleTree.ty + 1) * TILE_SIZE + 2,
      -4,
      -10,
      PLAYER_FOOT_BOX,
      farm,
      solids,
      true
    );
    expect(slid.y).toBeLessThan((sampleTree.ty + 1) * TILE_SIZE + 2);
  });
});
