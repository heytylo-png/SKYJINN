# Embed the Despot's curved twin beam (art/beams/curve/beam_para_curve.png) as assets/beamc_para.<hash>.webp and its
# file name in index.html as BEAMC_DATA (loaded with the Fallen Paragons).
#
#   python3 tools/beam_curve.py
#
# The sheet is 1024x1024: 4x4 cells of 256 px, all pointing right. Row 1 the twin-beam start burst at the eyes (eyes at
# about (95, 120)), row 2 a seamless straight twin segment (opaque x 6-249, centre line y 120, band y 40-193), row 3 the
# bend frames (frame 4 is the full 45 degree bend), row 4 the curved impact (ground contact at about (140, 205)).
# drawCurveBeams() in index.html builds each beam along a curve from these pieces.
import sys, os, json, re
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from assets import save

HTML = 'index.html'
d = save('beamc_para', Image.open('art/beams/curve/beam_para_curve.png').convert('RGBA'))
s = open(HTML).read(); js = 'const BEAMC_DATA=' + json.dumps({'d': d}) + ';\n'
if 'const BEAMC_DATA=' in s: s = re.sub(r'const BEAMC_DATA=.*?;\n', lambda _: js, s, count=1)
else: s = s.replace('const TOWER_DATA=', js + 'const TOWER_DATA=', 1)
open(HTML, 'w').write(s); print(d, os.path.getsize(d) // 1024, 'KB ->', HTML)
