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

- **Explicit leave** (the player taps leave, or the page closes cleanly and sends `leave` on `pagehide`): the other player's match ends at once with "Your opponent left the match".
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
- **Desync check:** every tick each client compares its own hash with the other player's hash for the same tick. A mismatch is logged (`console.warn('[mp] desync …')`) and, since step 2, ends the match (see "When a match can't go on").
- **Match setup:** the relay assigns sides by join order and sends both clients one `start` message: `{seed, fac:[f0,f1], map:'dunes'}`. Both start an AI-free lockstep match with 200 gold, no Forge bonuses and no pause.
- **Left for step 2:** side 1's own controls. In step 1 the second player could only watch.

**Try it:** run `node tools/mp-relay.js`, serve the folder (`python3 -m http.server 8000`), then open `http://localhost:8000/?mp=test` in two windows. Pick a faction in each and press PLAY in both. Without `?mp=` the game is the normal solo game.

### Step 2: both players play, in their own view

- **Controls:** both players use the same five actions through `act()`: unit cards, upgrade, income, wish and shield. The card bar, gold, upgrade sheet, wish button, end screen and HUD all show this device's own side (`ME()`: 0 in solo, the relay's side online).
- **Mirrored view (side 1):** only the drawing is mirrored. On the screen canvas, every `setTransform` gets an x-flip in front of it, and text is turned back so it reads normally. The top HUD is drawn unmirrored, with this device's base on the left. The battle's sides, x coordinates, ticks and state are the same on both devices.
- **Taps:** a pointer's x is mirrored in one place (`ptrX`). From there a tap becomes the same battlefield x, and the same command payload, in either view. Tap scheduling, frames, sequence numbers and hash checks are unchanged from step 1.
- **Connection trouble:** see "When a match can't go on". A dropped socket reconnects by itself, and also at once when the page becomes visible again. It sends `rejoin`, gets the frames it missed and resends its own. The waiting player sees why the battle is frozen. The relay's grace timer is the only clock that ends a frozen match. The pause button becomes "Leave this match?", and a clean page close sends `leave` on `pagehide`. A normal end tells the other player (`bye`) but keeps the connection open, so a player a few ticks behind still finishes. Protocol v2: the relay turns away an old build.
- **Desync:** logged with the tick, both hashes and both devices' user agents, in the browser console and on the relay. A one-time toast says "Out of sync at tick N (logged)" and the match carries on. `?desync=end` ends it.
- **Not yet:** lobby and invite codes, AI takeover, prediction, and cheat checks. The relay forwards commands without validating them, and wishes are only charge-gated by the UI.

**Test:** `node tools/mptest.js [test]` (needs Playwright with Chromium, and git for `solo`). Every tap is a real click at a screen pixel. `__sky.mpAt` pins the tick a tap runs on, so runs can be compared.

| Test | What it checks |
|---|---|
| `play` | The host taps alone, the guest taps alone, then both tap for the same tick. Each tap lands on its own side, identically on both pages. |
| `side` | Income, an upgrade and a shield from each player hit the right side. Each shield shows on screen where its player tapped: 300 px from that player's own left edge, mirrored for the guest. |
| `mirror` | One tap plan runs three ways: guest mirrored, nobody mirrored, everybody mirrored. All three give identical `stateHash` logs. |
| `narrow` | On 568×320, 640×360, iPhone SE and Pixel 5 screens, every control is inside the screen, at least 28 px, and doesn't overlap another. Taps at the battlefield's edges stay on it and map the right way round. |
| `full` | Both players play a whole match on an 8× lockstep clock. Both end on the same tick and state, one sees Victory and the other Defeat. |
| `desync` | A battle changed on one page: logged on both pages and at the relay with both user agents, and the match goes on. `desyncEnd`: with `?desync=end` it ends on both. |
| `stall` | A page stops ticking but stays connected. The relay ends the match on both after 20 s. |
| `drop5` | A page's socket drops and its battle freezes for 5 s. The relay holds the seat, the page rejoins and catches up, and both carry on with no desync. |
| `drop25` | The same for 25 s. The relay ends the match at 20 s; the page that comes back is told it timed out while away. |
| `left` / `close` | The leave button, and a page closing, both end the other page's match at once (`leave`). |
| `solo` | `tools/detcheck.js` gives the same solo hashes as tag `Solo_baseline_v0`. |

`?mprate=N` (lockstep clock ×N) and `?mirror=0|1` (force the view) are test switches that only apply to an online match. The relay's `MP_SEED` environment variable gives every match the same seed, `MP_GRACE` sets the grace time, and `MP_LOG` writes its log to a file.

The tests can't stand in for a locked phone. Chrome's page-lifecycle freeze doesn't freeze a visible headless page, so `drop5` and `stall` each test one half of a lock: the socket drop and the frozen battle. What a real phone does is what the device test below records.

### Testing on real phones over local Wi-Fi

**Setup**
1. On a computer on the same Wi-Fi as the phones, from the repository folder (branch `multiplayer-controls`), run `MP_LOG=relay-log.txt node tools/mp-relay.js`. In another terminal run `python3 -m http.server 8000`.
2. Find the computer's LAN address: `ipconfig getifaddr en0` (Mac), `hostname -I` (Linux) or `ipconfig` (Windows). It looks like `192.168.1.23`. Allow ports 8000 and 8790 through the computer's firewall.
3. **Fresh build on both phones.** Over plain `http://` on a LAN address the service worker can't install, so the page always loads the computer's current files. To be sure, clear the site data for that address first. On iPhone: Settings → Apps → Safari → Advanced → Website Data. On Android Chrome: ⋮ → Settings → Site settings → All sites → the address → Clear. When a phone joins, its toast must say "protocol v2"; the relay turns away anything older.
4. On both phones, open `http://192.168.1.23:8000/?mp=wifi1`, turn to landscape, pick a faction and press PLAY. Use a new match id for each run (`wifi2`, …).

The relay's console and `relay-log.txt` record each phone's user agent, every socket drop and rejoin, page lifecycle events (hidden, visible, pagehide, freeze, resume, online, offline) with the tick and the phone's clock, any desync with both hashes, and how each match ended.

**Matrix.** Record the device, OS and browser for each phone, and attach `relay-log.txt`.

| # | Check | Expect | Record |
|---|---|---|---|
| 1 | Both join and pick factions | Both see "Battle! You are the …". The second phone sees its own base on the left, and the HUD says YOU on the left on both. | Factions, any wrong-way-round view |
| 2 | Play a full match | Both phones end on the same result from their own side (Victory / Defeat). No "Out of sync" toast. | Result on each phone, any desync line in the log |
| 3a | Lock one phone for 5 s, then unlock | The other phone shows "Waiting…" or "lost connection — waiting…", then both carry on. | Does the log show `socket dropped` and `rejoined`? When? Which lifecycle events? What each screen showed |
| 3b | Lock one phone for 25 s, then unlock | At about 20 s the relay ends the match. The waiting phone shows "Your opponent stopped responding", and the locked one shows "The match timed out while you were away" when unlocked. | The same, plus the `ended by the relay` line |
| 4 | Swap roles (the other phone locks) and repeat 3a | As 3a | As 3a |

If the stall doesn't work on iOS (for example, Safari kills the page instead of only the socket, or never fires `visibilitychange`), keep the log before changing anything, because that changes the relay design.

### Next

1. Real phones over local Wi-Fi (above): iPhone Safari against Android Chrome.
2. The Cloudflare Worker + Durable Object relay, with the same messages as `tools/mp-relay.js`, in its own PR.
3. Lobby: create a match, join by code, waiting and connection-lost screens.
