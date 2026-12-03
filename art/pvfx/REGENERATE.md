# PVFX effects to regenerate

The game's art is drawn at **0.25–0.6 world px per art pixel**:

| Art | World px per art pixel |
|---|---|
| Unit sheets | 0.25–0.58 |
| Maps | 0.42 |
| Towers | 0.56 |

An effect only matches if it can cover its job at that density. Effects are drawn at about **0.5 world px per pixel** (`PV_K` in `index.html`).

Effects in `PV_OFF` are switched off, but their hooks are still in place. To bring one back:

1. Redraw it at the size below.
2. Run `python3 tools/pvfx.py`.
3. Remove the effect from `PV_OFF` and give it a density in `PV_K`.

"Visible" is the drawn content. Leave a few pixels of margin around it in the frame.

## Still off

| Effect | Why | Needed (visible px) |
|---|---|---|
| status_bleeding | unused: the game has no bleed | ~56×80 |
| ui_heal-plus | unused: the game has no floating heal numbers | smooth, ~128 px frames |

## Kept

### Drawn at 0.3–0.6 world px per pixel

- **Hits and deaths:** hit-spark, crit-hit, metal-clang, magic-hit, block-guard, death-poof
- **Telegraphs:** lock-on-reticle, meteor-shadow
- **Dust:** landing-dust, skid-dust, footstep-puff, dust-puff
- **Support and unit effects:** holy-heal, nature bloom-heal, shield-bubble, grave-rise, soul-harvest, stun-stars, power-up-aura (champion ascension)
- **Status auras:** burning-aura, frozen-chill, poisoned, slowed, electrified, blessed, haste
- **Arrows:** buff-arrow and debuff-arrow (in battle)
- **ui_level-up-pixel:** the original pixel level-up, played over the champion on ascension
- **Map ambience:** drawn at 0.45, which suits these loops at any size

### Scaled to an area

These two flat rings are stretched to the actual radius, not drawn at a fixed density (`pvRing` in `index.html`):

- **telegraphs_aoe-circle-warn:** each wish's radius (`WISH_R`, or `PV_WR` for wishes with no radius)
- **impacts_shockwave-ring:** each champion ability's radius (`PV_AR`), 90 for a tower collapse, 60 for ascension

### Smooth UI overlays

These are painted art, not pixel art. They are drawn with smoothing on, as DOM overlays of 48–60 CSS px:

| Effect | Where |
|---|---|
| ui_coin-pickup | gold counter icon, whenever gold goes up |
| ui_gem-pickup | the 💎 in the end-of-match gem reward |
| ui_level-up | unit upgrade (sheet portrait) and Forge rows |
