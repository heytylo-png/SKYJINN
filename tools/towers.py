# Embed the faction towers (art/towers/src/tower_<faction>.png) in index.html as TOWER_DATA.
#
#   python3 tools/towers.py
#
# Each sheet is 512x512: a 2x2 grid of 256x256 states, base bottom-centre.
# Or an animated tower: a grid of 256x256 frames with C columns and 4 rows (e.g. 1280x1024 = 5x4), all on one baseline.
#   Most factions: row 1 idle (above 66% HP), row 2 damaged (33-66%), row 3 burning (below 33%), each looping; row 4 the
#   collapse, played once with the rubble held. The demon tower (FIRE_ROWS): rows 1-2 idle, row 3 when it fires, row 4
#   destruction. Animated towers also record F (frame size) and n (frames per row).
#   top-left: above 66% HP · top-right: 33-66% · bottom-left: 1-33% · bottom-right: destroyed (0 HP)
# For each state the tool measures the base line and the top of the structure (ignoring translucent smoke), which
# the game uses for the tower's shot origin.
import base64, io, json, os, re, glob
import numpy as np
from PIL import Image
from scipy import ndimage

SRC, HTML, CELL = 'art/towers/src', 'index.html', 256
FIRE_ROWS = {'demon'}   # animated towers laid out as idle / idle / firing / destruction (the rest: one row per HP state)

def structure_top(cell):
    """top of the tower itself: the largest solid piece once the mauve smoke (painted solid) is removed"""
    r, g, b, a = [cell[..., i].astype(int) for i in range(4)]
    smoke = (r - g > 22) & (b - g > 10) & (np.abs(r - b) < 40) & (np.maximum(r, b) < 160)
    solid = ndimage.binary_opening((a > 200) & ~smoke, iterations=2)
    lab, n = ndimage.label(solid)
    if not n: return CELL // 2
    sz = ndimage.sum(solid, lab, range(1, n + 1)); big = lab == (int(np.argmax(sz)) + 1)
    return int(np.nonzero(big.any(1))[0].min())

def main():
    out = {}
    for f in sorted(glob.glob(os.path.join(SRC, 'tower_*.png'))):
        fac = re.match(r'tower_(\w+)\.png', os.path.basename(f)).group(1)
        im = Image.open(f).convert('RGBA'); a = np.asarray(im); C, R = im.width // CELL, im.height // CELL
        def meas(i):
            r, c = divmod(i, C); cell = a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
            ys = np.nonzero((cell[..., 3] > 40).any(1))[0]
            return (int(ys.max()) if len(ys) else CELL - 4), structure_top(cell)
        b = io.BytesIO(); im.save(b, 'WEBP', quality=86, alpha_quality=95, method=6)
        o = dict(d='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode())
        if (C, R) == (2, 2):                       # 4 HP states
            m = [meas(q) for q in range(4)]; o['bot'] = [x[0] for x in m]; o['top'] = [x[1] for x in m]
        else:                                      # animated C x 4 grid
            m = [meas(i) for i in range(C * R)]; al = a[..., 3] > 40
            n = [sum(1 for c in range(C) if al[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL].any()) for r in range(R)]
            o.update(F=CELL, n=n)
            if fac in FIRE_ROWS:                   # rows 1-2 idle, row 3 firing, row 4 destruction
                first, last = m[0], m[-1]
                o['bot'] = [first[0]] * 3 + [last[0]]; o['top'] = [first[1]] * 3 + [last[1]]
                o['anim'] = dict(c=C, fb=[x[0] for x in m], idle=list(range(0, 2 * C)), fire=list(range(2 * C, 3 * C)), dead=list(range(3 * C, 4 * C)))
            else:                                  # one row per HP state: idle, damaged, burning loop; row 4 collapses once
                rows = [list(range(r * C, r * C + n[r])) for r in range(4)]
                o['bot'] = [m[rows[r][0]][0] for r in range(3)] + [m[rows[3][-1]][0]]
                t0 = int(np.median([m[i][1] for i in rows[0]]))   # the structure's top (damage adds smoke and flames above it, not height)
                o['top'] = [t0] * 3 + [m[rows[3][-1]][1]]
                o['anim'] = dict(c=C, fb=[x[0] for x in m], rows=rows, mode='state')
        out[fac] = o; top, bot = o['top'], o['bot']
        print('%-8s tops %s base %s  %d KB' % (fac, top, bot, len(b.getvalue()) // 1024))
    s = open(HTML).read(); js = 'const TOWER_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const TOWER_DATA=' in s:
        s = re.sub(r'const TOWER_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else:
        s = s.replace('const BASE_SRC=', js + 'const BASE_SRC=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
