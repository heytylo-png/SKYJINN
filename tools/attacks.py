# Write the per-unit attack effect sheets (art/attacks/atk_<faction>_<unit>.png + attacks.json) to assets/atk_<key>.<hash>.webp
# (lossy q82, loaded with the unit's faction) and their metadata into index.html as ATK_DATA.
#
#   python3 tools/attacks.py
#
# Each sheet is 768x576, transparent: 3 rows x 4 frames of 192x192 cells.
#   kind "proj":  row 1 muzzle / launch flash (16 fps, cell left-middle (0, 96) on the muzzle, turned to the shot)
#                 row 2 the projectile in flight (12 fps loop, head at the right of the cell, turned to its heading)
#                 row 3 the impact (14 fps, cell centre on the contact point, or bottom-centre on the target's feet for
#                 ground eruptions)
#   kind "beam":  row 1 muzzle flare, row 2 a seamless middle tiled from the muzzle to the target, row 3 the impact with
#                 the beam entering from the left (contact point at x = 96 of the cell). The tool makes row 2 loop
#                 seamlessly and fades rows 1 and 3 into it (seamless_beam), so the beam shows no tile or cell edges.
# attacks.json gives each file's unit key and kind; vine_lasher_alt becomes 'vin3' (the Vine Lasher's tier-3 effect).
# Per sheet the tool records (cell pixels): the row-2 head point (h), the row-2 strip band (b: x0, x1, y0, y1), the
# row-3 bottom-centre (g) for ground eruptions, plus the game-side settings below.
import sys, base64, io, json, os, re
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

SRC, HTML, CELL = 'art/attacks', 'index.html', 192
KEYMAP = {}   # attacks.json uses the game's unit keys
GROUND = {'hcs', 'far', 'fow', 'fqn', 'gry', 'brg', 'bcn', 'prg', 'drc', 'dth', 'dgo', 'dsm', 'dkg', 'vpr'}          # row-3 impacts that erupt from the ground at the target's feet
SCATTER = {'gyr', 'gbc', 'flk'}                        # machine guns and flak: 2-3 impacts spread slightly apart
BEAM_T = {'rai': 0.4}                                   # beam time per shot (default 0.25 s)
BEAM_H = {'rai': 40}                                    # beam middle strip height in world px (default 26)
LOCK = {'itc'}                                          # row 1 is a lock-on reticle: 0.3 s on the target before the shot, frames 3-4 are the launch flash
INSTANT = set()                                         # every beam keeps its (hidden) bolt, so the hit lands when it always did


def ramp(x, a, b):   # 0 at x <= a, 1 at x >= b (either direction)
    return np.clip((x - a) / (b - a), 0, 1)


def seamless_beam(a, b):
    # a beam's middle (row 2) is tiled from the muzzle to the target: cross-fade each tile's end into its start so it
    # loops with no seam and fill the whole cell with the loop; fade the muzzle flare (row 1) out to the right and the
    # impact (row 3) in from the left (and out at its right edge, where the next frame's art starts), so both melt into the tiled middle instead of ending on a hard cell edge.
    a = a.copy(); x0, x1, y0, y1 = b; W = x1 - x0; O = W // 4; P = W - O; x = np.arange(CELL)
    w = ((np.arange(O) + 0.5) / O)[None, :, None]
    for f in range(4):
        c = a[CELL:2 * CELL, f * CELL:(f + 1) * CELL].astype(np.float64); al = c[..., 3:] / 255
        pm = np.concatenate([c[..., :3] * al, al], -1)[:, x0:x1]
        loop = pm[:, :P].copy(); loop[:, :O] = pm[:, P:] * (1 - w) + pm[:, :O] * w
        full = loop[:, (x - x0) % P]; A = full[..., 3:]
        rgb = np.where(A > 0, full[..., :3] / np.maximum(A, 1e-6), 0)
        a[CELL:2 * CELL, f * CELL:(f + 1) * CELL] = np.concatenate([rgb, A * 255], -1).round().clip(0, 255).astype(np.uint8)
        for r, k in ((0, 1 - ramp(x, CELL * 0.45, CELL * 0.78)), (2, ramp(x, 10, 70) * (1 - ramp(x, CELL - 16, CELL - 4)))):
            cell = a[r * CELL:(r + 1) * CELL, f * CELL:(f + 1) * CELL, 3]; cell[:] = (cell * k[None, :]).round().astype(np.uint8)
    return a, [x0, x0 + P, y0, y1]


def main():
    J = json.load(open(os.path.join(SRC, 'attacks.json'))); out = {}
    for e in J:
        key = KEYMAP.get(e['key'], e['key'])
        if e['unit'].endswith('_alt'): key += '3'
        a = np.asarray(Image.open(os.path.join(SRC, e['file'])).convert('RGBA')); al = a[..., 3] > 60
        row = lambda r: np.any([al[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] for c in range(4)], axis=0)
        r2 = row(1); ys, xs = np.nonzero(r2); hx = int(xs.max()); hy = float(np.median(ys[xs >= hx - 8]))
        r3 = row(2); ys3, xs3 = np.nonzero(r3)
        o = dict(kind=e['kind'], h=[hx, hy], b=[int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1],
                 g=[float((xs3.min() + xs3.max()) / 2), int(ys3.max())])
        if key in GROUND: o['ground'] = 1
        if key in SCATTER: o['scatter'] = 1
        if key in LOCK: o['lock'] = 1
        if e['kind'] == 'beam':
            o['t'] = BEAM_T.get(key, 0.25); o['bh'] = BEAM_H.get(key, 26)
            if key in INSTANT: o['instant'] = 1
            a, o['b'] = seamless_beam(a, o['b'])
        o['d'] = save('atk_' + key, Image.fromarray(a, 'RGBA')); out[key] = o   # assets/atk_<key>.<hash>.webp, loaded with the unit's faction
        print('%-5s %-4s %-36s head %s  strip y %d-%d%s  %d KB' % (key, e['kind'], e['file'], o['h'], o['b'][2], o['b'][3],
              ' ground' if key in GROUND else ' scatter' if key in SCATTER else '', os.path.getsize(o['d']) // 1024))
    s = open(HTML).read(); js = 'const ATK_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const ATK_DATA=' in s: s = re.sub(r'const ATK_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(out), 'sheets,', len(js) // 1024, 'KB ->', HTML)


if __name__ == '__main__':
    main()
