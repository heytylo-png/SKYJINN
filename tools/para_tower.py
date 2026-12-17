# Build art/towers/src/tower_para.png (the Fallen Paragons' angel-statue tower) from the two magenta drops.
#
#   python3 tools/para_tower.py <grid.png> <collapse.png>
#
# grid.png:     1536x1024, 5 columns x 4 rows on magenta: row 1 idle, row 2 idle 2, row 3 firing glow (row 4 unused).
# collapse.png: 1536x1024 on magenta, one row of 5 collapse frames across the middle.
# Each sprite is keyed out, found by where its centre falls, scaled by one factor for the whole tower (idle frame 1 is
# 212 px wide) and placed in a 256 px cell with its base bottom-centre on y = 252. Output: 1280x1024, rows idle / idle 2
# / firing / collapse, which tools/towers.py shows as >66% HP / 33-66% / 1-33% / destroyed.
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

C, BASE, IDLE_W = 256, 252, 212


def key(path):
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    mag = np.minimum(r, b) - g                                   # how magenta a pixel is
    a = np.clip((150 - mag) / 90, 0, 1)                          # solid magenta -> 0, art -> 1
    a = ndimage.binary_opening(a > 0.5, iterations=1) * a
    M = np.array([255, 0, 255], np.float32)                      # un-mix glows and soft edges painted over magenta:
    rgb = (im - (1 - a[..., None]) * M) / np.maximum(a[..., None], 0.05)   # pixel = a * art + (1 - a) * magenta
    rgb = np.clip(rgb, 0, 255); r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    pink = (r > 170) & (b > g + 15)                              # magenta-tinted gold glow (halo): back to gold
    rgb[..., 2] = np.where(pink, np.minimum(b, g * 0.55), b)    # (crimson banners have b ~ g; the smoke is darker)
    rgb[..., 1] = np.where(pink, np.maximum(g, r * 0.72), g)
    return np.dstack([rgb, a * 255]).astype(np.uint8)


def sprites(rgba, cols, rows):
    """trimmed sprites keyed [row][col] by where each blob's centre falls"""
    al = rgba[..., 3] > 60; H, W = al.shape; cw, ch = W / cols, H / rows
    lab, n = ndimage.label(ndimage.binary_dilation(al, iterations=4))
    masks = [[np.zeros_like(al) for _ in range(cols)] for _ in range(rows)]
    for i, sl in enumerate(ndimage.find_objects(lab)):
        comp = (lab[sl] == i + 1)
        if comp.sum() < 40: continue
        ys, xs = np.nonzero(comp); cy, cx = ys.mean() + sl[0].start, xs.mean() + sl[1].start
        masks[min(rows - 1, int(cy // ch))][min(cols - 1, int(cx // cw))][sl] |= comp
    out = [[None] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            m = masks[r][c]
            if not m.any(): continue
            ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            fr = rgba[y0:y1, x0:x1].copy(); fr[..., 3] = fr[..., 3] * m[y0:y1, x0:x1]
            solid = fr[..., 3] > 200; by = np.nonzero(solid.any(1))[0].max()
            bx = np.nonzero(solid[max(0, by - 12):by + 1].any(0))[0]            # the plinth's width at its bottom
            out[r][c] = (Image.fromarray(fr), (bx.min() + bx.max() + 1) / 2, by)
    return out


def main():
    grid, coll = sprites(key(sys.argv[1]), 5, 4), sprites(key(sys.argv[2]), 5, 1)
    s = IDLE_W / grid[0][0][0].width
    sheet = Image.new('RGBA', (5 * C, 4 * C))
    rows = [grid[0], grid[1], grid[2], coll[0]]
    for r, row in enumerate(rows):
        for c, (im, bx, by) in enumerate(row):
            w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
            sm = im.resize((w, h), Image.LANCZOS)
            x, y = round(c * C + C / 2 - bx * s), round(r * C + BASE - by * s)
            cell = Image.new('RGBA', sheet.size); cell.alpha_composite(sm, (x, y))
            sheet.alpha_composite(cell.crop((c * C, r * C, (c + 1) * C, (r + 1) * C)), (c * C, r * C))
    sheet.save('art/towers/src/tower_para.png'); print('scale %.3f -> art/towers/src/tower_para.png' % s)


if __name__ == '__main__':
    main()
