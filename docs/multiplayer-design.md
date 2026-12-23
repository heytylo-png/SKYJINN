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
4. **Check:** every tick each client sends its `stateHash`. A mismatch (a desync) is logged for debugging; see "When a match can't go on" for what happens next.
5. **End:** the normal win check (`result()`, `endGame`) runs on both clients from the same state, so both see the same result.

## When a match can't go on

There is no AI to take over a player's side in this milestone. A match that can't continue ends for both players, with no result and no rewards. A dropped connection isn't a leave: the player gets their seat back if they return in time.

- **Explicit leave** (only the in-game Leave match button, with a confirm): the other player's match ends at once with "Your opponent left the match". Nothing else is a leave.
- **Page lifecycle is never a leave.** A closed tab, a reload, a lock, backgrounding or a crash all count as a dropped socket. `pagehide` fires on a phone for a lock, backgrounding, a reload and a close alike, so it isn't proof that the player meant to quit. The page reports `pagehide` (`final` or `kept`), `hidden`, `visible` and the rest to the relay as lifecycle events, for the log only. The trade-off: an opponent who really closed the tab keeps the other player waiting up to 20 s.
- **Reload:** the reloaded page keeps its player ID but has lost its battle, so it can't resume (that would need a full replay). The relay tells it so, and the seat stays held until the grace timer ends the match.
- **Socket drop** (a locked phone, the app in the background, a network blip): the relay holds the seat and tells the other player "Your opponent lost connection — waiting…". The battle freezes for both, because nobody can advance past the missing tick. The dropped phone reconnects with its match and player ID when it can, for example when its page becomes visible again. The relay sends it the frames it missed, and it resends the frames that never reached the relay. The match then carries on.
- **Grace timer:** the relay, not a browser, decides when a frozen match is over. If no frames arrive from either side for 20 s (`MP_GRACE`), whether a socket dropped or a page just stopped ticking, the relay sends both players `end`. The waiting player sees "Your opponent stopped responding", and the other sees "The match timed out while you were away" when they come back. Browsers can suspend a background tab's timers and sockets, so no client counts down.
- **Desync** (the two `stateHash` values differ for the same tick): for the prototype, the first mismatch is logged with the tick, both hashes and both devices' user agents. It's logged in the browser console and on the relay's console, and the match carries on. `?desync=end` ends the match for both instead. The plan is to make ending the default once real-device logs show whether float differences between phones happen at all.
- **A desynced match that reaches an end** isn't reported as a normal result. Each phone shows "Result unconfirmed" with "The two battles stopped matching at tick N; this device saw a victory/defeat/draw" instead of Victory or Defeat. If only one phone's battle reaches the end, the other runs out of frames and shows "Result unconfirmed" too, instead of waiting. Online matches give no rewards either way.

**The relay's match record.** Every match that started ends with one `FINAL {…}` line in the relay log: `status` (`over`, `desynced`, `stall` or `left`), the winner each phone reported (`win`, by side; `null` if it never saw an end), the tick each phone ended on, both sides' last frame ticks, the first desync report (tick, reporting side, both hashes), both player IDs, both user agents and the duration. `desynced` means any hash mismatch, phones that disagree on the winner, or a phone that never saw the end.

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
- **Desync check:** every tick each client compares its own hash with the other player's hash for the same tick. A mismatch is logged (`console.warn('[mp] desync …')`); for what happens next see "When a match can't go on".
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
| `full` | Both players play a whole match on an 8× lockstep clock. Both end on the same tick and state, one sees Victory and the other Defeat. The relay's `FINAL` record says `over`, with the same winner from both phones. |
| `desync` | A battle changed on one page: logged on both pages and at the relay with both user agents, and the match goes on. When it then ends, both pages show "Result unconfirmed" and the `FINAL` record says `desynced`, with the first mismatch's tick and hashes, both player IDs and both user agents. `desyncEnd`: with `?desync=end` it ends on both. `oneEnd`: only one page's battle reaches the end; the other shows "Result unconfirmed" instead of waiting, and the record says `desynced`. |
| `stall` | A page stops ticking but stays connected. The relay ends the match on both after 20 s. The other page kept its socket open and kept rendering, but stopped sending at the barrier: its last frame is at most a few ticks past the frozen page's, so it didn't keep the match alive. |
| `drop5` | A page's socket drops and its battle freezes for 5 s. The relay holds the seat, the page rejoins and catches up, and both carry on with no desync. |
| `drop25` | The same for 25 s. The relay ends the match at 20 s; the page that comes back is told it timed out while away. |
| `left` | The Leave match button ends the other page's match at once (`leave`). |
| `close` / `reload` | A page that closes without Leave: the other page is still waiting after 3 s, the relay logs `pagehide final` and `socket dropped`, holds the seat, and ends the match as a stall after about 20 s. `reload`: a page freezes 8 s, then reloads and presses PLAY. It's told it can't resume, the other page is told its opponent reloaded, and the match ends 20 s after the freeze (the reload doesn't reset the clock), with one `FINAL` record, `stall`. |
| `solo` | `tools/detcheck.js` gives the same solo hashes as tag `Solo_baseline_v0`. |

`?mprate=N` (lockstep clock ×N), `?mirror=0|1` (force the view) and `?mpdesync=T` (this device alone adds 1 gold to its own side at tick T, to cause a desync on a phone) are test switches that only apply to an online match. The relay's `MP_SEED` environment variable gives every match the same seed, `MP_GRACE` sets the grace time, and `MP_LOG` writes its log to a file.

**What the grace timer counts.** Only a frame for a new tick resets it. A page sends exactly one frame per tick it simulates, and only once it has the other player's frame for the tick it is about to run, so a page waiting at the barrier sends nothing. There are no heartbeat packets. Resent frames after a rejoin, joins, lifecycle events and desync reports don't reset it. Frames with no commands still count, because a quiet stretch of battle (nobody buying) is real progress.

The tests can't stand in for a locked phone. Chrome's page-lifecycle freeze doesn't freeze a visible headless page, so `drop5` and `stall` each test one half of a lock: the socket drop and the frozen battle. What a real phone does is what the device test below records.

### Testing on real phones over local Wi-Fi

**Setup**
1. On a computer on the same Wi-Fi as the phones, from the repository folder (branch `multiplayer-controls`, at the commit named in PR #96), run `MP_LOG=relay-log.txt node tools/mp-relay.js`. In another terminal run `python3 -m http.server 8000`.
2. Find the computer's LAN address: `ipconfig getifaddr en0` (Mac), `hostname -I` (Linux) or `ipconfig` (Windows). It looks like `192.168.1.23`. Allow ports 8000 and 8790 through the computer's firewall.
3. **Fresh build on both phones.** Over plain `http://` on a LAN address the service worker can't install, so the page always loads the computer's current files. To be sure, clear the site data for that address first. On iPhone: Settings → Apps → Safari → Advanced → Website Data. On Android Chrome: ⋮ → Settings → Site settings → All sites → the address → Clear. When a phone joins, its toast must say "protocol v2"; the relay turns away anything older.
4. On both phones, open `http://192.168.1.23:8000/?mp=wifi1`, turn to landscape, pick a faction and press PLAY. Use a new match id for each run (`wifi2`, …).

The relay's console and `relay-log.txt` record each phone's user agent, every socket drop and rejoin, page lifecycle events (hidden, visible, pagehide, freeze, resume, online, offline) with the tick and the phone's clock, any desync with both hashes, and how each match ended.

**Matrix.** For each run record: match id, each phone's device, OS and browser, what each screen showed, and the outcome (the `FINAL` line). A is the phone that joined first (side 0), B the second (side 1). Use a new match id for every row (`wifi2`, `wifi3`, …), and keep `relay-log.txt` even when a row fails.

| # | Check | Expect |
|---|---|---|
| 1 | Join, mirrored view and controls on a narrow screen | Both see "Battle! You are the …" and "protocol v2". B sees its own base on the left; the HUD says YOU on the left on both. Cards, shield and wish are reachable with a thumb, and a tap on the battlefield lands where it was aimed on both phones. |
| 2 | Play a full match | Both end on the same result from their own side (Victory / Defeat). No "Out of sync" toast. `FINAL`: `over`, the same winner from both. |
| 3 | Lock or background A for 5 s | B shows "Waiting…" or "lost connection — waiting…", then both carry on. |
| 4 | The same for B | As 3 |
| 5 | Lock or background A for 25 s | At about 20 s the relay ends it. B: "Your opponent stopped responding"; A on return: "The match timed out while you were away". `FINAL`: `stall`. |
| 6 | The same for B | As 5 |
| 7 | Close the tab or kill the browser on A, without Leave | Same as 5: the seat is held and it ends at about 20 s. `FINAL`: `stall`, not `left`. |
| 8 | Reload the page on A mid-match, then press PLAY | A: "This match can't be resumed after a reload". B: "Your opponent reloaded and can't resume — the match ends in about N s". It ends about 20 s after A's last frame. `FINAL`: `stall`. |
| 9 | Lock or background A for about 5 s, then reload it | As 8. The reload does not restart the 20 s: it still ends about 20 s after the lock began (the relay logs the seconds left). |
| 10 | Leave match from the pause button on A, confirmed | B: "Your opponent left the match", at once. `FINAL`: `left`. |
| 11 | Deliberate desync: open A's link with `&mpdesync=300` added (B's link stays plain), then play it out | At about 10 s both show "Out of sync at tick N (logged)" and the match goes on. Its end reads "Result unconfirmed" on both, not Victory/Defeat. The log has a `DESYNC` line with the tick and both hashes. `FINAL`: `desynced`. |

**Close or suspend.** None of this changes the outcome; it's recorded to learn what each phone reports. For rows 3–9, note which of these the relay log shows for the phone that locked, closed or reloaded:
- `pagehide final` (or `pagehide kept`) followed by `socket dropped`;
- only `hidden` (no drop while it was away);
- `visible` followed by `rejoined after X s away`;
- an abrupt `socket dropped` with no lifecycle event before it (the browser was killed or the network went first);
- `came back from a fresh page (reload)`: the page was reloaded or discarded and lost its battle. A suspended page that kept its battle shows `rejoined` instead; one that was discarded comes back as a reload.

`pagehide` is a hint, not proof of why the page went away: browsers fire it for a close, a lock, backgrounding and process shutdown alike.

If the stall doesn't work on iOS (for example, Safari kills the page instead of only the socket, or never fires `visibilitychange`), keep the log before changing anything, because that changes the relay design.

### Hosted relay (Cloudflare)

`relay/` is the relay hosted on Cloudflare: a Worker that sends each match to its own Durable Object, keyed by the match id in the WebSocket URL (`wss://…/?match=ID`, which the game now adds). The match rules moved into `relay/src/rooms.js`, which both relays run, so the hosted relay behaves exactly like the local one: the same messages, held seats, the 20 s grace timer (driven by a Durable Object alarm, not a browser), reload handling, desync reports and one `FINAL` record per match. Each match's log is kept in its Durable Object and served at `/log` (the hosted `relay-log.txt`). `MPTEST_RELAY=cf node tools/mptest.js` runs the whole two-browser suite against it under `wrangler dev`. Setup steps are in `relay/README.md`.

With it, the phone test needs no computer: both phones open the site's https address with `?mp=<id>&relay=wss://<worker address>`, and the log comes from `<worker address>/log`.

### Next

1. Real phones over local Wi-Fi (above): iPhone Safari against Android Chrome.
2. Deploy the hosted relay (above) and set `MP_HOSTED` in `index.html` to its address.
3. Lobby: create a match, join by code, waiting and connection-lost screens.
