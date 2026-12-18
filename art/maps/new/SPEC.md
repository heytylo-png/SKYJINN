```
Add 3 new maps with parallax layers and ambient effects. I uploaded new_maps.zip.

MAPS (each has 4 layers, 1920x1080 PNG: map_<id>_sky (opaque), _far, _mid, _ground (transparent)):
- frozen: "Frozen Wastes"
- tech: "Tech Planet"
- forest: "Overgrown Forest"
Draw back to front with parallax: sky 0.1, far 0.3, mid 0.6, ground 1.0. Tile each layer horizontally across the lane. The ground strip's top edge is the walking line, so line it up with the existing ground Y the same way as the other maps. Embed like MAP_LAYERS, add the maps to map select, campaign and AI rotation, and give each map its own music track from the existing pool.

AMBIENT FX (fx_<name>.png, 1152x192, 6 frames of 192x192):
- frozen: fx_aurora (loop in the sky at 0.5 opacity, 2-3 copies drifting slowly), fx_snow (loop, screen-space, tiled across the view, drifting down), fx_owl (an owl flies across the sky left to right every 15-30s at random heights, 10fps), fx_ice_crack (play once at a random ground spot every 20-40s, hold the last frame 3s then fade)
- tech: fx_drone (drones fly across every 10-20s, sometimes 2-3 in a row), fx_lightning (strike at a random far-background spot every 12-25s with a quick white screen flash at 0.15 opacity), fx_steam_vent (burst at fixed vent spots on the ground every 6-12s), fx_circuit_crack (loop at 2-3 fixed ground spots, pulse travelling along)
- forest: fx_leaves (loop, screen-space, drifting down at low opacity), fx_fireflies (loop at 3-4 spots near the ground and mid layer, glowing), fx_birds (a flock flies across every 12-25s), fx_deer (walks across the far-mid area every 30-60s at 0.8 scale, 8fps)
- shared, usable on any map: fx_bats (swarm crosses at night/dark maps, e.g. frozen and volcano, every 25-45s), fx_lightning_white (storm strike, e.g. volcano and frozen, every 20-40s with a flash), fx_ground_crack (play once near big impacts: champion slams, wishes, tower collapse)
Effects play behind units (between the mid and ground layers, except snow, which goes in front at low opacity). Skip all ambience in sim/AI-headless and low-quality mode, and cap them at about 12 active.

Bump VERSION in sw.js, play AI vs AI on each new map with no console errors, open a PR.
```
