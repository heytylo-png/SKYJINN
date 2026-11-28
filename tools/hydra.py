# Build the Frost Hydra champion sheets from its parts (art/sheets/hydra/):
#   body sheet (4x4, 128px cells: idle, walk, attack, death), neck segments with a collar at each end, three heads.
# Each tier rears its head higher: T1 the level neck segment, T2 the rising one, T3 the steep one.
# Output: art/sheets/src/frost_frost_hydra_t<tier>.png (4 rows of F x F cleaned frames, feet bottom-centre).
import numpy as np
from PIL import Image, ImageEnhance
D = 'art/sheets/hydra/'
F = 320; C = 128; S = 0.19                 # output frame, body cell, part scale
body = Image.open(D + 'frost_hydra_body_t1.png').convert('RGBA')
NECK = {i: Image.open(D + 'frost_hydra_neck_%d.png' % i).convert('RGBA') for i in (1, 2, 3)}
COL = {1: ((25, 170), (415, 140)), 2: ((45, 265), (395, 140)), 3: ((50, 345), (385, 90))}  # left / right collar centres
HEAD = {k: Image.open(D + 'frost_hydra_head_%s.png' % k).convert('RGBA') for k in ('closed', 'half', 'open')}
HEAD_AT = (48, 285)                         # where the head meets the collar, head pixels
MOUTH = {'closed': (440, 250), 'half': (440, 255), 'open': (430, 260)}
TIERS = {1: [1], 2: [2], 3: [3]}
HEADS = {0: ['closed'] * 4, 1: ['closed'] * 4, 2: ['half', 'open', 'open', 'half'], 3: ['closed', 'closed', None, None]}

def collar(cell):
    """centre of the metal collar ring at the front of the body"""
    a = np.asarray(cell).astype(int); al = a[..., 3] > 200; rgb = a[..., :3]
    grey = al & ((rgb.max(2) - rgb.min(2)) < 28) & (rgb.mean(2) > 95)
    grey[:, :86] = False; grey[104:, :] = False
    ys, xs = np.where(grey)
    return (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2

def sc(im): return im.resize((max(1, round(im.width * S)), max(1, round(im.height * S))), Image.LANCZOS)

def build(tier, bx0=None):
    if bx0 is None:                         # first pass with the body at the left edge, then centre the idle pose
        build(tier, 0); fr = Image.open('art/sheets/src/frost_frost_hydra_t%d.png' % tier).crop((0, 0, F, F)); l, _, r, _ = fr.getbbox()
        return build(tier, F // 2 - (l + r) // 2)
    out = Image.new('RGBA', (F * 4, F * 4)); mouths = {}
    for r in range(4):
        for c in range(4):
            cell = body.crop((c * C, r * C, c * C + C, r * C + C))
            fr = Image.new('RGBA', (F, F)); oy = F - C
            hk = HEADS[r][c]
            if hk:
                cx, cy = collar(cell); px, py = bx0 + cx - 3, oy + cy
                parts = []
                for n in TIERS[tier]:
                    (lx, ly), (rx, ry) = COL[n]; im = sc(NECK[n])
                    parts.append((im, round(px - lx * S), round(py - ly * S))); px += (rx - lx) * S; py += (ry - ly) * S
                hd = sc(HEAD[hk]); hx, hy = round(px - HEAD_AT[0] * S), round(py - HEAD_AT[1] * S)
                if r == 3 and c == 1:                       # freezing: tint the neck and head icy pale
                    parts = [(ImageEnhance.Color(im).enhance(0.3), x, y) for im, x, y in parts]; hd = ImageEnhance.Brightness(ImageEnhance.Color(hd).enhance(0.3)).enhance(1.3)
                for im, x, y in parts: fr.alpha_composite(im, (x, y))
                fr.alpha_composite(cell, (bx0, oy))         # body over the neck root, collar hides the seam
                fr.alpha_composite(hd, (hx, hy))
                mouths[(r, c)] = (round(hx + MOUTH[hk][0] * S), round(hy + MOUTH[hk][1] * S))
            else:
                fr.alpha_composite(cell, (bx0, oy))
            out.alpha_composite(fr, (c * F, r * F))
    out.save('art/sheets/src/frost_frost_hydra_t%d.png' % tier, optimize=True)
    mouths['ax'] = bx0 + 60                 # feet under the body, not under the neck
    return mouths

if __name__ == '__main__':
    import json
    m = {t: build(t) for t in (1, 2, 3)}
    ov_p = 'art/sheets/src/effects.json'; ov = json.load(open(ov_p))
    for t, mm in m.items(): ov['fqn%d' % t] = {'mz': list(mm[(2, 2)]), 'hit': 2, 'ax': mm['ax']}
    json.dump(ov, open(ov_p, 'w'), indent=1); print({k: ov[k] for k in ('fqn1', 'fqn2', 'fqn3')})
