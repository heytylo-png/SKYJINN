# Write the faction towers (art/towers/src/tower_<faction>.png) to assets/tower_<faction>.<hash>.webp (lossy q82, loaded
# when the faction is needed) and their metadata into index.html as TOWER_DATA.
#
#   python3 tools/towers.py
#
# Each sheet is 512x512: a 2x2 grid of 256x256 states, base bottom-centre.
#   top-left: above 66% HP · top-right: 33-66% · bottom-left: 1-33% · bottom-right: destroyed (0 HP)
# Animated towers (any other size): rows of square frames (row 1 idle, row 2 idle/hurt, row 3 attack, row 4 collapse),
# shown as above 66% HP: row 1 looped, 33-66%: row 2 looped, 1-33%: row 3 looped, 0 HP: row 4 played once and held.
# Frames are embedded at their own size; F (frame size) and n (frames per row) tell the game how to read them, and the
# measured top/bottom lines are given in 256 px units like the static towers.
# For each state the tool measures the base line and the top of the structure (ignoring translucent smoke), which
# the game uses for the tower's shot origin.
import sys, base64, io, json, os, re, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save
from scipy import ndimage

SRC, HTML, CELL = 'art/towers/src', 'index.html', 256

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
        im = Image.open(f).convert('RGBA'); a = np.asarray(im); top, bot = [], []; extra = {}
        if im.size == (2 * CELL, 2 * CELL):
            for q in range(4):
                r, c = divmod(q, 2); cell = a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
                ys = np.nonzero((cell[..., 3] > 40).any(1))[0]
                bot.append(int(ys.max()) if len(ys) else CELL - 4); top.append(structure_top(cell))
        else:
            F = im.height // 4; C = im.width // F; k = CELL / F
            n = [sum(1 for c in range(C) if (a[r * F:(r + 1) * F, c * F:(c + 1) * F, 3] > 40).any()) for r in range(4)]
            for r in range(4):
                c = n[r] - 1 if r == 3 else 0; cell = a[r * F:(r + 1) * F, c * F:(c + 1) * F]
                if F != CELL: cell = np.asarray(Image.fromarray(cell).resize((CELL, CELL), Image.LANCZOS))
                ys = np.nonzero((cell[..., 3] > 40).any(1))[0]
                bot.append(int(ys.max()) if len(ys) else CELL - 4); top.append(int(ys.min()) if len(ys) else CELL // 2)
            # shot origin: the intact structure's top (median over row 1) for the three live states; damage rows add smoke
            # and flames above the tower, not height
            t0 = []
            for c in range(n[0]):
                cell = a[0:F, c * F:(c + 1) * F]
                if F != CELL: cell = np.asarray(Image.fromarray(cell).resize((CELL, CELL), Image.LANCZOS))
                ys = np.nonzero((cell[..., 3] > 40).any(1))[0]
                if len(ys): t0.append(int(ys.min()))
            if t0: top[:3] = [int(np.median(t0))] * 3
            extra = dict(F=F, n=n)
        d = save('tower_' + fac, im)   # assets/tower_<faction>.<hash>.webp, loaded with the faction
        out[fac] = dict(d=d, top=top, bot=bot, **extra)
        print('%-8s tops %s base %s  %d KB' % (fac, top, bot, os.path.getsize(d) // 1024))
    s = open(HTML).read(); js = 'const TOWER_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const TOWER_DATA=' in s:
        s = re.sub(r'const TOWER_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else:
        s = s.replace('const BASE_SRC=', js + 'const BASE_SRC=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
