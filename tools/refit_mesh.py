"""Malla de Sniper (cuerpo, cabeza, brazales, capa, gorro, hombreras y rifle) sobre los huesos del juego, mas la mochila cohete si ya esta hecha.
blender -b --factory-startup --python refit_mesh.py -- <salida.npz>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; from meshout import emit; from sniper_map import *
OUT = sys.argv[sys.argv.index('--')+1]; names = sorted(set(BODY)|set(NEW)|{'weapon_bone', 'spine_0', *WING.values()}); ni = {n: i for i, n in enumerate(names)}; out = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
for k, p in PARTS.items():
    P, N, U, j, W, F = (p[x] for x in 'PNUJWF'); V = P*K if k == 'gun' else warp(P); D = np.zeros((len(P), len(names)))
    for c in range(4):
        for b in np.unique(j[:, c]):
            m = (j[:, c] == b) & (W[:, c] > 0)
            if not m.any(): continue
            for t, w in spread(G.names[b]): np.add.at(D, (np.nonzero(m)[0], ni[t]), W[m, c]*w)
    for r in (1., .5, .25): emit(out, names, k, V, N, U, D, F, r)
f = HERE+'/../assets/jetpack.npz'
if os.path.exists(f):
    z = np.load(f); D = np.zeros((len(z['P']), len(names))); D[np.arange(len(D)), [ni[{0: 'spine_3', 1: 'bell_0', 2: 'bell_1', 3: 'spine_3'}[int(b)]] for b in z['B']]] = 1; b = PARTS['body']; S_ = np.nonzero(z['B'] == 3)[0]
    for i in S_:   # las correas se mueven con la piel que tienen debajo
        d = np.linalg.norm(b['P']-z['P'][i], axis=1); o = np.argsort(d)[:4]; w = 1/(d[o]+.02); w /= w.sum(); D[i] = 0
        for v, u in zip(o, w):
            for c in range(4):
                if b['W'][v, c] > 0:
                    for t, q in spread(G.names[b['J'][v, c]]): D[i, ni[t]] += u*b['W'][v, c]*q
        D[i] /= D[i].sum()
    for r in (1., .5, .25): emit(out, names, 'pack', warp(z['P']), z['N'], z['U'], D, z['F'], r)
np.savez(OUT, names=np.array(names), **out); print('RES', {k: len(v) for k, v in out.items() if k.endswith('_F')})
