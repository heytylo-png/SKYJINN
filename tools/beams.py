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
# Beam-end impacts: beam_impact_<type>.png, 1 row x 4 frames, the beam arriving from the left. Frame 1 hits, frames 2-3
# loop while the beam is held, frame 4 plays when it ends. Per frame the tool records the white-hot core (the contact
# point, imp.c) and the height of the incoming beam's bright band, so the game can match it to the beam's middle (imp.b vs mb).
# beam_spirit.png and beam_void.png (no sheets delivered) are derived from beam_electric.png by turning its blue to teal
# and to violet (Starless).
# beam_frost.png was assembled from the earlier Glacial Hydra rig's frost_beam_mouth / mid / impact parts.
import base64, io, json, os, re, glob
import numpy as np
from PIL import Image

SRC, HTML, K = 'art/beams/src', 'index.html', 0.5
USE = {'spirit', 'holy', 'void'}   # beam types the game draws (electric is only the source of the spirit and void recolours)
# Impact strips with their own frame count and a fixed contact point (cell pixels) instead of the measured white-hot core.
# void: 12 cells of 256x192, contact (104, 96); frames 1-4 hit, 5-8 loop while the beam is held, 9-12 play as it fades.
IMP = {'void': dict(n=12, c=(104, 96))}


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


def coreband(x):
    # height of the bright core band (rows with near-white pixels) in a strip
    r = np.nonzero(((x[..., 3] > 128) & (x[..., :3].min(-1) > 200)).any(1))[0]
    return int(r.max() - r.min() + 1) if len(r) else 1


def impact(path, name=None):
    a = clean(path); H, W = a.shape[:2]
    if name in IMP:
        n, c = IMP[name]['n'], IMP[name]['c']; fw = W // n
        return a, dict(fw=fw, fh=H, n=n, c=[list(c)] * n, b=coreband(a[:, 4:40]))
    fw = W // 4; hot = (a[..., 3] > 128) & (a[..., :3].min(-1) > 235); c = []
    for f in range(4):
        col = hot[:, f * fw:(f + 1) * fw].sum(0); x = int(np.argmax(np.convolve(col, np.ones(25), 'same')))
        ys = np.nonzero(hot[:, f * fw + max(0, x - 12):f * fw + x + 12].any(1))[0]; c.append([x, float(np.median(ys)) if len(ys) else H / 2])
    return a, dict(fw=fw, fh=H, c=c, b=coreband(a[:, 4:40]))


def recolour(name, shift, dark=1.0, hue=None):
    out, src = os.path.join(SRC, 'beam_%s.png' % name), os.path.join(SRC, 'beam_electric.png')
    if os.path.exists(out) or not os.path.exists(src): return
    im = Image.open(src).convert('RGB'); a = np.asarray(im.convert('HSV')).copy()
    blue = (a[..., 1] > 60) & (a[..., 0] > 130) & (a[..., 0] < 185)     # blue / cyan hues
    if hue is not None:   # set every coloured pixel to one hue (blue, cyan and the pale halo), keeping its value
        blue = (a[..., 1] > 25) & (a[..., 0] > 100) & (a[..., 0] < 200); a[..., 1] = np.where(blue, np.maximum(a[..., 1], 150), a[..., 1])
    a[..., 0] = np.where(blue, hue if hue is not None else (a[..., 0].astype(int) + shift) % 256, a[..., 0])
    a[..., 2] = np.where(blue, (a[..., 2] * dark).astype(np.uint8), a[..., 2])
    Image.fromarray(a, 'HSV').convert('RGB').save(out); print('built', out)


def spirit_sheet():
    recolour('spirit', -22); recolour('void', 0, 0.8, hue=192)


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
    return dict(mb=coreband(cell(1, 0)), fw=fw, rh=[rh[1] - rh[0], rh[2] - rh[1], rh[3] - rh[2]], ry=rh[:3], o=o, m=[int(op.min()), int(op.max()) + 1, my],
                i=[float((band.min() + band.max()) / 2), bot])


def main():
    os.makedirs(SRC, exist_ok=True); spirit_sheet(); out = {}
    for f in sorted(g for g in glob.glob(os.path.join(SRC, 'beam_*.png')) if '_impact_' not in g and re.match(r'beam_(\w+)\.png', os.path.basename(g)).group(1) in USE):
        name = re.match(r'beam_(\w+)\.png', os.path.basename(f)).group(1); a = clean(f); e = measure(a)
        im = Image.fromarray(a, 'RGBA'); im = im.resize((round(im.width * K), round(im.height * K)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, 'WEBP', quality=90, alpha_quality=100, method=6)
        out[name] = dict(d='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), k=K, **e)
        ip = os.path.join(SRC, 'beam_impact_%s.png' % name)
        if os.path.exists(ip):
            ia, ie = impact(ip, name); ii = Image.fromarray(ia, 'RGBA'); ii = ii.resize((round(ii.width * K), round(ii.height * K)), Image.LANCZOS)
            bb = io.BytesIO(); ii.save(bb, 'WEBP', quality=90, alpha_quality=100, method=6)
            out[name]['imp'] = dict(d='data:image/webp;base64,' + base64.b64encode(bb.getvalue()).decode(), **ie); print('  + impact', ie['c'], 'band', ie['b'], 'vs', e['mb'])
        print('%-9s origin %s  tile x %d-%d y %.0f  impact %s  %d KB' % (name, [round(v) for v in e['o']], e['m'][0], e['m'][1], e['m'][2], [round(v) for v in e['i']], len(b.getvalue()) // 1024))
    s = open(HTML).read(); js = 'const BEAM_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const BEAM_DATA=' in s: s = re.sub(r'const BEAM_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)


if __name__ == '__main__':
    main()
