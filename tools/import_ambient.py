"""Cut magenta-background ambient sheets (6 frames side by side) into art/maps/ambient/fx_<name>.png.

    python3 tools/import_ambient.py            # every art/maps/ambient/src/<name>.png
    python3 tools/import_ambient.py rain ash   # just these

Each output is 1152x192: 6 square cells of 192. A cell's square is cut around the union of all frames'
content (same box for every frame, so the animation doesn't jitter) and scaled down. Then run tools/maps.py.
CROP_BOTTOM trims a band off the bottom of a sheet first (the rain sheet's splashes would sit mid-screen
once the rain is tiled over the view)."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from fx import key

SRC, OUT = 'art/maps/ambient/src', 'art/maps/ambient'
CROP_BOTTOM = {'rain': 0.2}

def cut(name):
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGB'); W, H = im.size
    if name in CROP_BOTTOM: im = im.crop((0, 0, W, int(H * (1 - CROP_BOTTOM[name]))))
    rgba, _ = key(np.asarray(im).astype(np.float32)); W, H = im.size; cw = W / 6
    a = rgba[..., 3] > 8; ys = np.where(a.any(1))[0]; y0, y1 = ys[0], ys[-1] + 1
    xs = [np.where(a[:, int(i * cw):int((i + 1) * cw)].any(0))[0] for i in range(6)]
    w = max((x[-1] - x[0] + 1) if len(x) else 0 for x in xs)
    s = int(max(w, y1 - y0) + 8); cy = (y0 + y1) / 2
    src = Image.fromarray(rgba, 'RGBA'); out = Image.new('RGBA', (1152, 192))
    for i in range(6):
        cx = i * cw + cw / 2; box = (int(cx - s / 2), int(cy - s / 2), int(cx - s / 2) + s, int(cy - s / 2) + s)
        cell = Image.new('RGBA', (s, s)); cell.paste(src.crop((max(box[0], int(i * cw)), box[1], min(box[2], int((i + 1) * cw)), box[3])),
                                                   (max(box[0], int(i * cw)) - box[0], 0))
        out.paste(cell.resize((192, 192), Image.LANCZOS), (i * 192, 0))
    out.save(os.path.join(OUT, 'fx_' + name + '.png')); return s

if __name__ == '__main__':
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(SRC) if f.endswith('.png'))
    for n in names: print(n, 'cell', cut(n), '-> 192')
