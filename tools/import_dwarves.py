# Import the Dwarf art drops (art/dwarf/drops/*.png, all on solid magenta) into the art folders the other tools read.
#
#   python3 tools/import_dwarves.py
#
# Unit sheets (1402x1122: 5 columns x 4 rows; row 1 idle, row 2 walk, row 3 attack, row 4 two hurt frames then three
# death frames) become cleaned 640x512 sheets in art/sheets/src/dwarf_<key>_t<tier>.png (128 px cells, transparent,
# feet bottom-centre on y = 125; row 4 keeps only the death frames). Each sprite is keyed out (the magenta un-mixed
# from glows and soft edges), found by where its centre falls in the grid, and placed relative to its source cell so
# the artist's in-place animation is kept: one scale per sheet (the first idle frame is IDLE_W px wide), each row
# shifted so its feet sit on the baseline, the sheet shifted so the idle body is centred. Lines with fewer than three
# tier sheets reuse them (Cannoneer: one sheet, its rune glow brightened per tier; King: sheet A for tiers 1-2).
# The first idle frame becomes the unit's static sprite in art/units (+ meta.json).
# Also: tower_hall.png -> art/towers/src/tower_dwarf.png (5x4 of 256 px: idle, forge glow, rune dome, collapse);
# emblem.png -> art/ui/emblem_dwarf.png; wish.png -> its top-left icon to art/ui/wish_dwarf.png and the other 14 frames
# to art/wish_fx/wish_fx_mountain_hammer.png (5x3 of 256 px, cell bottoms on the ground); atkfx_a/b.png -> the
# per-unit attack sheets in art/attacks (768x576: 3 rows x 4 frames of 192 px) + attacks.json.
# Then: tools/sheets.py, tools/embed_sheets.py, tools/embed.py, tools/towers.py, tools/ui.py, tools/wishfx.py,
# tools/attacks.py.
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage

D = 'art/dwarf/drops'
C, BASE, IDLE_W = 128, 125, 100
# line -> (unit key, game height, movement, [sheet per tier], champion)
UNITS = {'axe': ('dax', 28, None, ['axe_t1', 'axe_t2', 'axe_t3']),
         'shield': ('dsh', 36, 'stomp', ['shield_t1', 'shield_t2', 'shield_t3']),
         'xbow': ('dxb', 32, None, ['xbow_t1', 'xbow_t2', 'xbow_t3']),
         'hammer': ('dth', 36, None, ['hammer_t1', 'hammer_t2', 'hammer_t3']),
         'golem': ('dgo', 48, 'stomp', ['golem_t1', 'golem_t2', 'golem_t3']),
         'cannon': ('dcn', 32, None, ['cannon', 'cannon', 'cannon']),
         'mage': ('drc', 34, None, ['mage_t1', 'mage_t2', 'mage_t3']),
         'smith': ('dsm', 34, None, ['smith_t1', 'smith_t2', 'smith_t3']),
         'king': ('dkg', 50, 'stomp', ['king_a', 'king_a', 'king_b'])}


def key(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    mag = np.minimum(r, b) - g                                   # how magenta a pixel is
    a = np.clip((150 - mag) / 90, 0, 1)                          # solid magenta -> 0, art -> 1
    a = ndimage.binary_opening(a > 0.5, iterations=1) * a
    M = np.array([255, 0, 255], np.float32)                      # un-mix glows and soft edges painted over magenta
    rgb = np.clip((im - (1 - a[..., None]) * M) / np.maximum(a[..., None], 0.05), 0, 255)
    return np.dstack([rgb, a * 255]).astype(np.uint8)


def blobs(rgba, cols, rows, W=None, H=None, dil=3):
    """per grid cell: the mask of every blob whose centre falls in it"""
    al = rgba[..., 3] > 60; H0, W0 = al.shape; cw, ch = (W or W0) / cols, (H or H0) / rows
    lab, n = ndimage.label(ndimage.binary_dilation(al, iterations=dil) if dil else al)
    masks = [[np.zeros_like(al) for _ in range(cols)] for _ in range(rows)]
    for i, sl in enumerate(ndimage.find_objects(lab)):
        comp = (lab[sl] == i + 1) & al[sl]
        if comp.sum() < 30: continue
        ys, xs = np.nonzero(comp); cy, cx = ys.mean() + sl[0].start, xs.mean() + sl[1].start
        masks[min(rows - 1, int(cy // ch))][min(cols - 1, int(cx // cw))][sl] |= comp
    return masks, cw, ch


def feet(m, solid):
    """feet line and x centre of the body's bottom (solid pixels)"""
    s = m & solid; ys, xs = np.nonzero(s if s.any() else m); by = ys.max()
    bx = xs[ys >= by - 14]; return by, (bx.min() + bx.max()) / 2


def unit_sheet(path, glow=1.0):
    rgba = key(path); masks, cw, ch = blobs(rgba, 5, 4); solid = rgba[..., 3] > 200
    m0 = masks[0][0]; xs = np.nonzero(m0.any(0))[0]; s = IDLE_W / (xs.max() - xs.min() + 1)
    ax = np.median([feet(masks[0][c], solid)[1] - c * cw for c in range(5) if masks[0][c].any()])
    if glow != 1.0:                                              # brighter runes on higher tiers (blue-dominant pixels)
        f = rgba.astype(np.float32); bl = (f[..., 2] > f[..., 0] + 40) & (f[..., 2] > 150)
        f[..., :3] = np.where(bl[..., None], np.clip(f[..., :3] * glow + (glow - 1) * 60, 0, 255), f[..., :3]); rgba = f.astype(np.uint8)
    out = Image.new('RGBA', (5 * C, 4 * C)); src = Image.fromarray(rgba)
    for r in range(4):
        cols = list(range(5)) if r < 3 else [2, 3, 4]
        base = np.median([feet(masks[r][c], solid)[0] - r * ch for c in cols if masks[r][c].any()])
        for j, c in enumerate(cols):
            m = masks[r][c]
            if not m.any(): continue
            ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            fr = rgba[y0:y1, x0:x1].copy(); fr[..., 3] = fr[..., 3] * m[y0:y1, x0:x1]
            im = Image.fromarray(fr); w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
            im = im.resize((w, h), Image.LANCZOS)
            x = round(C / 2 + (x0 - c * cw - ax) * s); y = round(BASE + (y0 - r * ch - base) * s)
            cell = Image.new('RGBA', (C, C)); tmp = Image.new('RGBA', (C * 3, C * 3)); tmp.alpha_composite(im, (x + C, y + C))
            cell = tmp.crop((C, C, 2 * C, 2 * C)); out.alpha_composite(cell, (j * C, r * C))
    a = np.asarray(out).copy(); a[..., 3] = np.where(a[..., 3] < 24, 0, a[..., 3]); return Image.fromarray(a)


def idle_sprite(sheet):
    fr = sheet.crop((0, 0, C, C)); a = np.asarray(fr)[..., 3] > 40; ys, xs = np.nonzero(a)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1); return fr.crop(box), round((C / 2 - box[0]) / (box[2] - box[0]), 3)


def place(im, cell, by=None, bx=None, base=None):
    """im bottom-centre (or at bx, by) onto a cell x cell canvas, scaled to fit"""
    s = min(1.0, (cell - 4) / im.width, (cell - 4) / im.height); im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    c = Image.new('RGBA', (cell, cell)); c.alpha_composite(im, ((cell - im.width) // 2, (base or cell - 2) - im.height)); return c


def sprites(path, cols, rows, dil=3):
    rgba = key(path); masks, cw, ch = blobs(rgba, cols, rows, dil=dil); out = [[None] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            m = masks[r][c]
            if not m.any(): continue
            ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            fr = rgba[y0:y1, x0:x1].copy(); fr[..., 3] = fr[..., 3] * m[y0:y1, x0:x1]
            out[r][c] = dict(im=Image.fromarray(fr), x0=x0 - c * cw, y0=y0 - r * ch, cw=cw, ch=ch, box=(x0, y0, x1, y1))
    return out


def grid_sheet(cells, cols, cell, s, anchor='bottom'):
    """cells: list of rows of sprite dicts (or None), drawn at one scale s; bottom: cell bottom on the sprite's base"""
    out = Image.new('RGBA', (cols * cell, len(cells) * cell))
    for r, row in enumerate(cells):
        for c, sp in enumerate(row):
            if sp is None: continue
            im = sp['im'].resize((max(1, round(sp['im'].width * s)), max(1, round(sp['im'].height * s))), Image.LANCZOS)
            if anchor == 'bottom': x, y = (cell - im.width) // 2, cell - 3 - im.height
            else: x, y = (cell - im.width) // 2, (cell - im.height) // 2
            tile = Image.new('RGBA', (cell * 3, cell * 3)); tile.alpha_composite(im, (x + cell, y + cell))
            out.alpha_composite(tile.crop((cell, cell, 2 * cell, 2 * cell)), (c * cell, r * cell))
    return out


def tower():
    sp = sprites(os.path.join(D, 'tower_hall.png'), 5, 4, dil=0); s = 212 / sp[0][0]['im'].width; C2 = 256
    out = Image.new('RGBA', (5 * C2, 4 * C2))
    ref = sp[0][0]
    for r in range(4):
        for c in range(5):
            q = sp[r][c]
            if q is None: continue
            im = q['im'].resize((max(1, round(q['im'].width * s)), max(1, round(q['im'].height * s))), Image.LANCZOS)
            a = np.asarray(q['im'])[..., 3] > 200; by = np.nonzero(a.any(1))[0].max()
            bx = np.nonzero(a[max(0, by - 10):by + 1].any(0))[0]; cx = (bx.min() + bx.max() + 1) / 2
            if r == 3 and c > 0:                                       # rubble: keep the standing frame's centre
                cx = ref['x0'] + ref['im'].width / 2 - q['x0']
            x, y = round(C2 / 2 - cx * s), round(252 - by * s)
            t = Image.new('RGBA', (C2 * 3, C2 * 3)); t.alpha_composite(im, (x + C2, y + C2))
            out.alpha_composite(t.crop((C2, C2, 2 * C2, 2 * C2)), (c * C2, r * C2))
    out.save('art/towers/src/tower_dwarf.png')


def ui_and_wish():
    em = Image.fromarray(key(os.path.join(D, 'emblem.png'))); bb = em.getbbox(); em = em.crop(bb)
    place(em, 128).save('art/ui/emblem_dwarf.png')
    rgba = key(os.path.join(D, 'wish.png')); H, W = rgba.shape[:2]
    sp = sprites(os.path.join(D, 'wish.png'), 5, 3)
    # the icon (a framed square) shares cell (0, 0) with frame 1: pick the blob that touches the top-left corner
    al = rgba[..., 3] > 60; lab, n = ndimage.label(al); ic = lab[30, 30]
    ys, xs = np.nonzero(lab == ic); icon = Image.fromarray(rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    icon.resize((128, 128), Image.LANCZOS).save('art/ui/wish_dwarf.png')
    m = (lab != ic) & al
    cw, ch = W / 5, H / 3; frames = []
    for r in range(3):
        for c in range(5):
            cell = np.zeros_like(m); cell[int(r * ch):int((r + 1) * ch), int(c * cw):int((c + 1) * cw)] = 1
            mm = m & cell; lab2, _ = ndimage.label(ndimage.binary_dilation(mm, iterations=3))
            ys, xs = np.nonzero(mm)
            fr = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy(); fr[..., 3] *= mm[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            frames.append(dict(im=Image.fromarray(fr), w=xs.max() - xs.min() + 1))
    s = 240 / max(f['w'] for f in frames)
    rows = [frames[0:5], frames[5:10], frames[10:15]]
    grid_sheet(rows, 5, 256, s).save('art/wish_fx/wish_fx_mountain_hammer.png')


def atk_sheets():
    A, B = sprites(os.path.join(D, 'atkfx_a.png'), 5, 4), sprites(os.path.join(D, 'atkfx_b.png'), 5, 4)
    s = 0.62

    def sheet(rows, name, anchors):
        out = Image.new('RGBA', (768, 576))
        for r, (row, an) in enumerate(zip(rows, anchors)):
            g = grid_sheet([row], 4, 192, s, an); out.alpha_composite(g, (0, r * 192))
        out.save('art/attacks/' + name)

    burst = lambda P: [P[1][4], P[1][4], P[1][4], P[1][4]]

    def fade(sp, k, al):                                         # a burst frame shrunk and faded (impact play-out)
        im = sp['im']; im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        x = np.asarray(im).copy(); x[..., 3] = (x[..., 3] * al).astype(np.uint8); return dict(sp, im=Image.fromarray(x))
    pop = lambda P: [fade(P[1][4], 0.55, 1), fade(P[1][4], 0.85, 1), fade(P[1][4], 0.75, 0.7), fade(P[1][4], 0.6, 0.35)]
    J = json.load(open('art/attacks/attacks.json')); J = [e for e in J if e['faction'] != 'dwarf']
    specs = {  # file: (key, unit, kind, rows, anchors)
        'atk_dwarf_crossbow.png': ('dxb', 'crossbow', 'proj', [burst(A), A[1][0:4], pop(A)], ['c', 'c', 'c']),
        'atk_dwarf_cannoneer.png': ('dcn', 'cannoneer', 'proj', [burst(A), A[1][0:4], pop(A)], ['c', 'c', 'c']),
        'atk_dwarf_runecaller.png': ('drc', 'runecaller', 'proj', [A[0][1:5], A[1][0:4], A[2][1:5]], ['bottom', 'c', 'bottom']),
        'atk_dwarf_thunderhammer.png': ('dth', 'thunderhammer', 'proj', [burst(B), B[1][0:4], B[0][1:5]], ['c', 'c', 'bottom']),
        'atk_dwarf_golem.png': ('dgo', 'golem', 'proj', [B[3][1:5], B[1][0:4], A[2][1:5]], ['bottom', 'c', 'bottom']),
        'atk_dwarf_runesmith.png': ('dsm', 'runesmith', 'proj', [burst(A), A[0][1:5], A[3][1:5]], ['c', 'bottom', 'bottom']),
        'atk_dwarf_king.png': ('dkg', 'king', 'proj', [A[0][1:5], B[1][0:4], B[2][1:5]], ['bottom', 'c', 'bottom']),
    }
    for fn, (k, unit, kind, rows, an) in specs.items():
        sheet(rows, fn, an); J.append(dict(file=fn, faction='dwarf', unit=unit, key=k, kind=kind))
    json.dump(J, open('art/attacks/attacks.json', 'w'), indent=1)


def main():
    meta_p = 'art/units/meta.json'; meta = json.load(open(meta_p))
    for line, (k, h, mv, sheets) in UNITS.items():
        for t, name in enumerate(sheets, 1):
            glow = 1.0 + 0.18 * (t - 1) if line == 'cannon' else 1.0
            sh = unit_sheet(os.path.join(D, name + '.png'), glow); sh.save('art/sheets/src/dwarf_%s_t%d.png' % (k, t))
            sp, ax = idle_sprite(sh); sp.save('art/units/%s%d.png' % (k, t))
        meta[k] = dict(h=h, ax=ax, **({'mv': mv} if mv else {}))
        print(line, 'ok')
    json.dump(meta, open(meta_p, 'w'), indent=1)
    tower(); ui_and_wish(); atk_sheets()
    print('imported the Dwarves; meta has', len(meta), 'units')


if __name__ == '__main__':
    main()
