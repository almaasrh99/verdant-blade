import { ITEMS } from '../data/items';
import { getIconSheetConfig } from '../systems/IconVisuals';

export function iconStyle(iconCol: number, iconRow: number, sizePx = 32): string {
  const cfg = getIconSheetConfig();
  const sheetW = cfg.cols * sizePx;
  const sheetH = cfg.rows * sizePx;
  const bx = -iconCol * sizePx;
  const by = -iconRow * sizePx;
  const rendering = cfg.isHd ? 'auto' : 'pixelated';
  return `width:${sizePx}px;height:${sizePx}px;display:inline-block;flex-shrink:0;background-image:url('${cfg.path}');background-size:${sheetW}px ${sheetH}px;background-position:${bx}px ${by}px;image-rendering:${rendering};filter:drop-shadow(0 2px 2px rgba(0,0,0,0.65));`;
}

export function renderIconHtml(itemId: string, sizePx = 32): string {
  const item = ITEMS[itemId];
  if (!item) return `<span style="width:${sizePx}px;height:${sizePx}px;display:inline-block;"></span>`;
  return `<span style="${iconStyle(item.iconCol, item.iconRow, sizePx)}"></span>`;
}

export function escapeHtml(str: string): string {
  return str
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

export const UI_CSS = `
  .vb-panel {
    background: linear-gradient(180deg, rgba(48, 33, 24, 0.95) 0%, rgba(30, 20, 15, 0.97) 100%);
    border: 2px solid #b88b52;
    border-radius: 8px;
    color: #fff6e5;
    box-shadow:
      inset 0 0 0 2px #3b2619,
      inset 0 1px 0 rgba(255, 232, 184, 0.24),
      0 8px 22px rgba(8, 5, 3, 0.72);
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.85);
  }
  .vb-btn {
    background: linear-gradient(180deg, #3c9b64 0%, #276e44 100%);
    color: #fffdf7;
    border: 1.5px solid #8ae0a8;
    border-radius: 6px;
    padding: 6px 12px;
    font-family: inherit;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.2px;
    cursor: pointer;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.75);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.25), 0 2px 0 rgba(12, 24, 16, 0.75);
    transition: transform 0.08s ease, filter 0.12s ease;
  }
  .vb-btn:hover:not(:disabled) { filter: brightness(1.12); }
  .vb-btn:active:not(:disabled) { transform: translateY(1px); }
  .vb-btn:disabled { opacity: 0.45; cursor: not-allowed; filter: grayscale(0.4); }
  .vb-btn-sec {
    background: linear-gradient(180deg, #5c4332 0%, #3d2c20 100%);
    border-color: #a6825c;
  }
  .vb-btn-blue {
    background: linear-gradient(180deg, #3a7ec2 0%, #24558a 100%);
    border-color: #90cdf4;
  }
  .vb-btn-amber {
    background: linear-gradient(180deg, #d6932b 0%, #9b6414 100%);
    border-color: #f6e05e;
  }
  .vb-btn-red {
    background: linear-gradient(180deg, #c53b3b 0%, #862222 100%);
    border-color: #feb2b2;
  }
  .vb-bar-wrap {
    height: 15px;
    background: #17100c;
    border: 1.5px solid #6e4e35;
    border-radius: 4px;
    overflow: hidden;
    position: relative;
    box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.75);
  }
  .vb-bar-gloss {
    position: relative;
    height: 100%;
    transition: width 0.15s ease-out;
  }
  .vb-bar-gloss::after {
    content: '';
    position: absolute;
    top: 1px;
    left: 2px;
    right: 2px;
    height: 4px;
    background: rgba(255, 255, 255, 0.28);
    border-radius: 2px;
  }
  .vb-bar-label {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 6px;
    font-size: 11px;
    font-weight: 800;
    color: #fffdf7;
    text-shadow: 0 1px 2px #000, 0 0 4px rgba(0,0,0,0.9);
  }
  .vb-vignette {
    position: absolute;
    inset: 0;
    pointer-events: none;
    box-shadow: inset 0 0 95px rgba(220, 38, 38, 0.65);
    animation: vbPulse 1.1s infinite alternate;
  }
  @keyframes vbPulse { from { opacity: 0.35; } to { opacity: 0.92; } }
  .vb-slot {
    width: 52px;
    height: 52px;
    background: linear-gradient(180deg, rgba(35, 24, 18, 0.95), rgba(20, 13, 10, 0.98));
    border: 2px solid #7d5b3e;
    border-radius: 6px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    box-shadow: inset 0 2px 5px rgba(0,0,0,0.65);
    transition: border-color 0.12s ease, transform 0.08s ease;
  }
  .vb-slot:hover { border-color: #d6a868; }
  .vb-slot.active {
    border-color: #f6e05e;
    background: linear-gradient(180deg, rgba(72, 50, 26, 0.96), rgba(40, 27, 14, 0.98));
    box-shadow: inset 0 0 8px rgba(246, 224, 94, 0.35), 0 0 12px rgba(246, 224, 94, 0.55);
    transform: translateY(-2px);
  }
  .vb-keycap {
    position: absolute;
    top: 2px;
    left: 3px;
    font-size: 11px;
    font-weight: 800;
    line-height: 1;
    padding: 1px 4px;
    border-radius: 3px;
    background: rgba(15, 10, 7, 0.85);
    color: #f7e6c4;
    border: 1px solid rgba(184, 139, 82, 0.45);
  }
  .vb-qty-badge {
    position: absolute;
    bottom: 2px;
    right: 3px;
    font-size: 11px;
    font-weight: 800;
    line-height: 1;
    padding: 1px 4px;
    border-radius: 3px;
    background: rgba(15, 10, 7, 0.85);
    color: #fef08a;
  }
  .vb-modal-backdrop {
    position: absolute;
    inset: 0;
    background: rgba(10, 7, 5, 0.68);
    backdrop-filter: blur(2px);
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: auto;
    z-index: 40;
  }
  .vb-modal-backdrop.dialogue-mode {
    align-items: flex-end;
    padding-bottom: 24px;
    background: rgba(10, 7, 5, 0.38);
    backdrop-filter: none;
  }
  .vb-modal-backdrop.prologue-mode {
    background: rgba(9, 6, 4, 0.84);
    backdrop-filter: blur(4px);
  }
  .vb-modal {
    width: min(900px, 94vw);
    max-height: 86vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .vb-modal.dialogue-box {
    width: min(780px, 92vw);
  }
  .vb-modal.story-box {
    width: min(760px, 94vw);
  }
  .vb-modal.lore-box {
    width: min(860px, 95vw);
  }
  .vb-cinema-top {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 54px;
    background: linear-gradient(180deg, rgba(10, 7, 5, 0.96) 0%, rgba(16, 11, 8, 0.88) 100%);
    border-bottom: 2px solid #9c7444;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 18px;
    z-index: 45;
    pointer-events: auto;
  }
  .vb-cinema-bottom {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    background: linear-gradient(0deg, rgba(10, 7, 5, 0.98) 0%, rgba(18, 12, 9, 0.9) 100%);
    border-top: 2px solid #9c7444;
    padding: 12px 20px 14px;
    display: flex;
    justify-content: center;
    z-index: 45;
    pointer-events: auto;
  }
  .vb-input {
    background: rgba(17, 11, 8, 0.96);
    border: 2px solid #9c7444;
    border-radius: 6px;
    padding: 7px 12px;
    color: #fff6e5;
    font-family: inherit;
    font-size: 14px;
    font-weight: 700;
    outline: none;
    transition: border-color 0.14s ease;
  }
  .vb-input:focus { border-color: #f6e05e; }
  .vb-scroll {
    overflow-y: auto;
    padding: 14px 16px;
  }
  .vb-scroll::-webkit-scrollbar { width: 8px; }
  .vb-scroll::-webkit-scrollbar-track { background: #1a110c; border-radius: 4px; }
  .vb-scroll::-webkit-scrollbar-thumb { background: #7d5b3e; border-radius: 4px; border: 1px solid #b88b52; }
  .vb-tab {
    padding: 9px 16px;
    background: #231710;
    color: #cbb89d;
    border: 1.5px solid #6b4c35;
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    cursor: pointer;
    font-family: inherit;
    font-weight: 700;
    font-size: 13px;
    transition: background 0.12s ease, color 0.12s ease;
  }
  .vb-tab:hover { color: #fff6e5; background: #362419; }
  .vb-tab.active {
    background: linear-gradient(180deg, #4b3424 0%, #342318 100%);
    color: #fef08a;
    border-color: #d6a868;
  }
  .vb-card {
    background: linear-gradient(180deg, rgba(64, 45, 34, 0.92) 0%, rgba(45, 31, 23, 0.96) 100%);
    border: 1.5px solid #75543a;
    border-radius: 6px;
    padding: 10px 11px;
    box-shadow: inset 0 1px 0 rgba(255, 228, 178, 0.12);
  }
  .vb-muted { color: #d6c3a8; }
  .vb-mono { font-family: Consolas, 'Courier New', monospace; }
`;
