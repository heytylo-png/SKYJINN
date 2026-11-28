# Build the Frost Hydra champion sheets from its parts (art/sheets/hydra/):
#   body sheet (4x4, 128px cells: idle, walk, attack, death), neck segments with a collar ring at each end, three heads.
# The neck plugs into the body's collar: its own ring is laid exactly over the body's ring, turned to point the way the
# collar opening faces, and the head hangs off the neck's other ring. Each tier uses a taller neck segment.
# Output: art/sheets/src/frost_frost_hydra_t<tier>.png (4 rows of F x F cleaned frames) + feet x / mouth in effects.json.
import json, math
import numpy as np
from PIL import Image, ImageEnhance
D = 'art/sheets/hydra/'
F, C = 320, 128
body = Image.open(D + 'frost_hydra_body_t1.png').convert('RGBA')
NECK = {i: Image.open(D + 'frost_hydra_neck_%d.png' % i).convert('RGBA') for i in (1, 2, 3)}
RING = {1: ((35, 165), (410, 138)), 2: ((48, 262), (393, 140)), 3: ((52, 342), (383, 90))}  # left / right ring centres
RING_H = {1: 140, 2: 150, 3: 150}            # ring height in the neck art
HEAD = {k: Image.open(D + 'frost_hydra_head_%s.png' % k).convert('RGBA') for k in ('closed', 'half', 'open')}
HEAD_AT = (80, 318)                          # head pixel that sits in the neck's end ring
MOUTH = {'closed': (440, 250), 'half': (440, 255), 'open': (430, 262)}
BODY_RING_H = 25                              # collar ring height in the body art
# collar ring centre (body cell px) and how far the opening is tilted up from horizontal, per frame
COLLAR = {(0, 0): (110, 70), (0, 1): (110, 68), (0, 2): (110, 66), (0, 3): (110, 71),
          (1, 0): (111, 65), (1, 1): (110, 65), (1, 2): (109, 64), (1, 3): (110, 65),
          (2, 0): (108, 73), (2, 1): (100, 57), (2, 2): (92, 41), (2, 3): (98, 38),
          (3, 0): (110, 78), (3, 1): (111, 82)}
TILT = {(2, 1): 10, (2, 2): 20, (2, 3): 20}  # extra tilt where the body rears up
TIER = {1: (1, 30), 2: (2, 18), 3: (3, 6)}    # neck segment and base tilt (degrees, up)
HEADS = {0: ['closed'] * 4, 1: ['closed'] * 4, 2: ['half', 'open', 'open', 'half'], 3: ['closed', 'closed', None, None]}

def place(dst, im, pivot, target, ang):
    """paste im rotated ang degrees counter-clockwise about its pixel `pivot`, with the pivot landing on `target`"""
    a = math.radians(ang); c, s = math.cos(a), math.sin(a); tx, ty = target; px, py = pivot
    coef = (c, -s, px - (c * tx - s * ty), s, c, py - (s * tx + c * ty))
    dst.alpha_composite(im.transform(dst.size, Image.AFFINE, coef, resample=Image.BICUBIC))
    return lambda x, y: (tx + c * (x - px) + s * (y - py), ty - s * (x - px) + c * (y - py))  # part px -> dst px

def build(tier, bx0):
    n, base = TIER[tier]; S = BODY_RING_H / RING_H[n]
    neck = NECK[n].resize((round(NECK[n].width * S), round(NECK[n].height * S)), Image.LANCZOS)
    (lx, ly), (rx, ry) = RING[n]
    out = Image.new('RGBA', (F * 4, F * 4)); mouths = {}
    for r in range(4):
        for c in range(4):
            cell = body.crop((c * C, r * C, c * C + C, r * C + C)); fr = Image.new('RGBA', (F, F)); oy = F - C
            fr.alpha_composite(cell, (bx0, oy)); hk = HEADS[r][c]
            if hk:
                cx, cy = COLLAR[(r, c)]; ang = base + TILT.get((r, c), 0)
                layer = Image.new('RGBA', (F, F))
                m = place(layer, neck, (lx * S, ly * S), (bx0 + cx, oy + cy), ang)
                ex, ey = m(rx * S, ry * S)
                hd = HEAD[hk]; hd = hd.resize((round(hd.width * S * 1.05), round(hd.height * S * 1.05)), Image.LANCZOS); hs = S * 1.05
                hl = Image.new('RGBA', (F, F)); mh = place(hl, hd, (HEAD_AT[0] * hs, HEAD_AT[1] * hs), (ex, ey), (ang - base) * 0.5)
                if r == 3 and c == 1:
                    layer = ImageEnhance.Color(layer).enhance(0.35); hl = ImageEnhance.Brightness(ImageEnhance.Color(hl).enhance(0.35)).enhance(1.25)
                fr.alpha_composite(hl); fr.alpha_composite(layer)      # head under the neck ring, neck ring over the body collar
                mouths[(r, c)] = tuple(round(v) for v in mh(MOUTH[hk][0] * hs, MOUTH[hk][1] * hs))
            out.alpha_composite(fr, (c * F, r * F))
    return out, mouths

if __name__ == '__main__':
    ov_p = 'art/sheets/src/effects.json'; ov = json.load(open(ov_p))
    for t in (1, 2, 3):
        im, _ = build(t, 0); l, _, rr, _ = im.crop((0, 0, F, F)).getbbox(); bx0 = F // 2 - (l + rr) // 2
        im, mouths = build(t, bx0); im.save('art/sheets/src/frost_frost_hydra_t%d.png' % t, optimize=True)
        ov['fqn%d' % t] = {'mz': list(mouths[(2, 2)]), 'hit': 2, 'ax': bx0 + 60}
    json.dump(ov, open(ov_p, 'w'), indent=1); print({k: ov[k] for k in ('fqn1', 'fqn2', 'fqn3')})
