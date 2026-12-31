"""Vindicta original con sus clips. blender -b --factory-startup --python view_vindicta.py -- salida.png clip:u ...  (CAM, D, Y, HT, COLS)"""
import sys, os, glob; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); from glbmesh import *; from view import grid
A_ = H_+'/../assets/glb/hornet/models/heroes_staging/hornet_v3/'; w = Glb(A_+'hornet.glb'); a = sys.argv[sys.argv.index('--')+1:]; E = os.environ
pr = [p for p in parts(w) if 'glow' not in p[0]]; B = w.bind(); up = {w.names[c]: w.names[p] for c, p in w.par.items()}
def tex(m): f = [x for x in glob.glob(A_+'*.png') if os.path.basename(x).startswith(m+'_') and 'color' in x]; return f[0] if f else (.5, .5, .5)
def pose(q):
    c, u = q.rsplit(':', 1); k = Glb(f'{H_}/../assets/clips_glb/models/heroes_staging/hornet_v3/clips/{c}.glb'); PP, QQ = k.fk(*k.sample(None, [k.dur()*float(u)])); M = {}; r0 = PP[0, k.idx['root_motion']]*[1, 0, 1]
    def get(n):
        if n in M: return M[n]
        if n in k.idx: r = (PP[0, k.idx[n]]-r0, qmul(QQ[0, k.idx[n]], qinv(B[n][1])))
        elif up.get(n) in B: p, q_ = get(up[n]); r = (p+qrot(q_, B[n][0]-B[up[n]][0]), q_)
        else: r = (B[n][0], np.array([0, 0, 0, 1.]))
        M[n] = r; return r
    o = []
    for _, m, P, N, U, j, W, F in pr:
        V = np.zeros_like(P)
        for i in range(4):
            for b in np.unique(j[:, i]):
                s = (j[:, i] == b) & (W[:, i] > 0)
                if s.any(): p, q_ = get(w.names[b]); V[s] += W[s, i, None]*(p+qrot(q_, P[s]-B[w.names[b]][0]))
        o.append((V, N, U, F, tex(m)))
    return o
print([(p[0], p[1], tex(p[1])) for p in pr]); grid(a[0], [pose(q) for q in a[1:]], E.get('CAM', 'tresd'), float(E.get('D', 4.2)), float(E.get('Y', 1.2)), float(E.get('HT', 2.2)), cols=int(E.get('COLS', 6)))
