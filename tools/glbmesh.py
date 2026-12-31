"""Lee las mallas de un glb y las posa con sus clips (sin Blender)."""
import numpy as np; from rig import *
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(w, i):
    a = w.g['accessors'][i]; v = w.g['bufferViews'][a['bufferView']]; n = NC[a['type']]; t = np.dtype(CT[a['componentType']]); st = v.get('byteStride', n*t.itemsize); o = v.get('byteOffset', 0)+a.get('byteOffset', 0)
    d = np.lib.stride_tricks.as_strided(np.frombuffer(w.B, np.uint8, st*(a['count']-1)+n*t.itemsize, o), (a['count'], n*t.itemsize), (st, 1)); return d.copy().view(t).reshape(-1, n)
def parts(w):
    """[(nombre de malla, material, P, N, U, indices de hueso (nodos), pesos, F)]"""
    r = []
    for nd in w.g['nodes']:
        if 'mesh' not in nd: continue
        J = np.array(w.g['skins'][nd['skin']]['joints']) if 'skin' in nd else None
        for p in w.g['meshes'][nd['mesh']]['primitives']:
            A = p['attributes']; P = acc(w, A['POSITION']).astype(float)
            if J is not None: W = acc(w, A['WEIGHTS_0']).astype(float); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); j = J[acc(w, A['JOINTS_0']).astype(int)]
            else: W = np.tile([1., 0, 0, 0], (len(P), 1)); j = np.zeros((len(P), 4), int)
            r.append((nd['name'], (w.g['materials'][p['material']]['name'].split('/')[-1].replace('.vmat', '') if 'material' in p and 'materials' in w.g else ''), P, acc(w, A['NORMAL']).astype(float), acc(w, A['TEXCOORD_0']).astype(float), j, W, acc(w, p['indices']).reshape(-1, 3).astype(int)))
    return r
def skin(w, P, j, W, anim, t):
    if not hasattr(w, '_ib'): w._ib = {}; [w._ib.update({q: x for q, x in zip(sk['joints'], w.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1))}) for sk in w.g['skins']]
    PP, QQ = w.fk(*w.sample(anim, [t])); V = np.zeros_like(P); h = np.c_[P, np.ones(len(P))]
    for c in range(4):
        for b in np.unique(j[:, c]):
            m = (j[:, c] == b) & (W[:, c] > 0)
            if m.any(): V[m] += W[m, c, None]*(qrot(QQ[0, b], (h[m]@w._ib[b].T)[:, :3])+PP[0, b])
    return V
