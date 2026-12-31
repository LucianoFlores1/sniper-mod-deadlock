"""Busca los giros fijos (uno por hueso, iguales en todos los clips) que llevan la guardia de Vindicta al cuerpo de Sniper: culata en el hombro, mano izquierda al alcance y cara despejada.
Al ser fijos, las mezclas y las capas que suma el juego dan lo mismo que en Vindicta.  fit_offsets.py  -> imprime OFF para sniper_map.py"""
from sim_move import *; from torso import LV, EL, H0, H1, AXIS, depth
CALM = os.environ.get('FAM') == 'calma'; AX8 = AXIS[AXIS[:, 2] < .75][::3]   # torso y eje del rifle, de la culata a la mano izquierda
B = SP+('neck_0', 'head')+tuple(f'{b}_{s}' for s in 'LR' for b in ('clavicle', 'arm_upper', 'arm_lower'))
def body(Q, ci, X):
    n = len(Q); PN, QN = {}, {}
    for b in B: q = Q[:, ci[b]]; QN[b] = norm(qmul(q, rep(qmul(qmul(qinv(GB[b][1]), X[b]), GB[b][1]), n))) if b in X else q
    PN['spine_0'] = np.zeros((n, 3))
    for b in B[1:]: p = UP[b]; PN[b] = PN[p]+qrot(QN[p], rep(LOC[b][0], n))
    GQ = rifle(0, _C, Q); hR = PN['arm_lower_R']+qrot(QN['arm_lower_R'], rep(LOC['hand_R'][0], n)); return PN, QN, GQ, hR-qrot(GQ, rep(GRIP['R'][0], n)), hR
TGT = -SHO-np.array([.07, 0, .09]); REACH = sum(ARML['n'])*.94
ARMN = sum(ARML['n']); _fa = lambda d: d/np.linalg.norm(d); FA0 = qrot(qinv(GRIP['R'][1]), np.array([0, 0, 1.]))
def sink(PN, QN, GQ, GP): return depth(PN, QN, None, GP, GQ, AX8, 1.1, soft=True)*.35   # cuanto se mete el rifle en el cuerpo, punto por punto (m)
def terms(p):
    PN, QN, GQ, GP, hR = body(QA, _C.idx, offs(p)); e = qrot(qinv(GQ), GP-PN['arm_upper_R'])-TGT; r = np.linalg.norm(GP+qrot(GQ, rep(GRIP['L'][0], len(GP)))-PN['arm_upper_L'], axis=1); u = qrot(GQ, rep([1., 0, 0], len(GP))); face = ((PN['head']-GP)*u).sum(1)
    fd = hR-PN['arm_lower_R']; fd /= np.linalg.norm(fd, axis=1, keepdims=True); hq = qmul(GQ, rep(GRIP['R'][1], len(GP))); rest = _fa(gb['hand_R']-gb['arm_lower_R']); wr = np.degrees(np.arccos(np.clip((fd*qrot(hq, rep(rest, len(GP)))).sum(1), -1, 1))); up = PN['neck_0']-PN['spine_2']; up /= np.linalg.norm(up, axis=1, keepdims=True); el = ((PN['arm_lower_R']-PN['arm_upper_R'])*up).sum(1)
    if CALM: el = np.maximum(PN['arm_lower_R'][:, 1]-PN['arm_upper_R'][:, 1]+.22, hR[:, 1]-PN['arm_upper_R'][:, 1]+float(os.environ.get('HD', .55)))-.12   # tranquilo: codo abajo y mano a la cadera, contra el piso
    return e, r, face, wr, sink(PN, QN, GQ, GP), el
def cost(p):
    e, r, f, wr, sk, el = terms(p); w = WG[:, None]; return np.concatenate([(e*w*AIMING[:, None]*[1., 1., .7]*float(os.environ.get('BW', .6))).ravel(), (sk*w*float(os.environ.get('SW', 2))).ravel(), np.sqrt(WG)*np.maximum(r-REACH, 0)*float(os.environ.get('RW', 8)), WG*AIMING*np.maximum(.14-f, 0)*2, WG*np.maximum(wr-40, 0)/45*float(os.environ.get('MW', .4)), WG*np.maximum(el+.12, 0)*float(os.environ.get('EW', 1)), REG*(np.asarray(p)-PRE)*np.sqrt(len(WG))])
_r = [float(x) for x in os.environ.get('REG', '1,.3,.25,.1,.1,.2').split(',')]; JUMP = ['jump_ground', 'jump_catapult', 'in_air_loop_apex', 'in_air_loop_down', 'dash_air_forward', 'dash_air_back', 'dash_air_left', 'dash_air_right', 'slide_loop']; REG = np.array([_r[0], _r[1]]+[_r[2]]*3+[_r[3]]*3+[_r[4]]*3+[_r[5]]*3)/100
PRE = np.array([float(os.environ.get('TAU', 0)), 10.]+[0.]*12)
def fit(p, it=25):
    p = np.array(p, float); lam = 1e-3; c = cost(p); best = (c**2).sum()
    for _ in range(it):
        J = np.stack([(cost(p+h)-c)/1. for h in np.eye(len(p))], 1); A = J.T@J
        while lam < 1e6:
            q = p-np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-9), J.T@c); cq = cost(q); v = (cq**2).sum()
            if v < best: gain = best-v; p, c, best = q, cq, v; lam /= 4; break
            lam *= 4
        else: break
        if gain < 1e-7*best: break
    return p, best
def report(p, nm):
    e, r, f, wr, sk, el = terms(p); sk = (sk > .03).sum(1)*(AX8[1, 2]-AX8[0, 2]); m = np.linalg.norm(e, axis=1)*100
    for g in ('quieto', 'corre', 'agachado', 'vuela', 'salta', 'tranquilo'):
        s = GR == g
        if s.any(): print(f'   {nm} {g:9s} rifle en el torso {np.median(sk[s])*100:.0f} cm (max {sk[s].max()*100:.0f}) | codo {np.median(el[s])*100:+.0f} cm del hombro (max {el[s].max()*100:+.0f}) | culata a {np.median(m[s]):.0f} cm (max {m[s].max():.0f}) | brazo izq estirado {np.median(r[s])/sum(ARML["n"])*100:.0f} % (max {r[s].max()/sum(ARML["n"])*100:.0f}) | cara sobre el rifle {np.median(f[s])*100:.0f} cm (min {f[s].min()*100:.0f}) | no llega en {(r[s] > ARMN).mean()*100:.0f} % de las poses | muneca {np.median(wr[s]):.0f} (max {wr[s].max():.0f})')
if __name__ == '__main__':
    L = {}; need = ['weapon_stand_idle', 'weapon_crouch_idle']+[f'{f}_{d}' for f in ('weapon_run', 'weapon_crouch_run', 'ability_flight', 'out_of_combat_run') for d in D8]+['ability_flight_center', 'out_of_combat_crouch_idle', *JUMP]+[f'{a}_{x}' for a in ('aim_weapon_idle', 'aim_ability_flight') for x in ('center', 'up', 'down')]+['aim_out_of_combat_idle'+x for x in ('', '_up', '_down')]
    for k in need:
        g = Glb(CL+k+'.glb')
        if k in ADDS:
            D = g.dur(); n = max(int(round(D*30))+1, 1); TA, RA = g.sample(None, np.linspace(0, D, n)); b = Glb(CL+based(k)+'.glb'); m = len(b.names); T = np.zeros((n, m, 3)); R = np.tile([0., 0, 0, 1], (n, m, 1))
            for i, x in enumerate(b.names):
                j = g.idx.get(x)
                if j is not None and x and not x.startswith('hornet') and i in b.par: T[:, i], R[:, i] = TA[:, j], RA[:, j]
            L[k] = ((b, T, R),)
        else: n = max(int(round(g.dur()*30))+1, 2); L[k] = ((g, *g.sample(None, np.linspace(0, g.dur(), n))),)
    _C = L['weapon_stand_idle'][0][0]; QA, WG, GR = [], [], []
    for k in need[:-9]:
        if ('out_of' in k) != (os.environ.get('FAM', 'arma') == 'calma'): continue
        ooc = 'out_of' in k; a = 'aim_ability_flight' if 'flight' in k else 'aim_out_of_combat_idle' if ooc else 'aim_weapon_idle'; g = 'tranquilo' if ooc else 'salta' if k in JUMP else 'vuela' if 'flight' in k else 'agachado' if 'crouch' in k else 'corre' if 'run' in k else 'quieto'
        for h, wh in ((0., .35), (.25, .7), (.5, 1.), (.75, .7), (1., .35)):
            for x, pw, wp in (('center', 0, 1.), ('up', .5, .6), ('down', .5, .6)):
                c, P, Q = compose(L, 0, [(k, 1.)], [(a+('' if ooc else '_center'), h, 1-pw)]+([(f'{a}_{x}', h, pw)] if pw else [])); s = slice(0, N, 6); QA.append(np.stack([Q[s, c.idx[_C.names[i]]] if _C.names[i] in c.idx else Q[s, 0] for i in range(len(_C.names))], 1)); WG += [wh*wp*(3. if g == 'quieto' and 'crouch' not in k else 1.)]*4; GR += [g]*4
    QA, WG, GR = np.concatenate(QA), np.array(WG), np.array(GR); AIMING = (GR != 'tranquilo')*1.; print(len(QA), 'poses combinadas'); z = PRE.copy(); p, v = fit(z); report(p, 'ajustado'); np.set_printoptions(precision=1, suppress=True, linewidth=200); print('OFF =', p.round(1).tolist(), 'costo', round(v, 2))
