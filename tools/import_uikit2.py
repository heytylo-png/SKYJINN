"""Cut the second pixel UI kit (art/ui_kit2/src/*.png, magenta backgrounds) into art/ui_kit2/ui_<name>.png.

    python3 tools/import_uikit2.py && python3 tools/uikit.py

Static pieces are cropped to their own bounding box. Animated rows become one horizontal strip of equal cells
(<name>_strip, n frames), and the wish-button frames are also written one file per frame (border-image can't
use a sprite). Everything is scaled to SCALE of the source (the art is drawn at about 4 px per pixel)."""
import os, sys, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from fx import key

SRC, OUT, SCALE = 'art/ui_kit2/src', 'art/ui_kit2', 0.5
# static sheets: [(row y-range, [(name, x0, x1)...])] from the component boxes of each sheet
STATIC = {
    'cards': [((10, 462), [('card_bronze', 40, 362), ('card_brass', 418, 741), ('card_gold', 795, 1119), ('card_cyan', 1172, 1498)]),
              ((505, 984), [('card_iron', 38, 362), ('card_silver', 418, 741), ('card_ornate', 783, 1131), ('card_ornate_violet', 1161, 1510)])],
    'plates': [((105, 270), [('plate_navy', 4, 380), ('plate_blue', 388, 764), ('plate_teal', 772, 1148), ('plate_stone', 1156, 1532)]),
               ((370, 536), [('plate_green', 4, 380), ('plate_cyan', 388, 764), ('plate_dteal', 772, 1148), ('plate_slate', 1156, 1532)]),
               ((620, 933), [('sq_navy', 23, 360), ('sq_blue', 407, 744), ('sq_teal', 791, 1128), ('sq_stone', 1175, 1512)])]}
# animated rows: (sheet, name, y0, y1, frame centres, cell width, also write single frames)
ANIM = [('squares', 'frame_gold', 30, 325, [199, 550, 902, 1253], 350, True),
        ('squares', 'frame_burst', 356, 694, [199, 550, 902, 1253], 350, False),
        ('squares', 'frame_steel', 727, 1018, [199, 550, 902, 1253], 350, True),
        ('currency', 'coin', 52, 256, [148 + i * 295.7 for i in range(6)], 290, False),
        ('currency', 'gem', 330, 540, [148 + i * 295.7 for i in range(6)], 290, False),
        ('currency', 'starburst', 600, 850, [148 + i * 295.7 for i in range(6)], 290, False),
        ('banners', 'banner_win', 88, 372, [221.75 + i * 443.5 for i in range(4)], 440, False),
        ('banners', 'banner_lose', 555, 780, [221.75 + i * 443.5 for i in range(4)], 440, False)]

def keyed(sheet):
    return Image.fromarray(key(np.asarray(Image.open(os.path.join(SRC, sheet + '.png')).convert('RGB')).astype(np.float32))[0], 'RGBA')

FILL = {'card': ((32, 42, 72), (17, 22, 43)), 'frame_gold': ((30, 38, 66), (19, 24, 46)), 'frame_steel': ((30, 34, 46), (18, 21, 30))}

def fill(im, top, bot):
    """paint the see-through middle of a frame (the hole connected to the centre) with a vertical gradient, so the
    9-slice 'fill' gives the card/button its background"""
    from scipy import ndimage
    a = np.array(im); hole = a[..., 3] < 200; lab, _ = ndimage.label(hole); c = lab[a.shape[0] // 2, a.shape[1] // 2]
    if not c: return im
    m = lab == c; t = np.linspace(0, 1, a.shape[0])[:, None, None]; g = (np.array(top) * (1 - t) + np.array(bot) * t)
    g = np.broadcast_to(g, a.shape[:2] + (3,)); k = a[..., 3:4] / 255.0
    rgb = np.where(m[..., None], a[..., :3] * k + g * (1 - k), a[..., :3]); a[..., :3] = rgb; a[..., 3] = np.where(m, 255, a[..., 3])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')

def small(im): return im.resize((max(1, round(im.width * SCALE)), max(1, round(im.height * SCALE))), Image.LANCZOS)

def main():
    meta = {}; cache = {}
    for sheet, rows in STATIC.items():
        im = cache.setdefault(sheet, keyed(sheet))
        for (y0, y1), pieces in rows:
            for name, x0, x1 in pieces:
                p = im.crop((x0, y0, x1, y1)); p = small(p.crop(p.getbbox()))
                if name.startswith('card_'): p = fill(p, *FILL['card'])
                p.save(os.path.join(OUT, f'ui_{name}.png'))
                meta[name] = {'w': p.width, 'h': p.height}
    for sheet, name, y0, y1, cx, w, singles in ANIM:
        im = cache.setdefault(sheet, keyed(sheet))
        cells = [small(im.crop((round(c - w / 2), y0, round(c - w / 2) + w, y1))) for c in cx]
        cw, ch = cells[0].size; strip = Image.new('RGBA', (cw * len(cells), ch))
        for i, c in enumerate(cells): strip.paste(c, (i * cw, 0))
        strip.save(os.path.join(OUT, f'ui_{name}_strip.png')); meta[name + '_strip'] = {'w': strip.width, 'h': ch, 'frames': len(cells)}
        if singles:
            for i, c in enumerate(cells):
                bb = cells[0].getbbox(); f = fill(c.crop(bb), *FILL[name]); f.save(os.path.join(OUT, f'ui_{name}{i}.png')); meta[f'{name}{i}'] = {'w': f.width, 'h': f.height}
    old = json.load(open(os.path.join(OUT, 'ui_kit2.json'))) if os.path.exists(os.path.join(OUT, 'ui_kit2.json')) else {}
    for k, v in meta.items():
        if 'slice' in old.get(k, {}): v['slice'] = old[k]['slice']
    json.dump(meta, open(os.path.join(OUT, 'ui_kit2.json'), 'w'), indent=1)
    print(len(meta), 'pieces ->', OUT)

if __name__ == '__main__':
    main()
