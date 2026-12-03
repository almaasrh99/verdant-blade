import { ACTIVE_SKILLS, ITEMS } from '../data/items';
import { MONSTERS } from '../data/monsters';
import { RECIPES } from '../data/recipes';
import {
  calculateCraftingRpCost,
  calculateCraftingSuccessRate,
  findInventoryCount
} from '../systems/CraftingSystem';
import { gameStore } from '../systems/GameState';
import { getDerivedStats, SKILL_METADATA } from '../systems/SkillSystem';
import { NPC_PROFILES } from '../systems/StorySystem';
import { ActiveSkillId, ItemCategory, NpcId } from '../types/game';
import { MenuTab, uiBridge } from '../world/WorldEvents';
import { escapeHtml, iconStyle, renderIconHtml } from './UiStyles';

export interface MenuFilterState {
  category: 'all' | ItemCategory;
  selectedSlotId: string | null;
}

export function renderMainMenuContent(
  tab: MenuTab,
  filterState: MenuFilterState
): string {
  switch (tab) {
    case 'inventory':
      return renderInventoryTab(filterState);
    case 'crafting':
      return renderCraftingOverviewTab();
    case 'skills':
      return renderSkillsTab();
    case 'map':
      return renderMapAndBestiaryTab();
  }
}

function renderInventoryTab(filterState: MenuFilterState): string {
  const state = gameStore.state;
  const stats = getDerivedStats(state);
  const categories: { id: 'all' | ItemCategory; label: string }[] = [
    { id: 'all', label: 'Semua' },
    { id: 'weapon', label: 'Senjata' },
    { id: 'tool', label: 'Alat' },
    { id: 'seed', label: 'Benih' },
    { id: 'crop', label: 'Panen' },
    { id: 'fish', label: 'Ikan' },
    { id: 'material', label: 'Material' },
    { id: 'consumable', label: 'Konsumsi' }
  ];

  const filtered = state.inventory.filter(
    (s) => filterState.category === 'all' || ITEMS[s.itemId]?.category === filterState.category
  );

  const selectedSlot =
    state.inventory.find((s) => s.slotId === filterState.selectedSlotId) ?? filtered[0];

  const weaponSlot = state.inventory.find((s) => s.slotId === state.player.equippedGear.weaponSlotId);
  const weaponInst = weaponSlot?.weaponInstanceId
    ? state.weaponInstances[weaponSlot.weaponInstanceId]
    : undefined;

  return `
    <div style="display:flex;gap:14px;flex-wrap:wrap;">
      <div style="flex:1.55;min-width:330px;">
        <div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:10px;">
          ${categories
            .map(
              (c) => `<button class="vb-btn ${filterState.category === c.id ? '' : 'vb-btn-sec'}" data-cat="${c.id}" style="padding:4px 10px;font-size:12px;">${c.label}</button>`
            )
            .join('')}
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(175px,1fr));gap:7px;max-height:310px;overflow-y:auto;">
          ${
            filtered.length === 0
              ? '<div class="vb-card vb-muted" style="grid-column:1/-1;font-size:13px;">Kategori ini kosong.</div>'
              : filtered
                  .map((slot) => {
                    const item = ITEMS[slot.itemId];
                    const inst = slot.weaponInstanceId ? state.weaponInstances[slot.weaponInstanceId] : undefined;
                    const isEquipped =
                      state.player.equippedGear.weaponSlotId === slot.slotId ||
                      state.player.equippedGear.shieldItemId === slot.itemId ||
                      state.player.equippedGear.accessoryItemId === slot.itemId;
                    const active = selectedSlot?.slotId === slot.slotId;
                    const tag = inst
                      ? `Lv.${inst.upgradeLevel}`
                      : slot.quantity > 1
                        ? `x${slot.quantity}`
                        : slot.level > 1
                          ? `Lv.${slot.level}`
                          : '';
                    return `
                      <div class="vb-card" data-select-slot="${slot.slotId}" style="cursor:pointer;border-color:${active ? '#f6e05e' : isEquipped ? '#8ae0a8' : '#75543a'};display:flex;align-items:center;gap:8px;padding:8px 10px;">
                        ${renderIconHtml(slot.itemId, 28)}
                        <div style="min-width:0;flex:1;">
                          <div style="font-size:12.5px;font-weight:700;color:#fff6e5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(item?.name ?? slot.itemId)}</div>
                          <div style="font-size:11.5px;color:${isEquipped ? '#8ae0a8' : '#d6c3a8'};font-weight:600;">${tag}${isEquipped ? ' · Dipakai' : ''}</div>
                        </div>
                      </div>
                    `;
                  })
                  .join('')
          }
        </div>
        ${selectedSlot ? renderSelectedSlotActions(selectedSlot.slotId) : ''}
      </div>

      <div style="flex:1;min-width:255px;display:flex;flex-direction:column;gap:10px;">
        <div class="vb-card" style="display:flex;align-items:center;gap:12px;">
          <img src="assets/art/avatar_player.jpg" alt="Adventurer" style="width:74px;height:74px;border-radius:7px;border:2px solid #d6a868;object-fit:cover;flex-shrink:0;" />
          <div style="font-size:12.5px;line-height:1.55;">
            <div style="font-weight:800;color:#fef08a;font-size:14px;margin-bottom:2px;">Lv.${state.player.level} Adventurer</div>
            <div>Senjata: <b style="color:#fffdf7;">${weaponSlot ? escapeHtml(ITEMS[weaponSlot.itemId].name) : 'Kosong'}</b> ${weaponInst ? `(Lv.${weaponInst.upgradeLevel}, ${weaponInst.elementType.toUpperCase()})` : ''}</div>
            <div>Perisai: <b style="color:#fffdf7;">${state.player.equippedGear.shieldItemId ? escapeHtml(ITEMS[state.player.equippedGear.shieldItemId].name) : stats.canUseShield ? 'Kosong' : 'Tidak Kompatibel'}</b></div>
            <div>Aksesori: <b style="color:#fffdf7;">${state.player.equippedGear.accessoryItemId ? escapeHtml(ITEMS[state.player.equippedGear.accessoryItemId].name) : 'Kosong'}</b></div>
          </div>
        </div>

        <div class="vb-card">
          <div style="font-weight:800;color:#90cdf4;margin-bottom:8px;font-size:13.5px;">Status Karakter</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:12.5px;">
            <div>ATK: <b style="color:#feb2b2;">${stats.atk}</b></div>
            <div>DEF: <b style="color:#8ae0a8;">${stats.def}</b></div>
            <div>MATK: <b style="color:#d6bcfa;">${stats.matk}</b></div>
            <div>MDEF: <b style="color:#90cdf4;">${stats.mdef}</b></div>
            <div>CRIT: <b style="color:#fef08a;">${stats.crit}%</b></div>
            <div>Elemen: <b style="color:#fffdf7;">${stats.element.toUpperCase()}</b></div>
            <div>STR: <b>${stats.str}</b></div>
            <div>VIT: <b>${stats.vit}</b></div>
            <div>INT: <b>${stats.int}</b></div>
            <div>HP/RP: <b>${stats.maxHp}/${stats.maxRp}</b></div>
          </div>
          ${
            stats.statusEffects.length > 0
              ? `<div style="margin-top:8px;font-size:12px;color:#fbb6ce;font-weight:700;">Efek Status: ${stats.statusEffects.map((s) => `${s.effect} (${s.chance}%)`).join(', ')}</div>`
              : ''
          }
        </div>
      </div>
    </div>
  `;
}

function renderSelectedSlotActions(slotId: string): string {
  const slot = gameStore.state.inventory.find((s) => s.slotId === slotId);
  if (!slot) return '';
  const item = ITEMS[slot.itemId];
  const inst = slot.weaponInstanceId ? gameStore.state.weaponInstances[slot.weaponInstanceId] : undefined;
  return `
    <div class="vb-card" style="margin-top:10px;display:flex;justify-content:space-between;align-items:center;gap:10px;border-color:#b88b52;">
      <div style="font-size:12.5px;line-height:1.45;">
        <div style="font-weight:800;color:#fef08a;font-size:13.5px;">${escapeHtml(item.name)} ${inst ? `Lv.${inst.upgradeLevel} (${inst.elementType.toUpperCase()})` : ''}</div>
        <div style="color:#f3e6cf;">${escapeHtml(item.description)}</div>
      </div>
      <div style="display:flex;gap:6px;flex-shrink:0;">
        ${
          item.category === 'consumable'
            ? `<button class="vb-btn" data-use-slot="${slot.slotId}">Konsumsi</button>`
            : `<button class="vb-btn vb-btn-blue" data-equip-slot="${slot.slotId}">Pasang / Quickbar</button>`
        }
      </div>
    </div>
  `;
}

function renderCraftingOverviewTab(): string {
  const state = gameStore.state;
  const inHouse = state.zone === 'house';
  return `
    <div class="vb-card" style="font-size:13px;margin-bottom:10px;color:${inHouse ? '#8ae0a8' : '#fef08a'};border-color:${inHouse ? '#3c9b64' : '#b88b52'};">
      ${
        inHouse
          ? 'Anda berada di dalam Rumah & Bengkel: Anda dapat langsung menempa/memasak di sini atau lewat stasiun Forge/Dapur.'
          : 'Katalog Resep — Untuk menempa & memasak langsung, masuk ke dalam Rumah lalu dekati Tungku Tempa / Dapur.'
      }
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(265px,1fr));gap:8px;max-height:360px;overflow-y:auto;">
      ${RECIPES.map((r) => {
        const resItem = ITEMS[r.resultItemId];
        const skillId = r.station === 'forge' ? 'forging' : 'cooking';
        const skillLv = state.player.skillLevels[skillId].level;
        const rate = calculateCraftingSuccessRate(skillLv, r.recipeLevel);
        const rp = calculateCraftingRpCost(r.rpCost, skillLv, r.recipeLevel);
        const canAfford = r.ingredients.every((ing) => findInventoryCount(state, ing.itemId) >= ing.qty);
        return `
          <div class="vb-card" style="display:flex;flex-direction:column;gap:5px;">
            <div style="display:flex;align-items:center;gap:8px;">
              ${renderIconHtml(r.resultItemId, 26)}
              <div style="font-weight:800;font-size:13px;color:#fff6e5;">${escapeHtml(resItem.name)}</div>
              <span style="margin-left:auto;font-size:11.5px;color:#f6e05e;font-weight:700;">${r.station === 'forge' ? 'Forge' : 'Masak'} Lv.${r.recipeLevel}</span>
            </div>
            <div style="font-size:12px;color:#e6d5bc;">
              Bahan: ${r.ingredients.map((i) => `${ITEMS[i.itemId].name} (${findInventoryCount(state, i.itemId)}/${i.qty})`).join(', ')}
            </div>
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:#8ae0a8;font-weight:700;margin-top:2px;">
              <span>Sukses: ${rate}% · ${rp} RP</span>
              ${inHouse ? `<button class="vb-btn" data-craft-recipe="${r.recipeId}" ${canAfford ? '' : 'disabled'} style="padding:4px 10px;font-size:12px;">Buat</button>` : ''}
            </div>
          </div>
        `;
      }).join('')}
    </div>
  `;
}

function renderSkillsTab(): string {
  const { player } = gameStore.state;
  return `
    <div style="display:flex;gap:14px;flex-wrap:wrap;">
      <div style="flex:1.4;min-width:310px;">
        <div style="font-weight:800;font-size:14px;color:#8ae0a8;margin-bottom:8px;">Passive Proficiency Skills</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;max-height:370px;overflow-y:auto;">
          ${SKILL_METADATA.map((meta) => {
            const prog = player.skillLevels[meta.id];
            const pct = Math.min(100, Math.round((prog.exp / prog.nextExp) * 100));
            return `
              <div class="vb-card">
                <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:800;">
                  <span style="color:#fff6e5;">${meta.name}</span>
                  <span style="color:#fef08a;">Lv.${prog.level}</span>
                </div>
                <div class="vb-bar-wrap" style="height:8px;margin:5px 0;">
                  <div class="vb-bar-gloss" style="width:${pct}%;background:linear-gradient(90deg,#2f855a,#68d391);"></div>
                </div>
                <div style="font-size:11.5px;color:#e6d5bc;">${meta.bonusSummary} (${prog.exp}/${prog.nextExp})</div>
              </div>
            `;
          }).join('')}
        </div>
      </div>

      <div style="flex:1;min-width:250px;">
        <div style="font-weight:800;font-size:14px;color:#90cdf4;margin-bottom:8px;">Active Combat Skills (Q / E / R / T)</div>
        <div style="display:flex;flex-direction:column;gap:7px;max-height:370px;overflow-y:auto;">
          ${Object.values(ACTIVE_SKILLS)
            .map((sk) => {
              const unlocked = player.unlockedActiveSkills.includes(sk.id as ActiveSkillId);
              const equippedIdx = player.equippedActiveSkills.indexOf(sk.id as ActiveSkillId);
              return `
                <div class="vb-card" style="opacity:${unlocked ? 1 : 0.6};">
                  <div style="display:flex;align-items:center;gap:8px;">
                    <span style="${iconStyle(sk.iconCol, sk.iconRow, 24)}"></span>
                    <div style="font-size:13px;font-weight:800;color:#fff6e5;">${sk.name}</div>
                    <span style="margin-left:auto;font-size:11.5px;color:#90cdf4;font-weight:700;">${sk.rpCost} RP · ${sk.cooldownSec}s</span>
                  </div>
                  <div style="font-size:12px;color:#e6d5bc;margin:5px 0;">${sk.description}</div>
                  ${
                    unlocked
                      ? `<div style="display:flex;gap:5px;">
                          ${['Q', 'E', 'R', 'T']
                            .map(
                              (key, idx) =>
                                `<button class="vb-btn ${equippedIdx === idx ? '' : 'vb-btn-sec'}" data-bind-skill="${sk.id}:${idx}" style="padding:3px 9px;font-size:11.5px;">Slot ${key}</button>`
                            )
                            .join('')}
                        </div>`
                      : `<div style="font-size:11.5px;color:#f6ad55;font-weight:700;">Belum terbuka (Peti Dungeon / Toko Mira)</div>`
                  }
                </div>
              `;
            })
            .join('')}
        </div>
      </div>
    </div>
  `;
}

function renderWorldRadarHtml(): string {
  const state = gameStore.state;
  const NPC_COLORS: Record<NpcId, string> = {
    mira: '#68d391',
    bram: '#f6ad55',
    garrick: '#fc8181',
    sera: '#f687b3',
    hana: '#faf089',
    elara: '#b794f4',
    pip: '#63b3ed',
    rowan: '#cbd5e0',
    finn: '#38b2ac',
    kael: '#48bb78',
    torin: '#90cdf4'
  };

  let heroTx = 8;
  let heroTy = 9;
  let heroPlace = 'Kota & Kebun';
  let heroRegion: 'town' | 'forest' | 'mountain' = 'town';
  if (state.zone === 'farm') {
    heroTx = Math.max(1, Math.min(54, state.playerPos.x / 16));
    heroTy = Math.max(1, Math.min(34, state.playerPos.y / 16));
  } else if (state.zone === 'house') {
    heroTx = 6.5;
    heroTy = 5.5;
    heroPlace = 'Rumah & Bengkel';
  } else if (state.zone === 'inn') {
    heroTx = 35.5;
    heroTy = 13.5;
    heroPlace = 'Dalam Verdant Inn';
  } else if (state.zone === 'wild_forest') {
    heroRegion = 'forest';
    heroTx = Math.max(1, Math.min(42, state.playerPos.x / 16));
    heroTy = Math.max(1, Math.min(28, state.playerPos.y / 16));
    heroPlace = 'Hutan Rimba Verdant';
  } else if (state.zone === 'highland_peaks') {
    heroRegion = 'mountain';
    heroTx = Math.max(1, Math.min(40, state.playerPos.x / 16));
    heroTy = Math.max(1, Math.min(26, state.playerPos.y / 16));
    heroPlace = 'Pegunungan Puncak Kristal';
  } else if (state.zone.startsWith('forest_dungeon_')) {
    heroRegion = 'forest';
    heroTx = 39;
    heroTy = 14.5;
    heroPlace = 'Sarang Rimba Kuno';
  } else {
    heroTx = 52;
    heroTy = 9.5;
    heroPlace = 'Reruntuhan Verdant';
  }

  const townHeroLeft = ((heroTx / 56) * 100).toFixed(1);
  const townHeroTop = ((heroTy / 36) * 100).toFixed(1);
  const forestHeroLeft = Math.max(6, Math.min(94, (heroTx / 44) * 100)).toFixed(1);
  const forestHeroTop = Math.max(8, Math.min(92, (heroTy / 30) * 100)).toFixed(1);
  const mountainHeroLeft = Math.max(6, Math.min(94, (heroTx / 42) * 100)).toFixed(1);
  const mountainHeroTop = Math.max(8, Math.min(92, (heroTy / 28) * 100)).toFixed(1);

  const townNpcOrder: NpcId[] = ['mira', 'bram', 'garrick', 'sera', 'hana', 'elara', 'pip', 'rowan', 'finn'];
  const allNpcOrder: NpcId[] = [...townNpcOrder, 'kael', 'torin'];
  const innShelterCoords: Partial<Record<NpcId, { tx: number; ty: number }>> = {
    sera: { tx: 35.5, ty: 12.6 },
    mira: { tx: 34.0, ty: 13.4 },
    bram: { tx: 34.8, ty: 14.2 },
    garrick: { tx: 36.2, ty: 14.1 },
    elara: { tx: 37.1, ty: 13.3 },
    pip: { tx: 35.6, ty: 14.5 }
  };

  const renderPin = (id: NpcId, leftPct: string, topPct: string, tip: string): string => {
    const prof = NPC_PROFILES[id];
    const color = NPC_COLORS[id] ?? '#e2e8f0';
    return `
      <div title="${escapeHtml(tip)}" style="position:absolute;left:${leftPct}%;top:${topPct}%;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;pointer-events:auto;z-index:3;">
        <div style="width:11px;height:11px;border-radius:50%;background:${color};border:1.5px solid #120c08;box-shadow:0 0 6px rgba(0,0,0,0.9);display:flex;align-items:center;justify-content:center;font-size:7px;font-weight:900;color:#120c08;">${escapeHtml(prof.name[0])}</div>
        <span style="margin-top:1px;padding:0 3px;border-radius:2px;background:rgba(15,10,7,0.82);font-size:8px;font-weight:700;color:${color};line-height:1.1;white-space:nowrap;">${escapeHtml(prof.name.split(' ')[0])}</span>
      </div>`;
  };

  const pinsHtml = townNpcOrder
    .map((id) => {
      const loc = uiBridge.npcLocations[id];
      const prof = NPC_PROFILES[id];
      if (!loc || !prof) return '';
      const inInn = loc.zone === 'inn';
      const coords = inInn ? innShelterCoords[id] ?? { tx: 35.5, ty: 13.5 } : { tx: loc.tx, ty: loc.ty };
      const left = Math.max(2, Math.min(97, (coords.tx / 56) * 100)).toFixed(1);
      const top = Math.max(4, Math.min(94, (coords.ty / 36) * 100)).toFixed(1);
      return renderPin(id, left, top, `${prof.name} (${inInn ? 'Berteduh di Inn' : `${Math.round(loc.tx)},${Math.round(loc.ty)}`})`);
    })
    .join('');

  const kaelLoc = uiBridge.npcLocations.kael ?? { tx: 13, ty: 12, zone: 'wild_forest' as const };
  const torinLoc = uiBridge.npcLocations.torin ?? { tx: 13, ty: 15, zone: 'highland_peaks' as const };
  const kaelPinHtml = renderPin(
    'kael',
    Math.max(8, Math.min(92, (kaelLoc.tx / 44) * 100)).toFixed(1),
    Math.max(12, Math.min(88, (kaelLoc.ty / 30) * 100)).toFixed(1),
    `Kael (${Math.round(kaelLoc.tx)},${Math.round(kaelLoc.ty)})`
  );
  const torinPinHtml = renderPin(
    'torin',
    Math.max(8, Math.min(92, (torinLoc.tx / 42) * 100)).toFixed(1),
    Math.max(12, Math.min(88, (torinLoc.ty / 28) * 100)).toFixed(1),
    `Torin (${Math.round(torinLoc.tx)},${Math.round(torinLoc.ty)})`
  );

  const heroPin = (leftPct: string, topPct: string) => `
    <div title="Posisi Kamu (${Math.round(heroTx)}, ${Math.round(heroTy)})" style="position:absolute;left:${leftPct}%;top:${topPct}%;transform:translate(-50%,-50%);z-index:5;display:flex;flex-direction:column;align-items:center;">
      <div style="width:13px;height:13px;border-radius:50%;background:#48bb78;border:2px solid #ffffff;box-shadow:0 0 8px #48bb78;display:flex;align-items:center;justify-content:center;font-size:8px;font-weight:900;color:#082012;">★</div>
      <span style="margin-top:1px;padding:0 3px;border-radius:2px;background:#0b2916;font-size:8px;font-weight:800;color:#9ae6b4;">KAMU</span>
    </div>`;

  const statusPills = allNpcOrder
    .map((id) => {
      const loc = uiBridge.npcLocations[id];
      const prof = NPC_PROFILES[id];
      if (!prof) return '';
      const color = NPC_COLORS[id] ?? '#e2e8f0';
      let where = id === 'kael' ? 'Hutan Rimba' : id === 'torin' ? 'Puncak Kristal' : 'Luar Ruangan';
      if (loc) {
        if (loc.zone === 'inn') {
          where = 'Di Verdant Inn';
        } else if (loc.zone === 'wild_forest') {
          where = 'Hutan Rimba Verdant';
        } else if (loc.zone === 'highland_peaks') {
          where = 'Puncak Kristal';
        } else if (id === 'hana') {
          where = 'Verdant Ranch';
        } else if (id === 'rowan') {
          where = 'Hutan Timur';
        } else if (id === 'elara') {
          where = loc.ty >= 18 ? 'Taman / Danau' : 'Taman Herbal';
        } else if (id === 'finn') {
          where = 'Dermaga Selatan';
        } else {
          where = 'Alun-Alun Kota';
        }
      }
      return `
        <div style="display:flex;align-items:center;gap:5px;padding:3px 7px;border-radius:4px;background:#160f0a;border:1px solid #4c3321;font-size:11px;">
          <span style="width:8px;height:8px;border-radius:50%;background:${color};flex-shrink:0;"></span>
          <span style="color:#fef08a;font-weight:700;">${escapeHtml(prof.name.split(' ')[0])}</span>
          <span style="color:#d6c3a5;">· ${escapeHtml(where)}</span>
        </div>`;
    })
    .join('');

  return `
    <div style="margin-top:10px;padding-top:10px;border-top:1px solid #5c3f2a;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:6px;">
        <div style="font-weight:800;color:#fef08a;font-size:12.5px;">Radar Posisi Warga, Rimba &amp; Pahlawan</div>
        <div style="font-size:11px;color:#cbd5e0;">Kamu: <b style="color:#48bb78;">${escapeHtml(heroPlace)}</b> (${Math.round(heroTx)}, ${Math.round(heroTy)})</div>
      </div>
      <div style="display:grid;grid-template-columns:2.4fr 1fr;gap:8px;">
        <div style="position:relative;width:100%;aspect-ratio:56/30;max-height:220px;border-radius:6px;overflow:hidden;border:2px solid #8c663b;background:linear-gradient(90deg,#254d2b 0%,#2b5830 34%,#3d4b33 65%,#1f3e27 100%);box-shadow:inset 0 0 28px rgba(0,0,0,0.45);">
          <div style="position:absolute;left:10.7%;top:33.3%;width:17.8%;height:16.7%;background:rgba(139,90,43,0.68);border:1px dashed #d69e2e;border-radius:2px;" title="Lahan Kebun"></div>
          <div style="position:absolute;left:7%;top:10%;width:11%;height:13%;background:#744210;border:1px solid #d6a868;border-radius:2px;display:flex;align-items:center;justify-content:center;font-size:8px;color:#fef08a;font-weight:700;">Rumah</div>
          <div style="position:absolute;left:3.6%;top:61%;width:23.2%;height:24%;background:rgba(120,76,36,0.45);border:1px dashed #ecc94b;border-radius:3px;display:flex;align-items:flex-end;justify-content:flex-start;padding:2px 4px;font-size:8px;color:#faf089;font-weight:700;">Ranch</div>
          <div style="position:absolute;left:32%;top:8%;width:38%;height:13%;background:rgba(90,62,40,0.72);border:1px solid #c59b65;border-radius:2px;display:flex;align-items:center;justify-content:center;font-size:8.5px;color:#fff5d6;font-weight:700;">Pasar (Benih · Bahan · Armory)</div>
          <div style="position:absolute;left:48%;top:28%;width:6%;height:8%;background:#3182ce;border:1px solid #bee3f8;border-radius:50%;" title="Air Mancur Alun-Alun"></div>
          <div style="position:absolute;left:58.9%;top:33.3%;width:10.7%;height:11.5%;background:#9b2c2c;border:1.5px solid #feb2b2;border-radius:2px;display:flex;align-items:center;justify-content:center;font-size:8px;color:#fff5f5;font-weight:800;">INN</div>
          <div style="position:absolute;left:60%;top:72%;width:24%;height:23%;background:rgba(43,108,176,0.72);border:1px solid #90cdf4;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:8px;color:#ebf8ff;font-weight:700;">Danau Selatan</div>
          <div style="position:absolute;left:80%;top:12%;width:18%;height:34%;background:rgba(24,42,31,0.78);border:1px dashed #fc8181;border-radius:4px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:8px;color:#fed7d7;font-weight:700;padding:2px;">Gerbang Reruntuhan</div>
          <div style="position:absolute;left:84%;top:55%;width:15%;height:22%;background:rgba(34,84,61,0.78);border:1px dashed #68d391;border-radius:4px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:7.5px;color:#9ae6b4;font-weight:700;padding:2px;">Jalur Rimba →</div>
          ${pinsHtml}
          ${heroRegion === 'town' ? heroPin(townHeroLeft, townHeroTop) : ''}
        </div>
        <div style="display:flex;flex-direction:column;gap:6px;">
          <div style="position:relative;flex:1;min-height:95px;border-radius:6px;overflow:hidden;border:2px solid #5b88a8;background:linear-gradient(180deg,#cfe8ff 0%,#6c7a89 48%,#2b4a33 100%);">
            <div style="position:absolute;top:3px;left:5px;font-size:8px;font-weight:800;color:#122230;background:rgba(255,255,255,0.78);padding:1px 4px;border-radius:3px;">Puncak Kristal (42×28)</div>
            <div style="position:absolute;left:66%;top:18%;width:18%;height:18%;border-radius:50%;background:rgba(79,209,197,0.65);border:1px solid #e6fffa;" title="Mata Air Panas"></div>
            ${torinPinHtml}
            ${heroRegion === 'mountain' ? heroPin(mountainHeroLeft, mountainHeroTop) : ''}
          </div>
          <div style="position:relative;flex:1;min-height:95px;border-radius:6px;overflow:hidden;border:2px solid #3f7c52;background:linear-gradient(135deg,#183621 0%,#244e2e 60%,#11261a 100%);">
            <div style="position:absolute;top:3px;left:5px;font-size:8px;font-weight:800;color:#d5f5e3;background:rgba(12,24,16,0.82);padding:1px 4px;border-radius:3px;">Hutan Rimba (44×30)</div>
            <div style="position:absolute;right:4%;top:42%;width:18%;height:26%;background:rgba(49,151,149,0.5);border:1px dashed #81e6d9;border-radius:3px;display:flex;align-items:center;justify-content:center;font-size:7px;color:#e6fffa;font-weight:700;">Sarang</div>
            ${kaelPinHtml}
            ${heroRegion === 'forest' ? heroPin(forestHeroLeft, forestHeroTop) : ''}
          </div>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:5px;margin-top:8px;">
        ${statusPills}
      </div>
    </div>
  `;
}

function renderMapAndBestiaryTab(): string {
  const state = gameStore.state;
  const nodes: { id: string; label: string }[] = [
    { id: 'house', label: 'Rumah & Bengkel' },
    { id: 'farm', label: 'Kota & Kebun' },
    { id: 'inn', label: 'Verdant Inn' },
    { id: 'dungeon_1', label: 'Reruntuhan R.1 (Slime)' },
    { id: 'dungeon_2', label: 'Reruntuhan R.2 (Goblin)' },
    { id: 'dungeon_3', label: 'Reruntuhan R.3 (Wisp)' },
    { id: 'dungeon_boss', label: 'Boss Bramble Warden' },
    { id: 'wild_forest', label: 'Hutan Rimba Verdant (Kael)' },
    { id: 'highland_peaks', label: 'Pegunungan Kristal (Torin)' },
    { id: 'forest_dungeon_1', label: 'Sarang Rimba L.1 (Serigala)' },
    { id: 'forest_dungeon_2', label: 'Sarang Rimba L.2 (Treant)' },
    { id: 'forest_dungeon_boss', label: 'Boss Shadowfang Alpha' }
  ];

  return `
    <div style="display:flex;flex-direction:column;gap:10px;">
      <div class="vb-card">
        <div style="font-weight:800;color:#8ae0a8;font-size:14px;margin-bottom:8px;">Peta Wilayah (World Map)</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;margin-bottom:10px;">
          <div style="position:relative;border-radius:6px;overflow:hidden;border:1.5px solid #9c7444;">
            <img src="assets/art/bg_workshop.jpg" alt="Rumah & Bengkel" style="width:100%;height:70px;object-fit:cover;display:block;" />
            <div style="position:absolute;bottom:0;left:0;right:0;background:rgba(20,13,9,0.86);padding:3px 7px;font-size:11.5px;font-weight:700;">Rumah & Bengkel</div>
          </div>
          <div style="position:relative;border-radius:6px;overflow:hidden;border:1.5px solid #9c7444;">
            <img src="assets/art/bg_market.jpg" alt="Kebun & Desa" style="width:100%;height:70px;object-fit:cover;display:block;" />
            <div style="position:absolute;bottom:0;left:0;right:0;background:rgba(20,13,9,0.86);padding:3px 7px;font-size:11.5px;font-weight:700;">Kota & Kebun Verdant</div>
          </div>
          <div style="position:relative;border-radius:6px;overflow:hidden;border:1.5px solid #9c7444;">
            <img src="assets/art/bg_dungeon.jpg" alt="Reruntuhan Verdant" style="width:100%;height:70px;object-fit:cover;display:block;" />
            <div style="position:absolute;bottom:0;left:0;right:0;background:rgba(20,13,9,0.86);padding:3px 7px;font-size:11.5px;font-weight:700;">Reruntuhan Verdant</div>
          </div>
          <div style="position:relative;border-radius:6px;overflow:hidden;border:1.5px solid #3f7c52;">
            <img src="assets/art/bg_forest.jpg" alt="Hutan Rimba Verdant" style="width:100%;height:70px;object-fit:cover;display:block;" />
            <div style="position:absolute;bottom:0;left:0;right:0;background:rgba(16,32,21,0.88);padding:3px 7px;font-size:11.5px;font-weight:700;color:#9ae6b4;">Hutan Rimba &amp; Sarang</div>
          </div>
          <div style="position:relative;border-radius:6px;overflow:hidden;border:1.5px solid #5b88a8;">
            <img src="assets/art/bg_mountain.jpg" alt="Pegunungan Puncak Kristal" style="width:100%;height:70px;object-fit:cover;display:block;" />
            <div style="position:absolute;bottom:0;left:0;right:0;background:rgba(15,24,36,0.88);padding:3px 7px;font-size:11.5px;font-weight:700;color:#bee3f8;">Pegunungan Puncak Kristal</div>
          </div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;">
          ${nodes
            .map((n, idx) => {
              const current = state.zone === n.id;
              return `
              <div style="padding:7px 10px;border-radius:5px;border:1.5px solid ${current ? '#f6e05e' : '#6b4c35'};background:${current ? '#276e44' : '#1b120d'};font-size:12px;font-weight:${current ? '800' : '600'};color:${current ? '#fef08a' : '#f3e6cf'};">
                ${idx + 1}. ${n.label}${current ? ' ★' : ''}
              </div>`;
            })
            .join('')}
        </div>
        ${renderWorldRadarHtml()}
        <div style="margin-top:9px;padding-top:8px;border-top:1px solid #5c3f2a;font-size:11.5px;color:#e6d5bc;line-height:1.5;">
          <b style="color:#fef08a;">Panduan Wilayah Lembah Verdant &amp; Frontier:</b>
          Lembah Kota: <b>Kebun, Ranch (Hana), Pasar (Mira · Bram · Garrick), Verdant Inn (Sera), Taman (Elara), Dermaga Danau (Finn — Pancing Gratis)</b> ·
          Keluar Tenggara menuju <b>Hutan Rimba Verdant</b> (Pondok Kael, Sungai Rimba, Satwa Liar &amp; <b>Sarang Rimba Kuno</b>) ·
          Ke utara Hutan Rimba mendaki menuju <b>Pegunungan Puncak Kristal</b> (Pos Tambang Torin, Sungai Gletser, &amp; Mata Air Panas).
        </div>
      </div>

      <div class="vb-card">
        <div style="font-weight:800;color:#81e6d9;font-size:14px;margin-bottom:6px;">Catatan Memancing &amp; Berburu</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;">
          <div style="background:#1c130e;border:1px solid #4c3321;border-radius:5px;padding:7px 9px;font-size:11.5px;color:#e6d5bc;">
            <b style="color:#63b3ed;">Total Ikan Ditangkap:</b> ${Object.values(state.fishingCaught ?? {}).reduce((a, b) => a + b, 0)} ekor<br/>
            <span style="color:#cbd5e0;">${
              Object.keys(state.fishingCaught ?? {}).length > 0
                ? Object.entries(state.fishingCaught ?? {})
                    .map(([id, n]) => `${ITEMS[id]?.name ?? id} (${n})`)
                    .join(', ')
                : 'Temui Finn di Dermaga Selatan untuk Joran Gratis (tanpa umpan!).'
            }</span>
          </div>
          <div style="background:#1c130e;border:1px solid #4c3321;border-radius:5px;padding:7px 9px;font-size:11.5px;color:#e6d5bc;">
            <b style="color:#f6ad55;">Total Satwa Diburu:</b> ${Object.values(state.huntingCaught ?? {}).reduce((a, b) => a + b, 0)} ekor<br/>
            <span style="color:#cbd5e0;">${
              Object.keys(state.huntingCaught ?? {}).length > 0
                ? Object.entries(state.huntingCaught ?? {})
                    .map(([id, n]) => `${id.replace('_', ' ')} (${n})`)
                    .join(', ')
                : 'Berburu kelinci, rusa, babi hutan, & kambing es di hutan/gunung.'
            }</span>
          </div>
        </div>
      </div>

      <div class="vb-card">
        <div style="font-weight:800;color:#feb2b2;font-size:14px;margin-bottom:8px;">Bestiary Monster &amp; Drop</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(255px,1fr));gap:7px;max-height:210px;overflow-y:auto;">
          ${Object.values(MONSTERS)
            .map((m) => {
              const entry = state.bestiary[m.monsterId];
              const defeated = entry?.defeatedCount ?? 0;
              const bossPortrait =
                m.monsterId === 'shadowfang_alpha' ? 'assets/art/avatar_wolf_boss.jpg' : 'assets/art/avatar_boss.jpg';
              return `
                <div class="vb-card" style="background:#1c130e;display:flex;gap:10px;align-items:center;">
                  ${m.isBoss ? `<img src="${bossPortrait}" alt="Boss" style="width:48px;height:48px;border-radius:6px;border:1.5px solid #fc8181;object-fit:cover;flex-shrink:0;" />` : ''}
                  <div style="flex:1;min-width:0;">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:12.5px;font-weight:800;">
                      <span style="color:#fff6e5;">${m.name} ${m.isBoss ? '(BOSS)' : ''}</span>
                      <span style="color:#8ae0a8;white-space:nowrap;flex-shrink:0;">Kalah: ${defeated}</span>
                    </div>
                    <div style="font-size:11.5px;color:#e6d5bc;">Elemen: ${m.element.toUpperCase()} · Lemah: <b style="color:#4fd1c5;">${m.weakness.toUpperCase()}</b></div>
                    <div style="font-size:11.5px;color:#d6c3a8;margin-top:2px;">
                      Drop: ${
                        entry && entry.discoveredDrops.length > 0
                          ? entry.discoveredDrops.map((id) => ITEMS[id]?.name ?? id).join(', ')
                          : '??? (Kalahkan untuk mencatat)'
                      }
                    </div>
                  </div>
                </div>
              `;
            })
            .join('')}
        </div>
      </div>
    </div>
  `;
}
