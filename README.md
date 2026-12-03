# Project Verdant Blade — Farming Action-RPG

2D Farming Action-RPG built with **Phaser 3**, **TypeScript**, and **Vite**, combining daily crop farming, ranching, fishing, wilds hunting, town NPC relationships & schedules, weapon crafting/forging, real-time combat with Rune skills, and atmospheric dungeon exploration.

## Highlights
- **Farming & Ranching:** Till soil, water, fertilize, plant seasonal crops, raise chickens/cows, and ship produce via the Shipping Bin.
- **Fishing & Hunting (`Paket Pancing & Berburu`):** Receive a free baitless Bamboo Rod from Finn at the Danau Selatan dock, fish biome-specific species across every river/lake with swimming fish shadows, and hunt wild prey with the Hunter's Bow.
- **Real-Time Combat & Dungeons:** Combos, dash invulnerability frames, Rune abilities, elemental affinities, East Ruins (`Elder Bramble Warden`), and Forest Dungeon (`Shadowfang Alpha`).
- **Living World & Atmosphere:** Dynamic day-to-night sun lighting, drifting cloud shadows, wind sway, village NPC schedules, interiors (Player Farmhouse, Inn Tavern, Livestock Barn), and expanded biomes (Hutan Rimba & Dataran Tinggi Kristal).
- **96×96 HD 2D Hero Prototype:** Smooth 8-frame articulated walk cycle (`player_hd_walk.png`) paired with `96×96` 14-column action sprite sheet (`player_hd.png`) for combat, farming tools, and fishing.

## Controls
- **Move:** `WASD` / `Arrow Keys`
- **Action / Tool / Attack:** `Space` / `Left Click` (hold to charge)
- **Interact / Talk / Gather / Shop:** `F` or `E`
- **Dash:** `Shift`
- **Rune Skills:** `Q`, `R`, `T`
- **Quickbar Slots:** `1`–`9`
- **Menu / Inventory / Map:** `Tab` / `M`

## Getting Started

```bash
npm install
npm run dev
```

### Verification & Production Build
```bash
npm test       # Vitest unit tests (10 suites)
npm run build  # TypeScript check (tsc --noEmit) + Vite production bundle
```

## Conversation Logs
Full development conversation logs and raw transcripts are archived in:
- [conversation.md](logs/conversation/conversation.md) (readable Markdown summary)
- [transcript.jsonl](logs/conversation/transcript.jsonl) & [transcript_full.jsonl](logs/conversation/transcript_full.jsonl)
