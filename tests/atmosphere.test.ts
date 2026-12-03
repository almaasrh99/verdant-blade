import { describe, expect, it } from 'vitest';
import { computeAtmosphereSnapshot, getWindProfile } from '../src/world/AtmosphereMath';

describe('24-Hour Lighting, Directional Sun Shadows, Clouds & Wind Atmosphere', () => {
  it('computes directional sun shadows slanting West in morning, centered at noon, and East in late afternoon', () => {
    const morning = computeAtmosphereSnapshot(7 * 60, 'sunny', 'farm');
    const noon = computeAtmosphereSnapshot(12 * 60, 'sunny', 'farm');
    const afternoon = computeAtmosphereSnapshot(17 * 60, 'sunny', 'farm');

    expect(morning.sunShadow.offsetX).toBeLessThan(-2);
    expect(Math.abs(noon.sunShadow.offsetX)).toBeLessThan(0.5);
    expect(afternoon.sunShadow.offsetX).toBeGreaterThan(2);

    // Midday shadows are shorter than low-angle morning/afternoon shadows
    expect(morning.sunShadow.scaleX).toBeGreaterThan(noon.sunShadow.scaleX);
    expect(afternoon.sunShadow.scaleX).toBeGreaterThan(noon.sunShadow.scaleX);
    expect(noon.skyAlpha).toBe(0);
    expect(noon.lanternIntensity).toBe(0);
    expect(noon.fireflyActivity).toBe(0);
  });

  it('activates rich night lighting, lanterns, fireflies, stars, and hero aura after dusk', () => {
    const dusk = computeAtmosphereSnapshot(17 * 60 + 45, 'sunny', 'farm');
    const night = computeAtmosphereSnapshot(21 * 60, 'sunny', 'farm');

    expect(dusk.skyAlpha).toBeGreaterThan(0.15);
    expect(dusk.lanternIntensity).toBeGreaterThan(0);

    expect(night.skyAlpha).toBeGreaterThanOrEqual(0.45);
    expect(night.lanternIntensity).toBe(1);
    expect(night.fireflyActivity).toBe(1);
    expect(night.starVisibility).toBe(1);
    expect(night.heroLightIntensity).toBeGreaterThan(0.5);
    expect(night.cloudShadowAlpha).toBeGreaterThan(0);
  });

  it('scales wind, drifting clouds, rain overcast & shelter lights accurately across weather and zones', () => {
    const calmWind = getWindProfile('sunny', 'farm');
    const strongWind = getWindProfile('windy', 'farm');
    expect(strongWind.speedX).toBeGreaterThan(calmWind.speedX);
    expect(strongWind.treeSwayDeg).toBeGreaterThan(calmWind.treeSwayDeg);

    const rainyNoon = computeAtmosphereSnapshot(12 * 60, 'rainy', 'farm');
    expect(rainyNoon.skyAlpha).toBeGreaterThan(0.1);
    expect(rainyNoon.lanternIntensity).toBeGreaterThanOrEqual(0.5);
    expect(rainyNoon.fireflyActivity).toBe(0);
    expect(rainyNoon.starVisibility).toBe(0);

    const indoorInnNight = computeAtmosphereSnapshot(22 * 60, 'rainy', 'inn');
    expect(indoorInnNight.skyAlpha).toBeLessThanOrEqual(0.25);
    expect(indoorInnNight.lanternIntensity).toBeGreaterThan(0.8);
    expect(indoorInnNight.cloudShadowAlpha).toBe(0);
    expect(indoorInnNight.wind.speedX).toBe(0);
  });
});
