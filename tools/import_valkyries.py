# Import the Valkyrie art drops (art/valkyrie/drops/*.png, all on solid magenta) into the art folders the other tools
# read. Uses the keying and sheet code of tools/import_dwarves.py (same 1402x1122 5x4 unit sheet layout).
#
#   python3 tools/import_valkyries.py
#
# Unit sheets -> art/sheets/src/valk_<key>_t<tier>.png + art/units/<key><tier>.png (+ meta.json).
# The Lancer (anti-air) has two sheets: its tier 3 is the tier-2 sheet with the gold brightened.
# Unused: sun_gilded.png and queen_alt_a/b.png (kept as alternates).
# tower.png (Eclipse Cathedral, 5x4: idle, idle 2, attack, collapse) -> art/towers/src/tower_valk.png
# emblem.png -> art/ui/emblem_valk.png; wish_icon.png -> art/ui/wish_valk.png
# wish.png (Divine Judgment, 4x4) -> art/wish_fx/wish_fx_eclipse_judgment.png (4x4 of 256 px, the source cells kept)
# fx_*.png (4 frames x 3 rows: muzzle, projectile, impact) -> art/attacks/atk_valk_<unit>.png + attacks.json
# Then: tools/sheets.py, tools/embed_sheets.py, tools/embed.py, tools/towers.py, tools/ui.py, tools/wishfx.py,
# tools/attacks.py.
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import import_dwarves
from import_dwarves import key, sprites, unit_sheet, idle_sprite, place
from scipy import ndimage


def blobs(rgba, cols, rows, W=None, H=None, dil=3):
    """like import_dwarves.blobs, but a blob that spans several grid cells (wide wings touching the next frame) is
    split at the cell lines instead of being given whole to one cell"""
    al = rgba[..., 3] > 60; H0, W0 = al.shape; cw, ch = (W or W0) / cols, (H or H0) / rows
    lab, n = ndimage.label(ndimage.binary_dilation(al, iterations=dil) if dil else al)
    masks = [[np.zeros_like(al) for _ in range(cols)] for _ in range(rows)]
    yy, xx = np.mgrid[0:H0, 0:W0]; cr = np.minimum(rows - 1, (yy // ch).astype(int)); cc = np.minimum(cols - 1, (xx // cw).astype(int))
    for i, sl in enumerate(ndimage.find_objects(lab)):
        comp = (lab[sl] == i + 1) & al[sl]
        if comp.sum() < 30: continue
        R, Cc = cr[sl][comp], cc[sl][comp]
        if R.min() == R.max() and Cc.min() == Cc.max() or comp.sum() < 400 or not (np.bincount(R * cols + Cc) > comp.sum() * 0.15).sum() > 1:
            ys, xs = np.nonzero(comp); cy, cx = ys.mean() + sl[0].start, xs.mean() + sl[1].start
            masks[min(rows - 1, int(cy // ch))][min(cols - 1, int(cx // cw))][sl] |= comp
        else:                                                   # split at the cell lines
            for r in range(rows):
                for c in range(cols):
                    part = comp & (cr[sl] == r) & (cc[sl] == c)
                    if part.sum() >= 30: masks[r][c][sl] |= part
    return masks, cw, ch


import_dwarves.blobs = blobs

D = 'art/valkyrie/drops'
C = 128
# line -> (unit key, game height, movement, [sheet per tier])
UNITS = {'dawn': ('vdm', 34, None, ['dawn_t1', 'dawn_t2', 'dawn_t3']),
         'aegis': ('vag', 40, None, ['aegis_t1', 'aegis_t2', 'aegis_t3']),
         'sun': ('vsw', 38, None, ['sun_t1', 'sun_t2', 'sun_t3']),
         'raven': ('vrk', 38, None, ['raven_t1', 'raven_t2', 'raven_t3']),
         'storm': ('vst', 40, None, ['storm_t1', 'storm_t2', 'storm_t3']),
         'lancer': ('vln', 38, None, ['lancer_t1', 'lancer_t2', 'lancer_t2']),
         'sentinel': ('vse', 46, 'stomp', ['sentinel_t1', 'sentinel_t2', 'sentinel_t3']),
         'priest': ('vpr', 40, None, ['priest_t1', 'priest_t2', 'priest_t3']),
         'queen': ('vqn', 54, None, ['queen_t1', 'queen_t2', 'queen_t3'])}


def gilded(path, out):
    """the sheet with its gold brightened (a higher tier from the same art)"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gold = (r > 140) & (g > 100) & (b < g - 25) & (r > b + 60)
    a[gold] = np.clip(a[gold] * 1.12 + 22, 0, 255); Image.fromarray(a.astype(np.uint8)).save(out); return out


def tower():
    sp = sprites(os.path.join(D, 'tower.png'), 5, 4, dil=0); s = 212 / sp[0][0]['im'].width; C2 = 256
    out = Image.new('RGBA', (5 * C2, 4 * C2)); ref = sp[0][0]
    for r in range(4):
        for c in range(5):
            q = sp[r][c]
            if q is None: continue
            im = q['im'].resize((max(1, round(q['im'].width * s)), max(1, round(q['im'].height * s))), Image.LANCZOS)
            a = np.asarray(q['im'])[..., 3] > 200; by = np.nonzero(a.any(1))[0].max()
            bx = np.nonzero(a[max(0, by - 10):by + 1].any(0))[0]; cx = (bx.min() + bx.max() + 1) / 2
            if r == 3 and c > 0: cx = ref['x0'] + ref['im'].width / 2 - q['x0']   # rubble: keep the standing centre
            x, y = round(C2 / 2 - cx * s), round(252 - by * s)
            t = Image.new('RGBA', (C2 * 3, C2 * 3)); t.alpha_composite(im, (x + C2, y + C2))
            out.alpha_composite(t.crop((C2, C2, 2 * C2, 2 * C2)), (c * C2, r * C2))
    out.save('art/towers/src/tower_valk.png')


def cells(path, cols, rows, cell):
    """keyed source cells, each scaled to cell px with the artist's placement kept"""
    rgba = Image.fromarray(key(path)); W, H = rgba.size; cw, ch = W / cols, H / rows
    out = Image.new('RGBA', (cols * cell, rows * cell))
    for r in range(rows):
        for c in range(cols):
            cr = rgba.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))).resize((cell, cell), Image.LANCZOS)
            a = np.asarray(cr).copy(); e = 3; a[:e, :, 3] = a[-e:, :, 3] = a[:, :e, 3] = a[:, -e:, 3] = 0   # no bleed from neighbours
            a[..., 3] = np.where(a[..., 3] < 20, 0, a[..., 3]); out.alpha_composite(Image.fromarray(a), (c * cell, r * cell))
    return out


def ui_and_wish():
    em = Image.fromarray(key(os.path.join(D, 'emblem.png'))); place(em.crop(em.getbbox()), 128).save('art/ui/emblem_valk.png')
    ic = Image.fromarray(key(os.path.join(D, 'wish_icon.png'))); ic = ic.crop(ic.getbbox())
    ic.resize((128, 128), Image.LANCZOS).save('art/ui/wish_valk.png')
    cells(os.path.join(D, 'wish.png'), 4, 4, 256).save('art/wish_fx/wish_fx_eclipse_judgment.png')


def atk_sheets():
    J = json.load(open('art/attacks/attacks.json')); J = [e for e in J if e['faction'] != 'valk']
    specs = {'fx_sun': ('vsw', 'sunweaver'), 'fx_raven': ('vrk', 'raven_knight'), 'fx_storm': ('vst', 'stormwing'),
             'fx_lance': ('vln', 'lancer'), 'fx_blade': ('vse', 'sentinel'), 'fx_heal': ('vpr', 'priestess'),
             'fx_eclipse': ('vqn', 'queen'), 'fx_aegis': ('vag', 'aegis')}
    for src, (k, unit) in specs.items():
        fn = 'atk_valk_%s.png' % unit; cells(os.path.join(D, src + '.png'), 4, 3, 192).save('art/attacks/' + fn)
        J.append(dict(file=fn, faction='valk', unit=unit, key=k, kind='proj'))
    json.dump(J, open('art/attacks/attacks.json', 'w'), indent=1)


def main():
    meta_p = 'art/units/meta.json'; meta = json.load(open(meta_p)); tmp = os.path.join(D, '..', '_lancer_t3.png')
    for line, (k, h, mv, sheets) in UNITS.items():
        for t, name in enumerate(sheets, 1):
            p = os.path.join(D, name + '.png')
            if line == 'lancer' and t == 3: p = gilded(p, tmp)
            sh = unit_sheet(p); sh.save('art/sheets/src/valk_%s_t%d.png' % (k, t))
            sp, ax = idle_sprite(sh); sp.save('art/units/%s%d.png' % (k, t))
        meta[k] = dict(h=h, ax=ax, **({'mv': mv} if mv else {}))
        print(line, 'ok')
    if os.path.exists(tmp): os.remove(tmp)
    json.dump(meta, open(meta_p, 'w'), indent=1)
    tower(); ui_and_wish(); atk_sheets()
    print('imported the Valkyries; meta has', len(meta), 'units')


if __name__ == '__main__':
    main()
