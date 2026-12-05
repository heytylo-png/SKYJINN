# Nudge every faction's FACMOD toward a 50% win rate, from one or more simrun.js results.
#
#   python3 tools/balance.py out1.json [out2.json ...] [--dry]
#
# For each faction, both hp and dmg are scaled by 1 + GAIN * (50 - win%) / 100, capped at MAX_STEP per round. A faction's
# power grows with roughly hp x dmg, so a small step on both moves its win rate a lot; GAIN is per faction where the
# simulator showed one faction reacting much more strongly (none at the moment). Factions within DEAD of 50% are left alone.
import json, re, sys

HTML = 'index.html'
GAIN = {}; GAIN_DEFAULT = 0.14   # half of the measured ~3.5 points per 1% on both hp and dmg: single runs are noisy (about +-4 points)
MAX_STEP, DEAD = 0.03, 1.0


def winrates(files):
    R = []
    for f in files: R += json.load(open(f))
    W = {}
    for r in R:
        for side, f in ((0, r['a']), (1, r['b'])):
            w = 0.5 if r['win'] < 0 else (1.0 if r['win'] == side else 0.0)
            s = W.setdefault(f, [0.0, 0]); s[0] += w; s[1] += 1
    return {f: s[0] / s[1] * 100 for f, s in W.items()}, len(R)


def main():
    files = [a for a in sys.argv[1:] if not a.startswith('--')]; dry = '--dry' in sys.argv
    wr, n = winrates(files); s = open(HTML, encoding='utf-8').read()
    m = re.search(r'const FACMOD=(\{.*?\});', s); fm = m.group(1)
    print('%d matches' % n)
    for f in sorted(wr):
        e = re.search(r'\b%s:\{hp:([0-9.]+),dmg:([0-9.]+)\}' % f, fm)
        if not e: continue
        hp, dmg = float(e.group(1)), float(e.group(2)); d = 50 - wr[f]
        k = 1 if abs(d) <= DEAD else 1 + max(-MAX_STEP, min(MAX_STEP, GAIN.get(f, GAIN_DEFAULT) * d / 100))
        nh, nd = round(hp * k, 3), round(dmg * k, 3)
        print('%-8s %5.1f%%  hp %.3f -> %.3f  dmg %.3f -> %.3f' % (f, wr[f], hp, nh, dmg, nd))
        fm = fm.replace(e.group(0), '%s:{hp:%s,dmg:%s}' % (f, nh, nd))
    if not dry:
        s = s.replace(m.group(1), fm); open(HTML, 'w', encoding='utf-8').write(s); print('FACMOD updated')


if __name__ == '__main__':
    main()
