# Write the normalized unit sheets (from tools/sheets.py) as one file per faction, assets/sheets_<faction>.<hash>.webp,
# and their metadata into index.html as SPR_SHEET (+ SHEET_FILE: faction -> file).
#   python3 tools/embed_sheets.py [out_dir] [html] [src_dir]      (defaults: art/sheets/out index.html art/sheets/src)
# Each faction's sheets are packed side by side on rows of 512 px (SPR_SHEET[id].a = [x, y, w, h] in its file) and
# saved as lossy WebP (q82, alpha q90) with hard alpha. The game loads a faction's file the first time it is needed.
# Champions are drawn larger than their source pixels, where lossy artefacts show, so each faction's champion sheets go
# into a second, lossless file (SHEET_FILE['<faction>_c'], sheets marked c:1).
import json, os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save, hard_alpha

OUT = sys.argv[1] if len(sys.argv) > 1 else 'art/sheets/out'
SRC = sys.argv[3] if len(sys.argv) > 3 else 'art/sheets/src'
HTML = sys.argv[2] if len(sys.argv) > 2 else 'index.html'
ROW_W = 4096                               # atlas width; sheets are 512 px tall and 512 / 640 / 1024 wide

man_path = os.path.join(OUT, 'sheets.json')
man = json.load(open(man_path)) if os.path.exists(man_path) else {}
s = open(HTML).read()
fac = dict(re.findall(r"^\s*(\w+):\{fac:'(\w+)'", s, flags=re.M))     # unit key -> faction, from TYPES
champ = set(re.findall(r"^\s*(\w+):\{fac:'\w+',role:'champion'", s, flags=re.M))

groups, ims = {}, {}
for id, e in sorted(man.items()):
    p = os.path.join(SRC, e['src']) if e.get('clean') else os.path.join(OUT, id + '.png')  # cleaned sheets are read from their source
    if not os.path.exists(p): continue
    k = re.sub(r'\d+$', '', id); f = fac.get(k)
    assert f, 'no faction for unit ' + k
    ims[id] = hard_alpha(Image.open(p)); groups.setdefault(f + '_c' if k in champ else f, []).append(id)

data, files, total = {}, {}, 0
for f, ids in sorted(groups.items()):
    ids.sort(key=lambda i: (-ims[i].width, i)); pos, x, y, rh = {}, 0, 0, 0      # shelf packing, widest first
    for i in ids:
        w, h = ims[i].size
        if x + w > ROW_W: x, y, rh = 0, y + rh, 0
        pos[i] = (x, y, w, h); x += w; rh = max(rh, h)
    atlas = Image.new('RGBA', (ROW_W if y else x, y + rh), (0, 0, 0, 0))
    for i in ids: atlas.paste(ims[i], pos[i][:2])
    files[f] = save('sheets_' + f, atlas, **(dict(lossless=True) if f.endswith('_c') else {})); total += os.path.getsize(files[f])
    for i in ids:
        e = man[i]
        data[i] = dict(a=list(pos[i]), F=e['F'], n=e['n'], ih=e['ih'], fy=e.get('fy', e['F'] - 1), ax=e.get('ax', e['F'] / 2),
                       hit=e.get('hit', 1), mz=e.get('mz'))
        if f.endswith('_c'): data[i]['c'] = 1
    print('%-8s %2d sheets  %dx%d  %d KB' % (f, len(ids), atlas.width, atlas.height, os.path.getsize(files[f]) // 1024))

js = 'const SPR_SHEET=' + json.dumps(dict(sorted(data.items())), separators=(',', ':')) + ';\nconst SHEET_FILE=' + json.dumps(files, separators=(',', ':')) + ';\n'
s, n = re.subn(r'const SPR_SHEET=\{.*?\};\n(const SHEET_FILE=\{.*?\};\n)?', lambda _: js, s, count=1, flags=re.S)
assert n == 1, 'SPR_SHEET not found in ' + HTML
open(HTML, 'w').write(s)
print(len(data), 'sheets in', len(files), 'files,', total // 1024, 'KB; metadata', len(js) // 1024, 'KB ->', HTML)
