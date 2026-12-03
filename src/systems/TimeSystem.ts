import { SaveState, Season, Weather } from '../types/game';
import { applyFaintPenalty, processMorningShipping, SHIPPING_PAYOUT_MINUTE } from './EconomySystem';
import { advanceFarmDay } from './FarmingSystem';
import { gainSkillExp, getDerivedStats } from './SkillSystem';

export const SEASONS: Season[] = ['spring', 'summer', 'autumn', 'winter'];
export const DAYS_PER_SEASON = 10;
export const SEASON_LABELS: Record<Season, string> = {
  spring: 'Semi',
  summer: 'Panas',
  autumn: 'Gugur',
  winter: 'Dingin'
};
export const WEATHER_LABELS: Record<Weather, string> = {
  sunny: 'Cerah',
  rainy: 'Hujan',
  windy: 'Berangin'
};

export function rollWeather(season: Season, rng: () => number = Math.random): Weather {
  const r = rng();
  const rainChance = season === 'summer' ? 0.3 : season === 'winter' ? 0.15 : 0.25;
  if (r < rainChance) return 'rainy';
  if (r < rainChance + 0.15) return 'windy';
  return 'sunny';
}

export function formatGameClock(minutesOfDay: number): string {
  const norm = ((Math.floor(minutesOfDay) % 1440) + 1440) % 1440;
  const hh = Math.floor(norm / 60);
  const mm = norm % 60;
  return `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
}

export interface TimeTickEvents {
  shippingPaidGold: number;
  lateNightWarning: boolean;
  exhaustionFainted: boolean;
}

/**
 * PRD 3.5: 1 real minute = 1 in-game hour (1 real second = 1 in-game minute).
 */
export function advanceInGameTime(
  state: SaveState,
  realDeltaSec: number,
  isPaused: boolean
): TimeTickEvents {
  const events: TimeTickEvents = {
    shippingPaidGold: 0,
    lateNightWarning: false,
    exhaustionFainted: false
  };
  if (isPaused || realDeltaSec <= 0) return events;

  // Update active cooking buffs
  for (let i = state.player.activeBuffs.length - 1; i >= 0; i--) {
    state.player.activeBuffs[i].remainingSec -= realDeltaSec;
    if (state.player.activeBuffs[i].remainingSec <= 0) {
      state.player.activeBuffs.splice(i, 1);
    }
  }

  const prevMin = state.time.minutesOfDay;
  state.time.minutesOfDay += realDeltaSec;

  if (prevMin < SHIPPING_PAYOUT_MINUTE && state.time.minutesOfDay >= SHIPPING_PAYOUT_MINUTE) {
    events.shippingPaidGold = processMorningShipping(state);
  }

  if (prevMin < 23 * 60 && state.time.minutesOfDay >= 23 * 60) {
    events.lateNightWarning = true;
  }

  // Past 02:00 AM (26:00 = 1560 min) triggers exhaustion fainting
  if (state.time.minutesOfDay >= 26 * 60) {
    events.exhaustionFainted = true;
  }

  return events;
}

export interface NewDayResult {
  day: number;
  season: Season;
  weather: Weather;
  shippingPaidGold: number;
  clinicFeeGold: number;
}

export function transitionToNextDay(
  state: SaveState,
  options: { fainted: boolean; rng?: () => number }
): NewDayResult {
  const rng = options.rng ?? Math.random;

  state.time.day += 1;
  if (state.time.day > DAYS_PER_SEASON) {
    state.time.day = 1;
    const idx = SEASONS.indexOf(state.time.season);
    state.time.season = SEASONS[(idx + 1) % SEASONS.length];
  }

  state.time.weather = rollWeather(state.time.season, rng);
  advanceFarmDay(state.farmTiles, state.time.season, state.time.weather);

  // PRD 4.3: Items dropped on the ground persist until day change
  state.worldDrops = [];
  // Dungeon monster gates & ores respawn each new day; reset daily ranch livestock gifts & town requests
  state.clearedRooms = [];
  state.ranchClaimedDay = {};
  state.dailyQuests = undefined;
  if (state.npcRelations) {
    for (const rel of Object.values(state.npcRelations)) {
      rel.talkedToday = false;
      rel.giftedToday = false;
      rel.specialUsedToday = false;
    }
  }

  let clinicFeeGold = 0;
  let shippingPaidGold = 0;

  if (options.fainted) {
    clinicFeeGold = applyFaintPenalty(state);
    state.time.minutesOfDay = 8 * 60; // Wake up at 08:00 AM at clinic/home
    const derived = getDerivedStats(state);
    state.player.hp = Math.round(derived.maxHp * 0.65);
    state.player.rp = Math.round(derived.maxRp * 0.5);
    shippingPaidGold = processMorningShipping(state);
  } else {
    state.time.minutesOfDay = 6 * 60; // Wake up fresh at 06:00 AM
    gainSkillExp(state.player, 'sleeping', 12);
    const derived = getDerivedStats(state);
    state.player.hp = derived.maxHp;
    state.player.rp = derived.maxRp;
  }

  return {
    day: state.time.day,
    season: state.time.season,
    weather: state.time.weather,
    shippingPaidGold,
    clinicFeeGold
  };
}
