# PVFX effects to regenerate

The game's art is drawn at **0.25–0.6 world px per art pixel**:

| Art | World px per art pixel |
|---|---|
| Unit sheets | 0.25–0.58 |
| Maps | 0.42 |
| Towers | 0.56 |

An effect only matches if it can cover its job at that density. Effects are drawn at about **0.5 world px per pixel** (`PV_K` in `index.html`).

The effects below would need chunkier pixels (0.7–2.1) to be big enough, so they are switched off in `PV_OFF`. Their hooks are still in place. To bring one back:

1. Redraw it at the size below.
2. Run `python3 tools/pvfx.py`.
3. Remove the effect from `PV_OFF` and give it a density in `PV_K`.

"Visible" is the drawn content. Leave a few pixels of margin around it in the frame.

## World effects

### Area effects

| Effect | Used for | Now (visible px) | Needed (visible px) |
|---|---|---|---|
| impacts_shockwave-ring | champion abilities, tower collapse, ascension | 109×48 | **~360×120** (flat ground ring) |
| telegraphs_aoe-circle-warn | warning before every wish lands | 96×56 | **~400×140** (wish areas are 120–230 world px wide) |
| telegraphs_meteor-shadow | shadow under each meteor | 59×38 | **~88×56** |

### Unit effects

| Effect | Used for | Now (visible px) | Needed (visible px) |
|---|---|---|---|
| status_power-up-aura | champion ascension | 51×56 | **~120×140** |
| nature_bloom-heal | Verdant and Dragon AoE heals | 34×58 | **~56×80** |

### Status auras

These are about a unit's height, roughly 44 world px.

| Effect | Status | Now (visible px) | Needed (visible px) |
|---|---|---|---|
| status_burning-aura | burning | 46×63 | **~64×88** |
| status_frozen-chill | frozen | 39×47 | **~72×88** |
| status_poisoned | acid | 55×60 | **~80×88** |
| status_slowed | chill or slow | 48×39 | **~88×72** |
| status_electrified | shocked (0.6 s) | 44×50 | **~80×88** |
| status_blessed | damage buff | 32×55 | **~56×88** |
| status_haste | Holy Rage | 63×45 | **~88×64** |
| status_bleeding | unused: the game has no bleed | 33×46 | ~56×80 |

## HTML UI overlays

The HTML UI is painted at high resolution:

- The gold icon is 206 px of art shown at 20 CSS px.
- Card portraits are 76 px of art shown at 38 CSS px.

Pixel-art overlays there are 3–16× chunkier than the UI. Redraw these in the UI icon style, with smooth painted frames of about 128 px, not chunky pixel art.

| Effect | Where |
|---|---|
| ui_coin-pickup | gold counter, whenever gold goes up |
| ui_gem-pickup | end-of-match gem reward |
| ui_level-up | unit upgrade (sheet portrait) and Forge rows. The pixel version still plays in battle on champion ascension, where it matches. |
| ui_heal-plus | unused: the game has no floating heal numbers |

## Kept

These are drawn at 0.3–0.6 world px per pixel:

- **Hits and deaths:** hit-spark, crit-hit, metal-clang, magic-hit, block-guard, death-poof
- **Telegraphs:** lock-on-reticle
- **Dust:** landing-dust, skid-dust, footstep-puff, dust-puff
- **Support and unit effects:** holy-heal, shield-bubble, grave-rise, soul-harvest, stun-stars
- **Arrows:** buff-arrow and debuff-arrow (in battle)
- **Map ambience:** drawn at 0.45, which suits these loops at any size
