# Multiplayer design

## First milestone: casual 1v1 by invite code

- **Mode:** casual 1v1 only. One player creates a match and gets a short invite code; the other enters it to join.
- **Map:** one map (Desert Ruins, `dunes`, which has no map modifier).
- **Solo stays:** solo play against the AI, the campaign and the daily challenge keep working unchanged, and stay the default. Multiplayer is a separate menu entry, and the game falls back to solo if no connection can be made.
- **Out of scope:** ranked play, matchmaking, accounts, leaderboards, spectating, rejoin after a dropped connection, and more than two players.

## Why lockstep

The game is already deterministic, which is what lockstep needs:

- Everything that changes the battle draws from one seeded stream per match (`srand`, mulberry32, state in `G.rs`). Visual-only randomness uses `rnd` / `Math.random` and never touches the battle.
- `?lockstep` runs the battle in fixed `STEP` ticks (1/30 s) through `lockTick`, with no speed-up and no hit-stop.
- Player actions already exist as data commands, `{tick, side, t: 'buy'|'up'|'inc'|'wish'|'shield', k, x}`, applied by `applyInput`.
- `stateHash` fingerprints the battle state, and CI (`.github/workflows/determinism.yml`, `tools/detcheck.js`) checks that V8 and JavaScriptCore (Chrome and Safari) produce identical hashes for the same seed and inputs.

So both browsers run the full simulation. They exchange only the players' commands, not the game state.

## How a match runs

1. **Create:** the host asks the relay for a room and gets an invite code.
2. **Join:** the guest enters the code. The relay pairs them and sends both the same match settings: seed, map, both factions, and which side each player is.
3. **Play:** each player's taps become commands stamped for a tick a little in the future (the input delay, about 3–4 ticks, or 100–130 ms). A command is sent to the relay, which forwards it to the other player; both apply it on that tick. A tick runs only once both players' commands for it are in. Each client sends an empty "nothing this tick" message so the other side can advance.
4. **Check:** every N ticks each client sends its `stateHash`. A mismatch (a desync) ends the match with a message and is logged for debugging.
5. **End:** the normal win check (`result()`, `endGame`) runs on both clients from the same state, so both see the same result.

## When a match can't go on

There is no AI to take over a player's side in this milestone. A match that can't continue ends for both players, with no result and no rewards. A dropped connection isn't a leave: the player gets their seat back if they return in time.

- **Explicit leave** (only the in-game Leave match button, with a confirm): the other player's match ends at once with "Your opponent left the match". Nothing else is a leave.
- **Page lifecycle is never a leave.** A closed tab, a reload, a lock, backgrounding or a crash all count as a dropped socket (below). `pagehide` fires on a phone for a lock, backgrounding, a reload and a close alike, so it is logged as a lifecycle event and never ends the match. An opponent who really closed the tab keeps the other player waiting up to 20 s; that's the accepted trade-off.
- **Socket drop** (a locked phone, the app in the background, a network blip): the relay holds the seat and tells the other player "Your opponent lost connection — waiting…". The battle freezes for both, because nobody can advance past the missing tick. The dropped phone reconnects with its match and player ID when it can, for example when its page becomes visible again. The relay sends it the frames it missed, and it resends the frames that never reached the relay. The match then carries on.
- **Grace timer:** the relay, not a browser, decides when a frozen match is over. If no frames arrive from either side for 20 s (`MP_GRACE`), whether a socket dropped or a page just stopped ticking, the relay sends both players `end`. The waiting player sees "Your opponent stopped responding", and the other sees "The match timed out while you were away" when they come back. Browsers can suspend a background tab's timers and sockets, so no client counts down.
- **Desync** (the two `stateHash` values differ for the same tick): for the prototype, the first mismatch is logged with the tick, both hashes and both devices' user agents. It's logged in the browser console and on the relay's console, and the match carries on. `?desync=end` ends the match for both instead. The plan is to make ending the default once real-device logs show whether float differences between phones happen at all.

## Relay

A small WebSocket relay. It creates rooms, pairs two clients by code, forwards messages, and closes idle rooms. It does not run the game, so it is small and cheap to host.

Hosting: a Cloudflare Worker as the entry point, with one **Durable Object per match** holding that room's two WebSocket connections and its state. A plain Worker is stateless and can't reliably keep a room's sockets together; a Durable Object can. `tools/mp-relay.js` is the local stand-in, written so that one room maps onto one Durable Object.

## Changes needed in the game

- Route the player's taps (`buy`, `upgrade`, `buyIncome`, `castWish`, `raiseShield`, around lines 3131–3167 of `index.html`) through a command queue instead of calling them directly. Solo play applies a command on the next tick, so it behaves as before.
- A multiplayer flag that turns off the AI for both sides and skips the player-only bonuses that differ per device (Forge upgrades: `upOf(pickFac)` in `newGame`).
- Mirror the view for the player on side 1, so both players see their own base on the left.
- A lobby screen: create, join by code, waiting, connection lost.

## Decisions

- **Roles:** symmetric. Both players use the same rules and the same tug-of-war lane.
- **License:** all rights reserved for now. No open-source license until the sound-effect rights are settled.
- **Hosting:** Cloudflare Worker + Durable Objects (above).
- **Testing:** real iPhone (Safari) and Android (Chrome) devices, not only desktop Chrome.
- **Platform:** web first. The Android app (TWA) waits until multiplayer is stable.

## Progress

Rollback point: tag `Solo_baseline_v0` (07b4e54), the last solo-only `main`.

### Step 1: deterministic input transport (prototype)

Proves that two clients run the same commands on the same tick and stay in the same state. Nothing else.

- **Input routing:** every player tap (unit card, upgrade, income, wish, shield) goes through `act()`. Solo applies it at once, through the same `applyInput` the replay tests use, so solo play is unchanged. In an online match it goes into a queue instead.
- **Frames:** in an online match each client sends one frame per tick to the relay, stamped `MP_DELAY` (4) ticks ahead:
  `{type:'frame', match, player, side, tick, seq, cmds:[{t:'buy', k:'cog', seq:3}], hash:{tick, h}}`.
  `cmds` is usually empty. `seq` counts frames per player, and each command has its own `seq` too. `hash` is the client's `stateHash()` at the current tick.
- **Tick barrier:** `lockTick` runs tick `t` only once both players' frames for `t` are in. It applies side 0's commands, then side 1's, each in tap order (`mpReady` / `mpStep` in `index.html`).
- **Desync check:** every tick each client compares its own hash with the other player's hash for the same tick. A mismatch is logged (`console.warn('[mp] desync …')`), counted, and shown once as a toast.
- **Match setup:** the relay assigns sides by join order and sends both clients one `start` message: `{seed, fac:[f0,f1], map:'dunes'}`. Both start an AI-free lockstep match with 200 gold, no Forge bonuses and no pause.
- **Not yet:** side 1's own controls (the second player watches in spectator view for now; their taps need the mirrored view), lobby and invite codes, reconnecting, AI takeover, prediction, cheat checks (the relay forwards commands without validating them; wishes are only charge-gated by the UI).

**Try it:** run `node tools/mp-relay.js`, serve the folder (`python3 -m http.server 8000`), then open `http://localhost:8000/?mp=test` in two windows. Pick a faction in each and press PLAY in both. Without `?mp=` the game is the normal solo game.

**Test:** `node tools/mptest.js [seconds]` (needs Playwright with Chromium). It runs a host and a guest page through the relay, has the host tap cards, an upgrade and income, then checks that both battles hold the same army, that every tick's hash matched, and that a deliberate change on one page is caught as a desync.

### Next

1. Side 1 controls: a mirrored view, so the second player sees their base on the left and their taps become side-1 commands.
2. The Cloudflare Worker + Durable Object relay, with the same messages as `tools/mp-relay.js`.
3. Real-device tests: iPhone Safari against Android Chrome, over mobile data.
4. Lobby: create a match, join by code, waiting and connection-lost screens.
