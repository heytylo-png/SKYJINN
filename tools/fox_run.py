# Cut the running fox out of the Hundred Foxes sheet (art/wish_fx/wish_fx_hundred_foxes.png) for the Kitsune wish's
# stampede, write it to assets/wfx_fox_run.<hash>.webp and its metadata into index.html as FOX_RUN.
#
#   python3 tools/fox_run.py
#
# The sheet draws one big fox tiled over a strip of spider lilies, so the game used to show the same fox three times.
# This takes the fox from loop frames 9 and 10 (two gallop poses), crops it above the lily strip, drops the small
# ghost foxes and wisps that touch it (lavender pixels in the upper part of the frame) and keeps the largest piece.
# The game runs many copies of it at different depths, sizes and speeds.
#
# Output strip: 2 columns (poses) x 2 rows; row 0 the fox, row 1 a pale lavender "spirit" tint of it. Cells share one
# box, so the poses stay aligned: the feet sit on the cell's bottom edge and the fox faces right.
import sys, os, re, json
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

SRC, HTML = 'art/wish_fx/wish_fx_hundred_foxes.png', 'index.html'
C = 256          # sheet frame size
POSES = (8, 9)   # frames 9 and 10, 0-based
CUT = 196        # lily strip starts here (rows below are dropped)
GHOST_Y = 100    # ghost foxes and wisps only fly above this row

def pose(sheet, i):
    f = sheet[(i // 4) * C:(i // 4 + 1) * C, (i % 4) * C:(i % 4 + 1) * C].astype(int).copy()
    f[CUT:] = 0
    r, g, b, a = f[..., 0], f[..., 1], f[..., 2], f[..., 3]
    yy = np.arange(C)[:, None]
    f[(a > 20) & (b > g + 18) & (r > 140) & (yy < GHOST_Y), 3] = 0   # the lavender ghost fox behind the big one
    on = f[..., 3] > 50
    lab, n = ndimage.label(ndimage.binary_dilation(on, iterations=1))
    keep = lab == 1 + int(np.argmax(ndimage.sum(on, lab, range(1, n + 1))))
    f[~keep] = 0
    return f.astype(np.uint8)

def main():
    sheet = np.array(Image.open(SRC).convert('RGBA'))
    P = [pose(sheet, i) for i in POSES]
    ys, xs = np.nonzero(np.maximum(*[p[..., 3] for p in P]) > 30)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cells = [p[y0:y1, x0:x1] for p in P]
    w, h = x1 - x0, y1 - y0
    out = np.zeros((h * 2, w * 2, 4), np.uint8)
    for c, cell in enumerate(cells):
        out[:h, c * w:(c + 1) * w] = cell
        g = cell.astype(float)   # spirit tint: pale lavender, keeps the shading
        lum = g[..., :3].mean(-1, keepdims=True) / 255
        g[..., :3] = (np.array([200, 170, 255]) * (0.55 + 0.45 * lum)).clip(0, 255)
        out[h:, c * w:(c + 1) * w] = g.astype(np.uint8)
    path = save('wfx_fox_run', Image.fromarray(out, 'RGBA'))
    meta = {'d': path, 'w': int(w), 'h': int(h), 'n': len(cells)}
    s = open(HTML, encoding='utf-8').read()
    line = 'const FOX_RUN=' + json.dumps(meta, separators=(',', ':')) + ';'
    s, k = re.subn(r'const FOX_RUN=\{[^\n]*?\};', lambda m: line, s)
    if k != 1: sys.exit('FOX_RUN line not found in index.html')
    open(HTML, 'w', encoding='utf-8').write(s)
    print(path, meta)

if __name__ == '__main__':
    main()
