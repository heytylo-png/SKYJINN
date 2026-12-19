# Write the faction power effect sheets (art/wish_fx/wish_fx_<name>.png) to assets/wfx_<name>.<hash>.webp (lossy q82,
# loaded with the faction whose wish it is) and their metadata into index.html as WFX_DATA.
#
#   python3 tools/wishfx.py
#
# Each sheet is a 4x4 grid of square frames (256 px unless the metadata gives C), read left to right, top to bottom.
# Frames 1-4 build up, 5-12 loop while the power is active, 13-16 fade out; 12 fps in game. The tool measures the drawn extent of the loop
# frames (left, right, bottom) so the game can match the effect's drawn width to the power's area and stand it on the
# ground.
import sys, base64, io, json, os, re, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

SRC, HTML = 'art/wish_fx', 'index.html'
# Grid sheets drawn around a centre instead of standing on the ground: name -> (columns, rows). The tool records the
# grid, the centre (cx, cy) and the width of the drawn disk on row 2 (disk), so the game can scale it to the area.
# Frame size C = sheet width / columns. Ground sheets also record `by`, the frame row stood on the ground.
#   black_hole: row 1 open (once), row 2 hold (loop), row 3 collapse + shockwave (once), centred on the core (cx, cy)
#   fall_from_grace: row 1 the Paragon's dive, row 2 impact + shockwave dome, row 3 crater
GRID = {'black_hole': (5, 3), 'fall_from_grace': (4, 3), 'mountain_hammer': (5, 3), 'eclipse_judgment': (4, 4)}
# Ground sheets: how far above the game's ground point the previous 256 px sheets' ground line sat, as a fraction of the
# disk width. The game stands each sheet's `by` row on its ground point, so the regenerated sheets stand where these
# effects were tuned.
LIFT = {'fall_from_grace': 0.086, 'eclipse_judgment': 0.144, 'mountain_hammer': 0.017}

def core(a, C, cols):
    # the black hole's centre: the middle of its dark, opaque core, over the row 2 (hold) frames
    xs, ys = [], []
    for c in range(cols):
        cell = a[C:2 * C, c * C:(c + 1) * C]; m = (cell[..., 3] > 200) & (cell[..., :3].max(-1) < 40)
        y, x = np.nonzero(m)
        if len(x): xs.append((x.min() + x.max() + 1) / 2); ys.append((y.min() + y.max() + 1) / 2)
    return int(round(np.median(xs))), int(round(np.median(ys)))

def main():
    out = {}
    for f in sorted(glob.glob(os.path.join(SRC, 'wish_fx_*.png'))):
        name = re.match(r'wish_fx_(\w+)\.png', os.path.basename(f)).group(1)
        im = Image.open(f).convert('RGBA')
        A = np.asarray(im); a = A[..., 3] > 40
        if name in GRID:
            C, R = GRID[name]; F = im.width // C; w, bot = [], []
            for c in range(C):
                cell = a[F:2 * F, c * F:(c + 1) * F]; xs = np.nonzero(cell.any(0))[0]; ys = np.nonzero(cell.any(1))[0]
                if len(xs): w.append(int(xs.max() - xs.min() + 1)); bot.append(int(ys.max() + 1))
            disk = int(np.median(w)); cx, cy = core(A, F, C) if name == 'black_hole' else (F // 2, F // 2)
            d = save('wfx_' + name, im)   # assets/wfx_<name>.<hash>.webp, loaded with the faction whose wish it is
            out[name] = dict(d=d, grid=[C, R], C=F, cx=cx, cy=cy, disk=disk)
            if name in LIFT: out[name]['by'] = int(round(np.median(bot) + LIFT[name] * disk))
            print('%-16s grid %dx%d of %d px, disk %d px, centre %d,%d%s  %d KB' % (name, C, R, F, disk, cx, cy,
                  ', ground row %d' % out[name]['by'] if 'by' in out[name] else '', os.path.getsize(d) // 1024)); continue
        CELL = im.width // 4
        xs0, xs1, ys1 = [], [], []
        for i in range(4, 12):                     # the loop frames define the effect's footprint
            r, c = divmod(i, 4); cell = a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
            ys, xs = np.nonzero(cell)
            if len(xs): xs0.append(xs.min()); xs1.append(xs.max() + 1); ys1.append(ys.max() + 1)
        d = save('wfx_' + name, im)
        out[name] = dict(d=d, x0=int(min(xs0)), x1=int(max(xs1)), by=int(max(ys1)))
        if CELL != 256: out[name]['C'] = CELL
        print('%-16s drawn x %d-%d, base y %d  %d KB' % (name, out[name]['x0'], out[name]['x1'], out[name]['by'], os.path.getsize(d) // 1024))
    s = open(HTML).read(); js = 'const WFX_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const WFX_DATA=' in s: s = re.sub(r'const WFX_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
