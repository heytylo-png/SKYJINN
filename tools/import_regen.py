"""Import the regenerated, higher resolution effect sheets (see the art brief's "Regeneration prompts") into the art
sources, then run tools/wishfx.py, tools/towers.py, tools/maps.py and tools/parts.py.

    python3 tools/import_regen.py art/regen

<folder> holds any of these PNGs (real alpha, frames on a regular grid):
    black_hole, fall_from_grace, eclipse_judgment, mountain_hammer, shield_dome   -> art/wish_fx/wish_fx_<name>.png
    tower_void                                                                    -> art/towers/src/tower_void.png
    aurora                                                                        -> art/maps/ambient/fx_aurora.png
    ring_open, ring_shatter, spear, impact                                        -> art/fx/parts/judgment_<name>.png

Grids whose size is not a whole multiple of the frame count (1619 px / 5) are cut at the rounded cell edges and each
frame is centred in a square cell of the rounded size. Pixels under 4% opacity (edge haze left by the background
removal) are cleared. Wish frames whose glow runs into the left, right or top edge of their cell are faded out over
the last FEATHER px, so the cut doesn't show as a hard line. Rows of ground sheets whose ground line drifts are moved
to a common ground line (GROUND). The Judgment parts are cropped so the effect fills its frame as much as the
previous art did, keeping their frame proportions (the game sizes them by frame width and aspect)."""
import os, sys
import numpy as np
from PIL import Image

WISH = {'black_hole': (5, 3), 'fall_from_grace': (4, 3), 'eclipse_judgment': (4, 4), 'mountain_hammer': (5, 3),
        'shield_dome': (4, 4)}
GROUND = ('fall_from_grace', 'mountain_hammer')   # rows moved so their lowest frame bottoms share one line
FEATHER, HAZE = 14, 10
# Judgment parts: frame aspect (w / h) and how much of the frame the effect's extent filled before (width, or height
# for the spear), and where it sits: 'c' centred, or the fraction of the frame height its bottom edge sits at.
PARTS = {'ring_open': (2.0, ('w', 0.927), 'c'), 'impact': (332 / 323, ('w', 0.973), 0.985),
         'spear': (153 / 362, ('h', 0.997), 0.997), 'ring_shatter': (335 / 231, None, 'c')}

def rgba(path):
    a = np.asarray(Image.open(path).convert('RGBA')).copy(); a[a[..., 3] < HAZE] = 0; return a

def cells(a, C, R):
    """the sheet's frames as a list of rows of arrays, each centred in a square cell of the rounded size"""
    H, W = a.shape[:2]; S = int(np.ceil(max(W / C, H / R))); out = []
    for r in range(R):
        row = []
        for c in range(C):
            x0, x1, y0, y1 = round(c * W / C), round((c + 1) * W / C), round(r * H / R), round((r + 1) * H / R)
            p = a[y0:y1, x0:x1]; cell = np.zeros((S, S, 4), np.uint8); ox = (S - p.shape[1]) // 2
            cell[S - p.shape[0]:, ox:ox + p.shape[1]] = p; row.append(cell)   # bottom-aligned: ground stays put
        out.append(row)
    return out, S

def feather(cell):
    al = cell[..., 3].astype(np.float32); S = cell.shape[0]; ramp = np.minimum(1, (np.arange(S) + 0.5) / FEATHER)
    if (al[:, 0] > 40).any(): al *= ramp[None, :]
    if (al[:, -1] > 40).any(): al *= ramp[::-1][None, :]
    if (al[0] > 40).any(): al *= ramp[:, None]
    cell[..., 3] = al.round().astype(np.uint8); return cell

def bottom(cell):
    ys = np.nonzero((cell[..., 3] > 40).any(1))[0]; return int(ys.max()) if len(ys) else None

def wish(name, a):
    C, R = WISH[name]; rows, S = cells(a, C, R)
    rows = [[feather(c) for c in row] for row in rows]
    if name in GROUND:
        b = [max(v for v in map(bottom, row) if v is not None) for row in rows]; t = max(b)
        rows = [[np.roll(c, t - bb, axis=0) for c in row] for row, bb in zip(rows, b)]
        print('  rows moved down', [t - bb for bb in b], 'px to ground row', t)
    return np.vstack([np.hstack(row) for row in rows]), S

def extent(frames):
    m = np.zeros(frames[0].shape[:2], bool)
    for f in frames: m |= f[..., 3] > 40
    ys, xs = np.nonzero(m); return xs.min(), xs.max() + 1, ys.min(), ys.max() + 1

def part(frames, aspect, fill, anchor, width=None):
    x0, x1, y0, y1 = extent(frames)
    if width: w = width
    elif fill[0] == 'w': w = (x1 - x0) / fill[1]
    else: w = (y1 - y0) / fill[1] * aspect
    w = round(w); h = round(w / aspect); cx = (x0 + x1) / 2
    top = (y0 + y1) / 2 - h / 2 if anchor == 'c' else y1 - anchor * h
    L, T = round(cx - w / 2), round(top); out = []
    for f in frames:
        p = np.zeros((h, w, 4), np.uint8); sx0, sy0 = max(0, L), max(0, T); sx1, sy1 = min(f.shape[1], L + w), min(f.shape[0], T + h)
        p[sy0 - T:sy1 - T, sx0 - L:sx1 - L] = f[sy0:sy1, sx0:sx1]; out.append(p)
    return out, w

def strip(a, n):
    W = a.shape[1]; return [a[:, round(i * W / n):round(i * W / n) + W // n] for i in range(n)]

def aurora(a):
    # 6 frames side by side, each cut to the same square around the union of all frames' content (as import_ambient.py)
    W = a.shape[1]; cw = W / 6; m = a[..., 3] > 8; ys = np.nonzero(m.any(1))[0]; y0, y1 = ys[0], ys[-1] + 1
    xs = [np.nonzero(m[:, round(i * cw):round((i + 1) * cw)].any(0))[0] for i in range(6)]
    s = int(max(max(x[-1] - x[0] + 1 for x in xs), y1 - y0) + 8); cy = (y0 + y1) // 2; out = np.zeros((s, 6 * s, 4), np.uint8)
    for i in range(6):
        c0, c1 = round(i * cw), round((i + 1) * cw); p = a[max(0, cy - s // 2):cy - s // 2 + s, c0:c1]; ox = (s - p.shape[1]) // 2
        out[(s - p.shape[0]) // 2:(s - p.shape[0]) // 2 + p.shape[0], i * s + max(0, ox):i * s + max(0, ox) + min(s, p.shape[1])] = p[:, max(0, -ox):max(0, -ox) + s]
    return out, s

def main(src):
    have = lambda n: os.path.exists(os.path.join(src, n + '.png'))
    for n in WISH:
        if not have(n): continue
        out, S = wish(n, rgba(os.path.join(src, n + '.png')))
        Image.fromarray(out).save('art/wish_fx/wish_fx_%s.png' % n); print(n, '%dx%d cells of %d px' % (*WISH[n], S))
    if have('tower_void'):
        rows, S = cells(rgba(os.path.join(src, 'tower_void.png')), 5, 4)
        Image.fromarray(np.vstack([np.hstack(r) for r in rows])).save('art/towers/src/tower_void.png'); print('tower_void cells of', S)
    if have('aurora'):
        out, s = aurora(rgba(os.path.join(src, 'aurora.png'))); Image.fromarray(out).save('art/maps/ambient/fx_aurora.png'); print('aurora cells of', s)
    open_w = open_f4 = None
    for n in ('ring_open', 'impact', 'spear', 'ring_shatter'):
        if not have(n): continue
        frames = strip(rgba(os.path.join(src, n + '.png')), 4); aspect, fill, anchor = PARTS[n]; width = None
        if n == 'ring_shatter':
            # the intact ring on shatter frame 1 is drawn as wide as ring_open's last frame, so the hand-off doesn't jump
            assert open_w, 'ring_shatter needs ring_open in the same folder'
            x0, x1 = extent(frames[:1])[:2]; width = (x1 - x0) * open_w / open_f4
        out, w = part(frames, aspect, fill, anchor, width)
        if n == 'ring_open': open_w, (x0, x1) = w, extent(frames[3:])[:2]; open_f4 = x1 - x0
        Image.fromarray(np.hstack(out)).save('art/fx/parts/judgment_%s.png' % n); print('judgment_' + n, '4 frames of %dx%d' % out[0].shape[1::-1])

if __name__ == '__main__':
    main(sys.argv[1])
