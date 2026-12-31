"""Sniper tal como viene de Dota 2: cuerpo, cabeza, brazales, capa, gorro, hombreras y rifle en un solo esqueleto."""
import os, re, glob; from glbmesh import *; HERE = os.path.dirname(os.path.abspath(__file__)); A_ = HERE+'/../assets/'; D_ = A_+'glb/sniper/models/heroes/sniper/'
G = Glb(D_+'sniper.glb'); BD = {k: v for k, v in G.bind().items() if k}   # hueso -> (posicion, giro) en reposo
for i in G.order:   # los que no mueven ningun vertice no traen reposo propio: se toma el del nodo
    if G.names[i] and G.names[i] not in BD: P, Q = G.fk(G.T[None], G.R[None]); BD[G.names[i]] = (P[0, i], Q[0, i])
def tx(n): return sorted(glob.glob(f'{D_}{n}_color*.png'))[0]
CAN = {n.lower(): n for n in G.names if n}   # los accesorios escriben algunos huesos en minuscula y el motor no distingue
def cn(n): return CAN[n.lower()]
def ibm(w): return {cn(w.names[q]): x for sk in w.g['skins'] for q, x in zip(sk['joints'], w.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1))}
def M4(p, q): m = np.eye(4); m[:3, :3] = np.stack([qrot(q, e) for e in np.eye(3)], 1); m[:3, 3] = p; return m
FILES = (('body', 'sniper', 'body'), ('head', 'sniper', 'head'), ('bracer', 'bracer', ''), ('cape', 'cape', ''), ('hat', 'headitem', ''), ('shoulder', 'shoulder', ''), ('gun', 'weapon', ''))
TEX = {'body': 'sniper_body', 'head': 'sniper_body', 'bracer': 'sniper_bracer', 'cape': 'sniper_cape', 'hat': 'sniper_headitem', 'shoulder': 'sniper_shoulder', 'gun': 'sniper_gun'}
PARTS = {}   # clave -> P, N, U, J (nodo de G), W, F, en el reposo de G
for k, f, pick in FILES:
    w = Glb(D_+f+'.glb'); ib = ibm(w); n, m, P, N, U, j, W, F = next(p for p in parts(w) if pick in p[0]); V, O = np.zeros_like(P), np.zeros_like(N)
    for c in range(4):
        for b in np.unique(j[:, c]):
            s = (j[:, c] == b) & (W[:, c] > 0)
            if s.any(): X = M4(*BD[cn(w.names[b])])@ib[cn(w.names[b])]; V[s] += W[s, c, None]*(P[s]@X[:3, :3].T+X[:3, 3]); O[s] += W[s, c, None]*(N[s]@X[:3, :3].T)
    PARTS[k] = dict(P=V, N=O/np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-9), U=U, J=np.vectorize(lambda b: G.idx[cn(w.names[b])])(j), W=W, F=F, moved=float(np.abs(V-P).max()))
def deform(p, PP, QQ):
    """vertices de una parte con el esqueleto en la pose global PP, QQ"""
    V = np.zeros_like(p['P'])
    for c in range(4):
        for b in np.unique(p['J'][:, c]):
            s = (p['J'][:, c] == b) & (p['W'][:, c] > 0)
            if s.any(): b0, q0 = BD[G.names[b]]; V[s] += p['W'][s, c, None]*(qrot(qmul(QQ[b], qinv(q0)), p['P'][s]-b0)+PP[b])
    return V
def at(clip, t): P, Q = G.fk(*G.sample(clip, [t])); return P[0], Q[0]
if __name__ == '__main__':
    for k, p in PARTS.items(): print(k, len(p['P']), 'vertices', len(p['F']), 'caras; reposo corrido', round(p['moved'], 4), 'min', p['P'].min(0).round(2), 'max', p['P'].max(0).round(2), 'huesos', sorted({G.names[b] for b in np.unique(p['J'][p['W'] > .01])}))
