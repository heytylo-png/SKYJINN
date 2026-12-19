# Embed loose effect parts (art/fx/parts/*.png) in index.html as PART_FX (one faction's parts go to assets/, see GROUP).
#
#   python3 tools/parts.py
#
# Single images (the Frost Hydra's neck pieces and heads) and horizontal strips of equal frames (the hydra's frost
# beam: mouth, mid, impact; the Fallen Host's Judgment: spear, ring_open, ring_shatter, impact). A strip's frame count
# is read from its width / height ratio unless named in STRIPS.
import base64, io, json, os, re, sys, glob
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

SRC, HTML = 'art/fx/parts', 'index.html'
STRIPS = {'frost_beam_mouth': 4, 'frost_beam_mid': 4, 'frost_beam_impact': 4, 'judgment_spear': 4,
          'judgment_ring_open': 4, 'judgment_ring_shatter': 4, 'judgment_impact': 4}
SHRINK = 0.5   # parts are drawn small in game; half size keeps them sharp and the file lean
# except these, drawn several times their size (the Judgment ring spans 2.2 x the wish radius): kept at full size
FULL = ('judgment_',)
# parts only one faction uses: written to assets/part_<name>.<hash>.webp and loaded with that faction (g)
GROUP = {'judgment_': 'demon'}

def main():
    out = {}
    for f in sorted(glob.glob(os.path.join(SRC, '*.png'))):
        name = os.path.basename(f)[:-4]; im = Image.open(f).convert('RGBA'); n = STRIPS.get(name, 1)
        fw = im.width // n; im = im.crop((0, 0, fw * n, im.height))
        k = 1 if name.startswith(FULL) else SHRINK
        w, h = round(fw * k), round(im.height * k)
        if k != 1: im = im.resize((w * n, h), Image.LANCZOS)
        g = next((v for p, v in GROUP.items() if name.startswith(p)), None)
        if g:
            d = save('part_' + name, im, quality=88, alpha_quality=100); out[name] = dict(d=d, g=g, n=n, w=w, h=h, k=k); kb = os.path.getsize(d) // 1024
        else:
            b = io.BytesIO(); im.save(b, 'WEBP', quality=88, alpha_quality=100, method=6); kb = len(b.getvalue()) // 1024
            out[name] = dict(d='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), n=n, w=w, h=h, k=k)
        print('%-24s %d frame(s) %dx%d  %d KB%s' % (name, n, w, h, kb, ' -> ' + out[name]['d'] if g else ''))
    s = open(HTML).read(); js = 'const PART_FX=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const PART_FX=' in s: s = re.sub(r'const PART_FX=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
