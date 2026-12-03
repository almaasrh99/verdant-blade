import { Weather, ZoneId } from '../types/game';

export interface SunShadowSpec {
  offsetX: number;
  offsetY: number;
  scaleX: number;
  alpha: number;
}

export interface WindProfile {
  speedX: number;
  speedY: number;
  treeSwayDeg: number;
  gustFreq: number;
  ribbonRate: number;
}

export interface AtmosphereSnapshot {
  normMinutes: number;
  skyColor: number;
  skyAlpha: number;
  sunShadow: SunShadowSpec;
  lanternIntensity: number;
  heroLightIntensity: number;
  fireflyActivity: number;
  starVisibility: number;
  cloudShadowAlpha: number;
  cloudWispAlpha: number;
  cloudWispColor: number;
  wind: WindProfile;
}

function clamp01(v: number): number {
  return Math.max(0, Math.min(1, v));
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * clamp01(t);
}

export function lerpColor(c1: number, c2: number, t: number): number {
  const k = clamp01(t);
  const r1 = (c1 >> 16) & 0xff;
  const g1 = (c1 >> 8) & 0xff;
  const b1 = c1 & 0xff;
  const r2 = (c2 >> 16) & 0xff;
  const g2 = (c2 >> 8) & 0xff;
  const b2 = c2 & 0xff;
  const r = Math.round(r1 + (r2 - r1) * k);
  const g = Math.round(g1 + (g2 - g1) * k);
  const b = Math.round(b1 + (b2 - b1) * k);
  return (r << 16) | (g << 8) | b;
}

function normalizeMinutes(minutesOfDay: number): number {
  return ((minutesOfDay % 1440) + 1440) % 1440;
}

function computeNightFactor(m: number): number {
  if (m >= 1170 || m < 300) return 1; // 19:30 .. 05:00
  if (m >= 1050 && m < 1170) return (m - 1050) / 120; // 17:30 .. 19:30
  if (m >= 300 && m < 405) return 1 - (m - 300) / 105; // 05:00 .. 06:45
  return 0;
}

export function isOutdoorZone(zoneId: ZoneId): boolean {
  return zoneId === 'farm' || zoneId === 'wild_forest' || zoneId === 'highland_peaks';
}

function computeSkyOverlay(
  m: number,
  weather: Weather,
  zoneId: ZoneId
): { skyColor: number; skyAlpha: number } {
  if (zoneId === 'house' || zoneId === 'inn') {
    const night = computeNightFactor(m);
    const rainTone = weather === 'rainy' ? 0.05 : 0;
    return {
      skyColor: weather === 'rainy' && night < 0.4 ? 0x202d44 : 0x160f1e,
      skyAlpha: Number((night * 0.16 + rainTone).toFixed(3))
    };
  }

  if (!isOutdoorZone(zoneId)) {
    if (zoneId.startsWith('forest_dungeon_')) {
      return {
        skyColor: 0x091914,
        skyAlpha: zoneId === 'forest_dungeon_boss' ? 0.25 : 0.19
      };
    }
    return {
      skyColor: 0x08101f,
      skyAlpha: zoneId === 'dungeon_boss' ? 0.24 : 0.18
    };
  }

  // Outdoor continuous 24h lighting curve
  const nightColor = 0x0a1433;
  const nightAlpha = weather === 'rainy' ? 0.54 : 0.48;
  let color = nightColor;
  let alpha = 0;

  if (m < 300) {
    color = nightColor;
    alpha = nightAlpha;
  } else if (m < 390) {
    // 05:00 -> 06:30: night indigo warms to rose-peach dawn
    const t = (m - 300) / 90;
    color = lerpColor(nightColor, weather === 'rainy' ? 0x3b4d6b : 0xff9b6a, t);
    alpha = lerp(nightAlpha, weather === 'rainy' ? 0.22 : 0.14, t);
  } else if (m < 465) {
    // 06:30 -> 07:45: dawn clears into bright morning
    const t = (m - 390) / 75;
    color = lerpColor(weather === 'rainy' ? 0x3b4d6b : 0xffbe7d, weather === 'rainy' ? 0x2b4160 : 0xfff0c2, t);
    alpha = lerp(weather === 'rainy' ? 0.22 : 0.14, weather === 'rainy' ? 0.16 : 0, t);
  } else if (m < 945) {
    // 07:45 -> 15:45: daytime
    if (weather === 'rainy') {
      color = 0x2b4160;
      alpha = 0.16;
    } else if (zoneId === 'wild_forest') {
      color = 0x163d26;
      alpha = 0.07;
    } else if (zoneId === 'highland_peaks') {
      color = 0xcfe8ff;
      alpha = weather === 'windy' ? 0.05 : 0.03;
    } else {
      color = 0xdbeafe;
      alpha = weather === 'windy' ? 0.03 : 0;
    }
  } else if (m < 1065) {
    // 15:45 -> 17:45: warm sunset golden hour
    const t = (m - 945) / 120;
    const baseCol = weather === 'rainy' ? 0x2b4160 : 0xf69049;
    const targetCol = weather === 'rainy' ? 0x3c4366 : 0xe06b42;
    color = lerpColor(baseCol, targetCol, t);
    alpha = lerp(weather === 'rainy' ? 0.16 : 0, weather === 'rainy' ? 0.25 : 0.22, t);
  } else if (m < 1160) {
    // 17:45 -> 19:20: dusk purple into deep night indigo
    const t = (m - 1065) / 95;
    const duskCol = weather === 'rainy' ? 0x3c4366 : 0x5c3663;
    const startCol = lerpColor(weather === 'rainy' ? 0x3c4366 : 0xe06b42, duskCol, Math.min(1, t * 2));
    color = lerpColor(startCol, nightColor, Math.max(0, (t - 0.25) / 0.75));
    alpha = lerp(weather === 'rainy' ? 0.25 : 0.22, nightAlpha, t);
  } else {
    color = nightColor;
    alpha = nightAlpha;
  }

  return { skyColor: color, skyAlpha: Number(alpha.toFixed(3)) };
}

function computeSunShadow(m: number, weather: Weather, zoneId: ZoneId): SunShadowSpec {
  if (!isOutdoorZone(zoneId)) {
    return { offsetX: 0, offsetY: 0.5, scaleX: 1.0, alpha: 0.28 };
  }

  // Daytime sun traversal 05:30 (330) .. 18:45 (1125)
  if (m >= 330 && m <= 1125) {
    const p = (m - 330) / (1125 - 330);
    const arc = Math.sin(p * Math.PI);
    const rainMute = weather === 'rainy' ? 0.65 : 1.0;
    const canopyMute = zoneId === 'wild_forest' ? 0.88 : 1.0;
    const edgeFade = Math.min(1, arc * 2.4);
    const baseAlpha = lerp(0.24, 0.34 * rainMute * canopyMute, edgeFade);
    const maxOffset = weather === 'rainy' ? 2.5 : 6.0;
    return {
      offsetX: Number(lerp(-maxOffset, maxOffset, p).toFixed(2)),
      offsetY: Number((1.4 - arc * 0.6).toFixed(2)),
      scaleX: Number((1.34 - arc * 0.36).toFixed(2)),
      alpha: Number(baseAlpha.toFixed(3))
    };
  }

  // Night / moonlight subtle grounded contact shadow
  return {
    offsetX: 0,
    offsetY: 0.5,
    scaleX: 0.92,
    alpha: weather === 'rainy' ? 0.18 : 0.24
  };
}

export function getWindProfile(weather: Weather, zoneId: ZoneId): WindProfile {
  if (!isOutdoorZone(zoneId)) {
    return { speedX: 0, speedY: 0, treeSwayDeg: 0, gustFreq: 0, ribbonRate: 0 };
  }
  const base: WindProfile =
    weather === 'windy'
      ? { speedX: 30, speedY: 4.0, treeSwayDeg: 4.8, gustFreq: 1.15, ribbonRate: 1.0 }
      : weather === 'rainy'
        ? { speedX: 21, speedY: 5.5, treeSwayDeg: 3.4, gustFreq: 0.9, ribbonRate: 0.25 }
        : { speedX: 11, speedY: 1.8, treeSwayDeg: 1.9, gustFreq: 0.55, ribbonRate: 0.35 };

  if (zoneId === 'highland_peaks') {
    return {
      speedX: Number((base.speedX * 1.35).toFixed(2)),
      speedY: Number((base.speedY * 1.15).toFixed(2)),
      treeSwayDeg: Number((base.treeSwayDeg * 1.2).toFixed(2)),
      gustFreq: Number((base.gustFreq * 1.2).toFixed(2)),
      ribbonRate: Number(Math.min(1.2, base.ribbonRate * 1.35).toFixed(2))
    };
  }
  if (zoneId === 'wild_forest') {
    return {
      speedX: Number((base.speedX * 0.9).toFixed(2)),
      speedY: base.speedY,
      treeSwayDeg: Number((base.treeSwayDeg * 1.15).toFixed(2)),
      gustFreq: base.gustFreq,
      ribbonRate: base.ribbonRate
    };
  }
  return base;
}

export function computeAtmosphereSnapshot(
  minutesOfDay: number,
  weather: Weather,
  zoneId: ZoneId
): AtmosphereSnapshot {
  const m = normalizeMinutes(minutesOfDay);
  const { skyColor, skyAlpha } = computeSkyOverlay(m, weather, zoneId);
  const sunShadow = computeSunShadow(m, weather, zoneId);
  const wind = getWindProfile(weather, zoneId);
  const night = computeNightFactor(m);
  const outdoor = isOutdoorZone(zoneId);

  // Lanterns turn on from 16:45 (1005) .. 19:00 (1140), stay bright until dawn, and glow in rain
  let lanternIntensity = 0;
  if (zoneId === 'house' || zoneId === 'inn') {
    lanternIntensity = 0.65 + night * 0.35;
  } else if (outdoor) {
    if (m >= 1140 || m < 330) lanternIntensity = 1;
    else if (m >= 1005) lanternIntensity = (m - 1005) / 135;
    else if (m >= 330 && m < 405) lanternIntensity = 1 - (m - 330) / 75;
    if (weather === 'rainy') lanternIntensity = Math.max(lanternIntensity, 0.55);
  }

  let heroLightIntensity = 0;
  if (!outdoor && zoneId !== 'house' && zoneId !== 'inn') {
    heroLightIntensity = 0.72;
  } else if (outdoor) {
    const canopyLift = zoneId === 'wild_forest' ? 0.14 : 0;
    heroLightIntensity = clamp01(Math.max(canopyLift, night * 0.85 + (weather === 'rainy' ? 0.25 : 0)));
  } else {
    heroLightIntensity = 0.22 + night * 0.2;
  }

  // Outdoor fireflies emerge from 18:15 (1095) until 05:15 (315), clear/windy nights only
  let fireflyActivity = 0;
  if (outdoor && weather !== 'rainy') {
    if (m >= 1155 || m < 290) fireflyActivity = 1;
    else if (m >= 1095) fireflyActivity = (m - 1095) / 60;
    else if (m >= 290 && m < 345) fireflyActivity = 1 - (m - 290) / 55;
    if (zoneId === 'wild_forest') fireflyActivity = Math.max(fireflyActivity, 0.22);
  }

  let starVisibility = 0;
  if (outdoor && weather !== 'rainy') {
    if (m >= 1185 || m < 290) starVisibility = 1;
    else if (m >= 1125) starVisibility = (m - 1125) / 60;
    else if (m >= 290 && m < 345) starVisibility = 1 - (m - 290) / 55;
  }

  let cloudShadowAlpha = 0;
  let cloudWispAlpha = 0;
  let cloudWispColor = zoneId === 'highland_peaks' ? 0xe6f4ff : 0xffffff;
  if (outdoor) {
    const baseShadow = weather === 'rainy' ? 0.24 : weather === 'windy' ? 0.2 : 0.14;
    cloudShadowAlpha = lerp(baseShadow, 0.06, night);

    const baseWisp = weather === 'rainy' ? 0.22 : weather === 'windy' ? 0.18 : 0.12;
    cloudWispAlpha = lerp(baseWisp, 0.07, night);

    if (night > 0.65) {
      cloudWispColor = zoneId === 'highland_peaks' ? 0x4c6b9e : 0x3b4d7a;
    } else if (m >= 975 && m < 1125 && weather !== 'rainy') {
      cloudWispColor = lerpColor(0xffc99e, 0xd47b8c, (m - 975) / 150);
    } else if (weather === 'rainy') {
      cloudWispColor = 0x7b8da8;
    } else if (m >= 330 && m < 430) {
      cloudWispColor = 0xffd5ad;
    }
  }

  return {
    normMinutes: m,
    skyColor,
    skyAlpha,
    sunShadow,
    lanternIntensity: Number(clamp01(lanternIntensity).toFixed(3)),
    heroLightIntensity: Number(clamp01(heroLightIntensity).toFixed(3)),
    fireflyActivity: Number(clamp01(fireflyActivity).toFixed(3)),
    starVisibility: Number(clamp01(starVisibility).toFixed(3)),
    cloudShadowAlpha: Number(cloudShadowAlpha.toFixed(3)),
    cloudWispAlpha: Number(cloudWispAlpha.toFixed(3)),
    cloudWispColor,
    wind
  };
}
