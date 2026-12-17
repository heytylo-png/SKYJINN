# Import the Fallen Paragons art drop (paragons_full.zip) into the art folders the other tools read.
#
#   python3 tools/import_paragons.py <unzipped_dir>
#
# Unit sheets (para_<unit>_t<tier>.png, 640x512: 5 columns x 4 rows of 128 px, transparent) go to art/sheets/src as
# para_<key>_t<tier>.png; tools/sheets.py counts each row's frames (columns per sheet). The first idle frame of each
# sheet becomes the unit's static sprite in art/units (+ meta.json).
# The tower in this drop was unusable (rows 1-3 hold a zoomed crop); the tower comes from the later magenta drop instead:
# python3 tools/para_tower.py <grid.png> <collapse.png>.
# Emblem / wish icon to art/ui (the alternate emblem to art/ui/alt), Fall from Grace to art/wish_fx, attack sheets to
# art/attacks (+ attacks.json), beam_para to art/beams/src (+ beam_impact_para, its row 3 as an impact strip), and the
# Despot's curved beam to art/beams/curve.
# Then: tools/para_tower.py (the tower), tools/sheets.py, tools/embed_sheets.py, tools/embed.py, tools/towers.py, tools/ui.py, tools/wishfx.py,
# tools/attacks.py, tools/beams.py, tools/beam_curve.py.
import glob, json, os, shutil, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1]
# drop name -> (unit key, sprite height in game px, movement style)
UNITS = {'tainted_sidekicks': ('tsk', 26, None), 'bloodrage': ('brg', 46, 'stomp'), 'glare': ('glr', 36, 'float'),
         'afterimage': ('aft', 38, None), 'skyfather': ('skf', 36, 'float'), 'mirrormind': ('mrm', 38, 'float'),
         'despot': ('dsp', 46, 'stomp'), 'beacon': ('bcn', 40, None), 'paragon': ('prg', 66, 'float')}
ATTACKS = {'glare': ('glr', 'beam'), 'despot': ('dsp', 'beam'), 'bloodrage': ('brg', 'proj'), 'beacon': ('bcn', 'proj'),
           'paragon': ('prg', 'proj')}


def idle_sprite(path):
    """first idle frame, trimmed to its opaque pixels, plus the feet anchor as a fraction of the width"""
    im = Image.open(path).convert('RGBA'); F = im.height // 4; fr = im.crop((0, 0, F, F))
    a = np.asarray(fr)[..., 3] > 40; ys, xs = np.nonzero(a)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1); fr = fr.crop(box)
    return fr, round((F / 2 - box[0]) / fr.width, 3)


def main():
    meta_p = 'art/units/meta.json'; meta = json.load(open(meta_p))
    for name, (key, h, mv) in UNITS.items():
        for t in (1, 2, 3):
            f = os.path.join(SRC, 'para_%s_t%d.png' % (name, t))
            shutil.copy(f, 'art/sheets/src/para_%s_t%d.png' % (key, t))
            sp, ax = idle_sprite(f); sp.save('art/units/%s%d.png' % (key, t))
        meta[key] = dict(h=h, ax=ax, **({'mv': mv} if mv else {}))
    json.dump(meta, open(meta_p, 'w'), indent=1)
    os.makedirs('art/ui/alt', exist_ok=True)
    shutil.copy(os.path.join(SRC, 'emblem_para.png'), 'art/ui/emblem_para.png')
    shutil.copy(os.path.join(SRC, 'emblem_para_alt.png'), 'art/ui/alt/emblem_para_alt.png')
    shutil.copy(os.path.join(SRC, 'wish_para.png'), 'art/ui/wish_para.png')
    shutil.copy(os.path.join(SRC, 'wish_fx_fall_from_grace.png'), 'art/wish_fx/wish_fx_fall_from_grace.png')
    J = json.load(open('art/attacks/attacks.json')); J = [e for e in J if e['faction'] != 'para']
    for name, (key, kind) in ATTACKS.items():
        fn = 'atk_para_%s.png' % name; shutil.copy(os.path.join(SRC, fn), 'art/attacks/' + fn)
        J.append(dict(file=fn, faction='para', unit=name, key=key, kind=kind))
    json.dump(J, open('art/attacks/attacks.json', 'w'), indent=1)
    shutil.copy(os.path.join(SRC, 'beam_para.png'), 'art/beams/src/beam_para.png')
    b = Image.open(os.path.join(SRC, 'beam_para.png')).convert('RGBA')
    b.crop((0, 512, 1024, 768)).save('art/beams/src/beam_impact_para.png')
    os.makedirs('art/beams/curve', exist_ok=True)
    shutil.copy(os.path.join(SRC, 'beam_para_curve.png'), 'art/beams/curve/beam_para_curve.png')
    print('imported the Fallen Paragons; meta has', len(meta), 'units')


if __name__ == '__main__':
    main()
