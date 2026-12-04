# Rebuild SPR_META in the game from art/units/meta.json (each unit's measured height, anchor and movement style).
# The unit art itself is the drawn sheets (tools/embed_sheets.py); the old single-pose sprites (SPRITE_DATA), champion
# poses (SPR_POSE) and region-warp animation (SPR_ANIM) were removed once every unit had sheets.
import json, re
p = 'index.html'; s = open(p).read()
meta = json.load(open('art/units/meta.json'))
s, n = re.subn(r'const SPR_META=\{.*?\};', lambda _: 'const SPR_META=' + json.dumps(meta) + ';', s, count=1)
assert n == 1, 'SPR_META not found'
open(p, 'w').write(s); print(len(meta), 'units ->', p)
