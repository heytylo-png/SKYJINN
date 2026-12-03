# Fill the see-through gaps inside a sprite's body (not the space around it) with the body's own surrounding colour.
#
#   python3 tools/solidify.py <in.png> <out.png> [frame_px] [close_px]
#
# Works per frame of a sheet (square frames of frame_px; default: height / 4). In each frame the opaque body is closed
# by close_px (default 3) so small gaps join up, its enclosed holes are filled, and every newly covered pixel takes the
# blurred colour of the opaque pixels around it, slightly darkened. Floating pieces and the outline stay as drawn.
# Used for the Starless tower, whose crystal mass showed the sky through it.
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

def solid(fr, close):
    a = fr[..., 3] > 128
    if a.sum() < 50: return fr
    body = ndimage.binary_fill_holes(ndimage.binary_closing(a, iterations=close))
    body &= ndimage.binary_erosion(body, iterations=1) | a          # don't grow the outer edge
    new = body & ~a
    if not new.any(): return fr
    w = ndimage.gaussian_filter(a.astype(float), 3) + 1e-6; out = fr.copy()
    for ch in range(3):
        c = ndimage.gaussian_filter(fr[..., ch].astype(float) * a, 3) / w
        out[..., ch][new] = np.clip(c[new] * 0.8, 0, 255)
    out[..., 3][new] = 255
    return out

def main():
    src, dst = sys.argv[1], sys.argv[2]
    im = np.asarray(Image.open(src).convert('RGBA')).copy()
    F = int(sys.argv[3]) if len(sys.argv) > 3 else im.shape[0] // 4; close = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    for y in range(0, im.shape[0], F):
        for x in range(0, im.shape[1], F):
            im[y:y + F, x:x + F] = solid(im[y:y + F, x:x + F], close)
    Image.fromarray(im).save(dst, optimize=True); print('solidified', src, '->', dst)

if __name__ == '__main__':
    main()
