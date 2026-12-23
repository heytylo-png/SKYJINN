# Hosted match relay (Cloudflare)

**Live at `https://skyjinn-relay.heytylo999.workers.dev`** (`MP_HOSTED` in `index.html`). It was deployed from this folder
with `npx wrangler deploy`, not through a GitHub connection, so a push does not redeploy it: run the command again
(it needs `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`), or connect the repository as described below.

The online match's relay, hosted on Cloudflare Workers with one Durable Object per match. It runs the same rules as
the local relay (`tools/mp-relay.js`): both use `src/rooms.js`. `src/worker.js` is only the Cloudflare transport.

## One-time setup (Cloudflare dashboard, no terminal)

1. dash.cloudflare.com → **Workers & Pages** → your Worker that is connected to `heytylo-png/SKYJINN`
   (or **Create → Import a repository** and pick SKYJINN).
2. **Settings → Build**:
   - **Root directory:** `relay`
   - **Build command:** leave empty
   - **Deploy command:** `npx wrangler deploy`
   - **Branch control → Production branch:** the branch that holds this folder (`multiplayer-relay-cf` until it is merged, then `main`)
3. The Worker's name in Cloudflare must be the `name` in `wrangler.toml` (`skyjinn-relay`). Use a separate Worker for the relay: the `skyjinn` Worker serves the game itself. If yours has another name,
   change `name` in `wrangler.toml` to match it.
4. **Deployments → Deploy** (or push to the production branch). When it's done, the Worker's page shows its address:
   `skyjinn-relay.heytylo999.workers.dev`.

Every push to the production branch redeploys it.

## Using it

- Game: `https://<site>/?mp=<match id>&relay=wss://skyjinn-relay.heytylo999.workers.dev`
  (once `MP_HOSTED` in `index.html` holds that address, `&relay=` isn't needed on https pages).
- Relay log (the hosted `relay-log.txt`): `https://skyjinn-relay.heytylo999.workers.dev/log`, the last 30 matches,
  oldest first. `?n=100` for more, `?match=wifi3` for one match.
- Optional: add a secret `LOG_KEY` (Settings → Variables and secrets) to require `&key=<it>` on `/log`.
- Live logs are also in the dashboard: the Worker → **Logs**.

## Settings

`MP_GRACE` (seconds, default 20) can be set as a variable. `MP_SEED` is for tests only (every match gets that seed).

## Testing the Worker locally

```
cd relay && npm ci
cd .. && MPTEST_RELAY=cf node tools/mptest.js
```

runs the full two-browser suite against this code under `wrangler dev`.

## Cost

Each match is two WebSockets carrying about 30 small messages a second each. Durable Objects bill incoming
WebSocket messages at a reduced rate (20 messages count as one request), and storage is only the match log, so
casual use fits Cloudflare's free plan; check the current Workers and Durable Objects limits in the dashboard.
