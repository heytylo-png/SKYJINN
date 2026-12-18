# Prepare the 4-layer battle maps (art/maps/new/map_<id>_{sky,far,mid,ground}.png, 1920x1080) for tools/maps.py:
# each layer is scaled to 720 px tall (1280 wide) into art/maps/layers/<id>_<layer>.png, with two seam fixes:
#   - the far layer's bottom row is extended down to just below the ground strip's top edge, so no sky shows through
#     the gap between the mid layer and the ground strip;
#   - the ground strip's last row is extended to the bottom of the image (Frozen Wastes stops 31 px short).
# Spec: art/maps/new/SPEC.md. Ambient effect sheets stay in art/maps/ambient/fx_<name>.png (6 frames of 192 px);
# tools/maps.py writes them to assets/.
#
#   python3 tools/import_maps.py && python3 tools/maps.py
import os
import numpy as np
from PIL import Image

SRC, OUT, H = 'art/maps/new', 'art/maps/layers', 720
MAPS = ('frozen', 'tech', 'forest')


def load(m, l):
    return Image.open(os.path.join(SRC, 'map_%s_%s.png' % (m, l))).convert('RGB' if l == 'sky' else 'RGBA')


def main():
    for m in MAPS:
        L = {l: load(m, l) for l in ('sky', 'far', 'mid', 'ground')}
        g = np.asarray(L['ground']).copy(); a = g[..., 3]
        rows = np.nonzero((a > 128).mean(1) > 0.98)[0]; top, bot = rows.min(), rows.max()
        g[bot + 1:] = g[bot]; L['ground'] = Image.fromarray(g)                       # fill to the bottom edge
        f = np.asarray(L['far']).copy(); fa = f[..., 3]
        frows = np.nonzero((fa > 128).mean(1) > 0.98)[0]; fb = frows.max()
        if fb < top + 6: f[fb + 1:top + 6] = f[fb]                                    # close the gap above the ground
        L['far'] = Image.fromarray(f)
        for l, im in L.items():
            w = round(im.width * H / im.height); im.resize((w, H), Image.LANCZOS).save(os.path.join(OUT, '%s_%s.png' % (m, l)))
        print('%-7s ground top %d/1080 (%.1f world)  far bottom %d' % (m, top, top / 1080 * 300, fb))


if __name__ == '__main__':
    main()
