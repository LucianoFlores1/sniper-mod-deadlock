"""Escribe mallas y animaciones con huesos en el formato que lee el compilador. Entra en metros, Y arriba; sale en pulgadas, Z arriba."""
import numpy as np, datamodel as dm
from rig import *
IN = 39.3701; G = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]]); GQ = m2q(G)
def world(p, q): return np.asarray(p)@G.T*IN, qmul(GQ, q)
def locals_(bones):
    """bones: {nombre: (padre o None, p, q)} -> transformaciones locales en pulgadas"""
    o = {}
    for n, (pa, p, q) in bones.items():
        wp, wq = world(p, q)
        if pa: pp, pq = world(*bones[pa][1:]); iq = qinv(pq); wp = qrot(iq, wp-pp); wq = qmul(iq, wq)
        o[n] = (wp, norm(wq))
    return o
def tr(d, n, p, q): t = d.add_element(n, 'DmeTransform'); t['position'] = dm.Vector3([float(x) for x in p]); t['orientation'] = dm.Quaternion([float(x) for x in q]); return t
def base(bones):
    d = dm.DataModel('model', 22); r = d.add_element('root', 'DmElement'); m = d.add_element('model', 'DmeModel'); r['skeleton'] = m; m['transform'] = tr(d, 'model', [0, 0, 0], [0, 0, 0, 1]); m['shape'] = None; m['visible'] = True; J = {}; T = {}; L = locals_(bones); ch = {None: []}
    for n, (pa, _, _) in bones.items(): ch.setdefault(pa, []).append(n); ch.setdefault(n, [])
    for n in bones: j = d.add_element(n, 'DmeJoint'); T[n] = tr(d, n, *L[n]); j['transform'] = T[n]; j['shape'] = None; j['visible'] = True; J[n] = j
    for n in bones: J[n]['children'] = dm.make_array([J[c] for c in ch[n]], dm.Element)
    ax = d.add_element('axis', 'DmeAxisSystem'); ax['upAxis'] = 3; ax['forwardParity'] = 1; ax['coordSys'] = 0; m['axisSystem'] = ax; return d, r, m, J, T, L, ch
def mesh(out, name, bones, parts):
    """parts: [(material, P, N, T(4), U, nombres, J, W, F)]"""
    d, r, m, J, T, L, ch = base(bones); ix = {n: i for i, n in enumerate(bones)}; A = [[] for _ in range(6)]; off = 0; FS = []
    for mt, P, N, Tn, U, nm, Jt, W, F in parts:
        W = np.where(W > 1e-4, W, 0); W = W/np.maximum(W.sum(1, keepdims=True), 1e-9); K_ = np.array([ix[x] if x in ix else -1 for x in nm]); I = np.where(W > 0, K_[Jt], 0); assert I.min() >= 0, name; tt = np.array(Tn, float); tt[:, :3] = tt[:, :3]@G.T
        for a, v in zip(A, (P@G.T*IN, N@G.T, tt, U, I, W)): a.append(v)
        FS.append((mt, F+off)); off += len(P)
    p, n, t, u, i, w = map(np.vstack, A); dag = d.add_element(name, 'DmeDag'); dag['transform'] = tr(d, name, [0, 0, 0], [0, 0, 0, 1]); me = d.add_element(name, 'DmeMesh'); dag['shape'] = me; dag['visible'] = True; dag['children'] = dm.make_array([], dm.Element); me['visible'] = True; me['bindState'] = None
    v = d.add_element('bind', 'DmeVertexData'); v['vertexFormat'] = dm.make_array(['position$0', 'texcoord$0', 'normal$0', 'tangent$0', 'blendindices$0', 'blendweights$0'], str); v['jointCount'] = 4; v['flipVCoordinates'] = False; seq = list(range(off))
    for q, a, c in (('position$0', p, dm.Vector3), ('texcoord$0', u, dm.Vector2), ('normal$0', n, dm.Vector3), ('tangent$0', t, dm.Vector4)): v[q] = dm.make_array([c(x) for x in a.tolist()], c); v[q+'Indices'] = dm.make_array(seq, int)
    v['blendindices$0'] = dm.make_array(i.ravel().tolist(), int); v['blendweights$0'] = dm.make_array(w.ravel().tolist(), float); me['currentState'] = v; me['baseStates'] = dm.make_array([v], dm.Element); me['deltaStates'] = dm.make_array([], dm.Element); X = []
    for mt, F in FS: f = d.add_element(mt, 'DmeFaceSet'); f['faces'] = dm.make_array(np.hstack([F, np.full((len(F), 1), -1)]).ravel().tolist(), int); k = d.add_element(mt, 'DmeMaterial'); k['mtlName'] = mt+'.vmat'; f['material'] = k; X.append(f)
    me['faceSets'] = dm.make_array(X, dm.Element); me['deltaStateWeights'] = dm.make_array([], dm.Vector2); me['deltaStateWeightsLagged'] = dm.make_array([], dm.Vector2)
    m['children'] = dm.make_array([J[c] for c in ch[None]]+[dag], dm.Element); m['jointList'] = dm.make_array(list(J.values())+[dag], dm.Element); b = d.add_element('bind', 'DmeTransformsList'); b['transforms'] = dm.make_array([tr(d, x, *L[x]) for x in bones]+[tr(d, name, [0, 0, 0], [0, 0, 0, 1])], dm.Element); m['baseStates'] = dm.make_array([b], dm.Element); r['model'] = m; d.write(out, 'binary', 9); return off, sum(len(F) for _, F in FS)
def anim(out, bones, ts, PW, QW, fps=30.):
    """PW/QW: {hueso: (n,3)/(n,4)} en el mundo"""
    d, r, m, J, T, L, ch = base(bones); m['children'] = dm.make_array([J[c] for c in ch[None]], dm.Element); m['jointList'] = dm.make_array(list(J.values()), dm.Element); m['baseStates'] = dm.make_array([], dm.Element); al = d.add_element('anims', 'DmeAnimationList'); r['animationList'] = al; c = d.add_element('clip', 'DmeChannelsClip'); al['animations'] = dm.make_array([c], dm.Element); tf = d.add_element('tf', 'DmeTimeFrame')
    for k, v in (('start', 0.), ('duration', float(ts[-1])), ('offset', 0.)): tf[k] = dm.Time(v)
    tf['scale'] = 1.; c['timeFrame'] = tf; c['color'] = dm.Color([0, 0, 0, 0]); c['text'] = ''; c['mute'] = False; c['trackGroups'] = dm.make_array([], dm.Element); c['displayScale'] = 1.; H = []
    for n, (pa, _, _) in bones.items():
        wp, wq = PW[n]@G.T*IN, qmul(GQ, QW[n])
        if pa: iq = qinv(qmul(GQ, QW[pa])); wp = qrot(iq, wp-PW[pa]@G.T*IN); wq = qmul(iq, wq)
        wq = norm(wq).copy()
        for k in range(1, len(wq)):
            if wq[k]@wq[k-1] < 0: wq[k] *= -1
        for suf, at, v, cl, ty in (('_p', 'position', wp, dm.Vector3, 'Vector3'), ('_o', 'orientation', wq, dm.Quaternion, 'Quaternion')):
            e = d.add_element(n+suf, 'DmeChannel'); e['fromElement'] = None; e['fromAttribute'] = ''; e['fromIndex'] = 0; e['toElement'] = T[n]; e['toAttribute'] = at; e['toIndex'] = 0; e['mode'] = 3; lg = d.add_element(ty.lower()+' log', f'Dme{ty}Log'); ly = d.add_element(ty.lower()+' log', f'Dme{ty}LogLayer'); ly['times'] = dm.make_array([dm.Time(float(x)) for x in ts], dm.Time); ly['curvetypes'] = dm.make_array([], int); ly['values'] = dm.make_array([cl(x) for x in v.tolist()], cl); lg['layers'] = dm.make_array([ly], dm.Element); lg['curveinfo'] = None; lg['usedefaultvalue'] = False; lg['defaultvalue'] = cl([0., 0, 0] if ty == 'Vector3' else [0., 0, 0, 1]); e['log'] = lg; H.append(e)
    c['channels'] = dm.make_array(H, dm.Element); c['frameRate'] = float(fps); d.write(out, 'binary', 9)
