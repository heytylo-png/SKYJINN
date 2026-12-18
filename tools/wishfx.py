# Write the faction power effect sheets (art/wish_fx/wish_fx_<name>.png) to assets/wfx_<name>.<hash>.webp (lossy q82,
# loaded with the faction whose wish it is) and their metadata into index.html as WFX_DATA.
#
#   python3 tools/wishfx.py
#
# Each sheet is 1024x1024: a 4x4 grid of 256x256 frames, read left to right, top to bottom. Frames 1-4 build up,
# 5-12 loop while the power is active, 13-16 fade out; 12 fps in game. The tool measures the drawn extent of the loop
# frames (left, right, bottom) so the game can match the effect's drawn width to the power's area and stand it on the
# ground.
import sys, base64, io, json, os, re, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

SRC, HTML, CELL = 'art/wish_fx', 'index.html', 256
# Grid sheets drawn around a centre instead of standing on the ground: name -> (columns, rows). The tool records the
# grid, the centre (cx, cy) and the width of the drawn disk on row 2 (disk), so the game can scale it to the area.
#   black_hole: row 1 open (once), row 2 hold (loop), row 3 collapse + shockwave (once), centred on the core at (128, 128)
#   fall_from_grace: row 1 the Paragon's dive, row 2 impact + shockwave dome, row 3 crater; cell bottoms on the ground
GRID = {'black_hole': (5, 3), 'fall_from_grace': (4, 3), 'mountain_hammer': (5, 3), 'eclipse_judgment': (4, 4)}
# Sheets whose source frames drift off the 256 px grid (shield_dome: rows ~231 px apart, columns ~4 px apart), so the
# effect would jump between frames: name -> the cell row every frame's base is moved to.
REGISTER = {'shield_dome': 190}

def register(im, base):
    # Each source row of frames is moved up or down so its base (the lowest bottom edge across the row, which ignores
    # debris falling below it) lands on `base` in its cell; each column is moved sideways to centre the loop frames.
    src = np.asarray(im); a = src[..., 3] > 40; out = np.zeros_like(src); bands, bases = [], []
    for c in range(4):
        col = a[:, c * CELL:(c + 1) * CELL]; runs, y0 = [], None
        for y, v in enumerate(list(col.any(1)) + [False]):      # vertical runs of drawn rows, 6 px or taller
            if v and y0 is None: y0 = y
            if not v and y0 is not None:
                if y - y0 >= 6: runs.append((y0, y))
                y0 = None
        assert len(runs) == 4, 'expected 4 rows of frames in column %d, found %d' % (c, len(runs))
        bases.append([r[1] for r in runs])
        xs = np.nonzero(col[runs[1][0]:runs[2][1]].any(0))[0]; dx = CELL // 2 - (xs.min() + xs.max() + 1) // 2
        for r, (y0, y1) in enumerate(runs):
            band = np.roll(src[y0:y1, c * CELL:(c + 1) * CELL], dx, axis=1)
            if dx > 0: band[:, :dx] = 0
            elif dx < 0: band[:, dx:] = 0
            bands.append((c, r, y0, y1, band))
    for c, r, y0, y1, band in bands:
        dy = r * CELL + base - min(b[r] for b in bases); t0 = max(r * CELL, y0 + dy); t1 = min((r + 1) * CELL, y1 + dy)
        out[t0:t1, c * CELL:(c + 1) * CELL] = band[t0 - (y0 + dy):t1 - (y0 + dy)]
    return Image.fromarray(out, 'RGBA')

def main():
    out = {}
    for f in sorted(glob.glob(os.path.join(SRC, 'wish_fx_*.png'))):
        name = re.match(r'wish_fx_(\w+)\.png', os.path.basename(f)).group(1)
        im = Image.open(f).convert('RGBA')
        if name in REGISTER: im = register(im, REGISTER[name])
        a = np.asarray(im)[..., 3] > 40
        if name in GRID:
            C, R = GRID[name]; w = []
            for c in range(C):
                xs = np.nonzero(a[CELL:2 * CELL, c * CELL:(c + 1) * CELL].any(0))[0]
                if len(xs): w.append(int(xs.max() - xs.min() + 1))
            d = save('wfx_' + name, im)   # assets/wfx_<name>.<hash>.webp, loaded with the faction whose wish it is
            out[name] = dict(d=d, grid=[C, R], cx=CELL // 2, cy=CELL // 2, disk=int(np.median(w)))
            print('%-16s grid %dx%d, disk %d px  %d KB' % (name, C, R, out[name]['disk'], os.path.getsize(d) // 1024)); continue
        xs0, xs1, ys1 = [], [], []
        for i in range(4, 12):                     # the loop frames define the effect's footprint
            r, c = divmod(i, 4); cell = a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
            ys, xs = np.nonzero(cell)
            if len(xs): xs0.append(xs.min()); xs1.append(xs.max() + 1); ys1.append(ys.max() + 1)
        d = save('wfx_' + name, im)
        out[name] = dict(d=d, x0=int(min(xs0)), x1=int(max(xs1)), by=int(max(ys1)))
        print('%-16s drawn x %d-%d, base y %d  %d KB' % (name, out[name]['x0'], out[name]['x1'], out[name]['by'], os.path.getsize(d) // 1024))
    s = open(HTML).read(); js = 'const WFX_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const WFX_DATA=' in s: s = re.sub(r'const WFX_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
