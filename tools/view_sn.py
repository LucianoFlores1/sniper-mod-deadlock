"""Mira el resultado sin compilar: malla ajustada con los clips convertidos. blender -b --factory-startup --python view_sn.py -- salida.png clip:u ...  (CAM, D, Y, HT, COLS). clip = '-' reposo; con '=' delante, el clip de Vindicta sin retoques"""
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); from view import grid
try: from build_clips import *
except ImportError: from retarget import *; convert = None
z = np.load(H_+'/../assets/refit.npz'); NM = z['names'].tolist(); PT = [k for k in ('body', 'head', 'bracer', 'cape', 'hat', 'shoulder', 'gun', 'pack') if k+'_P' in z.files]
TXT = {k: tx(v) for k, v in TEX.items()}; pk = H_+'/../assets/tex/pack_c.png'; TXT['pack'] = pk if os.path.exists(pk) else (.6, .45, .2)
def cell(PN, QN, ix, f):
    W = {}; r0 = PN[f, ix['root_motion']] if ix else np.zeros(3)
    def get(n):
        if n in W: return W[n]
        if ix and n in ix: r = (PN[f, ix[n]]-r0, qmul(QN[f, ix[n]], qinv(GB[n][1])))
        elif not ix: r = ((GB[n][0] if n in GB else NEW[n]), ONE)
        else: p = PAR[n]; o, q = get(p); r = (o+qrot(q, NEW[n]-(GB[p][0] if p in GB else NEW[p])), q)
        W[n] = r; return r
    O = []
    for k in PT:
        P, J, w = (z[k+x] for x in ('_P', '_J', '_W')); V = np.zeros_like(P); S = np.zeros_like(P)
        for c in range(J.shape[1]):
            for b in np.unique(J[:, c]):
                s = (J[:, c] == b) & (w[:, c] > 0)
                if s.any(): n = NM[b]; o, q = get(n); V[s] += w[s, c, None]*(o+qrot(q, P[s]-(GB[n][0] if n in GB else NEW[n])))
        O.append((V, z[k+'_N'], z[k+'_U'], z[k+'_F'], TXT[k]))
    return O
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; C = []; memo = {}; import re
    for q in a[1:]:
        if q == '-': C.append(cell(None, None, None, 0)); continue
        k, u = q.rsplit(':', 1)
        if k not in memo: memo[k] = run(CL+k.lstrip('=')+'.glb', air=bool(re.search(AIR, k))) if k[0] == '=' or convert is None else convert(k)
        c, ts, TN, RN, PN, QN = memo[k]; C.append(cell(PN, QN, c.idx, int(round(float(u)*(len(ts)-1)))))
    grid(a[0], C, E.get('CAM', 'tresd'), float(E.get('D', 4.2)), float(E.get('Y', 1.1)), float(E.get('HT', 1.8)), cols=int(E.get('COLS', 5)), W=int(E.get('W', 330)), H=int(E.get('W', 330)))
