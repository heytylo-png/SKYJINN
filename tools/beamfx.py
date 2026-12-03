# Embed the beam-end impact strips (art/fx/beam_impact_<element>.png) in index.html as BIMP_DATA.
#
#   python3 tools/beamfx.py
#
# Each strip is 4 frames of 256x192 (a 1024x192 PNG, transparent). The beam enters from the left at mid-height and
# the contact point sits at (104, 96) of every cell; the game draws that point on the target's body, rotated to the shot.
# Strips are cut from the generated magenta sheets by tools/beam_impact_cut.py.
import base64, io, json, os, re
from PIL import Image

SRC, HTML = 'art/fx', 'index.html'

def enc(path):
    b = io.BytesIO(); Image.open(path).convert('RGBA').save(b, 'WEBP', lossless=True, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()

def main():
    out = {}
    for f in sorted(os.listdir(SRC)):
        m = re.match(r'beam_impact_(\w+)\.png$', f)
        if m: out[m.group(1)] = enc(os.path.join(SRC, f))
    s = open(HTML).read(); js = 'const BIMP_DATA=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const BIMP_DATA=' in s: s = re.sub(r'const BIMP_DATA=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s)
    print('impacts', sorted(out), '|', len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
