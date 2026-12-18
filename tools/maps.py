# Embed the layered battle maps (art/maps/layers/<map>_{sky,[far,]mid,ground}.png) in index.html as MAP_LAYERS, and
# the ambient effect sheets (art/maps/ambient/fx_<name>.png) as AMB_DATA.
#
#   python3 tools/maps.py
#
# Desert Ruins, Sky Bridge and Volcanic Wastes have 3 layers (sky, mid, ground) embedded as data URIs. The 4-layer maps
# (Frozen Wastes, Tech Planet, Overgrown Forest: sky, far, mid, ground; see tools/import_maps.py) are written to
# assets/map_<map>_<layer>.<hash>.webp and loaded the first time the map is played: sky and far lossy q86, mid q90,
# ground lossless (units stand on its edge). All layers are 720 px tall and tile left to right. The ambient sheets
# (6 frames of 192 px) go to assets/amb_<name>.<hash>.webp and load with the first map that uses them.
import base64, glob, hashlib, io, json, os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

SRC, HTML, LAYERS = 'art/maps/layers', 'index.html', ('sky', 'far', 'mid', 'ground')
AMB = 'art/maps/ambient'


def asset(name, im, lossless=False, q=86):
    b = io.BytesIO()
    if lossless: im.save(b, 'WEBP', lossless=True, method=6)
    else: im.save(b, 'WEBP', quality=q, alpha_quality=95, method=6)
    data = b.getvalue(); h = hashlib.sha1(data).hexdigest()[:8]
    for old in glob.glob('assets/%s.*.webp' % name): os.remove(old)
    p = 'assets/%s.%s.webp' % (name, h); open(p, 'wb').write(data); return p, len(data)

def b64(im, lossless):
    b = io.BytesIO()
    # mid and ground stay lossless: at q82 (even q95) the crisp pixel edges units stand on visibly soften
    if lossless: im.save(b, 'WEBP', lossless=True, method=6)
    else: im.save(b, 'WEBP', quality=82, method=6)                    # the distant sky: lossy q82 is invisible there
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), len(b.getvalue())

def main():
    maps = sorted({f.rsplit('_', 1)[0] for f in os.listdir(SRC) if f.endswith('.png')})
    out = {}
    for m in maps:
        out[m] = {}
        four = os.path.exists(os.path.join(SRC, '%s_far.png' % m))
        for L in LAYERS:
            p = os.path.join(SRC, '%s_%s.png' % (m, L))
            if not os.path.exists(p): continue
            im = Image.open(p); im = im.convert('RGB') if L == 'sky' else im.convert('RGBA')
            if four: d, n = asset('map_%s_%s' % (m, L), im, L == 'ground', 90 if L == 'mid' else 86)
            else: d, n = b64(im, L != 'sky')
            out[m][L] = d
            print('%-8s %-6s %dx%d  %d KB%s' % (m, L, im.width, im.height, n // 1024, '  -> ' + d if four else ''))
    amb = {}
    for f in sorted(glob.glob(os.path.join(AMB, 'fx_*.png'))):
        k = os.path.basename(f)[3:-4]; amb[k] = save('amb_' + k, Image.open(f).convert('RGBA'))
    print('ambient:', ', '.join(amb))
    s = open(HTML).read(); js = 'const MAP_LAYERS=' + json.dumps(out, separators=(',', ':')) + ';\n'
    if 'const MAP_LAYERS=' in s: s = re.sub(r'const MAP_LAYERS=.*?;\n', lambda _: js, s, count=1, flags=re.S)
    else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
    aj = 'const AMB_DATA=' + json.dumps(amb, separators=(',', ':')) + ';\n'
    if 'const AMB_DATA=' in s: s = re.sub(r'const AMB_DATA=.*?;\n', lambda _: aj, s, count=1, flags=re.S)
    else: s = s.replace('const MAP_LAYERS=', aj + 'const MAP_LAYERS=', 1)
    open(HTML, 'w').write(s); print(len(js) // 1024, 'KB ->', HTML)

if __name__ == '__main__':
    main()
