# SKYJINN

Mobile tug-of-war auto-battler (inspired by Art of War: Red Tides). Fantasy mixed with advanced technology.

## Play
Open `index.html` in a phone browser. Everything (code, sprites, maps) is embedded in that one file, except the music in `audio/`.

**Landscape only.** In portrait, a full-screen prompt (logo, rotating phone, "Rotate your phone to play") covers the game, and a running match pauses behind it, resuming when the phone is turned back. The first tap on any start-menu button asks the browser for fullscreen and a landscape orientation lock. Where that's unsupported (iOS Safari), the game just continues. The ⛶ button next to music toggles fullscreen.

**Install.** `manifest.json` declares `"display": "fullscreen"` and `"orientation": "landscape"`, with the dark `#140e09` background and icons made from the logo. Together with `sw.js`, "Add to Home screen" launches SKYJINN fullscreen with no browser bar.

**Android (Google Play, Trusted Web Activity).** `android/` is the Bubblewrap TWA project.
- **App:** package `com.skyjinn.game`, version 1 (1.0.0).
- **SDK levels:** minSdk 24, targetSdk and compileSdk 36.
- **Display:** landscape, immersive fullscreen.
- **Splash:** the title background with the logo, centre-cropped.
- **Content:** it opens https://skyjinn.netlify.app/.

Building and signing:
- Build with `cd android && ./gradlew bundleRelease`. This needs an Android SDK; set `sdk.dir` in `android/local.properties`.
- Sign the bundle with the upload key using `jarsigner` (alias `skyjinn`).
- The upload keystore is **not** in the repo (`.gitignore`), so keep your backup.

Removing the browser bar:
- `/.well-known/assetlinks.json` lists the upload key's SHA-256. That proves the app owns the site, so the app opens without a browser bar.
- After the first Play upload, add Google Play's app-signing key fingerprint with `python3 tools/add_play_fingerprint.py AB:CD:…`.
- `tools/assetlinks.template.json` shows the final shape.

Store pages and installability:
- Store pages: `/privacy/` (privacy policy) and `/support/` (contact).
- `manifest.json` has 192 and 512 icons, plus 192 and 512 maskable icons (`icon-maskable-*.png`: the logo inside the safe zone, on the title art).
- The service worker caches every game file, the store pages and the icons, so the app works offline.

**Hosting.** `.github/workflows/pages.yml` publishes the game to GitHub Pages on every push to main, at https://heytylo-png.github.io/SKYJINN/. It publishes only `index.html`, `sw.js`, the manifest, the icons and `audio/`.
- One-time setup: in the repo, go to **Settings → Pages → Source** and choose **GitHub Actions**.
- Netlify can stay on for PR previews.

**Offline cache.** `sw.js` is cache-first, so a return visit loads entirely from the cache and downloads nothing.
- The browser re-checks the small `sw.js` on each visit.
- Bumping its `VERSION` (do it whenever `index.html` changes) makes the browser download the new game once in the background and swap caches.
- The page then reloads itself, but only on the menu, never mid-battle.

**Match pacing (balance pass).** Tuned with the headless simulator so that equal AIs usually finish by base destruction.

| Setting | Value |
|---|---|
| Base (anchor) HP | 3000 |
| Siege `anchorMult` | 2.0 |
| Champions vs bases | ×1.5 |
| Tower | 30 damage, 200 range |
| `HOME_DEF` / `HOME_DMG` | 0.10 |

- **Base-damage ramp:** ×0.6 before 2:30 (early fortification), ×1 until 4:00, ×2 from 4:00 (HUD shows "BASE DMG ×2"), ×3 in the final minute (**☠ SUDDEN DEATH**).
- **Sudden-death pressure:** in the final minute, each base also loses 1.5 HP/s per enemy ground unit in its half of the map.
- **Breach:** a unit that survives 3 s at the enemy base deals a one-time 60.
- **Income growth:** wave income grows 10% per wave, capped at ×2.
- **Gate rule:** at the enemy gate, ranged and siege units fire on the base. Melee units do too, unless a foe is in contact.
- **Ranks:**
  - Melee units pass through ranged allies.
  - A unit blocked for 0.6 s sidesteps into the freer neighbouring row.
- **Faction stats:** `FACMOD` multipliers were re-tuned per faction.
- **Simulator:**
  - `window.__sky.sim(faction, diff, true, enemy, map)` runs one AI-vs-AI match headless.
  - `node tools/simrun.js <reps> out.json` runs every ordered faction pair on all 3 maps at Normal and Hard, 4 browsers in parallel.
  - `python3 tools/simstat.py out.json` prints the summary.
  - Target search, rank blocking and separation scan x-sorted lists, which keeps big late-game armies fast.
- **Online match (prototype):** open the game with `?mp=<match id>` in two windows while `node tools/mp-relay.js` runs; Both players play; the second sees the battle mirrored. `node tools/mptest.js` runs the two-browser tests. Without `?mp=` nothing changes. See [docs/multiplayer-design.md](docs/multiplayer-design.md).

**Camera.** Each map shows a vertical slice of the 300-unit world (`VIEW`, set in `setView()`), cropped from the top so the sky and mid layers lose their upper part instead of shrinking.

- **Slice size:** the slice ends just below the lane. It is only as tall as needed for the lane to sit in the bottom 40% and for the towers to clear the top HUD. That works out to about 199 units on Desert Ruins, 206 on Sky Bridge and 231 on Volcanic Wastes.
- **Unit size:** a normal unit is about 16% of battlefield height (14% on Volcanic Wastes).
- **Fliers:** they cruise at 30–47% of the visible slice.

**Unit spacing.**
- Every ground unit spawns at a random depth across the full lane (`GY`) and drifts back to that depth while marching.
- Units close only 35% of the vertical gap to a target, so groups move in loose ranks.
- The separation radius is 40% larger.
- At most 3 ground units can share a 14×8 spot; extras slide toward the emptier lane edge.

**Ranks and contact.** Ground units march in 5 rows across the lane depth; each new unit takes the next row.
- Melee units stop at attack range measured from the drawn bodies, so fighters meet edge to edge instead of walking into each other.
- A unit whose row is blocked by an ally just ahead holds position right behind it.
- Allies separate at 1.4× their drawn width. Depth counts 3.5× in that test, so neighbouring rows don't shove each other sideways.
- Enemies are only kept from overlapping, so melee can still connect.

**Particles.** Every particle lives at most 1.5 s and fades out. There are at most 250 at once (oldest removed first). Verdant ground flowers also last at most 1.5 s, capped at 60.

**Aiming a wish.** A 10% dark tint covers the battlefield, plus a dashed, slowly turning ellipse on the ground under the finger or cursor showing the wish's area. The Shield Dome uses an 80 px radius.

**Toasts.** Toasts show in a small strip just above the unit bar for 1.8 s. A wish description appears only the first time that wish is armed in each match.

**Wish effects.** The `wish_fx` sheets play at 10 fps, and each frame crossfades into the next by its fractional time.
- **Timing:** frames 1–4 build up once, frames 5–12 ping-pong for the whole power's duration, and frames 13–16 close it out. The effect fades in over 0.25 s and out over 0.4 s.
- **Layout:** each faction power is 3 copies across its area (left, centre, right). Each copy is 70–100% scale with a 0–0.3 s start offset, and some are mirrored, so one sheet's edges are covered by the next. Every copy draws the full 256×256 cell, bottom-centre on the lane's feet line at the tapped world x, and scrolls with the camera.
- **Draw order:** Sandstorm, Airstrike, Meteor Shower and Divine Judgment draw in front of units. The other powers draw behind them.
- **Damage timing:** a power's damage, zone and summons land when the loop starts (0.4 s after the cast), in sync with the art.
- **Particles:** each power adds particles on top:
  - dust streaks for Sandstorm
  - falling leaves for Overgrowth
  - crimson drops and splashes for Acid Rain
  - spark bursts for EMP
  - embers for Meteor Shower, with a shake of 4 on each impact
  - smoke and shake for Airstrike
  - rising gold sparkles for Divine Judgment, plus a white 0.1 s flash at the peak
  - teal wisps for Plague of Bones
  - teal sparkles on the Shield Dome, which stays a single centred copy

**Airstrike and Meteor Shower** use their own 4-frame sprite sheets in `art/wish_fx/drops/`: `goblin_bomber.png` (300×210 frames, faces right) and `meteor.png` (306×346 frames, falls toward the bottom-right). `python3 tools/wishdrops.py` embeds them as `DROP_DATA` and measures the meteor's rock and its drawn flight angle. Both play at 12 fps.
- **Airstrike:** the bomber (`BOMBER_S` 0.28×) crosses the whole screen high up, from off-screen to off-screen, mirrored when it flies left. It drops bombs over the target that arc down and blast where they land.
- **Meteor Shower:** each meteor (`METEOR_S` 0.22×) spawns above the top of the screen and flies diagonally to its ground target, along the art's own angle (mirrored for the enemy). A glow marks each landing spot.

**Readability.**
- Every unit sprite has a 1px dark outline: a cached silhouette of its sheet, drawn 1 screen px out in four directions.
- The mid and ground map layers are dimmed: Volcanic Wastes ×0.75, Desert Ruins and Sky Bridge ×0.85. The sky is unchanged.
- Buffed units shed 3 small gold sparkles every 0.4 s.
- A unit in Holy Rage gets a pulsing gold team ring; there is no glow shape over the sprite.
- Heal and ability rings are 1.5px wide, start at 60% opacity, expand once and are gone within 0.4 s.
- Team rings under units are 1.0× unit width at 55% opacity.

**Pixel UI kit.** The menus and HUD use the art in `art/ui_kit/`, which `tools/uikit.py` embeds as `UI_KIT`. At startup each piece becomes a `--k-<name>` CSS variable. Frames are drawn with `border-image` 9-slicing at the slice insets from `ui_kit.json`, with corners scaled uniformly to phone size and `image-rendering: pixelated`.

**UI kit 2.** `art/ui_kit2/` (cut from the magenta sheets in `art/ui_kit2/src/` by `tools/import_uikit2.py`; slice insets in `ui_kit2.json`) is embedded into `UI_KIT` by the same `tools/uikit.py` run. It supplies:
- **Plates** for buttons: navy (pressed: blue, disabled: stone) and teal for the main action (pressed: cyan, disabled: slate).
- **Card frames**: in battle, bronze for tier 1, silver for tier 2, gold for tier 3, cyan when selected, iron when you can't afford the unit, and the ornate gold frame for champions (violet when selected). The faction picker and campaign stages use brass, and boss stages the violet frame. The MVP card uses ornate gold.
- **The gold box**, on the square navy plate.
- **The Wish and Shield buttons.** They're framed by `::before`, so the frame can animate: a steel shimmer while charging, a burst when they become ready, then a gold shimmer.
- **A spinning coin** next to your gold, and **a spinning gem** wherever gems are shown (`GEM`).
- **The end screen**: the Victory or Defeat banner plays once, and a star burst plays over each earned campaign star.
- With reduced motion, the spins and frame shimmer don't animate and the banners show their last frame.

- **Windows:** every overlay sits in a `panel_large` window. Sub-sections use `panel_medium`, and titles sit on `bar_top`.
- **Buttons:** `btn_brass` for normal actions and `btn_teal` for main actions (Play, Next stage, Resume, Fight, Upgrade).
  - When pressed, teal buttons switch to `btn_teal_pressed`. Brass buttons shift their content down 2px, because their pressed art matches the normal art.
  - Disabled buttons use `btn_*_disabled`.
- **Cards:** faction picker, campaign stages and unit cards use `card_normal`.
  - `card_selected` marks the chosen faction, the next stage, and the unit whose info sheet is open.
  - `card_locked` marks locked stages.
  - `card_champion` is the champion card. Its crown is split off by the embed tool so the 9-slice does not stretch it.
- **HUD:** `bar_hp` and `bar_progress` are drawn on the canvas around the base health bars and the wave timer.
  - `badge_teal` shows owned-unit counts. `badge_red` marks warnings: can't afford, and army full.
  - `star_*` icons show stars on campaign stages and the end screen.
  - The icons replace the old top-left buttons and also mark gold, income, settings and Play.
- **Start menu changes:** the difficulty is now picked first (and remembered), then ⚔ PLAY starts the match. A ⚙ settings window toggles sound, music and fullscreen.

**Music.** Real MP3 tracks in `audio/` replace the old procedural loop:
- `music_menu` loops on the start menu and campaign screen.
- `music_desert`, `music_bridge` and `music_volcano` loop in battle on the matching map.
- `sting_victory` or `sting_defeat` plays once on the end screen, after the battle music stops.

One `<audio>` element plays the music (loop, volume 0.5) and crossfades over 1 s when the track changes. Stings play at 0.7 on their own element. Browsers block autoplay, so music starts on the first tap. The 🎵 toggle is saved to localStorage. Music pauses while the tab is hidden and resumes when it comes back. The service worker pre-caches the tracks for offline play. 

**Sound effects.** Sampled SFX from `art/sfx/` (Kenney Impact Sounds, CC0) are embedded as `SFX_DATA` by `tools/sfx.py`. At startup they are decoded into Web Audio buffers. Each play picks a random variant at ±8% playback rate and goes through the SFX gain, so 🔊 mutes them. Per-sound minimum gaps still apply, and off-screen sounds are skipped.
- Melee unit attacks play a `slash` swing, and the impact lands about 0.09 s later.
- Tank and champion melee plays `hit_heavy`.
- Every other hit on a unit sounds like the target's material:
  - `hit_metal`: Knights, Automatons, Goblin vehicles and armored units.
  - `hit_flesh`: Mutants, Dragons and other organic units.
  - `hit_wood`: Verdant and wooden siege.
  - `hit_bone`: Undead.
  - `hit_stone`: Magma Golem and Storm Coil.
  - `hit_light`: swarm units.
- `base_hit`: anything hitting a tower.
- `wave_start`: each wave.
- `buy`: buying a unit or income.
- `upgrade`: unit tier ups and Forge upgrades.
- `ui_click`: menu buttons.
- `ui_nope`: can't afford.

- Projectile launches, by shooter:
  - `zap`: Sparkcaster, Storm Coil, Wraith, Lich, Necromancer casts, and tower shots.
  - `laser`: Drone Swarm, Arc Gunner, Aero Drone.
  - `bolt`: Rail Cannon.
  - `rocket`: Rocket Battery, Warboss and Gyrocopter rockets, and the Interceptor's missile. Three recorded launch variants (ignition thump, rising hiss, crackle, fly-off) at volume 0.25, with at least 0.12 s between plays so a Rocket Battery salvo stays readable.
  - Synth `gun`: Goblin rifles, gatlings, flak and the Junk Tank.
  - Other shooters are silent at launch; their impacts still play a sound.
- `explosion`: lobbed and siege impacts, machine deaths, and most champion abilities and wishes.
- `explosion_big`: tower state changes, meteor and airstrike impacts, and champion deaths.
- `bolt`: Sandstorm, Divine Judgment and lightning.
- `emp`: EMP Blast and the Colossus shockwave.
- `shield`: Shield Dome casts and hits on energy shields.
- `splat`: Mutant bile hits, bile lobs and Acid Rain.
- `heal`: every heal tick.

Only the synth `gun`, plus the death and lob-launch thumps, are still synthesized.

## Factions (16)
Djinn · Verdant · Mutants · Magic Knights · Goblins · Undead · Automatons · Dragons · Fallen Host · Everwinter Court · Starless · Kitsune Clan · The Abyssal · The Fallen Paragons · Stonehold Dwarves · Eclipse Valkyries

Drawn sprite sheets (idle, walk, attack, death) done for all eleven factions. Painted unit art done for all of them.

### Fallen Host, Everwinter Court, Starless
| Faction | Units | Champion (every 6s) | Traits | Wish |
|---|---|---|---|---|
| **Fallen Host** (`demon`) | Cinderlings ×3, Penitent Colossus, Choir Archon (hits air, burns), Blade Seraph, Burning Herald, Chainwarden, Brimstone Censer (burning splash), Flame Sister (allies near her heal 25% of damage dealt) | Fallen Archangel: ring of hellfire | +25% damage, lose 1% max HP/s while fighting; explode on death for 20% max HP nearby | **Fallen Judgment**: a sigil opens, a burning spear falls into it, the ground erupts |
| **Everwinter Court** (`frost`) | Rime Wolves ×3, Frost Troll, Rimewitch (hits air), Skate Assassin, Aurora Serpent, Frost Hydra (frost beam), War Mammoth (lobbed boulder), Cryo Embalmer (heal + small shield) | Winter Matriarch: freezes nearby enemies 1.5s | Frostbite: hits slow 15% for 2s; 3 stacks freeze 1s (champions immune) | **Absolute Zero**: crystals freeze everything inside for 1.6s, then chill and wound |
| **Starless** (`void`) | Star Mites ×3, Hollow Colossus, Void Seer (beam, hits air), Rift Stalker (blinks to the backline every 8s), Night Wyrm, Grasper, Gravity Maw (splash that drags enemies together), Star Shepherd (shields, even at full HP) | The Devourer: pulls nearby enemies in and bites | Once per unit at 50% HP: blink 40px back, untargetable 1s; kills heal the killer 15% | **Black Hole**: pulls enemies in for 3s, then bursts |
| **Kitsune Clan** (`kitsune`) | Fox Kits ×3, Oni Bodyguard, Shuriken Thrower (small splash, hits air), Shadow Ninja (blinks to the backline every 8s), Paper Crane Swarm, Kitsune Kunoichi, Firework Monk (burning splash), Illusionist (heal + fresh decoy) | Nine-Tailed Kitsune: volley of fox-fire orbs (3/6/9 by tier) | Decoy: the first hit on each unit strikes an illusion; Fox-fire: units burst on death and burn enemies nearby | **Hundred Foxes**: ghost foxes stampede for 5s, burning and slowing enemies |
| **The Abyssal** (`abyss`) | Merfolk Raiders ×3, Great White Warlord (bleeding hits, double frenzy), Siren (charm), Eel Stalker (blinks to the backline), Manta Ray Riders, Pufferfish Spiker, Tidewarden (tidal siege), Tide Priestess | The Kraken Queen: tentacle slam that drags enemies in and stuns them | Tidal: hits slow 15%; Blood in the Water: enemies below half health bleed, nearby Abyssal units frenzy (+25% attack speed, +10% move) and heal 5% when a bleeding enemy dies | **The Maelstrom**: a whirlpool drags and drowns enemies for 4s |
| **The Fallen Paragons** (`para`) | Tainted Sidekicks ×3 (flying kicks), Bloodrage (ground-slam splash), Glare (flies, twin heat beams that pierce armor; tier 3 uses `beam_para`), Afterimage (very fast, three hits per attack), Skyfather (flies, dive punch), Mirrormind (flying anti-air disruptor, long whip reach, 30% slow for 1.5s), The Despot (two homing crimson eye beams that arc onto the target), Beacon (golden shields on every nearby ally) | The Paragon (flies, dives onto foes): shockwave punch, a golden fist through the enemy line | Corruption: each enemy killed has a 15% chance to rise as a Tainted Sidekick on our side | Fall from Grace: the Paragon dives from above the screen onto the densest enemy cluster near the tap, then a gold shockwave (140 damage, knockback) and a smoking crater |
| **Stonehold Dwarves** (`dwarf`) | Clan Axemen ×2, Shieldwall (hammer splash), Rune Crossbow (rune bolts pierce armor, hit air), Thunderhammer (backline charger, lightning splash), Rune Golem (the air slot: Dwarves never fly; a slow stone brute whose slam also hits flyers), Rune Cannoneer (anti-air hand cannon), Runecaller (rune crystal that bursts into stone spikes), Runesmith (heal + rune ward) | The Mountain King: rune circle that hurts and stuns nearby enemies 0.9s and wards nearby allies | Runeforged: every 4th attack of each Dwarf is a rune strike (double damage, lightning, 0.4s stun; champions are not stunned) | Hammer of the Mountain: a giant rune hammer falls on the tap point: 110 damage and a 1.2s stun, then a shattered crater |
| **Eclipse Valkyries** (`valk`) | Dawnmaidens ×2 (long-reach spears), Aegis Maiden (shield-bash splash), Sunweaver (sunfire arrows pierce armor, hit air), Raven Knight (fast backline diver), Stormwing (flyer, lightning bolts), Skylancer (anti-air lances), Heaven's Sentinel (siege: greatsword waves of light, splash), Aurora Priestess (heal) | The Valkyrie Queen: eclipse slash that hurts and blinds (0.5s stun) enemies ahead and Blesses nearby Valkyries for 4s | Valhalla's Call: when a Valkyrie falls, Valkyries within 90 px heal 2% and are Blessed (+20% damage) for 3s | Eclipse Judgment: the sun goes black and a winged blade falls: 120 damage to everything below, then any non-champion under 20% health is slain |

Fallen Paragons art: `python3 tools/import_paragons.py <unzipped paragons_full.zip>`, then the tools below plus `attacks.py`, `beams.py` and
`beam_curve.py` (the Despot's curved beam, drawn by `drawCurveBeams`: start burst on the eyes, the straight twin segment cut into thin slices turned
along a curve that swoops up and comes down on the target, a bend frame on the travelling head, the curved impact on landing). The tower (the
angel statue) is built by `python3 tools/para_tower.py <grid.png> <collapse.png>` from the magenta drop: idle, idle 2 and firing-glow rows plus the
collapse, keyed and un-mixed from the magenta, one scale, base on y = 252. The alternate emblem is kept in `art/ui/alt/`. FACMOD 0.94 gives the Paragons 50.8% over 780 AI-vs-AI matches against the other 13 factions
(`FOCUS=para node tools/simrun.js 5 out.json`).

Stonehold Dwarves art: the magenta drops are kept in `art/dwarf/drops/`; `python3 tools/import_dwarves.py` keys them (the magenta

Eclipse Valkyries art: the magenta drops are kept in `art/valkyrie/drops/`; `python3 tools/import_valkyries.py` keys them with the Dwarf importer's code (wide wings touching the next frame are split at the cell lines) and writes the unit sheets, the Eclipse Cathedral tower, the crest and wish icon, the Eclipse Judgment wish sheet (4x4) and the 8 attack sheets. The Skylancer's tier 3 is its tier-2 sheet with brighter gold; the Gilded Sunweaver and two alternate Queen sheets are kept but unused. Then run the usual sheets/embed/towers/ui/wishfx/attacks tools.
un-mixed from glows and soft edges) and writes the unit sheets (5x4 grids cut by where each sprite's centre falls, placed relative to
their source cell so the in-place animation is kept, row 4 keeps the three death frames), the tower (forge hall: idle, forge glow, rune
dome, collapse), the emblem, the wish icon and Hammer of the Mountain sheet (5x3, drawn by `drawHammer`; now replaced by the regenerated 324 px sheet, see `tools/import_regen.py`), and the attack sheets
cut from the two rune FX drops. The Rune Cannoneer has one drawn sheet (its runes brightened per tier) and the Mountain King two (A for
tiers 1-2). The rune-spire tower and the hooded Rune Warden sheet in the drops are not used yet. Then the usual `sheets.py`, `embed_sheets.py`,
`embed.py`, `towers.py`, `ui.py`, `wishfx.py` and `attacks.py`.

Art import: `python3 tools/import_factions.py <unzipped packs>` copies the drops into the art folders, then `tools/sheets.py`,
`embed_sheets.py`, `embed.py`, `towers.py`, `ui.py`, `wishfx.py` and `parts.py` embed them.
- Animated towers (Fallen, Everwinter, Starless): rows idle / hurt / burning loop by HP, the collapse row plays once at 0 HP.
- The Frost Hydra has drawn sheets with one, two and three heads for tiers 1–3 (`art/sheets/hydra/`, cleaned to 128 px
  frames by `python3 tools/hydra.py`, then `tools/sheets.py` and `tools/embed_sheets.py`). Its attack is a frost beam (mouth,
  mid strip, impact) from each breathing head: two at tier 2. Every 4th attack of a tier-3 hydra plays the three-headed
  lightning breath (`frost_sht_t4`) with three lightning beams (`HYD_EVERY`, visual only). Mouth points are `HYD_M`.

Balance (`FACMOD`, tuned with `tools/balance.py` on the 12 factions): two runs of 3,960 AI-vs-AI matches. The first had Kitsune at 57.1%, Undead at 54.8% and Mutants at 44.2%; after one round they measured 50.2%, 49.5% and 51.2%. Pooled where a faction's numbers didn't change between runs, every faction wins 46.4–51.5% (Goblins 46.4, Fallen Host 48.8, Everwinter 48.9, Undead 49.5, Knights 49.6, Automatons 50.0, Dragons 50.0, Djinn 50.2, Kitsune 50.2, Starless 51.1, Mutants 51.2, Verdant 51.5), and a last small nudge followed (Goblins +0.5%). Average match length 4.6 min. A single 5-rep run swings about ±2 points per faction, so smaller gaps are noise.

## Layout
- `index.html` — the full game
- `art/units/` — cut-out unit sprites (`<unit><tier>.png`) + `meta.json` (height, foot anchor)
- `art/source/` — original art on magenta backgrounds
- `art/wish_fx/` — faction power effect sheets (`tools/wishfx.py`)
- `art/ui/` — menu background, logo, faction emblems, wish icons (`tools/ui.py`)
- `art/projectiles/` — projectile sheets (`tools/projectiles.py`)
- `art/towers/src/` — faction towers, 4 damage states each (`tools/towers.py`)
- `art/bases/` — the earlier single-image base art (used only if a tower sheet is missing)
- `art/maps/layers/` — the battle maps: `<map>_sky/_mid/_ground.png` for Desert Ruins, Sky Bridge and Volcanic Wastes, plus `_far` for Frozen Wastes, Tech Planet and Overgrown Forest (`tools/import_maps.py`, `tools/maps.py`); `art/maps/ambient/` — map ambience sheets
- `tools/cut.py` — removes the magenta background and trims a sprite
- `tools/embed.py` — re-embeds `art/units/meta.json` (each unit's measured height, anchor and movement style) into `index.html` as `SPR_META`

## Animation
Each unit plays its drawn sheet (idle, walk, attack, death; see Unit sprite sheets below), plus:
- **Whole-sprite motion** — movement style per unit (`mv` in `meta.json`: `hop` default, `stomp`, `gallop`, `crawl`, `roll`, `float`), attack wind-up and strike, hit knockback, and a death animation.
- **Combat effects** — drawn in code, no art needed: melee slash arcs, muzzle bursts, spell charge-ups before each cast (units listed in `CAST`), impact sparks and blasts, hit recoil, footstep dust in time with the walk cycle, a shadow that shrinks when a unit leaves the ground, speed lines on divers, and a dust ring when a unit arrives.
- **Faction powers** — each power has a cast flash, a ground rune, its own effect while active (tornado, vines, storm cloud, ground cracks, EMP rings and arcs, meteors, bombers with falling bombs, holy beam) and marks left on the ground. These are visual only: `wishFx`, `drawZone` and `blastFx` in `index.html`.
- **Champion abilities and the shield** — champion specials get matching effects (`champFx`, including fire and acid cones), and the shield is a rising hex dome that ripples where it absorbs a hit.

To preview, open `index.html#anim`. Options are separated by `;`, e.g. `index.html#anim=wyv,gry;t=2;s=move;z=4` (units, tier, state `idle|move|atk|die`, zoom). After editing `meta.json`, run `python3 tools/embed.py`.

## Game file size and faction art on demand
`index.html` holds the code, sounds, maps, UI and shared effects (about 7 MB). Art that only one faction uses lives in
`assets/` as lossy WebP files (q82, alpha q90): `sheets_<faction>` (all its unit sheets, `tools/embed_sheets.py`),
`sheets_<faction>_c` (its champion's three sheets, lossless, because champions are drawn larger than their source pixels),
`tower_<faction>` (`tools/towers.py`), `wfx_<wish>` (`tools/wishfx.py`) and `atk_<unit>` (`tools/attacks.py`). The tools
write the files with a content hash in the name (`tools/assets.py`) and keep only the metadata in `index.html`. The
game loads a faction's files the first time it is needed (`needFac`): when it is picked in the menu, when a match
starts (the clock waits for both factions, showing "Loading art"), or when one of its unit icons is shown. The service
worker caches each file on first use, so later visits and offline play load nothing.

## Install as an app
`manifest.json`, `sw.js` and `icon-*.png` make the game installable (home-screen icon, fullscreen, works offline) when `index.html` is served from its own web address, e.g. GitHub Pages. The claude.ai artifact can't install because its frame blocks service workers. Bump `VERSION` in `sw.js` whenever `index.html` changes.

## Unit sprite sheets
Drawn idle, walk, attack and death animation for any unit. Every unit has sheets; a tier without its own sheet uses the tier below. Combat effects (slashes, muzzle bursts, dust) still apply.

**Making a sheet**
- One PNG per unit per tier, named `<faction>_<unit>_t<tier>.png`, e.g. `mutant_leaper_t1.png` or `knight_grand_paladin_t1.png`. The unit part can be the full name with underscores, one distinctive word, or the 3-letter key (`lep`). Faction can be singular or plural (`mutant`, `mutants`, `auto`, `automatons`).
- 4 rows × 4 columns on solid magenta. Row 1 idle, row 2 walk, row 3 attack (the hit lands on frame 2), row 4 death. Frames read left to right. Flying units: hover idle, fly, attack, death fall.
- Every frame faces right; the enemy side is mirrored in code.
- Frames don't need to be evenly spaced: each sprite is assigned to a cell by where its centre falls, then trimmed.
- **Already-cleaned sheets** (transparent background, 4 rows of equal square frames with feet bottom-centre, e.g. 512×512 with 128×128 frames) are kept as they are. A row can have more frames than the others (e.g. an 8-frame walk on a 1024×512 sheet): each row's frame count is read from the sheet, counting from the left up to the first empty cell. The tool only measures them: idle height (the game scales the unit to its usual on-screen height), baseline, and any projectile or slash drawn into the attack row.
- If an attack frame draws its own projectile or slash, that frame becomes the hit frame. The game's projectile then launches from the drawn glob, and the game's own muzzle burst, spell charge-up and melee slash are skipped for that unit so nothing doubles up. Damage still travels with the game's projectile. Where auto-detection misses or misplaces a drawn effect, set its position by hand in `art/sheets/src/effects.json` (frame pixels on the hit frame, or `null` for none). To also fix a wrongly picked hit frame, use `{"mz": [x, y], "hit": 2}` (0-based frame index).

**Adding sheets**
1. Put them in `art/sheets/src/`.
2. `python3 tools/sheets.py` (for magenta sheets) keys out the magenta, trims each frame, scales the whole sheet by one factor so the unit never changes size, and normalizes to 64×64 frames (128×128 for champions), bottom-centre aligned with the feet on one baseline. Output: `art/sheets/out/<key><tier>.png` and `sheets.json`. It prints a warning if a row doesn't have 4 frames.
3. `python3 tools/embed_sheets.py` packs each faction's sheets into one file, `assets/sheets_<faction>.<hash>.webp` (lossy WebP q82, hard alpha; the champion's sheets go losslessly into `sheets_<faction>_c`), and writes their metadata into `index.html` as `SPR_SHEET` / `SHEET_FILE`.
4. Check them with `index.html#anim=lep;s=atk` (states `idle`, `move`, `atk`, `die`), then bump `VERSION` in `sw.js`.

**Fire glow and embers** (`FIRE_GLOW` in `index.html`, Dragons): bright fire pixels in each frame (flames, breath, fireballs, lava) get a soft orange halo baked into the frames once at match start, and small embers drift up from them, more on attack frames. Fire projectiles trail embers, fire impacts and meteors burst into them, and burning units shed them. Tunables: `FIRE_GLOW_ALPHA`, `FIRE_EMBER_RATE`, `FIRE_EMBER_ATK`.

**Energy glow and discharge motes** (Automatons; `FIRE_GLOW` and `GLOW_KIND` in `index.html`): the same baked-halo system as the dragon fire, with a cool blue-white halo on bright blue energy pixels (weapon barrels, cores, shields, beams, thrusters). Glowing parts shed very fine discharge motes, more on attack frames (`MOTE_RATE`, `MOTE_ATK`). Motes drift with a slow random jitter, flicker, and fade like radiation. Beam hits (`MOTE_HIT`: Drone Swarm, Aero Drone, Arc Gunner, Interceptor, Rail Cannon) release a burst of motes in the beam's colour mixed with pale cyan. The Rail Cannon also leaves a charged trail of motes along the whole beam line. Automaton deaths release a mote cloud on top of the explosion.

**Soulfire glow and souls** (Undead): the glow system's third kind, `soul`, puts a teal halo on the drawn soulfire (eyes, flames, ghost trails, spells). Glowing parts shed rising soul motes. When an Undead unit dies, its soul leaves the body and floats away: a small ghost with dark eyes and a wavy tail, swaying as it rises and trailing motes, fading over 2.8 s (`soulRise`, `SOUL_LIFE`, `SOUL_MAX` in `index.html`). Bigger units have bigger souls.

**Magic glow** (Djinn): a fourth glow kind, `magic`, puts a soft cyan halo on the drawn teal magic (orbs, beams, lamp light, Storm Coil lightning), and glowing parts shed fine sparkles.

**Holy glow** (Knights): a fifth glow kind, `holy`, puts a warm gold halo on the brightest pale gold in the art: crowns, halos, blades, bow tips, holy slashes and the trebuchet's fireball. The ordinary gold trim and white robes don't glow. Glowing parts shed rising golden sparkles.

**Field flowers** (Verdant): small pixel flowers (white, yellow, pink, lilac) sprout where Verdant units walk, bloom around the Bloom Shrine when it heals, and spring up where a Verdant unit falls. Each grows a stem, opens its petals, sways, then wilts and fades (`FLOWER_RATE`, `FLOWER_LIFE`, `FLOWER_MAX` in `index.html`).

**Cut-off art** (`tools/declip.py`): some drawn frames have art running into the frame edge (a lance tip, a lightning bolt, a slash, a dust cloud), which ends in a hard straight line, or small pieces of the neighbouring frame spilled across the cell boundary. `python3 tools/declip.py art/sheets/src/<files>.png` fixes both in place. It removes small detached pieces that sit against the edge, then fades art touching the top, left or right edge to transparent over 12 px, only along the stretch of edge it touches. The bottom edge is the ground line and is left alone. Edges the unit's idle pose already reaches (a trebuchet wider than its frame, wings taller than it) are also left alone, so solid parts never fade. Run it once on new sheets before `tools/sheets.py`. Frames with nothing at the edge are untouched.

**Launch angle** (`LAUNCH_ANG` in `index.html`): for units whose drawn missiles leave the launcher at an angle (Interceptor: 30° at tiers 1–2, 20° at tier 3; Bone Ballista: 40°, 35° at tier 3; Skyward Arbalest: 45°, 40° at tier 3), the projectile is drawn on a curve that starts along that angle and bends onto the target. Only the drawing bends, so hits land at the same moment as before.

**Ability-only frames** (`SHEET_SALVO` in `index.html`): an attack frame can be kept for the champion ability instead of playing on every shot. The Warboss Mega-Mech's rocket frame plays only when its 6-second barrage fires, held for 0.5 s (`SALVO_HOLD`); the six rockets launch from just past the drawn missile tips (a point per tier, in frame pixels). Ordinary gatling shots play the first three attack frames.

**Shell casings** (`SHELL` in `index.html`): gun units throw spent brass out behind the gun each time they fire. Casings tumble, bounce, lie on the ground (fliers' casings fall to the ground below them), then fade after 3.5 s; at most 140 at once. Each entry is `[casings per shot, size]` with size 0 small, 1 rifle, 2 cannon. Currently: Grunt Squad, Sniper, Dirt Bike Raider, Gyrocopter, Flak Truck, Junk Tank and Warboss Mega-Mech.

**Tier 3** units drawn with their own tier-3 sheet are drawn 15% bigger to show off the tier-3 glow (`SHEET_TIER_SCALE` in `index.html`); the health bar and projectile launch point scale with them.

**Playback** (`SHEET_FPS` and `SHEET_HIT` in `index.html`): idle 4 fps loop, walk 8 fps loop, attack 10 fps timed so the hit frame shows at the moment of the hit (frame 2 by default; for cleaned sheets, the frame with the drawn effect or the furthest reach), death 8 fps then holds the last frame while it fades.

## Hit effects and ground decals
Drawn effect sheets live in `art/fx/src/` (4×4 on magenta). `python3 tools/fx.py` keys out the magenta (translucent smoke drawn over magenta is un-mixed back to grey), keeps each frame where it was drawn in its cell so a row plays back as drawn, scales each row to fit 112 px, and embeds everything in `index.html` as `FX_DATA` and `DECAL_DATA`.

| Sheet | Rows (top to bottom) |
|---|---|
| `fx_explosions.png` | explosion, debris, fire, smoke |
| `fx_hits_a.png` | Mutant blood, Dragon fire, Undead ghost, Automaton lightning |
| `fx_hits_b.png` | Knight holy, Verdant sap, Djinn sand, Goblin shrapnel |
| `fx_hits_c.png` | Fallen: chain swing, hook impact, wing slash, fire burst (built by `tools/fallen.py`) |
| `fx_impacts.png` | blood, spark, dust, crystal |
| `decals_ground.png` | 16 stills: blood, scorch, rubble, bile (4 each) |

Row names and blending are set in `SHEETS` in `tools/fx.py`: additive for fire, magic, electric and holy rows, normal for blood, dust, smoke and debris (the explosion's last frame is smoke, so it's drawn normally).

**In the game** (`FX_FPS`, `FX_MAX`, `DECAL_FADE`, `DECAL_MAX` in `index.html`): each effect plays once at 14 fps with its base at the target's feet, then is removed; at most 90 play at once.
- Every hit plays the attacker's faction row on the target, flipped to face away from the attacker. Fallen Host hits play the fire burst (`hit_demon`); the Chainwarden's hook and the Blade Seraph's wing slash have their own rows (`HIT_UNIT`), and the Chainwarden whirls its chain as it throws. Hits on a shielded unit play `crystal`; base-tower shots play `spark`.
- Siege splash hits and airstrike bombs play `explosion` (fire-type siege plays `fire`), meteors add `smoke`, and each leaves a scorch decal.
- Deaths play an effect and leave a decal by what the unit is made of (`MATERIAL` and `MAT_UNIT`): flesh → blood, Mutants → bile, machines → explosion and rubble, golems → debris and rubble, Undead → ghost and rubble, plants (Verdant) and spirits → their effect, no decal. Fliers leave no decal.
- Decals use a random variant and random horizontal flip, draw beneath units, fade out over 8 s, and at most 40 stay on the ground (oldest removed first).

**Depth**: every effect (hit and death effects, blood and debris, sparks, embers and motes, slashes, muzzle bursts and rings) takes the ground depth of the unit it belongs to when it is created, and is drawn right after that unit. A unit standing in front covers it, and nothing shows through a foreground character. Effects on fliers draw with the fliers. Effects that belong to no unit (projectile trails, faction powers) stay on top (`zItems`, `drawZ`, `zInstall` in `index.html`).

**Size**: hit effects are capped at 34 px (0.75× the target's height), death effects at 54 px, and splash explosions at 1.2× the splash radius. Blood and acid sprays fly about half as far with fewer drops, so splatter stays around the unit.

## Battle maps
Six maps. Desert Ruins, Sky Bridge and Volcanic Wastes are drawn from three layers in `art/maps/layers/`: `<map>_sky.png` (opaque), `<map>_mid.png` and `<map>_ground.png` (transparent). All are 720 px tall and loop seamlessly left to right. `python3 tools/maps.py` embeds them in `index.html` as `MAP_LAYERS`: mid and ground lossless (crisp pixels), sky lossy q82.

- **Drawing**: each layer is scaled to the canvas height with nearest-neighbour scaling, then tiled across the screen with whole-pixel tile edges (no gaps). The order is sky, mid, ground, then the battle.
- **Parallax**: sky scrolls at 0.05× the camera, mid at 0.45×, ground at 1× (`MAP_PAR`).
- **Lanes** (`gy` in `MAPS`, world px where 300 = canvas height): unit feet stay between the ground layer's walkable line and the bottom 5% of the screen. That is 83–95% for the desert and 74–95% for the volcano. The bridge uses 74–88%: on the planks below the rope rail, ending at the deck's bottom edge, since below that is open sky.
- **4-layer maps**: Frozen Wastes, Tech Planet and Overgrown Forest (`frozen`, `tech`, `forest`) add a `far` layer between sky and mid and scroll sky/far/mid/ground at 0.1/0.3/0.6/1× (`MAP_PAR4`). Their 1920×1080 originals are kept in `art/maps/new/` (spec in `SPEC.md`). `python3 tools/import_maps.py` scales them to 720 px tall and closes two seams: the far layer is extended down to the ground strip, and the Frozen Wastes ground is extended to the bottom edge. `tools/maps.py` then writes them to `assets/map_<map>_<layer>.<hash>.webp` (ground lossless), loaded the first time the map is played (`mapNeed`). Lanes start on each ground strip's top edge: frozen 233–285, tech 231–285, forest 225–285.
- **Where maps are used**: all six are in the map picker and the daily challenge rotation. Campaign stages run Desert Ruins, Sky Bridge, Frozen Wastes, Overgrown Forest, Tech Planet, then Volcanic Wastes for the boss. Each AI vs AI match moves on to the next map, starting from the selected one. The new maps borrow battle music: Frozen Wastes plays the Sky Bridge track, Tech Planet the volcano track, Overgrown Forest the desert track (`MAP_MUS`).
- **Ambience** (`AMB_MAP`, sheets in `art/maps/ambient/fx_<name>.png`: 6 square frames in a row, 192 px except the 370 px aurora, written to `assets/amb_<name>.<hash>.webp`):
  - Frozen Wastes: aurora (3 copies drifting in the sky, 50% opacity), snow (in front of the battle, 45%), an owl every 15–30 s, an ice crack every 20–40 s (held 3 s, then fades), bats every 25–45 s, a white lightning strike every 20–40 s, a snow gust along a lane every 10–20 s, and a glittering frost crack every 25–45 s.
  - Tech Planet: drones every 10–20 s (sometimes 2–3 in a row), lightning on the skyline every 12–25 s with a 0.15 white flash, steam vents at three fixed ground spots every 6–12 s, and circuit cracks pulsing at three fixed spots.
  - Overgrown Forest: falling leaves (32%), fireflies at four spots (two near the ground, two among the trees), a bird flock every 12–25 s, and a deer every 30–60 s along the back of the clearing.
  - Volcanic Wastes: falling ash and embers (in front, 50%), a smoke wisp along the back of the field every 8–15 s, plus bats and white lightning, as on Frozen Wastes.
  - Desert Ruins: a sand gust (sometimes two) blowing along a lane every 8–16 s.
  - Sky Bridge: wind wisps drifting across the sky every 6–12 s, and a rain shower every 40–80 s that fades in, lasts 14–22 s and fades out.
  - Any map: a ground crack under champion abilities, wishes and a fallen tower.
  - Layering: aurora and lightning draw after the sky; flyers and the deer after the mid layer; cracks, vents, circuits, gusts, smoke, fireflies and leaves after the ground. All of these stay behind the units; only snow, rain and ash are in front.
  - New sheets: drop a magenta-background strip of 6 frames into `art/maps/ambient/src/<name>.png`, run `python3 tools/import_ambient.py <name>`, then `python3 tools/maps.py`.
  - Never in the simulator, headless AI runs or low-quality (reduced-motion) mode. At most 12 effects at once (`AMB_MAX`).
- The desert's dust streaks no longer fall back onto other maps (`drawWeather`).

**Unit size**: the battlefield is 300 world units tall and fills all the height above the unit bar. Units are drawn at `UNIT_SCALE` 1.54 and champions at `CHAMP_SCALE` 1.27 (35% and 30% smaller than the earlier 2.37 and 1.81). A full tower is about 45% of the battlefield height (`TOWER_H` 135). This is visual only: hit boxes, ranges and the balance simulator are unchanged.

**Team marker** (`teamRing`): sprites are drawn plain, with no team-coloured outline or glow.
- **Ground units** stand on a thin flat ring in the team colour (player `#3fe0d0`, enemy `#ff7a3a`): about 1.2× the unit's width and 0.3× as tall, 2 px, 70% opacity, with a soft dark shadow inside.
- **Champions** get a 3 px ring and a small gold diamond at the front.
- **Flyers** get a smaller ring at 40% opacity on the ground below them.
- **Health bars** use the team colour. The white hit flash is unchanged.

**Sky**: the sky layer keeps its aspect ratio and is scaled to the battlefield height. It tiles at a very slow 0.05× parallax, alternating its own tile with a copy that has the moon (Desert Ruins) or sun (Sky Bridge) painted out (`SKY_BODY`, `skyAlt`). The moon stays round, and only one is ever on screen.

**Unit icons** (`iconFrame`, `iconTo` in `index.html`): every unit icon is frame 1 of the idle row of the unit's sheet for its current tier, trimmed to its opaque pixels, then centred and scaled to the icon box with nearest-neighbour scaling. That covers the unit cards, the hold sheet, and the last-wave rows. Trimmed frames are cached per sheet and side, so each is built once; enemy icons face left. When a unit is upgraded or ascends, its card and open sheet switch to the new tier's frame. The old hand-drawn vector unit art has been removed.

**Last wave**: the units each side sent last wave are shown on a small dark strip directly under that side's HP bar, scaled to fit its width, so they never cover a tower.

## UI art
`art/ui/` holds the menu art; `python3 tools/ui.py` embeds it as `UI_ART`.
- **Start menu background**: `title_bg.png`, cover-fit, under a 40% black overlay.
- **Logo**: `logo.png` replaces the text title. It is at most 80% of the screen width, keeps its aspect ratio, is capped in height so the whole menu fits without scrolling, and floats 3 px up and down.
- **Faction emblems** (`emblem_<faction>.png`): shown on the faction picker buttons, on the Campaign stage cards (the opponent's emblem), and beside each side's label in the AI vs AI HUD.
- **Wish buttons**: the Wish button shows `wish_<faction>.png` for the player's faction, and the Shield button shows `wish_shield.png`. Icons are greyed and dim while charging, and turn full colour with a pulse when ready.

## Projectiles
Drawn projectiles come from `art/projectiles/proj_<sheet>.png`: five 256×256 sheets, each a 4×4 grid of 64×64 cells. Each row is one projectile with 4 looping frames, all pointing right. `python3 tools/projectiles.py` embeds them as `PROJ_DATA`.

| Sheet | Row 1 | Row 2 | Row 3 | Row 4 |
|---|---|---|---|---|
| `physical` | wooden arrow (Bone Archer T1–2) | gold rune arrow (Runebow Archer, Skyward Arbalest) | ghost arrow (Bone Archer T3, Bone Ballista) | chained harpoon (Harpoon Crew) |
| `magic` | fireball (Firecaller, Wyvern, Ancient Wyrm) | spirit bolt (Sparkcaster, Storm Coil, Skyskiff, Wraith, Lich King) | plasma (Arc Gunner, Aero Drone, Drone Swarm, Rail Cannon) | holy orb (Sun Trebuchet T2–3, Knight tower shots) |
| `siege` | boulder (Corpse Catapult, Sun Trebuchet T1) | lava rock (Magma Golem) | rune shell (Rune Mortar) | rocket (Rocket Battery, Gyrocopter, Warboss barrage) |
| `organic` | bile glob (Acid Spitter, Gore Wing, Bile Cannon) | bone spine (Spine Hurler) | sap blob (Sap Gunner) | seed pod (Grove Catapult) |
| `fallen` | chain hook (Chainwarden) | fire bolts (Choir Archon, Burning Herald) | | |

**Fallen Host effects**: `art/fx/fallen/chain_hook.png` and `flame_wing.png` are two drawn sheets (4 frames × 3 rows on magenta). `python3 tools/fallen.py` cuts them into `art/fx/src/fx_hits_c.png` (swing, impacts and slash, for `tools/fx.py`) and `art/projectiles/proj_fallen.png` (the flying hook and fire bolts, looping their grown frames, tip at the same spot as the other projectiles, for `tools/projectiles.py`). Run all three after changing a source.

- **Animation and rotation**: frames loop at 12 fps (`PROJ_FPS`). Each projectile is rotated to its flight angle. Lobbed shots follow the arc, and bent shots (Interceptor, Bone Ballista, Skyward Arbalest) follow the bend. A shot flying left is flipped so it stays right side up.
- **Size and blending**: drawn at half the unit sprite scale (`PROJ_SCALE`), with the head on the target. The magic sheet is drawn additively.
- **Unchanged**: Goblin guns (Grunt Squad, Sniper, Flak Truck, Junk Tank, the Warboss's gatling) keep their tracer lines. Vine Lasher, Mothwing and Gryphon Rider shots keep their drawn shapes.
- **Mapping**: `PROJ_SPR` in `index.html` maps each unit to its sheet and row.

## Polish pass
All these screens use the pixel UI kit.

**Tutorial.** The first ⚔ PLAY starts a short guided match as the Djinn on Easy. It covers buying a unit, holding its card to upgrade it, buying income and casting a wish.
- **Skip** on the coach panel ends the guide; the match carries on as a normal game.
- It is shown once (`skyjinn-tut` in localStorage) and can be replayed from Settings.

**Juice** (`HITSTOP`, `DNUM_MIN`, `SLOWMO`, `ZOOM`):
- **Hit-stop:** a 60 ms freeze on champion hits and on base hits of 25+ damage, at most once every 0.45 s.
- **Damage numbers:** every hit over 40 floats a number. They can be turned off in Settings.
- **Coin pops:** a coin and `+N` jump from each enemy your units kill.
- **Final base kill:** 1.5 s of 0.3× slow motion while the camera zooms 1.6× onto the falling base, then the end screen.

**End screen.** Shows kills, units lost, gold earned and damage to base, plus the MVP: the unit type that dealt the most damage, with its sprite.
- Buttons: Rematch, Campaign and Menu, plus Next stage ▶ after a campaign win, which opens that stage's briefing.

**Campaign world map.** Each faction has a winding path of 6 stage nodes over the world art. The travelled part is gold, the next stage pulses and the boss stage wears a crown.
- Tapping a stage opens its briefing: a 2-line story intro (`STORY`, written for all 11 factions), the opponent, the map and the stars so far.

**Settings** (`skyjinn-settings`):
- music and SFX volume sliders
- game speed: 1×, 1.5× or 2×
- damage numbers on or off
- fullscreen
- replay tutorial
- reset progress, behind a confirm dialog. It clears stars, crowns, unlocks, tints, gems and Forge upgrades, and keeps settings.

The pause menu also opens Settings, without the tutorial and reset buttons.

**Progression** (`skyjinn-meta`):
- **Crowns:** 1 per campaign ★, plus 5 for conquering a faction's campaign.
- **Factions:** Djinn, Verdant, Mutants and Knights start unlocked. The other seven cost 12 crowns each. A faction with campaign progress stays unlocked.
- **Unit tints:** Frost, Ember, Venom, Royal, Gilded and Shadow cost 4–10 crowns. They are baked into the player's sheets and icons (`TINTS`), and AI vs AI ignores them.

## Per-unit attack sheets
`art/attacks/atk_<faction>_<unit>.png` are 768×576 sheets: 3 rows of 4 frames, 192 px cells. `attacks.json` gives each file's unit key and kind. `python3 tools/attacks.py` embeds them as `ATK_DATA`.
- **Projectile units:**
  - Row 1 is the muzzle flash (16 fps, left-middle on the muzzle, turned to the shot).
  - Row 2 is the bolt in flight (12 fps loop, the head on the projectile).
  - Row 3 is the impact (14 fps, centred on the target's body).
  - The Choir Archon, Rimewitch, Aurora Serpent, Winter Matriarch and Gryphon Rider impacts are ground eruptions at the target's feet.
  - The Gyrocopter, Warboss and Flak Truck scatter 2–3 impacts.
  - A cell is 40 world px.
- **Beam units** (Arc Gunner, Drone Swarm, Aero Drone, Rail Cannon):
  - The flare, a strip tiled to the target's body (26 px, the Rail Cannon's 40) and the impact show for 0.25 s (the Rail Cannon's 0.4 s).
  - The bolt stays hidden, so damage lands exactly when it did.
- **Coverage:** every listed unit has its sheet, including the Void Grasper, and the Vine Lasher uses the `_alt` sheet from tier 3. The Mothwing's sheet is a wing-flick puff, a pollen dart and a pollen cloud.
- **Interceptor lock-on:** its row 1 is a lock-on reticle. Frames 1–2 sit on the target for the 0.3 s before the missile fires, frames 3–4 play as the launch flash on the muzzle, then the missile (row 2) flies along its launch curve and row 3 explodes on the hit (`LOCK` in `tools/attacks.py`).

## Beams and weapon shots
**Beams** (`tools/beams.py`, `art/beams/src/`): spirit for the Sparkcaster, Storm Coil, Wraith and Lich King, holy for the Sun Trebuchet from tier 2 and the Knights' tower shots, and void for the Void Seer, Night Wyrm, the Starless tower shots and The Devourer's pull (a void beam to each of up to 5 enemies it drags in).
- **Drawing:** the start burst sits on the muzzle, the middle is tiled to the target's front edge at body-centre height, and the beam-end impact is drawn over the target along the beam. The impact plays frame 1 on contact, loops frames 2–3, then plays frame 4.
- **Area beams:** the Trebuchet and the tower also get the ground eruption.
- **Hit reaction:** a beam flashes its target for 2 frames and knocks it back 2 px. The bolt stays hidden, so damage timing is unchanged.
- **Spirit and void sheets:** both are derived from the electric beam sheet (blue turned to teal, or to a darker violet), since no spirit or void beam body was drawn.
- **Void impact** (`beam_impact_void.png`): 12 cells of 256x192 with the contact point at (104, 96) (`IMP` in `tools/beams.py`). It plays at 20 fps: frames 1–4 as the hit, 5–8 looped while the beam is held, 9–12 as the beam fades. A void beam shows for 0.6 s (`BEAM_LIFE`) so all three phases fit; damage timing is unchanged.

**Weapon shots** (`tools/shots.py`, `art/shots/src/`):
- flame jets on Kobold and Raptor hits
- a handgun flash on the Dirt Bike Raider
- `flames_pulse` for the Ancient Wyrm's breath
- the Rail Cannon's charge-up at its muzzle just before it fires

## Faction power effects
`art/wish_fx/wish_fx_<name>.png`: a 4×4 grid of square frames read left to right, top to bottom, 256 px unless the sheet is larger (the frame size is then stored as `C`; `shield_dome` is 512 px). `python3 tools/wishfx.py` embeds them as `WFX_DATA`, along with each sheet's drawn width and base line measured from its loop frames.

Regenerated, higher resolution sheets (the art brief's "Regeneration prompts") are kept in `art/regen/` and go in with `python3 tools/import_regen.py art/regen`. It cuts grids that aren't a whole number of pixels per frame into square cells, clears the faint edge haze left by background removal, fades glow that runs into a cell edge, moves drifting rows of ground sheets onto one ground line, and crops the Fallen Judgment strips to the framing the game expects. Then run `tools/wishfx.py`, `tools/towers.py`, `tools/maps.py` and `tools/parts.py`. The older importers (`import_dwarves.py`, `import_valkyries.py`, `import_paragons.py`, `import_factions.py`, `import_ambient.py`) write the previous versions of these sheets, so run `import_regen.py` again after any of them.

- **Playback** (12 fps): frames 1–4 build up once, frames 5–12 loop while the power is active (at least one full loop, so short powers still read), and frames 13–16 fade out once after it ends.
- **Placement**: each effect is drawn bottom-centre at the target on the ground, scaled so its drawn width matches the power's area. Effects draw over ground units and under fliers.
- **Blending**: additive for `emp` and `divine_judgment`, normal for the rest.

| Sheet | Power | Notes |
|---|---|---|
| `sandstorm` | Djinn Sandstorm | moves forward with the storm |
| `overgrowth` | Verdant Overgrowth | 3 copies side by side, offset in time and mirrored |
| `acid_rain` | Mutant Acid Rain | |
| `emp` | Automaton EMP Blast | |
| `airstrike` | Goblin Airstrike | the sheet draws the bombs and blasts; damage is unchanged |
| `divine_judgment` | Knight Divine Judgment | |
| `shield_dome` | Shield Dome (all factions) | a 20% teal ellipse on the ground behind units |
| `meteor_shower` | Dragon Meteor Shower | the sheet draws the meteors and impacts; the meteors still hit as before |
| `plague_of_bones` | Undead Plague of Bones | the 6 skeletons rise one by one during the loop frames |
| `black_hole` | Starless Black Hole | its own layout: 5×3 frames (324 px), centred on the core, which the tool measures as `cx`, `cy` (`GRID` in `tools/wishfx.py`). Drawn at the pull point, above the ground and below units, scaled so the disk spans 2× the pull radius (about 230 world px). Row 1 opens over the first 0.5 s, row 2 loops at 8 fps until the burst, and row 3 (collapse and shockwave) plays at 10 fps from the burst, outliving the zone, with a light shake on the shockwave. The old gradient stays as the fallback until the sheet decodes. |

Every faction power keeps its short screen flash; the old vector drawings, runes and rings are no longer drawn.

## Pixel effects (PVFX)
42 pixel effects live in `art/pvfx/fx/<family>_<effect>/`, each a `sprite-sheet.png` plus a `manifest.json` with every frame's sheet rect, duration in ms, pivot and loop mode. `python3 tools/pvfx.py` embeds every sheet as lossless WebP, with a compact frame table (`[x, y, w, h, ms]` per frame, plus the pivot and a loop flag), as `PVFX_DATA`. Frames play at their exact rects and durations, anchored at the pivot, with image smoothing off (except the painted `ui_coin-pickup`, `ui_gem-pickup` and `ui_level-up`).

`pvfx(name, x, y, {loop, follow: unit})` starts a one-shot effect. Effects are drawn at a fixed pixel density that matches the game art (`PV_K`, 0.3–0.6 world px per pixel). One-shots are depth-sorted with the other effects, with at most 60 live at once. The wish warning ring and the shockwave ring are stretched to the wish's or ability's actual radius instead. Unused effects (`status_bleeding`, `ui_heal-plus`) are switched off in `PV_OFF`; `art/pvfx/REGENERATE.md` lists what is on and the sizes needed for the rest. Status auras are drawn from each unit's state for as long as the status lasts:

| Status | Effect |
|---|---|
| burning | burning-aura |
| frozen | frozen-chill |
| acid | poisoned |
| stun | stun-stars |
| chill or slow | slowed |
| auto or electric hits | electrified (0.6 s) |
| damage buff | blessed |
| Holy Rage | haste |
| support shields | shield-bubble |

Hits, deaths, champion abilities, wish telegraphs, dust, heals, lifesteal, skeleton raising, map ambience (Desert Ruins, Volcanic Wastes, Sky Bridge) and champion ascension use the rest. The gold counter, the end-of-match gem reward, unit upgrades and Forge rows play the smooth painted `ui_` effects as 48–60 CSS px DOM overlays; ascension in battle keeps the pixel `ui_level-up-pixel`. All of this is visual only: no stat or timing changes, and nothing runs in the sim. Ambience is skipped when the system asks for reduced motion.

Effects: PVFX Foundry (CC0). See `art/pvfx/LICENSE_PVFX_CC0.txt`.

## Faction towers
Each side's Sky Anchor is drawn from `art/towers/src/tower_<faction>.png`. `python3 tools/towers.py` measures each state's base line and the top of the structure, and embeds the sheets in `index.html` as `TOWER_DATA`.

- **Animated towers** (every faction except the Everwinter Court): 4 rows of square frames, for example 1280×1024 = 5×4 frames of 256 px, all on one baseline. `F` (frame size) and `n` (frames per row) tell the game how to read them.
  - Row 1 is idle (above 66% HP), row 2 damaged (33–66%) and row 3 burning (below 33%). Each loops.
  - Row 4 plays the collapse once when the base falls, then holds the rubble.
  - For the three live states the shot origin is the intact structure's top (the median of row 1), since damage adds smoke and flames above the tower, not height.
- **Everwinter Court:** a 2×2 sheet of four HP states (top-left above 66%, top-right 33–66%, bottom-left 1–33%, bottom-right destroyed).
- **Size:** `TOWER_SIZE` multiplies the shared scale (`TOWER_H`) per faction: demon 0.85, frost 0.85, void 0.8, all others 1. The newer towers are drawn a little smaller so they look less pixelated.
  - It applies through `towerScale` to drawing, the shot origin and the break debris.
  - It also applies to the point beams and attack effects aim at, and to the final-kill debris and zoom.
- **Breaking:** when a tower drops to a worse state, debris bursts play over it, and the tower and screen shake briefly (`towerBreak`).
- **Drawing:** the enemy tower is mirrored.
- **End screen:** shows both towers in their final state.

## Match end
A match lasts 6 minutes. The last minute is overtime (`OVERTIME` in `index.html`): the home-defence bonus is off and bases take double damage. If both bases still have the same HP at the time limit, the side whose front line has pushed further wins, then the side with more kills; only then is it a draw. A campaign win decided this way earns 1 star.
