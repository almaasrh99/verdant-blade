import { ITEMS } from '../data/items';
import { RECIPES } from '../data/recipes';
import {
  calculateCraftingRpCost,
  calculateCraftingSuccessRate,
  findInventoryCount,
  previewWeaponUpgrade
} from '../systems/CraftingSystem';
import {
  calculateSellPrice,
  getShopCatalog,
  INN_REST_FEE_GOLD,
  SHOP_META
} from '../systems/EconomySystem';
import {
  countAvailableQuestItem,
  ensureDailyQuestsForToday
} from '../systems/DailyQuestSystem';
import { gameStore } from '../systems/GameState';
import {
  ensureStoryAndRelations,
  getGiftPreferenceTier,
  getHeroName,
  getNpcDialogueLine,
  getStoryBannerText,
  getStoryProgressChecklist,
  HERO_BACKSTORY_LORE,
  isGiftableCategory,
  NPC_FAVORITE_GIFTS,
  NPC_PROFILES,
  PROLOGUE_PAGES,
  STORY_CHAPTERS
} from '../systems/StorySystem';
import { ModalType, uiBridge } from '../world/WorldEvents';
import { escapeHtml, renderIconHtml } from './UiStyles';

export interface ForgeSelectionState {
  weaponSlotId: string | null;
  materialId: string | null;
}

export function renderStationModal(
  modal: Exclude<ModalType, null | 'menu'>,
  forgeSel: ForgeSelectionState
): string {
  switch (modal) {
    case 'shipping':
      return renderShippingModal();
    case 'shop':
      return renderShopModal();
    case 'forge':
      return renderForgeModal(forgeSel);
    case 'cooking':
      return renderCookingModal();
    case 'bed':
      return renderBedModal();
    case 'dialogue':
      return renderDialogueModal();
    case 'notice_board':
      return renderNoticeBoardModal();
    case 'prologue':
      return renderPrologueModal();
    case 'cutscene':
      return '';
    case 'story_event':
      return renderStoryEventModal();
  }
}

function renderShippingModal(): string {
  const state = gameStore.state;
  const pendingTotal = state.pendingShipping.reduce((a, b) => a + b.totalValue, 0);
  const shippable = state.inventory.filter(
    (s) => s.slotId !== state.player.equippedGear.weaponSlotId
  );

  return `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:10px;flex-wrap:wrap;">
      <div>
        <div style="font-size:16px;font-weight:800;color:#fef08a;">Shipping Bin</div>
        <div style="font-size:12.5px;color:#f3e6cf;">Barang yang dimasukkan akan dicairkan besok pukul <b>08:00</b> (<b style="color:#8ae0a8;">+${pendingTotal} G</b> tertunda).</div>
      </div>
      <div class="vb-card" style="font-size:12px;color:#8ae0a8;padding:6px 10px;font-weight:700;">
        Quest Toko: Turnip ${state.quests.turnipsShipped}/5 · Strawberry ${state.quests.strawberriesShipped}/5
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px;max-height:330px;overflow-y:auto;">
      ${
        shippable.length === 0
          ? '<div class="vb-card" style="font-size:13px;">Tidak ada barang untuk dijual di tas.</div>'
          : shippable
              .map((s) => {
                const item = ITEMS[s.itemId];
                const price = calculateSellPrice(s.itemId, s.level);
                return `
                  <div class="vb-card" style="display:flex;align-items:center;gap:8px;">
                    ${renderIconHtml(s.itemId, 28)}
                    <div style="flex:1;min-width:0;">
                      <div style="font-size:13px;font-weight:700;color:#fff6e5;">${escapeHtml(item.name)} ${s.level > 1 ? `Lv.${s.level}` : ''}</div>
                      <div style="font-size:12px;color:#f6e05e;font-weight:700;">${price}G/unit · Stok: ${s.quantity}</div>
                    </div>
                    <button class="vb-btn" data-ship-one="${s.slotId}" style="padding:4px 9px;font-size:12px;">+1</button>
                    ${s.quantity > 1 ? `<button class="vb-btn vb-btn-amber" data-ship-all="${s.slotId}" style="padding:4px 9px;font-size:12px;">Semua</button>` : ''}
                  </div>
                `;
              })
              .join('')
      }
    </div>
  `;
}

function renderShopModal(): string {
  const state = gameStore.state;
  const shopId = uiBridge.activeShopId ?? 'seed_shop';
  const meta = SHOP_META[shopId];
  const catalog = getShopCatalog(state, shopId);
  return `
    <div style="position:relative;border-radius:7px;overflow:hidden;margin-bottom:12px;border:2px solid #9c7444;">
      <img src="${meta.bannerPath}" alt="${escapeHtml(meta.title)}" style="width:100%;height:104px;object-fit:cover;display:block;filter:brightness(0.75);" />
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(26,17,12,0.94) 35%,rgba(26,17,12,0.5));display:flex;align-items:center;gap:14px;padding:10px 14px;">
        <img src="${meta.avatarPath}" alt="${escapeHtml(meta.npcName)}" style="width:74px;height:74px;border-radius:7px;border:2px solid ${meta.accent};object-fit:cover;flex-shrink:0;image-rendering:pixelated;" />
        <div style="flex:1;min-width:0;">
          <div style="font-size:16px;font-weight:800;color:${meta.accent};">${escapeHtml(meta.title)}</div>
          <div style="font-size:12.5px;color:#fff6e5;margin-top:2px;line-height:1.35;">${escapeHtml(meta.greeting)}</div>
        </div>
        <div class="vb-mono" style="font-size:15px;font-weight:800;color:#fef08a;background:rgba(24,15,10,0.9);padding:6px 12px;border-radius:6px;border:1.5px solid #d6a868;white-space:nowrap;">🪙 ${state.player.gold} G</div>
      </div>
    </div>
    ${
      shopId === 'inn_shop'
        ? `<div class="vb-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;border-color:#d6a868;background:linear-gradient(90deg,rgba(64,39,24,0.94),rgba(42,27,18,0.94));flex-wrap:wrap;">
            <div>
              <div style="font-size:13.5px;font-weight:800;color:#fef08a;">Layanan Kamar Penginapan (${INN_REST_FEE_GOLD} G)</div>
              <div style="font-size:12px;color:#f3e6cf;">Pulihkan penuh HP & RP seketika atau beristirahat nyenyak hingga pagi besok.</div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button class="vb-btn vb-btn-amber" data-inn-rest="quick" ${state.player.gold >= INN_REST_FEE_GOLD ? '' : 'disabled'}>Istirahat (${INN_REST_FEE_GOLD}G)</button>
              <button class="vb-btn vb-btn-blue" data-inn-rest="sleep" ${state.player.gold >= INN_REST_FEE_GOLD ? '' : 'disabled'}>Menginap Besok (${INN_REST_FEE_GOLD}G)</button>
            </div>
          </div>`
        : ''
    }
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px;max-height:335px;overflow-y:auto;">
      ${catalog
        .map((c) => {
          const item = ITEMS[c.itemId];
          const locked = Boolean(c.lockedReason);
          const canBuy = !locked && state.player.gold >= c.price;
          return `
            <div class="vb-card" style="display:flex;flex-direction:column;gap:5px;opacity:${locked ? 0.65 : 1};">
              <div style="display:flex;align-items:center;gap:8px;">
                ${renderIconHtml(c.itemId, 26)}
                <div style="font-size:13px;font-weight:800;color:#fff6e5;">${escapeHtml(item.name)}</div>
                <span class="vb-mono" style="margin-left:auto;font-size:13px;color:#fef08a;font-weight:800;">${c.price}G</span>
              </div>
              <div style="font-size:12px;color:#e6d5bc;">${escapeHtml(item.description)}</div>
              <div style="display:flex;justify-content:flex-end;gap:6px;margin-top:3px;">
                ${
                  locked
                    ? `<span style="font-size:12px;color:#feb2b2;font-weight:700;">🔒 Terkunci: ${c.lockedReason}</span>`
                    : `<button class="vb-btn" data-buy-item="${c.itemId}:1" ${canBuy ? '' : 'disabled'} style="padding:4px 10px;font-size:12px;">Beli x1</button>
                       ${item.maxStack > 1 ? `<button class="vb-btn vb-btn-blue" data-buy-item="${c.itemId}:5" ${state.player.gold >= c.price * 5 ? '' : 'disabled'} style="padding:4px 10px;font-size:12px;">x5</button>` : ''}`
                }
              </div>
            </div>
          `;
        })
        .join('')}
    </div>
  `;
}

function renderForgeModal(forgeSel: ForgeSelectionState): string {
  const state = gameStore.state;
  const forgeRecipes = RECIPES.filter((r) => r.station === 'forge');
  const forgingLv = state.player.skillLevels.forging.level;
  const weapons = state.inventory.filter((s) => s.weaponInstanceId);
  const materials = state.inventory.filter((s) => ITEMS[s.itemId]?.category === 'material');

  const chosenWeapon = weapons.find((w) => w.slotId === forgeSel.weaponSlotId) ?? weapons[0];
  const chosenMat = materials.find((m) => m.itemId === forgeSel.materialId) ?? materials[0];
  const wpnInst = chosenWeapon?.weaponInstanceId
    ? state.weaponInstances[chosenWeapon.weaponInstanceId]
    : undefined;
  const preview =
    wpnInst && chosenMat ? previewWeaponUpgrade(wpnInst, chosenMat.itemId, forgingLv) : null;

  return `
    <div style="position:relative;border-radius:7px;overflow:hidden;margin-bottom:12px;border:2px solid #9c7444;">
      <img src="assets/art/bg_workshop.jpg" alt="Bengkel Tempa" style="width:100%;height:84px;object-fit:cover;object-position:left center;display:block;filter:brightness(0.75);" />
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(26,17,12,0.92),rgba(26,17,12,0.4));display:flex;align-items:center;padding:10px 16px;">
        <div>
          <div style="font-size:16px;font-weight:800;color:#fbd38d;">Tungku Tempa & Upgrade Senjata (Forging Lv.${forgingLv})</div>
          <div style="font-size:12.5px;color:#fff6e5;">Tempa senjata baru, tingkatkan alat tani, atau tanamkan elemen & status lewat Upgrade Lv.1–10.</div>
        </div>
      </div>
    </div>
    <div style="display:flex;gap:14px;flex-wrap:wrap;">
      <div style="flex:1.2;min-width:290px;">
        <div style="font-size:14px;font-weight:800;color:#fbd38d;margin-bottom:8px;">Resep Tempa & Alat</div>
        <div style="display:flex;flex-direction:column;gap:7px;max-height:320px;overflow-y:auto;">
          ${forgeRecipes
            .map((r) => {
              const res = ITEMS[r.resultItemId];
              const rate = calculateCraftingSuccessRate(forgingLv, r.recipeLevel);
              const rp = calculateCraftingRpCost(r.rpCost, forgingLv, r.recipeLevel);
              const ok = r.ingredients.every((i) => findInventoryCount(state, i.itemId) >= i.qty);
              return `
                <div class="vb-card" style="display:flex;align-items:center;gap:9px;">
                  ${renderIconHtml(r.resultItemId, 26)}
                  <div style="flex:1;">
                    <div style="font-size:13px;font-weight:800;color:#fff6e5;">${escapeHtml(res.name)} <span style="color:#d6c3a8;font-weight:600;">(Lv.${r.recipeLevel})</span></div>
                    <div style="font-size:11.5px;color:#e6d5bc;">${r.ingredients.map((i) => `${ITEMS[i.itemId].name} ${findInventoryCount(state, i.itemId)}/${i.qty}`).join(', ')}</div>
                    <div style="font-size:11.5px;color:#8ae0a8;font-weight:700;">Sukses: ${rate}% · ${rp} RP</div>
                  </div>
                  <button class="vb-btn" data-craft-recipe="${r.recipeId}" ${ok ? '' : 'disabled'}>Tempa</button>
                </div>
              `;
            })
            .join('')}
        </div>
      </div>

      <div style="flex:1;min-width:270px;">
        <div style="font-size:14px;font-weight:800;color:#90cdf4;margin-bottom:8px;">Upgrade Senjata (Lv.1 – Lv.10)</div>
        <div class="vb-card" style="display:flex;flex-direction:column;gap:8px;">
          <div style="font-size:12.5px;font-weight:700;color:#f3e6cf;">Pilih Senjata:</div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;">
            ${weapons
              .map((w) => {
                const inst = state.weaponInstances[w.weaponInstanceId!];
                const act = chosenWeapon?.slotId === w.slotId;
                return `<button class="vb-btn ${act ? '' : 'vb-btn-sec'}" data-upg-wpn="${w.slotId}" style="font-size:12px;padding:4px 9px;">${ITEMS[w.itemId].name} Lv.${inst.upgradeLevel}</button>`;
              })
              .join('')}
          </div>

          <div style="font-size:12.5px;font-weight:700;color:#f3e6cf;margin-top:2px;">Pilih Material (1 unit):</div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;max-height:110px;overflow-y:auto;">
            ${
              materials.length === 0
                ? '<span style="font-size:12px;color:#d6c3a8;">Tidak ada material. Tambang bijih atau lawan monster!</span>'
                : materials
                    .map((m) => {
                      const act = chosenMat?.itemId === m.itemId;
                      return `<button class="vb-btn ${act ? 'vb-btn-blue' : 'vb-btn-sec'}" data-upg-mat="${m.itemId}" style="font-size:12px;padding:4px 9px;">${ITEMS[m.itemId].name} (${m.quantity})</button>`;
                    })
                    .join('')
            }
          </div>

          ${
            preview && chosenWeapon && chosenMat
              ? `<div style="background:#19110c;border:1px solid #6b4c35;padding:9px 10px;border-radius:6px;font-size:12px;line-height:1.55;">
                  <div>Target: <b style="color:#fef08a;">Lv.${preview.nextLevel}</b> · Biaya: <b style="color:#90cdf4;">${preview.rpCost} RP</b></div>
                  <div>Efektivitas Material: <b style="color:${preview.diminishingFactor < 1 ? '#f6ad55' : '#8ae0a8'};">${Math.round(preview.diminishingFactor * 100)}%</b> ${preview.diminishingFactor < 1 ? '(Diminishing Return -50%/ulang)' : ''}</div>
                  <div>Bonus: <b style="color:#fffdf7;">${Object.entries(preview.appliedBonuses).map(([k, v]) => `+${v} ${k.toUpperCase()}`).join(', ') || '+0'}</b>${preview.elementOverride ? ` · Elemen → <b style="color:#f6ad55;">${preview.elementOverride.toUpperCase()}</b>` : ''}</div>
                </div>
                <button class="vb-btn vb-btn-amber" data-do-upgrade="${chosenWeapon.slotId}:${chosenMat.itemId}">Upgrade Senjata</button>`
              : wpnInst && wpnInst.upgradeLevel >= 10
                ? '<div style="font-size:13px;color:#8ae0a8;font-weight:700;">Senjata sudah Lv.10 (Maksimal)!</div>'
                : ''
          }
        </div>
      </div>
    </div>
  `;
}

function renderCookingModal(): string {
  const state = gameStore.state;
  const cookRecipes = RECIPES.filter((r) => r.station === 'cooking');
  const cookingLv = state.player.skillLevels.cooking.level;
  return `
    <div style="position:relative;border-radius:7px;overflow:hidden;margin-bottom:12px;border:2px solid #9c7444;">
      <img src="assets/art/bg_workshop.jpg" alt="Dapur Masak" style="width:100%;height:84px;object-fit:cover;object-position:right center;display:block;filter:brightness(0.75);" />
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(26,17,12,0.92),rgba(26,17,12,0.4));display:flex;align-items:center;padding:10px 16px;">
        <div>
          <div style="font-size:16px;font-weight:800;color:#8ae0a8;">Dapur Masak (Cooking Lv.${cookingLv})</div>
          <div style="font-size:12.5px;color:#fff6e5;">Hasil panen berlevel tinggi menghasilkan masakan pemulih & buff tempur lebih kuat!</div>
        </div>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(265px,1fr));gap:8px;max-height:330px;overflow-y:auto;">
      ${cookRecipes
        .map((r) => {
          const res = ITEMS[r.resultItemId];
          const rate = calculateCraftingSuccessRate(cookingLv, r.recipeLevel);
          const rp = calculateCraftingRpCost(r.rpCost, cookingLv, r.recipeLevel);
          const ok = r.ingredients.every((i) => findInventoryCount(state, i.itemId) >= i.qty);
          return `
            <div class="vb-card" style="display:flex;flex-direction:column;gap:5px;">
              <div style="display:flex;align-items:center;gap:8px;">
                ${renderIconHtml(r.resultItemId, 26)}
                <div style="font-size:13px;font-weight:800;color:#fff6e5;">${escapeHtml(res.name)}</div>
                <span style="margin-left:auto;font-size:11.5px;color:#f6e05e;font-weight:700;">Lv.${r.recipeLevel}</span>
              </div>
              <div style="font-size:12px;color:#e6d5bc;">${escapeHtml(res.description)}</div>
              <div style="font-size:12px;color:#8ae0a8;">Bahan: ${r.ingredients.map((i) => `${ITEMS[i.itemId].name} ${findInventoryCount(state, i.itemId)}/${i.qty}`).join(', ')}</div>
              <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;margin-top:2px;">
                <span style="color:#f3e6cf;font-weight:700;">Sukses: ${rate}% · ${rp} RP</span>
                <button class="vb-btn" data-craft-recipe="${r.recipeId}" ${ok ? '' : 'disabled'}>Masak</button>
              </div>
            </div>
          `;
        })
        .join('')}
    </div>
  `;
}

function renderBedModal(): string {
  const inInn = uiBridge.currentZone === 'inn';
  if (inInn) {
    const canAfford = gameStore.state.player.gold >= INN_REST_FEE_GOLD;
    return `
      <div style="text-align:center;padding:16px;">
        <div style="font-size:18px;font-weight:800;color:#feb2b2;margin-bottom:8px;">Kamar Tamu Verdant Inn (${INN_REST_FEE_GOLD} G)</div>
        <div style="font-size:13.5px;color:#f3e6cf;margin-bottom:16px;line-height:1.5;">
          Ranjang empuk khas Verdant Inn siap memulihkan seluruh HP &amp; RP kamu — baik istirahat sejenak maupun menginap hingga pagi besok (Gold saat ini: <b style="color:#fef08a;">${gameStore.state.player.gold} G</b>).
        </div>
        <div style="display:flex;justify-content:center;gap:12px;flex-wrap:wrap;">
          <button class="vb-btn vb-btn-amber" data-inn-rest="quick" ${canAfford ? '' : 'disabled'} style="padding:8px 16px;font-size:13.5px;">Istirahat Penuh (${INN_REST_FEE_GOLD}G)</button>
          <button class="vb-btn vb-btn-blue" data-inn-rest="sleep" ${canAfford ? '' : 'disabled'} style="padding:8px 16px;font-size:13.5px;">Menginap Besok Pagi &amp; Save (${INN_REST_FEE_GOLD}G)</button>
        </div>
      </div>
    `;
  }
  return `
    <div style="text-align:center;padding:16px;">
      <div style="font-size:18px;font-weight:800;color:#90cdf4;margin-bottom:8px;">Kasur &amp; Buku Harian</div>
      <div style="font-size:13.5px;color:#f3e6cf;margin-bottom:16px;line-height:1.5;">
        Tidur untuk memulihkan penuh HP &amp; RP, menumbuhkan tanaman yang sudah disiram, serta melakukan Auto-Save ke hari berikutnya.
      </div>
      <div style="display:flex;justify-content:center;gap:12px;flex-wrap:wrap;">
        <button class="vb-btn" data-bed-action="sleep" style="padding:8px 16px;font-size:13.5px;">Tidur &amp; Simpan (Hari Berikutnya)</button>
        <button class="vb-btn vb-btn-blue" data-bed-action="save" style="padding:8px 16px;font-size:13.5px;">Simpan Manual (Buku Harian)</button>
      </div>
    </div>
  `;
}

function renderDialogueModal(): string {
  const state = gameStore.state;
  const npcId = uiBridge.activeNpcId;
  const prof = NPC_PROFILES[npcId];
  const { relations } = ensureStoryAndRelations(state);
  const rel = relations[npcId];
  const hearts = Math.min(5, Math.floor(rel.points / 20));
  const heartStr = '♥'.repeat(hearts) + '♡'.repeat(5 - hearts);
  const line = getNpcDialogueLine(state, npcId, uiBridge.dialogueLineIndex);
  const lovedNames = NPC_FAVORITE_GIFTS[npcId].loved
    .map((id) => ITEMS[id]?.name ?? id)
    .join(', ');
  const giftSlots = state.inventory.filter(
    (s) => s.quantity > 0 && isGiftableCategory(ITEMS[s.itemId]?.category)
  );
  const reactionHtml = uiBridge.giftReactionText
    ? `<div class="vb-card" style="background:rgba(42,24,18,0.94);border-color:#f687b3;font-size:13px;line-height:1.5;color:#fed7e2;margin-bottom:9px;padding:8px 12px;">
         ♥ ${escapeHtml(uiBridge.giftReactionText)}
       </div>`
    : '';
  const giftTrayHtml = rel.giftedToday
    ? `<div style="font-size:11.5px;color:#cbd5e0;margin-top:8px;">Sudah memberi hadiah ke ${escapeHtml(prof.name)} hari ini (kembali besok!).</div>`
    : giftSlots.length > 0
      ? `<div style="margin-top:10px;padding-top:8px;border-top:1px solid #5c3f2a;">
           <div style="font-size:11.5px;color:#fef08a;font-weight:700;margin-bottom:5px;">Pilih Hadiah dari Tas (★ Favorit: ${escapeHtml(lovedNames)}):</div>
           <div style="display:flex;gap:6px;flex-wrap:wrap;max-height:92px;overflow-y:auto;">
             ${giftSlots
               .slice(0, 8)
               .map((s) => {
                 const it = ITEMS[s.itemId];
                 const tier = getGiftPreferenceTier(npcId, s.itemId);
                 const tierTag = tier === 'loved' ? '★ +35♥' : tier === 'liked' ? '+25♥' : '+15♥';
                 const border = tier === 'loved' ? '#f687b3' : tier === 'liked' ? '#68d391' : '#8c663b';
                 return `
                   <button class="vb-btn vb-btn-sec" data-npc-gift="${npcId}:${s.slotId}" style="display:flex;align-items:center;gap:5px;padding:4px 8px;border-color:${border};font-size:11.5px;" title="Berikan ${escapeHtml(it?.name ?? s.itemId)} (${tierTag})">
                     ${renderIconHtml(s.itemId, 20)}
                     <span>${escapeHtml(it?.name ?? s.itemId)} ×${s.quantity}</span>
                     <span style="color:${tier === 'loved' ? '#f687b3' : tier === 'liked' ? '#8ae0a8' : '#e6d5bc'};font-weight:800;">${tierTag}</span>
                   </button>`;
               })
               .join('')}
           </div>
         </div>`
      : `<div style="font-size:11.5px;color:#d6c3a8;margin-top:8px;">Tas belum memiliki hasil panen, bahan, atau makanan untuk dihadiahkan. (Favorit: ${escapeHtml(lovedNames)})</div>`;

  return `
    <div style="display:flex;gap:16px;align-items:flex-start;padding:4px 4px 8px;">
      <img src="${prof.avatarPath}" alt="${escapeHtml(prof.name)}" style="width:104px;height:104px;border-radius:8px;border:2.5px solid #d6a868;object-fit:cover;flex-shrink:0;image-rendering:pixelated;background:#1a110c;box-shadow:0 4px 12px rgba(0,0,0,0.65);" />
      <div style="flex:1;min-width:0;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:6px;">
          <div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;">
            <span style="font-size:18px;font-weight:800;color:#fef08a;">${escapeHtml(prof.name)}</span>
            <span style="font-size:12.5px;color:#e6d5bc;font-weight:600;">${escapeHtml(prof.role)}</span>
          </div>
          <span style="color:#f687b3;font-size:15px;letter-spacing:2px;" title="Persahabatan ${rel.points}/100">${heartStr} (${rel.points})</span>
        </div>
        <div class="vb-card" style="background:rgba(20,13,9,0.92);border-color:#9c7444;font-size:14.5px;line-height:1.6;color:#fff8ea;margin-bottom:10px;min-height:62px;padding:11px 14px;">
          "${escapeHtml(line)}"
        </div>
        ${reactionHtml}
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button class="vb-btn vb-btn-sec" data-npc-next="${npcId}">Ngobrol Lagi</button>
          <button class="vb-btn vb-btn-amber" data-npc-gift="${npcId}" ${rel.giftedToday || giftSlots.length === 0 ? 'disabled' : ''}>Hadiah Cepat</button>
          <button class="vb-btn vb-btn-blue" data-npc-special="${npcId}">${escapeHtml(prof.specialLabel)}</button>
        </div>
        ${giftTrayHtml}
      </div>
    </div>
  `;
}

function renderNoticeBoardModal(): string {
  const state = gameStore.state;
  const current = getStoryBannerText(state);
  const { story, relations } = ensureStoryAndRelations(state);
  const heroName = getHeroName(state);
  const checklist = getStoryProgressChecklist(state);
  const dailyBoard = ensureDailyQuestsForToday(state);

  return `
    <div style="display:flex;flex-direction:column;gap:11px;">
      <div class="vb-card" style="border-color:#68d391;background:linear-gradient(180deg,rgba(25,52,37,0.94),rgba(17,34,25,0.96));">
        <div style="font-size:16px;font-weight:800;color:#8ae0a8;margin-bottom:5px;">Jurnal Kisah & Papan Misi — Perjalanan ${escapeHtml(heroName)}</div>
        ${HERO_BACKSTORY_LORE.map(
          (line) => `<div style="font-size:12.5px;color:#f3efe2;line-height:1.5;margin-top:3px;">${escapeHtml(line)}</div>`
        ).join('')}
      </div>

      <div class="vb-card" style="border-color:#f6e05e;">
        <div style="font-size:14.5px;font-weight:800;color:#fef08a;margin-bottom:4px;">Misi Aktif — ${escapeHtml(current.title)}</div>
        <div style="font-size:13px;color:#fff8ea;line-height:1.45;margin-bottom:7px;">${escapeHtml(current.objective)}</div>
        <div style="display:flex;flex-direction:column;gap:4px;background:rgba(20,13,9,0.72);padding:8px 10px;border-radius:5px;border:1px solid #6b4c35;">
          ${checklist
            .map(
              (c) => `<div style="font-size:12.5px;color:${c.done ? '#8ae0a8' : '#fff6e5'};font-weight:${c.done ? '700' : '600'};">
                ${c.done ? '☑' : '☐'} ${escapeHtml(c.label)}
              </div>`
            )
            .join('')}
        </div>
        <div style="font-size:12.5px;color:#8ae0a8;margin-top:6px;font-weight:700;">Hadiah Bab: ${escapeHtml(current.rewardText)}</div>
      </div>

      <div class="vb-card" style="border-color:#d69e2e;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
          <div style="font-size:14.5px;font-weight:800;color:#fef08a;">Pesanan Harian Warga (Hari ${dailyBoard.generatedDay})</div>
          <div style="font-size:11.5px;color:#d6c3a8;">Selesaikan permintaan warga untuk Gold &amp; Hati (♥)</div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px;">
          ${dailyBoard.quests
            .map((q) => {
              const requester = NPC_PROFILES[q.npcId];
              const targetItem = ITEMS[q.targetItemId];
              const owned = countAvailableQuestItem(state, q.targetItemId);
              const ready = !q.completed && owned >= q.requiredQty;
              return `
                <div style="background:rgba(20,13,9,0.88);border:1.5px solid ${q.completed ? '#48bb78' : ready ? '#f6e05e' : '#6b4c35'};border-radius:6px;padding:9px 10px;display:flex;flex-direction:column;justify-content:space-between;gap:7px;">
                  <div>
                    <div style="display:flex;align-items:center;gap:8px;margin-bottom:5px;">
                      <img src="${requester.avatarPath}" alt="${escapeHtml(requester.name)}" style="width:32px;height:32px;border-radius:5px;border:1px solid #b88b52;object-fit:cover;image-rendering:pixelated;flex-shrink:0;" />
                      <div style="min-width:0;">
                        <div style="font-size:12.5px;font-weight:800;color:#fef08a;">${escapeHtml(q.title)}</div>
                        <div style="font-size:11px;color:#d6c3a8;">Dari ${escapeHtml(requester.name)}</div>
                      </div>
                    </div>
                    <div style="font-size:11.5px;color:#f3e6cf;line-height:1.4;margin-bottom:6px;">${escapeHtml(q.description)}</div>
                    <div style="display:flex;align-items:center;gap:7px;padding:5px 7px;border-radius:4px;background:#160f0a;border:1px solid #4c3321;">
                      ${renderIconHtml(q.targetItemId, 24)}
                      <div style="font-size:11.5px;">
                        <div style="font-weight:700;color:#fff6e5;">${escapeHtml(targetItem?.name ?? q.targetItemId)} ×${q.requiredQty}</div>
                        <div style="color:${owned >= q.requiredQty ? '#8ae0a8' : '#feb2b2'};font-size:11px;">Tas kamu: ${owned}/${q.requiredQty}</div>
                      </div>
                    </div>
                  </div>
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                    <div style="font-size:11px;font-weight:700;color:#f6e05e;">+${q.rewardGold}G · <span style="color:#f687b3;">+${q.rewardFriendship}♥</span></div>
                    <button class="vb-btn ${q.completed ? 'vb-btn-sec' : ready ? '' : 'vb-btn-sec'}" data-claim-daily-quest="${q.questId}" ${q.completed || !ready ? 'disabled' : ''} style="padding:4px 10px;font-size:11.5px;">
                      ${q.completed ? 'Tuntas ✓' : ready ? 'Serahkan' : 'Kurang Bahan'}
                    </button>
                  </div>
                </div>
              `;
            })
            .join('')}
        </div>
      </div>

      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(195px,1fr));gap:8px;max-height:200px;overflow-y:auto;">
        ${Object.values(NPC_PROFILES)
          .map((p) => {
            const pts = relations[p.id].points;
            const h = Math.min(5, Math.floor(pts / 20));
            return `
              <div class="vb-card" style="display:flex;align-items:center;gap:10px;">
                <img src="${p.avatarPath}" alt="${escapeHtml(p.name)}" style="width:46px;height:46px;border-radius:6px;border:1.5px solid #b88b52;object-fit:cover;image-rendering:pixelated;flex-shrink:0;" />
                <div style="min-width:0;">
                  <div style="font-size:13px;font-weight:800;color:#fff6e5;">${escapeHtml(p.name)}</div>
                  <div style="font-size:11px;color:#d6c3a8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(p.role)}</div>
                  <div style="font-size:12px;color:#f687b3;">${'♥'.repeat(h)}${'♡'.repeat(5 - h)} <span style="color:#e6d5bc;">(${pts})</span></div>
                </div>
              </div>
            `;
          })
          .join('')}
      </div>

      <div style="font-size:12px;color:#e6d5bc;font-weight:700;">
        Progres Bab Cerita: ${Object.values(STORY_CHAPTERS)
          .map((ch) => (ch.chapter < story.chapter ? `[✓ Bab ${ch.chapter}]` : ch.chapter === story.chapter ? `[★ Bab ${ch.chapter}]` : `[Bab ${ch.chapter}]`))
          .join(' → ')}
      </div>
    </div>
  `;
}

function renderPrologueModal(): string {
  const pageIdx = Math.max(0, Math.min(PROLOGUE_PAGES.length - 1, uiBridge.prologuePage));
  const page = PROLOGUE_PAGES[pageIdx];
  const isLast = pageIdx === PROLOGUE_PAGES.length - 1;
  const heroName = getHeroName(gameStore.state);

  return `
    <div style="display:flex;flex-direction:column;gap:11px;">
      <div style="position:relative;border-radius:8px;overflow:hidden;border:2px solid #d6a868;box-shadow:0 6px 20px rgba(0,0,0,0.65);">
        <img src="${page.art}" alt="${escapeHtml(page.title)}" style="width:100%;height:290px;object-fit:cover;display:block;" />
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(12,8,6,0.08) 45%,rgba(16,10,7,0.92) 100%);display:flex;align-items:flex-end;justify-content:space-between;padding:12px 16px;gap:12px;">
          <div style="display:flex;align-items:center;gap:12px;">
            <img src="${page.speakerAvatar}" alt="${escapeHtml(page.speakerName)}" style="width:62px;height:62px;border-radius:8px;border:2px solid #f6e05e;object-fit:cover;image-rendering:pixelated;flex-shrink:0;background:#1a110c;" />
            <div>
              <div style="font-size:11.5px;font-weight:800;color:#8ae0a8;letter-spacing:0.6px;text-transform:uppercase;">${escapeHtml(page.badge)}</div>
              <div style="font-size:19px;font-weight:800;color:#fef08a;margin-top:2px;">${escapeHtml(page.title)}</div>
              <div style="font-size:12px;color:#f3e6cf;">${escapeHtml(page.speakerName)}</div>
            </div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;padding-bottom:4px;">
            ${PROLOGUE_PAGES.map(
              (_, i) => `<span style="width:${i === pageIdx ? 20 : 9}px;height:9px;border-radius:999px;background:${i === pageIdx ? '#f6e05e' : '#75543a'};transition:all 0.2s;"></span>`
            ).join('')}
          </div>
        </div>
      </div>

      <div class="vb-card" style="background:rgba(20,13,9,0.92);border-color:#9c7444;padding:12px 15px;display:flex;flex-direction:column;gap:7px;">
        ${page.paragraphs
          .map((p) => `<div style="font-size:14px;line-height:1.58;color:#fff8ea;">${escapeHtml(p)}</div>`)
          .join('')}
      </div>

      ${
        isLast
          ? `<div class="vb-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border-color:#d6a868;padding:8px 12px;">
              <div>
                <div style="font-size:13px;font-weight:800;color:#fef08a;">Nama Pewaris Kebun & Verdant Blade</div>
                <div style="font-size:11.5px;color:#d6c3a8;">Kakek Rowan & warga Lembah Verdant akan menyapamu dengan nama ini.</div>
              </div>
              <input id="vb-hero-name-input" class="vb-input" type="text" maxlength="16" value="${escapeHtml(heroName)}" placeholder="Arel" style="width:190px;" />
            </div>`
          : ''
      }

      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div style="display:flex;gap:8px;">
          <button class="vb-btn vb-btn-sec" data-prologue-skip="1">⏭ Lewati Semua (Skip)</button>
          ${!isLast ? `<button class="vb-btn vb-btn-blue" data-prologue-scene="1">Masuk Scene Kedatangan ▸</button>` : ''}
        </div>
        <div style="display:flex;gap:8px;">
          ${pageIdx > 0 ? `<button class="vb-btn vb-btn-sec" data-prologue-prev="1">← Sebelumnya</button>` : ''}
          ${
            isLast
              ? `<button class="vb-btn" data-prologue-scene="1" style="padding:8px 18px;font-size:14px;">Masuk ke Lembah Verdant →</button>`
              : `<button class="vb-btn vb-btn-amber" data-prologue-next="1" style="padding:8px 18px;font-size:14px;">Lanjut Ilustrasi →</button>`
          }
        </div>
      </div>
    </div>
  `;
}

function renderStoryEventModal(): string {
  const ev = uiBridge.storyEvent;
  if (!ev) return '';

  const accentBorder =
    ev.kind === 'boss_intro' ? '#fc8181' : ev.kind === 'boss_victory' ? '#f6e05e' : '#68d391';
  const titleColor =
    ev.kind === 'boss_intro' ? '#feb2b2' : ev.kind === 'boss_victory' ? '#fef08a' : '#8ae0a8';

  return `
    <div style="display:flex;flex-direction:column;gap:12px;">
      <div style="position:relative;border-radius:8px;overflow:hidden;border:2px solid ${accentBorder};">
        <img src="${ev.bannerArt}" alt="${escapeHtml(ev.title)}" style="width:100%;height:132px;object-fit:cover;display:block;filter:brightness(0.75);" />
        <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,12,8,0.28) 0%,rgba(20,12,8,0.94) 100%);display:flex;align-items:flex-end;gap:12px;padding:12px 16px;">
          <img src="${ev.speakerAvatar}" alt="${escapeHtml(ev.speakerName)}" style="width:66px;height:66px;border-radius:8px;border:2px solid ${accentBorder};object-fit:cover;image-rendering:pixelated;flex-shrink:0;background:#1a110c;" />
          <div>
            <div style="font-size:12px;font-weight:800;color:${titleColor};text-transform:uppercase;letter-spacing:0.5px;">${escapeHtml(ev.subtitle)}</div>
            <div style="font-size:19px;font-weight:800;color:#fff8ea;margin-top:2px;">${escapeHtml(ev.title)}</div>
            <div style="font-size:12px;color:#e6d5bc;">${escapeHtml(ev.speakerName)}</div>
          </div>
        </div>
      </div>

      <div class="vb-card" style="background:rgba(20,13,9,0.92);border-color:#9c7444;padding:14px 16px;display:flex;flex-direction:column;gap:9px;">
        ${ev.paragraphs
          .map((p) => `<div style="font-size:14px;line-height:1.65;color:#fff8ea;">${escapeHtml(p)}</div>`)
          .join('')}
      </div>

      ${
        ev.rewardText
          ? `<div class="vb-card" style="border-color:#68d391;background:linear-gradient(90deg,rgba(27,64,43,0.92),rgba(20,42,30,0.96));font-size:13px;font-weight:800;color:#8ae0a8;">
              🎁 ${escapeHtml(ev.rewardText)}
            </div>`
          : ''
      }

      <div style="display:flex;justify-content:flex-end;">
        <button class="vb-btn" data-action="close_modal" style="padding:8px 18px;font-size:14px;">Lanjutkan Petualangan →</button>
      </div>
    </div>
  `;
}
