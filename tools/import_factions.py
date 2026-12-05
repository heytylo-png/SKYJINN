# Import the Fallen Host / Everwinter Court / Starless art drops into the art folders the other tools read.
#
#   python3 tools/import_factions.py <unzipped_dir>
#
# <unzipped_dir> holds the unzipped packs (fallen_host_sheets, fallen_host_ui, everwinter_court_all, starless_sheets).
# Unit sheets go to art/sheets/src as <faction>_<key>_t<tier>.png (the unit keys below), the idle frame of each sheet
# becomes the unit's static sprite in art/units (+ meta.json), towers to art/towers/src, emblems and wish icons to
# art/ui, the Absolute Zero sheet to art/wish_fx and the hydra / judgment parts to art/fx/parts.
# Then: tools/sheets.py, tools/embed_sheets.py, tools/embed.py, tools/towers.py, tools/ui.py, tools/wishfx.py,
# tools/parts.py.
import glob, json, os, re, shutil, sys
import numpy as np
from PIL import Image

SRC = sys.argv[1]
# file stem -> (faction, unit key, sprite height in game px, movement style)
UNITS = {
    'demon_cinderlings': ('demon', 'imp', 30, None), 'demon_penitent_colossus': ('demon', 'pbr', 48, 'stomp'),
    'demon_choir_archon': ('demon', 'hcs', 42, None), 'demon_blade_seraph': ('demon', 'hhd', 42, None),
    'demon_burning_herald': ('demon', 'wfn', 36, None), 'demon_chainwarden': ('demon', 'bsp', 46, 'stomp'),
    'demon_brimstone_censer': ('demon', 'hfe', 42, None), 'demon_flame_sister': ('demon', 'bpr', 42, None),
    'demon_fallen_archangel': ('demon', 'afd', 72, 'float'),
    'frost_rime_wolves': ('frost', 'fsp', 28, 'gallop'), 'frost_frost_troll': ('frost', 'gwn', 48, 'stomp'),
    'frost_rimewitch': ('frost', 'far', 40, None), 'frost_skate_assassin': ('frost', 'pnt', 40, None),
    'frost_aurora_serpent': ('frost', 'fow', 38, None), 'frost_hydra_body': ('frost', 'sht', 40, 'stomp'),
    'frost_war_mammoth': ('frost', 'igl', 48, 'stomp'), 'frost_cryo_embalmer': ('frost', 'apr', 42, None),
    'frost_winter_matriarch': ('frost', 'fqn', 72, 'float'),
    'void_mites': ('void', 'vdl', 22, 'crawl'), 'void_hollow_colossus': ('void', 'ahk', 48, 'stomp'),
    'void_seer': ('void', 'eys', 42, None), 'void_rift_stalker': ('void', 'rfs', 34, 'gallop'),
    'void_night_wyrm': ('void', 'vry', 40, None), 'void_grasper': ('void', 'tmw', 36, 'crawl'),
    'void_gravity_maw': ('void', 'gvw', 40, 'stomp'), 'void_star_shepherd': ('void', 'vsh', 42, 'float'),
    'void_devourer': ('void', 'dvr', 72, 'stomp'),
}

def idle_sprite(path):
    """first idle frame, trimmed to its opaque pixels, plus the feet anchor as a fraction of the width"""
    im = Image.open(path).convert('RGBA'); F = im.height // 4; fr = im.crop((0, 0, F, F))
    a = np.asarray(fr)[..., 3] > 40; ys, xs = np.nonzero(a)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1); fr = fr.crop(box)
    return fr, round((F / 2 - box[0]) / fr.width, 3)

def main():
    meta_p = 'art/units/meta.json'; meta = json.load(open(meta_p))
    for f in sorted(glob.glob(os.path.join(SRC, '**', '*.png'), recursive=True)):
        b = os.path.basename(f); m = re.match(r'(.+)_t(\d)\.png$', b)
        if m and m.group(1) in UNITS:
            fac, key, h, mv = UNITS[m.group(1)]; t = m.group(2)
            shutil.copy(f, 'art/sheets/src/%s_%s_t%s.png' % (fac, key, t))
            sp, ax = idle_sprite(f); sp.save('art/units/%s%s.png' % (key, t))
            meta[key] = dict(h=h, ax=ax, **({'mv': mv} if mv else {}))
        elif re.match(r'(tower_(demon|frost)|void_tower)\.png$', b):
            shutil.copy(f, 'art/towers/src/' + ('tower_void.png' if b == 'void_tower.png' else b))
        elif re.match(r'(emblem|wish)_(demon|frost)\.png$', b):
            shutil.copy(f, 'art/ui/' + b)
        elif b == 'wish_fx_absolute_zero.png':
            shutil.copy(f, 'art/wish_fx/' + b)
        elif re.match(r'(frost_(hydra_(neck|head)_\w+|beam_\w+)|judgment_\w+)\.png$', b):
            os.makedirs('art/fx/parts', exist_ok=True); shutil.copy(f, 'art/fx/parts/' + b)
    json.dump(meta, open(meta_p, 'w'), indent=1)
    print('imported; meta has', len(meta), 'units')

if __name__ == '__main__':
    main()
