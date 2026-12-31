"""Simula los efectos propios sobre un clip, para ver de donde sale el fuego y hasta donde llega (colores planos, sin brillo).
blender -b --factory-startup --python view_fx.py -- salida.png efecto[+efecto]@clip:u[@rapidez en pulgadas/s] ...   (CAM, D, Y, HT, COLS, W)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from view_sn import *; import build_effects as be, re
be.build_new(); V_ = lambda v: np.array([float(x) for x in v['m_vLiteralValue']]); RN_ = np.random.default_rng(3)
def rnd(v): t = v['m_nType']; return RN_.uniform(float(v['m_flRandomMin']), float(v['m_flRandomMax'])) if 'RANDOM' in t else float(v['m_flLiteralValue']) if 'LITERAL' in t else float(v['m_flMultFactor'])
def curve(ops, f, u):
    k = 1.
    for x in ops:
        if x['_class'] == '"C_OP_SetFloat"' and x['m_nOutputField'] == str(f): c = x['m_InputValue']['m_Curve']['m_spline']; k *= np.interp(u, [float(p['x']) for p in c], [float(p['y']) for p in c])
    return k
def sim(name, noz, vh, cam, turn=None):
    r = be.NEW[name]; I, O_ = r['m_Initializers'], r['m_Operators']; e = r['m_Emitters'][0]; g = lambda c: next((x for x in I if x['_class'] == f'"{c}"'), None); fl = {x.get('m_nOutputField'): x['m_InputValue'] for x in I if x['_class'] == '"C_INIT_InitFloat"'}; T = 6.; dt = 1/60
    if '1' not in fl or 'Trails' not in r['m_Renderers'][0]['_class'] and 'Sprites' not in r['m_Renderers'][0]['_class']: return []
    n = int(rnd(e['m_flEmitRate'])*T) if 'm_flEmitRate' in e else int(rnd(e['m_nParticlesToEmit'])); Q = []; lk = any('LockToBone' in x['_class'] or 'PositionLock' in x['_class'] for x in O_); mv = next((x for x in O_ if 'BasicMovement' in x['_class']), None); G_ = V_(mv['m_Gravity']) if mv else np.zeros(3); dr = float(mv['m_fDrag']) if mv else 0
    dash = name.startswith('sn_dash'); n *= 1+dash   # el del dash sale una vez por tobera y gira con la espalda
    for i in range(n):
        lf = rnd(fl['1']); age = RN_.uniform(0, T); age = age if 'm_flEmitRate' in e else .12
        if age > lf: continue
        v = g('C_INIT_VelocityRandom'); vel = RN_.uniform(V_(v['m_LocalCoordinateSystemSpeedMin']), V_(v['m_LocalCoordinateSystemSpeedMax'])) if v else np.zeros(3); p = noz[RN_.integers(2)].copy() if g('C_INIT_CreateOnModel') or dash else np.zeros(3); vel = turn(vel) if dash else vel; f = g('C_INIT_PositionOffset')
        if f: p += RN_.uniform(V_(f['m_OffsetMin']), V_(f['m_OffsetMax'])+1e-9)
        w = g('C_INIT_RingWave')
        if w: t = RN_.uniform(0, 6.283); d = np.array([np.cos(t), np.sin(t), 0]); p += d*rnd(w['m_flInitialRadius']); vel += d*RN_.uniform(rnd(w['m_flInitialSpeedMin']), rnd(w['m_flInitialSpeedMax']))
        if not lk: p = p-vh*age
        for _ in range(int(age/dt)): vel = vel*(1-dr)+G_*dt; p += vel*dt
        u = age/lf; s = rnd(fl['3'])*curve(O_, 3, u); a = rnd(fl['7']) if '7' in fl else 1; a *= curve(O_, 7, u); tr = 'Trails' in r['m_Renderers'][0]['_class']; c = (1, 1-.55*u, .75-.72*u) if 'smoke' not in name and 'dust' not in name and 'column' not in name else (.55, .5, .44); L_ = float(r['m_Renderers'][0].get('m_flMaxLength', 0))*min(1, age/.2) if tr else 0
        if a < .06: continue
        d = vel/max(np.linalg.norm(vel), 1e-6); Q.append((p, d*max(L_, s if tr else 0), s*(1 if tr else .8*min(1, a+.25)), c))
    M = {}
    for p, d, s, c in Q:   # losange de cara a la camara
        h = lambda q: np.array([q[1], q[2], q[0]])/39.37; o = h(p); vw = cam-o; vw /= np.linalg.norm(vw); ax = h(d) if np.linalg.norm(d) > 0 else np.cross(vw, [0, 1, .01])*s/39.37; sd = np.cross(ax, vw); sd *= s/39.37/max(np.linalg.norm(sd), 1e-9)*(1 if np.linalg.norm(d) > 0 else 1); P = np.array([o-ax*.2 if np.linalg.norm(d) > 0 else o-ax, o+sd, o+ax, o-sd]); key = tuple(round(x*6)/6 for x in c); M.setdefault(key, []).append(P)
    out = []
    for c, P in M.items(): P = np.concatenate(P); k = np.arange(len(P)//4)[:, None]*4; F_ = np.concatenate([k+[0, 1, 2], k+[0, 2, 3]]); out.append((P, np.tile([0, 1., 0], (len(P), 1)), np.zeros((len(P), 2)), F_, c))
    return out
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; C = []; memo = {}; cm = E.get('CAM', 'tresd'); D, HT = float(E.get('D', 4.2)), float(E.get('HT', 1.8)); cam = {'atras': (-.55, HT, -D), 'lado': (D, HT, 0), 'tresd': (-D*.7, HT, D*.7), 'tres': (D*.7, HT, D*.7), 'der': (-D, HT, 0), 'frente': (0, HT, D)}[cm]
    for q in a[1:]:
        fx, k, *sp = q.split('@'); k, u = k.rsplit(':', 1); vh = np.array([float(x) for x in (sp[0] if sp else '0,0,0').split(',')])
        if k not in memo: memo[k] = convert(k)
        c, ts, TN, RN, PN, QN = memo[k]; f = int(round(float(u)*(len(ts)-1))); ix = c.idx; r0 = PN[f, ix['root_motion']]; o, w = PN[f, ix['spine_3']]-r0, qmul(QN[f, ix['spine_3']], qinv(GB['spine_3'][1])); nz = [(lambda p: np.array([p[2], p[0], p[1]])*39.37)(o+qrot(w, warp(NOZ[s])-GB['spine_3'][0])) for s in 'LR']; cell_ = cell(PN, QN, ix, f)
        for n in sorted(be.NEW):
            if any(re.fullmatch(x, n) for x in fx.split('+')): cell_ += sim(n, nz, vh, np.array(cam), lambda v: (lambda q: np.array([q[2], q[0], q[1]]))(qrot(w, np.array([v[1], v[2], v[0]]))))
        C.append(cell_)
    grid(a[0], C, cm, D, float(E.get('Y', 1.1)), HT, cols=int(E.get('COLS', 5)), W=int(E.get('W', 330)), H=int(E.get('W', 330)))
