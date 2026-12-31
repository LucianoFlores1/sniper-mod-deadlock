"""Contorno del torso de Sniper y eje de su rifle, para que uno no atraviese al otro (sale de la malla ajustada, assets/refit.npz)"""
import os; from sniper_map import *
_z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../assets/refit.npz')); _N = _z['names'].tolist(); _J, _W = _z['body_J'], _z['body_W']
_P = _z['body_P'][np.isin([_N[j] for j in _J[np.arange(len(_J)), _W.argmax(1)]], ['spine_0', 'spine_1', 'spine_2', 'spine_3', 'pelvis'])]; _g = _z['gun_P']
ZS = np.linspace(_g[:, 2].min(), _g[:, 2].max(), 40); AXIS = np.array([_g[np.abs(_g[:, 2]-q) < .06].mean(0) if (np.abs(_g[:, 2]-q) < .06).any() else [0, 0, q] for q in ZS]); SEG = (ZS[-1]-ZS[0])/len(ZS)
H0, H1 = _P[:, 1].min(), _P[:, 1].max(); LV = np.linspace(H0+.03, H1-.03, 14); EL = []   # por cada altura del reposo, elipse que lo encierra
for _h in LV: _s = _P[np.abs(_P[:, 1]-_h) < .06]; EL.append((_s.mean(0)[[0, 2]], np.percentile(np.abs(_s-_s.mean(0)), 92, axis=0)[[0, 2]]))
CX = np.array([e[0] for e in EL]); RX = np.array([e[1] for e in EL])*.85; ZONE = (('spine_1', H0, gb['spine_2'][1]), ('spine_2', gb['spine_2'][1], gb['spine_3'][1]), ('spine_3', gb['spine_3'][1], H1))
_h = _z['head_P']; HC = np.array([0., np.median(_h[:, 1]), np.median(_h[:, 2])]); HR = np.array([.21, .27, .24])   # cabeza: elipsoide
def depth(PN, QN, ix, GP, GQ, pts, pad=1., head=True, soft=False):
    """cuanto entra cada punto del rifle en el torso (0 afuera, 1 en el centro); PN, QN se piden por hueso con ix"""
    n = len(GP); out = []; hp, hq = (PN['head'], QN['head']) if isinstance(PN, dict) else (PN[:, ix['head']], QN[:, ix['head']]); hq = qmul(hq, np.repeat(qinv(GB['head'][1])[None], n, 0))
    fr = [(PN[:, ix[b]] if not isinstance(PN, dict) else PN[b], qmul(QN[:, ix[b]] if not isinstance(QN, dict) else QN[b], np.repeat(qinv(GB[b][1])[None], n, 0)), gb[b], lo, hi) for b, lo, hi in ZONE]
    for a in pts:
        g = GP+qrot(GQ, np.repeat(a[None], n, 0)); best = np.zeros(n)
        for p, q, g0, lo, hi in fr:
            l = qrot(qinv(q), g-p)+g0; y = np.clip(l[:, 1], LV[0], LV[-1]); c = np.stack([np.interp(y, LV, CX[:, j]) for j in (0, 1)], 1); r = np.stack([np.interp(y, LV, RX[:, j]) for j in (0, 1)], 1)*pad
            best = np.maximum(best, np.maximum(1-np.sqrt((((l[:, [0, 2]]-c)/r)**2).sum(1)), 0)*(np.clip(np.minimum(l[:, 1]-lo, hi-l[:, 1])/.06+1, 0, 1) if soft else (l[:, 1] >= lo) & (l[:, 1] <= hi)))
        if head: l = qrot(qinv(hq), g-hp)+gb['head']; best = np.maximum(best, np.maximum(1-np.sqrt((((l-HC)/(HR*pad))**2).sum(1)), 0))
        out.append(best)
    return np.stack(out, 1)
def smooth(v, k=5):
    if len(v) < 3: return v
    e = np.pad(v, k, 'edge'); m = np.max([np.roll(e, i) for i in range(-2, 3)], 0); w = np.hanning(2*k+1); return np.convolve(m, w/w.sum(), 'same')[k:-k]
def push(PN, QN, ix, GP, GQ, floor=None, front=True):
    """corrimiento (m) que saca al rifle del torso, y del piso si se da su altura: siempre para el mismo lado dentro del clip, y parejo en el tiempo; front: por delante, que atras esta la mochila"""
    n = len(GP); f = qrot(GQ, np.repeat(np.array([[0, 0, 1.]]), n, 0)); u = np.array([0, 1., 0]); d = np.cross(f, u); l = np.linalg.norm(d, axis=1, keepdims=True); d = np.where(l > .15, d/np.maximum(l, 1e-6), 0)
    for i in range(1, n):
        if d[i]@d[i-1] < 0: d[i] *= -1
    pts = AXIS[::3]; S = np.arange(0, 1.01, .04); best = None
    q3 = qmul(QN[:, ix['spine_3']], np.repeat(qinv(GB['spine_3'][1])[None], n, 0)); fw = np.sign((qrot(q3, np.repeat(np.array([[0, 0, 1.]]), n, 0))*d).sum()) or 1
    for sg in ((fw,) if front else (1, -1)):
        s = np.full(n, S[-1]); done = np.zeros(n, bool)
        for x in S: ok = (depth(PN, QN, ix, GP+sg*d*x, GQ, pts, 1.12) > 0).sum(1) <= 1; s[ok & ~done] = x; done |= ok
        if best is None or s.sum() < best[0]: best = (s.sum(), sg, s)
    o = d*best[1]*smooth(best[2])[:, None]
    if floor is not None: low = np.min([(GP+qrot(GQ, np.repeat(a[None], n, 0)))[:, 1]-m for a, m in ((AXIS[0], .06), (AXIS[-1], .10))], 0)-floor; o[:, 1] += smooth(np.maximum(-low, 0))
    return o
