"""Animaciones de Vindicta sobre el cuerpo de Sniper, y las de Sniper (Dota 2) sobre el esqueleto de Vindicta.
Cada hueso de Sniper copia el giro del de Vindicta con una diferencia FIJA, la misma en todos los clips (OFF). El juego mezcla direcciones y suma capas hueso por hueso (inclinarse, apuntar, disparar):
con diferencias fijas la cuenta da lo mismo que en Vindicta y el rifle apunta siempre igual que el arma de ella. Si algun clip se acomoda por su cuenta, al moverse el arma se retuerce."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sniper_map import *; import datamodel as dm
IN = 39.3701; CL = A_+'clips_glb/models/heroes_staging/hornet_v3/clips/'; IDLE, CALM = 'sniper_idle_aggressive', 'sniper_idle'
def ease(w): w = np.clip(w, 0, 1); return w*w*(3-2*w)
def rep(v, n): return np.repeat(np.asarray(v, float)[None], n, 0)
def ang(a, b): return 2*np.arccos(np.clip(np.abs((a*b).sum(-1)), 0, 1))
CHAIN = [n for n in (VI.names[i] for i in VI.order) if n in GB]   # padres antes que hijos
LOC = {n: (qrot(qinv(GB[UP[n]][1]), gb[n]-gb[UP[n]]), norm(qmul(qinv(GB[UP[n]][1]), GB[n][1]))) for n in CHAIN if UP.get(n) in GB}
def pose(anim, t):
    """giros del cuerpo de Dota; pel: cadera; g_q, g_p: rifle respecto de la mano derecha"""
    t = np.asarray(t, float); P, Q = G.fk(*G.sample(anim, t)); i = G.idx; de = lambda b: norm(qmul(Q[:, i[b]], qinv(BD[b][1]))); o = {'q_'+a: norm(qmul(de(b), GB[a][1])) for a, b in MAP.items()}
    o['q_spine_0'] = norm(qmul(slerp(de('root'), de('Spine_0'), np.full(len(t), .4)), GB['spine_0'][1])); h = de('wrist_R'); o['g_q'] = norm(qmul(qinv(h), de('WeaponRoot_0'))); o['g_p'] = qrot(qinv(h), P[:, i['WeaponRoot_0']]-P[:, i['wrist_R']])*K; o['pel'] = warp(P[:, i['root']]); return o
def mix(a, b, w):
    w = np.broadcast_to(np.asarray(w, float), (len(a['pel']),)); return {k: slerp(a[k], b[k], w) if a[k].shape[-1] == 4 else a[k]*(1-w[:, None])+b[k]*w[:, None] for k in a if k in b}
def ik(H, T_, kn, L1, L2, soft=.9):
    d = T_-H; r = np.linalg.norm(d, axis=1); q = r/(L1+L2); m = .995-soft; rc = (L1+L2)*np.where(q < soft, q, soft+m*np.tanh((q-soft)/m)); rc = np.maximum(rc, abs(L1-L2)+1e-3); u = d/np.maximum(r, 1e-6)[:, None]; a = (L1**2-L2**2+rc**2)/(2*rc); hg = np.sqrt(np.maximum(L1**2-a**2, 0)); w = kn-H; w = w-u*(w*u).sum(1, keepdims=True); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-6); return H+u*a[:, None]+w*hg[:, None], H+u*rc[:, None]
def qbt(u, v): u = u/np.linalg.norm(u, axis=1, keepdims=True); v = v/np.linalg.norm(v, axis=1, keepdims=True); return norm(np.concatenate([np.cross(u, v), 1+(u*v).sum(1, keepdims=True)], 1))
_l = lambda B, a, b, s: np.linalg.norm(B[f'{a}_{s}'][0]-B[f'{b}_{s}'][0]); LEGL = {k: (_l(B, 'leg_upper', 'leg_lower', 'L'), _l(B, 'leg_lower', 'ankle', 'L')) for k, B in (('n', GB), ('v', VB))}; ARML = {k: (_l(B, 'arm_upper', 'arm_lower', 'L'), _l(B, 'arm_lower', 'hand', 'L')) for k, B in (('n', GB), ('v', VB))}
RAT, ARAT = sum(LEGL['n'])/sum(LEGL['v']), sum(ARML['n'])/sum(ARML['v']); STEP, SPLAY = float(os.environ.get('STEP', 1.0)), .045   # largo del paso respecto del de Vindicta y cuanto se abren los pies (m)
AIR = 'hornet_fly|into_fly|select_fly|pose_ag2|airdash|air_melee|ladder|WallAttach|RopeClimb|wall_jump|leap|flight|in_air|jump|dash_air|zipline|lift|rope|mantle|wall_attach|knockdown|slide|ui_|sleep'   # aca los pies no pisan: las piernas copian el giro de las de Vindicta
_c = Glb(CL+'weapon_stand_idle.glb'); _PA, _QA = _c.fk(*_c.sample(None, [0.])); _wq = norm(qmul(qmul(_QA[0, _c.idx['weapon_bone']], qinv(VB['weapon_bone'][1])), GV))
OFF = {'arma': [-0.3, 10.5, -12.7, 15.5, 4.8, 61.0, -54.2, 20.4, 33.0, -39.7, -44.6, -36.5, -46.2, 25.5], 'calma': [-1.2, 9.1, 4.7, -5.1, -2.2, 10.2, 6.9, 13.9, 67.3, -17.1, -49.3, -46.4, -44.3, -39.1]}   # grados, de fit_offsets.py: giro y enderezado del torso, clavicula der, brazo der, antebrazo der, clavicula izq
for _k in OFF: OFF[_k] = [float(x) for x in os.environ['OFF_'+_k].split(',')] if 'OFF_'+_k in os.environ else OFF[_k]   # para probar otros
SP = ('spine_0', 'spine_1', 'spine_2', 'spine_3'); TWS = dict(zip(SP, (.15, .45, .8, 1.))); UPS = dict(zip(SP, (.3, .65, 1., 1.))); TILT = qrot(ax([0, 1, 0], 30.), np.array([1., 0, 0]))
def rv(v): v = np.asarray(v, float); a = np.linalg.norm(v); return ax(v/a, a) if a > 1e-9 else ONE
AWAY = np.array([float(x) for x in os.environ.get('AWAY', '-.05,0,.03').split(',')])   # al correr tranquilo, cuanto se separa la mano del cuerpo (m)
TIP = {'clavicle_R': 'arm_upper_R', 'arm_upper_R': 'arm_lower_R', 'arm_lower_R': 'hand_R', 'clavicle_L': 'arm_upper_L'}
def offs(p):
    """giros fijos sobre los ejes del reposo"""
    X = {b: qmul(ax([0, 1, 0], p[0]*TWS[b]), ax(TILT, -p[1]*UPS[b])) for b in SP}; X['neck_0'] = ax([0, 1, 0], p[0]*.45)
    for i, b in enumerate(('clavicle_R', 'arm_upper_R', 'arm_lower_R', 'clavicle_L')): v = np.asarray(p[2+3*i:5+3*i], float); d = gb[TIP[b]]-gb[b]; d = d/np.linalg.norm(d); X[b] = rv(v-d*(v@d))   # sin torcer el hueso sobre su eje
    return X
def right(b, X): return qmul(qmul(qinv(GB[b][1]), X[b]), GB[b][1])   # el mismo giro, puesto del lado del hueso
VGL = qrot(qinv(_QA[0, _c.idx['weapon_bone']]), _PA[0, _c.idx['lefthand_ik_target']]-_PA[0, _c.idx['weapon_bone']])   # donde agarra la izquierda en el arma de Vindicta
def tracks(clip, dur=None):
    c = Glb(clip); D0 = c.dur(); D = D0 if dur is None else dur; n = max(int(round(D*30))+1, 1); ts = np.linspace(0, D, n); T, R = c.sample(None, ts*(D0/D if D else 0)); return c, ts, T, R
def solve(c, ts, T, R, body=None, legs=False, spine=.45, air=False, up=None, lift=0, wings=0., lean=None, left=None, hold=None, shake=0., clamp=True, guard='arma', dodge=None, steady=0.):
    """T, R: pose de Vindicta. body: pose de Dota ya calculada, o None; legs: cadera y piernas de Vindicta; air: los pies no pisan; up: grados que se endereza la espalda (None: el de siempre); lift: sube el cuerpo (m);
    wings: apertura de las alas de la mochila (0 a 1); lean: inclinacion de las alas en grados (adelante, costado); left: fuerza la mano izquierda (1 rifle, 0 libre); shake: temblor de la mochila (m); clamp: que nada atraviese el piso; guard: que juego de giros fijos usa; dodge: aparta el rifle del cuerpo, por delante ('piso': y del piso; 'golpe': para el lado mas corto). Solo para clips a los que el juego no les suma el apuntado"""
    n = len(ts); Pp, Q = c.fk(T, R); ci = {k: v for k, v in c.idx.items() if k}; b = body; nl = b is None or legs; PN, QN = Pp.copy(), Q.copy(); RM = Pp[:, ci['root_motion']]; one = lambda v: np.broadcast_to(np.asarray(v, float), (n,))
    skip = {'root_motion', 'pelvis', 'weapon_bone', 'muzzle_fx', 'lefthand_ik_target', 'weaponHand_L', 'attachWorld', 'bell_0', 'bell_1', *FOL}; seq = [c.names[i] for i in c.order if c.names[i] in GB and c.names[i] not in skip]; LEG = ('leg_', 'ankle', 'ball'); H = {k: right(k, X_) for X_ in (offs([OFF[guard][0], OFF[guard][1] if up is None else up, *OFF[guard][2:]]),) for k in X_}
    def place(nm):
        i = ci[nm]; p = ci[UP[nm]]; l = LOC[nm]; PN[:, i] = PN[:, p]+qrot(QN[:, p], rep(l[0], n)); isleg = nm.startswith(LEG); k = 'q_'+nm
        if b is not None and k in b and not (legs and isleg): QN[:, i] = slerp(QN[:, p], b[k], np.full(n, spine)) if legs and nm == 'spine_0' else b[k]
        elif nm in MAP or nm == 'spine_0':
            QN[:, i] = norm(qmul(Q[:, i], rep(H[nm], n))) if nm in H else Q[:, i]
        else: QN[:, i] = qmul(QN[:, p], rep(l[1], n))
    pl = ci['pelvis']; h = Pp[:, pl]-RM
    if nl: PN[:, pl] = RM+np.stack([h[:, 0]*RAT, gb['ankle_L'][1]+(h[:, 1]-vb['ankle_L'][1])*RAT+lift, h[:, 2]*RAT+gb['pelvis'][2]-vb['pelvis'][2]*RAT], 1); QN[:, pl] = Q[:, pl]
    else: PN[:, pl] = RM+b['pel']; QN[:, pl] = b['q_pelvis']
    for nm in seq: place(nm)
    if nl and not air:   # los pies pisan donde y cuando pisa Vindicta, con un paso acorde a sus piernas
        for s in 'LR':
            a, k, f, bl = (ci[f'{x}_{s}'] for x in ('leg_upper', 'leg_lower', 'ankle', 'ball')); sg = 1 if s == 'L' else -1; g = Pp[:, f]-RM; low = np.clip(1-(g[:, 1]-vb['ankle_L'][1])/.5, 0, 1); tg = RM+np.stack([g[:, 0]*STEP+sg*SPLAY*low, gb['ankle_L'][1]+(g[:, 1]-vb['ankle_L'][1])*RAT, g[:, 2]*STEP+(gb['ankle_L'][2]-vb['ankle_L'][2]*STEP)*low], 1)
            kn = PN[:, a]+(Pp[:, k]-Pp[:, a])+qrot(qmul(Q[:, pl], qinv(VB['pelvis'][1])), rep([sg*.14, 0, .1], n)); K_, A_n = ik(PN[:, a], tg, kn, *LEGL['n']); QN[:, a] = qmul(qbt(PN[:, k]-PN[:, a], K_-PN[:, a]), QN[:, a]); PN[:, k] = K_; v2 = PN[:, k]+qrot(QN[:, k], rep(LOC['ankle_'+s][0], n)); QN[:, k] = qmul(qbt(v2-PN[:, k], A_n-K_), QN[:, k]); PN[:, f] = A_n; PN[:, bl] = PN[:, f]+qrot(QN[:, f], rep(LOC['ball_'+s][0], n))
    if clamp and (not nl or air):   # nada atraviesa el piso
        s3 = ci['spine_3']; bq = qmul(QN[:, s3], rep(qinv(GB['spine_3'][1]), n)); pk = np.min([(PN[:, s3]+qrot(bq, rep(p-gb['spine_3'], n)))[:, 1] for p in PACKP], 0)
        vl = np.minimum(np.min([Pp[:, ci[j], 1]-vb[j][1] for j in ('ball_L', 'ball_R', 'ankle_L', 'ankle_R')], 0)-RM[:, 1], 0) if air else 0.   # en el aire los pies de Vindicta bajan de la raiz: el tope baja con ellos, si no el cuerpo pega un tiron
        lo = RM[:, 1]+.012+vl-np.min([pk]+[PN[:, ci[j], 1]-m for j, m in (('ball_L', gb['ball_L'][1]), ('ball_R', gb['ball_L'][1]), ('ankle_L', gb['ankle_L'][1]-.03), ('ankle_R', gb['ankle_L'][1]-.03))], 0); PN[:, [pl]+[ci[x] for x in seq], 1] += np.maximum(0, lo)[:, None]
    # ---- rifle
    wi, hL, hR = ci['weapon_bone'], ci['hand_L'], ci['hand_R']; iv = lambda nm: rep(qinv(GB[nm][1]), n)
    if b is not None: hd = qmul(QN[:, hR], iv('hand_R')); GQ = norm(qmul(hd, b['g_q'])); GP = PN[:, hR]+qrot(hd, b['g_p'])   # de Dota: va en la mano, tal cual
    else:
        GQ = norm(qmul(qmul(Q[:, wi], rep(qinv(VB['weapon_bone'][1]), n)), rep(GV, n))); QN[:, hR] = norm(qmul(GQ, rep(qmul(GRIP['R'][1], GB['hand_R'][1]), n))); GP = PN[:, hR]-qrot(GQ, rep(GRIP['R'][0], n))   # apunta igual que el de Vindicta y va en la mano derecha
    def arm(s, tp, tq):   # lleva la muneca a tp con el giro tq (respecto del reposo)
        a, k, f = (ci[f'{x}_{s}'] for x in ('arm_upper', 'arm_lower', 'hand')); pole = PN[:, k]+qrot(QN[:, ci['spine_3']], qrot(qinv(GB['spine_3'][1]), np.array([.12 if s == 'L' else -.12, -.16, -.05]))[None].repeat(n, 0)); E_, H_ = ik(PN[:, a], tp, pole, *ARML['n'], soft=.96)
        QN[:, a] = qmul(qbt(PN[:, k]-PN[:, a], E_-PN[:, a]), QN[:, a]); PN[:, k] = E_; v2 = PN[:, k]+qrot(QN[:, k], rep(LOC['hand_'+s][0], n)); QN[:, k] = qmul(qbt(v2-E_, H_-E_), QN[:, k]); PN[:, f] = H_; QN[:, f] = norm(qmul(tq, rep(GB['hand_'+s][1], n)))
    def fingers(s, w):
        i = ci.get(f'finger_middle_meta_{s}')
        if i is not None: PN[:, i] = PN[:, ci['hand_'+s]]+qrot(QN[:, ci['hand_'+s]], rep(LOC[f'finger_middle_meta_{s}'][0], n)); QN[:, i] = qmul(QN[:, ci['hand_'+s]], rep(LOC[f'finger_middle_meta_{s}'][1], n))
        for f in FNG: f = f'{f}_{s}'; i, p = ci[f], ci[UP[f]]; PN[:, i] = PN[:, p]+qrot(QN[:, p], rep(LOC[f][0], n)); QN[:, i] = slerp(QN[:, i], norm(qmul(QN[:, ci['hand_'+s]], rep(FIST[f], n))), w)
    if b is None and steady and n > 2:   # el vaiven de la mano respecto del pecho, achicado: el brazo de Vindicta lo compensa con el codo y el de Sniper, mas bajo, no
        l = PN[:, hR]-PN[:, ci['spine_3']]; l = l.mean(0)+(l-l.mean(0))*(1-steady)+AWAY; arm('R', PN[:, ci['spine_3']]+l, qmul(QN[:, hR], iv('hand_R'))); GP = PN[:, hR]-qrot(GQ, rep(GRIP['R'][0], n))
    if b is None and dodge:
        from torso import push
        GP = GP+push(PN, QN, ci, GP, GQ, RM[:, 1] if 'piso' in dodge else None, 'golpe' not in dodge); arm('R', GP+qrot(GQ, rep(GRIP['R'][0], n)), qmul(GQ, rep(GRIP['R'][1], n))); GP = PN[:, hR]-qrot(GQ, rep(GRIP['R'][0], n))
    if b is None:
        fingers('R', np.ones(n)); r = np.linalg.norm(Pp[:, hL]-(Pp[:, wi]+qrot(Q[:, wi], rep(VGL, n))), axis=1); w = 1-ease((r-.10)/.15) if left is None else one(left); aL = ci['arm_upper_L']; free = PN[:, hL].copy()
        far = ease((r-.27)/.25); near = GP+qrot(GQ, rep(GRIP['L'][0], n)+qrot(qmul(qinv(GQ), Q[:, wi]), qrot(qinv(Q[:, wi]), Pp[:, hL]-Pp[:, wi])-VGL)*1.05)   # agarra; cerca del rifle se mueve respecto de el; lejos, queda como la de Vindicta
        tp = near*(1-far[:, None])+free*far[:, None]; grip = GP+qrot(GQ, rep(GRIP['L'][0], n)); tp = tp*(1-w[:, None])+grip*w[:, None]; tq = slerp(qmul(Q[:, hL], iv('hand_L')), qmul(GQ, rep(GRIP['L'][1], n)), w); arm('L', tp, tq); fingers('L', w)
    PN[:, wi] = GP; QN[:, wi] = qmul(GQ, rep(GB['weapon_bone'][1], n)); on = np.zeros(n) if b is not None else w
    if 'muzzle_fx' in ci: i = ci['muzzle_fx']; PN[:, i] = GP+qrot(GQ, rep(MUZ, n)); QN[:, i] = qmul(GQ, rep(GB['muzzle_fx'][1], n))   # no todos los clips la traen
    for x in ('lefthand_ik_target', 'weaponHand_L'):
        if x not in ci: continue
        i = ci[x]; PN[:, i] = PN[:, hL]*(1-on[:, None])+(GP+qrot(GQ, rep(GRIP['L'][0], n)))*on[:, None]; hq = slerp(QN[:, hL], norm(qmul(GQ, rep(qmul(GRIP['L'][1], GB['hand_L'][1]), n))), on); QN[:, i] = norm(qmul(hq, rep(qmul(qinv(_QA[0, _c.idx['hand_L']]), _QA[0, _c.idx[x]]), n)))
    # ---- mochila: alas y toberas
    ww, s3 = one(wings), ci['spine_3']; ln = np.zeros((n, 2)) if lean is None else np.broadcast_to(np.asarray(lean, float), (n, 2)); back = qmul(QN[:, s3], iv('spine_3')); sh = np.zeros((n, 3))
    if np.any(shake): t_ = ts*2*np.pi; per = max(ts[-1], 1e-6); f1, f2 = np.round(9*per)/per, np.round(13*per)/per; sh = np.stack([np.sin(t_*f1)*.5, np.sin(t_*f2+1.), np.cos(t_*f1+.6)*.6], 1)*shake*ww[:, None]
    for s in 'LR':
        i = ci[WING[s]]; sg = 1 if s == 'L' else -1; fl = np.sin(ts*2*np.pi*f2+(0 if s == 'L' else 1.1))*220*shake*ww if np.any(shake) else 0.; q = qmul(ax([1, 0, 0], ln[:, 0]), ax([0, 0, 1], ln[:, 1]-sg*(66*(1-ww)+fl))); PN[:, i] = PN[:, s3]+qrot(back, rep(gb[WING[s]]-gb['spine_3'], n)+sh); QN[:, i] = qmul(qmul(back, q), rep(GB[WING[s]][1], n))
    if hold: hold(ts, PN, QN, ci)
    for x, a in FOL.items():
        if x in ci: i, a = ci[x], ci[a]; PN[:, i] = PN[:, a]; QN[:, i] = qmul(qmul(QN[:, a], qinv(Q[:, a])), Q[:, i])
    TN, RN = T.copy(), R.copy()
    for i in c.order:
        p = c.par.get(i)
        if p is None: continue
        iq = qinv(QN[:, p]); TN[:, i] = qrot(iq, PN[:, i]-PN[:, p]); RN[:, i] = norm(qmul(iq, QN[:, i]))
    return c, ts, TN, RN, PN, QN
def run(clip, body=None, dur=None, **k): c, ts, T, R = tracks(clip, dur); return solve(c, ts, T, R, body=body(ts) if body else None, **k)
CY = np.array([-.5, -.5, -.5, .5])
def write_dmx(template, out, c, ts, TN, RN, check=False, old=False):
    d = dm.load(template); ch = {e.name.lower(): e for e in d.elements if e.type == 'DmeChannel'}; err = 0; miss = []
    for i, b in enumerate(c.names):
        if b in (None, 'root_motion') or i not in c.par or b.startswith('hornet'): continue
        k = b.lower()
        if k+'_p' not in ch: miss.append(b); continue
        t, r = TN[:, i]*IN, RN[:, i]
        if c.names[c.par[i]] == 'root_motion' and not old: t, r = qrot(CY, t), qmul(CY, r)
        r = r.copy()
        for j in range(1, len(r)):
            if r[j]@r[j-1] < 0: r[j] *= -1
        if check: l = ch[k+'_p']['log']['layers'][0]['values']; e1 = np.abs(np.array(list(l[0]))-t[0]).max(); l = ch[k+'_o']['log']['layers'][0]['values']; e2 = 1-abs(np.array(list(l[0]))@r[0]); err = max(err, e1, e2); continue
        for suf, v, cls in (('_p', t, dm.Vector3), ('_o', r, dm.Quaternion)): l = ch[k+suf]['log']['layers'][0]; l['times'] = dm.make_array([dm.Time(x) for x in ts], dm.Time); l['values'] = dm.make_array([cls(x.tolist()) for x in v], cls)
    if check: return err, miss
    for e in d.elements:
        if e.type == 'DmeChannelsClip' and len(ts) > 2 and float(e.get('frameRate') or 0) < 29: e['frameRate'] = 30.
        if e.type == 'DmeTimeFrame': e['duration'] = dm.Time(float(ts[-1]))
    d.write(out, 'binary', 9)
CV_ = _c.R[_c.idx['root_motion']]   # ejes del juego -> los nuestros
def tracks_dmx(f):
    """pistas de un .dmx, sobre el mismo esqueleto que usan los clips"""
    c = _c; d = dm.load(f); ch = {e.name.lower(): e for e in d.elements if e.type == 'DmeChannel'}; L = {}; D = 0.
    for i, b in enumerate(c.names):
        for suf in ('_p', '_o'):
            e = ch.get((b or '').lower()+suf)
            if b and e is not None and i in c.par: l = e['log']['layers'][0]; t = np.array([float(x) for x in l['times']]); x = np.array([list(q) for q in l['values']], float); L[i, suf] = (t, x); D = max(D, t[-1]) if len(t) else D
    n = max(int(round(D*30))+1, 1); ts = np.linspace(0, D, n); T, R = np.repeat(c.T[None], n, 0), np.repeat(c.R[None], n, 0)
    for (i, suf), (t, x) in L.items():
        if not len(t): continue
        k = np.clip(np.searchsorted(t, ts, 'right')-1, 0, max(len(t)-2, 0)); j = np.minimum(k+1, len(t)-1); w = np.clip((ts-t[k])/np.where(t[j] > t[k], t[j]-t[k], 1), 0, 1); root = c.names[i] == 'root_motion'   # la raiz lleva el giro de los ejes; lo que cuelga de ella ya esta en los nuestros
        if suf == '_p': y = (x[k]*(1-w[:, None])+x[j]*w[:, None]); T[:, i] = (qrot(rep(CV_, n), y) if root else y)/IN
        else: y = slerp(x[k], x[j], w); R[:, i] = qmul(rep(CV_, n), y) if root else y
    return c, ts, T, R
def menu(anim, t0=0., sec=1/30, yaw=52., at_=(-.62, 1.42, .0), legs='ability_flight_center', spd=.55):
    """Sniper flotando con la mochila abierta para la pantalla de seleccion: torso y rifle de Dota (anim), piernas de vuelo, girado hacia la camara y con la cadera en at_ (m)"""
    n = max(int(round(sec*30))+1, 1); ts = np.arange(n)/30.; f = Glb(CL+legs+'.glb'); D = f.dur(); T, R = f.sample(None, (ts*spd) % (D-1e-4)); da = G.dur(anim); b = pose(anim, (t0+ts*.8) % (da-1e-4)); per = 4.; w = 2*np.pi*ts/per
    c, _, _, _, PN, QN = solve(f, ts, T, R, body=b, legs=True, air=True, wings=1., spine=.8, shake=.004, clamp=False, lean=np.stack([5*np.sin(w), 0*w], 1)); i = f.idx; q = qmul(ax([0, 1, 0], yaw+2.5*np.sin(w*.5)), rep(ax([0, 0, 1], 0.), n)); pv = PN[:, i['pelvis']].copy(); to = np.asarray(at_)+np.stack([0*w, .035*np.sin(w), .02*np.sin(w*.5+.7)], 1)
    P, Q = PN.copy(), QN.copy(); rt = i['root_motion']
    for x, k in i.items():
        if k in f.par and x not in ('root_motion', 'attachWorld'): P[:, k] = to+qrot(q, PN[:, k]-pv); Q[:, k] = qmul(q, QN[:, k])
    T1, R1 = np.repeat(_c.T[None], n, 0), np.repeat(_c.R[None], n, 0); T1[:, _c.idx['root_motion']] = 0; R1[:, _c.idx['root_motion']] = ONE; P1, Q1 = _c.fk(T1, R1)
    for x, k in _c.idx.items():
        if x in i and x != 'root_motion' and k in _c.par: P1[:, k], Q1[:, k] = P[:, i[x]], Q[:, i[x]]
    for x, k in _c.idx.items():
        if x and x != 'root_motion' and k in _c.par and _c.names[_c.par[k]] in i: y = qinv(Q1[:, _c.par[k]]); T1[:, k] = qrot(y, P1[:, k]-P1[:, _c.par[k]]); R1[:, k] = norm(qmul(y, Q1[:, k]))
    return _c, ts, T1, R1, P1, Q1
