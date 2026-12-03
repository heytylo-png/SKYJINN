# Embed the beam attack sheets (art/beams/src/beam_<type>.png) in index.html as BEAM_DATA.
#
#   python3 tools/beams.py
#
# Each sheet is 3 rows x 4 frames on solid magenta (or transparent), all beams pointing right:
#   row 1  start burst at the muzzle (the beam leaves it to the right)
#   row 2  the middle section, tiled to fill the distance to the target
#   row 3  the impact, standing on the ground (bottom-anchored)
# The game plays each row at 14 fps and shows a beam for 0.4 s per attack, rotated to the target (BEAM_FX in index.html).
# Per sheet the tool records, in source pixels:
#   o   start burst origin: the centre of the white-hot core on frame 1 (where the muzzle is)
#   m   middle section: the opaque x span of a tile (x0, x1) and the beam's centre line y
#   i   impact anchor: bottom centre of the drawn burst
# A sheet is stored downscaled by K, so the coordinates are multiplied by K in the game.
# beam_frost.png is assembled from the Glacial Hydra's frost_beam_mouth / mid / impact (art/hydra/src) when missing.
import base64, io, json, os, re, glob
import numpy as np
from PIL import Image

SRC, HTML, K = 'art/beams/src', 'index.html', 0.5


def clean(path):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (r > 150) & (b > 150) & (np.minimum(r, b) - g > 120)     # magenta and its anti-aliased fringe
    a[bg, 3] = 0
    return a.astype(np.uint8)


def frost_sheet():
    out = os.path.join(SRC, 'beam_frost.png'); parts = ['mouth', 'mid', 'impact']
    srcs = [os.path.join('art/hydra/src', 'frost_beam_%s.png' % p) for p in parts]
    if os.path.exists(out) or not all(map(os.path.exists, srcs)): return
    ims = [Image.open(p).convert('RGBA') for p in srcs]; W, H = max(i.width for i in ims), max(i.height for i in ims)
    sheet = Image.new('RGBA', (W, H * 3), (0, 0, 0, 0))
    for r, im in enumerate(ims): sheet.alpha_composite(im, (0, r * H))
    sheet.save(out); print('built', out)


def measure(a):
    H, W = a.shape[:2]; fw = W // 4; rh = [round(r * H / 3) for r in range(4)]
    cell = lambda r, c: a[rh[r]:rh[r + 1], c * fw:(c + 1) * fw]
    hot = lambda x: (x[..., 3] > 128) & (x[..., :3].min(-1) > 225)
    c0 = cell(0, 0); ys, xs = np.nonzero(hot(c0))
    if not len(xs): ys, xs = np.nonzero(c0[..., 3] > 128)
    o = [float(np.median(xs)), float(np.median(ys))]
    m1 = cell(1, 0); op = np.nonzero((m1[..., 3] > 128).any(0))[0]; hr = hot(m1).sum(1)
    my = float(np.argmax(hr)) if hr.max() else (rh[2] - rh[1]) / 2
    i0 = cell(2, 2); ys, xs = np.nonzero(i0[..., 3] > 128); bot = int(ys.max())
    band = xs[ys >= bot - 12]
    return dict(fw=fw, rh=[rh[1] - rh[0], rh[2] - rh[1], rh[3] - rh[2]], ry=rh[:3], o=o, m=[int(op.min()), int(op.max()) + 1, my],
                i=[float((band.min() + band.max()) / 2), bot])


def main():
    os.makedirs(SRC, exist_ok=True); frost_sheet(); out = {}
    for f in sorted(glob.glob(os.path.join(SRC, 'beam_*.png'))):
        name = re.match(r'beam_(\w+)\.png', os.path.basename(f)).group(1); a = clean(f); e = measure(a)
        im = Image.fromarray(a, 'RGBA'); im = im.resize((round(im.width * K), round(im.height * K)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, 'WEBP', quality=90, alpha_quality=100, method=6)
        out[name] = dict(d='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), k=K, **e)
        print('%-9s origin %s  tile x %d-%d y %.0f  impact %s  %d KB' % (name, [round(v) for v in e['o']], e['m'][0], e['m'][1], e['m'][2], [round(v) for v in e['i']], len(b.getvalue()) // 1024))
    s = open(HTML).read(); js = 'const BEAM_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const BEAM_DATA=' in s: s = re.sub(r'const BEAM_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)


if __name__ == '__main__':
    main()
