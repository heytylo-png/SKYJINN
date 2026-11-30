# Build the Fallen Host wish effect sheet (art/wish_fx/wish_fx_judgment.png, 4x4 of 256px) from its strips in
# art/wish_fx/parts/: a burning halo opens on the ground (frames 1-4), flaming spears fall into it and burst
# (5-12, looped while the wish lasts), then the halo shatters (13-16).
import numpy as np
from PIL import Image
P = 'art/wish_fx/parts/judgment_'; CELL = 256; GY = 214          # ground line in the cell

def strip(name, n):
    im = Image.open(P + name + '.png').convert('RGBA'); a = np.asarray(im)[..., 3] > 20
    cols = np.where(a.any(0))[0]; w = im.width / n; out = []
    for i in range(n):                                            # split at the emptiest column near each 1/n mark
        x0 = int(i * w); x1 = int((i + 1) * w); fr = im.crop((x0, 0, x1, im.height)); out.append(fr.crop(fr.getbbox()))
    return out

def put(cell, im, s, cx, by):
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    cell.alpha_composite(im, (round(cx - im.width / 2), round(by - im.height)))

ring_open, spear, impact, shatter = strip('ring_open', 4), strip('spear', 4), strip('impact', 4), strip('ring_shatter', 4)
RS = 232 / max(r.width for r in ring_open + shatter)               # halo fills the cell width
full = ring_open[3]
out = Image.new('RGBA', (CELL * 4, CELL * 4))
def cell(i):
    c = Image.new('RGBA', (CELL, CELL)); return c
frames = []
for i in range(4):                                               # halo opens
    c = cell(i); put(c, ring_open[i], RS, 128, GY + ring_open[i].height * RS / 2); frames.append(c)
SY = [70, 130, 180, GY + 8]                                       # spear tip height as it falls
for i in range(4):                                               # spear falls into the halo
    c = cell(i); put(c, full, RS, 128, GY + full.height * RS / 2); put(c, spear[i], 0.5, 128, SY[i]); frames.append(c)
IS = 250 / max(m.width for m in impact)
for i in range(4):                                               # it bursts
    c = cell(i); put(c, full, RS, 128, GY + full.height * RS / 2); put(c, impact[i], IS, 128, GY + 22); frames.append(c)
for i in range(4):                                               # halo shatters
    c = cell(i); put(c, shatter[i], RS, 128, GY + shatter[i].height * RS / 2); frames.append(c)
for i, c in enumerate(frames): out.alpha_composite(c, ((i % 4) * CELL, (i // 4) * CELL))
out.save('art/wish_fx/wish_fx_judgment.png', optimize=True); print('ok')
