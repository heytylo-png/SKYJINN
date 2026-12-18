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

def main():
    out = {}
    for f in sorted(glob.glob(os.path.join(SRC, 'wish_fx_*.png'))):
        name = re.match(r'wish_fx_(\w+)\.png', os.path.basename(f)).group(1)
        im = Image.open(f).convert('RGBA'); a = np.asarray(im)[..., 3] > 40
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
