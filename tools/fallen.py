# Build the Fallen Host effect sheets from the two drawn sources in art/fx/fallen/ (each 4 columns x 3 rows on magenta).
#
#   python3 tools/fallen.py && python3 tools/fx.py && python3 tools/projectiles.py
#
# chain_hook.png: chain swing, flying hook, hook impact.  flame_wing.png: wing slash, fire bolts, fire burst.
# Writes art/fx/src/fx_hits_c.png (4x4 on magenta for tools/fx.py; rows: chain swing, hook impact, wing slash, burst)
# and art/projectiles/proj_fallen.png (4x4 of 64 px for tools/projectiles.py; rows: hook, fire bolts).
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from fx import key

SRC = 'art/fx/fallen'
FX_OUT, PROJ_OUT = 'art/fx/src/fx_hits_c.png', 'art/projectiles/proj_fallen.png'
TIP, TAIL, MAXH = 57, 6, 24        # projectile cells: tip at x=57, tail no further left than x=6, at most 24 px tall (as the other sheets)
LOOP = [1, 2, 3, 2]                # projectile frames: frame 0 is the launch, so the flight loops on the grown frames

def load(n): return Image.open(os.path.join(SRC, n)).convert('RGB')

def fx_sheet(chain, flame):
    """rows 1 and 3 of the chain sheet, rows 1 and 3 of the flame sheet, stacked into one 4x4 magenta sheet"""
    ch = chain.height // 3; out = Image.new('RGB', (chain.width, ch * 4), tuple(int(v) for v in np.median(np.asarray(chain)[:8].reshape(-1, 3), 0)))
    for i, (im, r) in enumerate([(chain, 0), (chain, 2), (flame, 0), (flame, 2)]):
        out.paste(im.crop((0, r * ch, im.width, (r + 1) * ch)), (0, i * ch))
    out.save(FX_OUT); print('wrote', FX_OUT, out.size)

def proj_row(im, r, sheet, row):
    rgba, fg = key(np.asarray(im).astype(np.float32)); H, W = fg.shape; ch, cw = H // 3, W // 4; frames = []
    for c in range(4):
        a = rgba[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]; ys, xs = np.nonzero(a[..., 3] > 30)
        frames.append((a, ys.min(), ys.max() + 1, xs.min(), xs.max() + 1))
    s = min((TIP - TAIL) / max(f[4] - f[3] for f in frames), MAXH / max(f[2] - f[1] for f in frames))
    for i, c in enumerate(LOOP):
        a, y0, y1, x0, x1 = frames[c]; crop = Image.fromarray(a).crop((x0, y0, x1, y1))
        w, h = max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s)); crop = crop.resize((w, h), Image.LANCZOS)
        sheet.alpha_composite(crop, (i * 64 + TIP - w, row * 64 + 32 - h // 2))
    print('  proj row %d: scale %.3f' % (row, s))

def main():
    chain, flame = load('chain_hook.png'), load('flame_wing.png')
    fx_sheet(chain, flame)
    sheet = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    proj_row(chain, 1, sheet, 0); proj_row(flame, 1, sheet, 1)
    sheet.save(PROJ_OUT); print('wrote', PROJ_OUT)

if __name__ == '__main__':
    main()
