# Embed the animated weapon shots (art/shots/src/<name>_<w>x<h>.png) in index.html as SHOT_DATA.
#
#   python3 tools/shots.py
#
# Each sheet is a grid of w x h frames, read left to right, top to bottom (empty cells at the end are skipped), all
# pointing right. Frame rates come from the pack's GIFs (SHOT_FPS below). Per sheet the tool records:
#   c, n      columns and the number of non-empty frames
#   ax, ay    anchor in frame pixels: the left edge of the drawn art at the muzzle (centre for 'center' sheets)
#   go        laser_charge only: the first frame where the charge launches as a bolt (the game shows the charge up to it)
# plasma is recoloured from green to the Automatons' cyan (hue shift) so it matches their other energy effects.
import base64, io, json, os, re, glob
import numpy as np
from PIL import Image

SRC, HTML = 'art/shots/src', 'index.html'
SHOT_FPS = {'gunshot': 20, 'gunshot_rifle': 50, 'handgun': 20, 'flame_continously': 33, 'flames_pulse': 33, 'laser_charge': 50, 'plasma': 50}
CENTER = {'plasma'}
HUE = {'plasma': 70}   # degrees to add


def recolor(im, deg):
    a = np.asarray(im.convert('RGBA')).copy(); hsv = np.asarray(im.convert('RGB').convert('HSV')).copy()
    hsv[..., 0] = (hsv[..., 0].astype(int) + round(deg * 256 / 360)) % 256
    rgb = np.asarray(Image.fromarray(hsv, 'HSV').convert('RGB')); a[..., :3] = rgb
    return Image.fromarray(a, 'RGBA')


def main():
    out = {}
    for f in sorted(glob.glob(os.path.join(SRC, '*.png'))):
        m = re.match(r'(\w+?)_(\d+)x(\d+)\.png$', os.path.basename(f))
        if not m: continue
        name, fw, fh = m.group(1), int(m.group(2)), int(m.group(3))
        im = Image.open(f).convert('RGBA')
        if name in HUE: im = recolor(im, HUE[name])
        a = np.asarray(im)[..., 3] > 40; C, R = im.width // fw, im.height // fh
        frames = [(r, c) for r in range(R) for c in range(C) if a[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw].any()]
        cell = lambda i: a[frames[i][0] * fh:(frames[i][0] + 1) * fh, frames[i][1] * fw:(frames[i][1] + 1) * fw]
        n = len(frames); e = dict(fw=fw, fh=fh, c=C, n=n, fps=SHOT_FPS.get(name, 30))
        if name in CENTER: e['ax'], e['ay'] = fw / 2, fh / 2
        else:
            xs = [int(np.nonzero(cell(i).any(0))[0].min()) for i in range(n)]; ax = min(xs)
            ys = np.concatenate([np.nonzero(cell(i)[:, ax:ax + 4].any(1))[0] for i in range(min(3, n))] or [np.array([fh // 2])])
            e['ax'], e['ay'] = ax, float(np.median(ys)) if len(ys) else fh / 2
        if name == 'laser_charge':
            w = [np.ptp(np.nonzero(cell(i).any(0))[0]) for i in range(n)]
            e['go'] = next((i for i in range(n) if w[i] > fw * 0.4), n)
        b = io.BytesIO(); im.save(b, 'WEBP', lossless=True, method=6)
        out[name] = dict(d='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), **e)
        print('%-18s %dx%d  %d frames @%d fps  anchor %s,%s%s' % (name, fw, fh, n, e['fps'], e['ax'], e['ay'], '  launch at frame %d' % e['go'] if 'go' in e else ''))
    s = open(HTML).read(); js = 'const SHOT_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const SHOT_DATA=' in s: s = re.sub(r'const SHOT_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)


if __name__ == '__main__':
    main()
