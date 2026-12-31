"""Compara los clips compilados (pasados a glb) con lo que se pidio.  check_clips.py <carpeta con glb> clip ..."""
import sys; from build_clips import *
if __name__ == '__main__':
    d = sys.argv[1]
    for k in sys.argv[2:]:
        g = Glb(f'{d}/{k}.glb'); add = k in ADDS
        if add: c, ts, T0, R0, dT, dR = additive(k); T, R = dT, dR
        else: c, ts, T, R, _, _ = convert(k)
        TA, RA = g.sample(None, ts); B = [i for i, x in enumerate(c.names) if x and x in g.idx and i in c.par and x not in ('root_motion', 'attachWorld') and not x.startswith('hornet')]; j = [g.idx[c.names[i]] for i in B]; r = RA[:, j]
        et = np.abs(TA[:, j]-T[:, B]).max((0, 2)); er = np.degrees(ang(r, R[:, B])).max(0); print(k, 'suma' if add else '', 'dur', round(g.dur(), 2), round(float(ts[-1]), 2), 'error lugar', et.max().round(4), c.names[B[et.argmax()]], 'giro', er.max().round(2), c.names[B[er.argmax()]])
