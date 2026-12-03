# Embed the PVFX Foundry effects (art/pvfx/fx/<family>_<effect>/) in index.html as PVFX_DATA.
#
#   python3 tools/pvfx.py
#
# Each effect folder holds sprite-sheet.png and manifest.json. The sheet is embedded as lossless WebP; the manifest is
# reduced to a compact frame table:
#   PVFX_DATA[name] = {d: data-URI, p: [pivot x, pivot y], l: 1 if it loops, f: [[x, y, w, h, ms], ...]}
# The pivot is in frame coordinates (every frame's trim bounds + trimmed pivot land on the same point), so the game
# anchors each frame's rect at it. Effects are CC0 (art/pvfx/LICENSE_PVFX_CC0.txt).
import base64, io, json, os, re, glob
from PIL import Image

SRC, HTML = 'art/pvfx/fx', 'index.html'

def main():
    out, total = {}, 0
    for d in sorted(glob.glob(os.path.join(SRC, '*'))):
        name = os.path.basename(d); m = json.load(open(os.path.join(d, 'manifest.json')))
        im = Image.open(os.path.join(d, 'sprite-sheet.png')).convert('RGBA')
        b = io.BytesIO(); im.save(b, 'WEBP', lossless=True, method=6); total += len(b.getvalue())
        px, py = m['pivot']; fr = []
        for f in m['frames']:
            s, du = f['sheet'], f['duration']
            tb, tp = f['trim_bounds'], f['trimmed_pivot']
            if (tb[0] + tp[0], tb[1] + tp[1]) != (px, py): raise SystemExit('%s: frame %d pivot differs' % (name, f['frame']))
            fr.append([s['x'], s['y'], s['width'], s['height'], round(du['numerator_ms'] / du['denominator'])])
        out[name] = dict(d='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), p=[px, py],
                         l=1 if m['loop_mode'] == 'loop' else 0, f=fr)
        print('%-28s %3d frames %5d ms %s %4d KB' % (name, len(fr), sum(x[4] for x in fr), m['loop_mode'], len(b.getvalue()) // 1024))
    s = open(HTML).read(); js = 'const PVFX_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const PVFX_DATA=' in s: s = re.sub(r'const PVFX_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(out), 'effects,', total // 1024, 'KB of sheets,', len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
