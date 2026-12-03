# Clean the Frost Hydra's drawn sheets (art/sheets/hydra/frost_sht_t<n>.png, 4x4 on magenta) into 128 px sheets for
# tools/sheets.py, which keeps clean sheets as they are (more detail than its 64 px cut of magenta sheets).
#
#   python3 tools/hydra.py && python3 tools/sheets.py && python3 tools/embed_sheets.py
#
# t1, t2, t3: one, two and three heads. t4: the three-headed lightning breath, played as the tier-3 hydra's special
# attack (every 4th attack). Each output is 512x512: 4 rows (idle, walk, attack, death) of 128x128 frames, feet
# bottom-centre, one scale for the whole sheet.
import glob, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from sheets import cut, normalize

SRC, OUT, F = 'art/sheets/hydra', 'art/sheets/src', 128

def main():
    for f in sorted(glob.glob(os.path.join(SRC, 'frost_sht_t*.png'))):
        atlas, n, ih = normalize(cut(f), F, False)
        atlas.save(os.path.join(OUT, os.path.basename(f)), optimize=True)
        print('%s -> %s  frames %s, idle height %d px' % (f, os.path.join(OUT, os.path.basename(f)), n, ih))

if __name__ == '__main__':
    main()
