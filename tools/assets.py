# Shared by the embed tools: art that only one faction uses is written to assets/ as its own lossy WebP file instead
# of being embedded in index.html, and the game loads it the first time that faction is needed (needFac in index.html).
#
#   save(name, im)  -> 'assets/<name>.<hash>.webp'   (q82, alpha q90; older copies of <name> are removed)
#   save(name, im, lossless=True) -> the same, lossless (champion sheets)
#   webp(im)        -> the encoded bytes, same settings (for art that stays embedded)
#
# The content hash in the file name means a changed file never hits a stale browser or service-worker cache.
import hashlib, io, glob, os

DIR, Q, AQ = 'assets', 82, 90

def webp(im, quality=Q, alpha_quality=AQ, lossless=False):
    b = io.BytesIO()
    if lossless: im.save(b, 'WEBP', lossless=True, quality=100, method=6, exact=False)   # exact=False: colour under alpha 0 may be dropped
    else: im.save(b, 'WEBP', quality=quality, alpha_quality=alpha_quality, method=6)
    return b.getvalue()

def save(name, im, **kw):
    data = webp(im, **kw); h = hashlib.sha1(data).hexdigest()[:8]
    os.makedirs(DIR, exist_ok=True)
    for old in glob.glob(os.path.join(DIR, name + '.*.webp')): os.remove(old)
    path = '%s/%s.%s.webp' % (DIR, name, h)
    open(path, 'wb').write(data)
    return path

def hard_alpha(im, cut=128):
    # unit sprites have hard edges: snap alpha to 0 / 255 (and clear the colour under transparent pixels) so the lossy
    # encode keeps a crisp silhouette with no soft halo, and compresses better
    import numpy as np
    from PIL import Image
    a = np.array(im.convert('RGBA')); on = a[..., 3] >= cut
    a[..., 3] = np.where(on, 255, 0); a[~on] = 0
    return Image.fromarray(a, 'RGBA')
