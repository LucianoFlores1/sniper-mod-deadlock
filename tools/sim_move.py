"""Simula lo que hace el juego al moverse (corrida en 8 direcciones + inclinacion + apuntado + disparo + mano izquierda enganchada al arma) y compara el rifle de Sniper con el arma de Vindicta.
sim_move.py [-v]   (devuelve error si algo se pasa del limite)"""
import re, sys
from concurrent.futures import ProcessPoolExecutor
from build_clips import *
D8 = 'n ne e se s sw w nw'.split(); XY = {'n': (0, 1), 'ne': (.7, .7), 'e': (1, 0), 'se': (.7, -.7), 's': (0, -1), 'sw': (-.7, -.7), 'w': (-1, 0), 'nw': (-.7, .7)}
ang = lambda q: np.degrees(2*np.arccos(np.clip(np.abs(q[..., 3]), 0, 1)))
N = 24; U = np.linspace(0, 1, N, endpoint=False)
def at(T, R, u):   # muestrea por fase
    n = len(T); x = np.clip(np.asarray(u, float), 0, 1)*(n-1); i = np.minimum(x.astype(int), max(n-2, 0)); j = np.minimum(i+1, n-1); f = x-i; return T[i]*(1-f)[:, None, None]+T[j]*f[:, None, None], mixq(R[i], R[j], f[:, None])
def mixq(a, b, w): b = np.where((a*b).sum(-1, keepdims=True) < 0, -b, b); return norm(a*(1-np.asarray(w)[..., None])+b*np.asarray(w)[..., None])
def load(k):
    g = Glb(CL+k+'.glb')
    if k in ADDS:
        D = g.dur(); n = max(int(round(D*30))+1, 1); TA, RA = g.sample(None, np.linspace(0, D, n)); b = Glb(CL+based(k)+'.glb'); m = len(b.names); T = np.zeros((n, m, 3)); R = np.tile([0., 0, 0, 1], (n, m, 1))
        for i, x in enumerate(b.names):
            j = g.idx.get(x)
            if j is not None and x and not x.startswith('hornet') and i in b.par: T[:, i], R[:, i] = TA[:, j], RA[:, j]
        c, ts, T0, R0, dT, dR = additive(k); return k, (b, T, R), (c, dT, dR)
    c, ts, TN, RN, PN, QN = convert(k); return k, (g, *g.sample(None, ts)), (c, TN, RN)
def hold_left(c, P, Q):   # el juego lleva la mano a su guia (nodo arm_L_IK): cuanto la mueve y cuanto le falta para llegar
    i = c.idx; a, k, f, t = (i[x] for x in ('arm_upper_L', 'arm_lower_L', 'hand_L', 'weaponHand_L')); gap = np.linalg.norm(P[:, f]-P[:, t], axis=1); return gap, np.maximum(np.linalg.norm(P[:, t]-P[:, a], axis=1)-np.linalg.norm(P[:, k]-P[:, a], axis=1)-np.linalg.norm(P[:, f]-P[:, k], axis=1), 0)
def rifle(who, c, Q): w = c.idx['weapon_bone']; n = len(Q); return norm(qmul(qmul(Q[:, w], rep(qinv((VB if who == 0 else GB)['weapon_bone'][1]), n)), rep(GV, n) if who == 0 else rep([0., 0, 0, 1], n)))
def compose(C, who, base, layers):
    """base: [(clip, peso)...]  layers: [(clip, fase, peso)...]"""
    c = C[base[0][0]][who][0]; T = R = None; tot = 0
    for k, w in base: _, t, r = C[k][who]; t, r = at(t, r, U); tot += w; T, R = (t, r) if T is None else (T+(t-T)*w/tot, mixq(R, r, np.full(R.shape[:2], w/tot)))
    for k, u, w in layers:
        _, t, r = C[k][who]; t, r = at(t, r, U if u is None else np.full(N, u)); T = T+t*w; R = norm(qmul(R, mixq(np.tile([0., 0, 0, 1], R.shape[:2]+(1,)), r, np.full(R.shape[:2], w))))
    P, Q = c.fk(T, R); return c, P, Q
def cases():
    for fam, aim in (('weapon_run', 'aim_weapon_idle'), ('weapon_crouch_run', 'aim_weapon_idle'), ('out_of_combat_run', 'aim_out_of_combat_idle'), ('ability_flight', 'aim_ability_flight')):
        for a, b, w in [(d, d, 0) for d in D8]+[(D8[i], D8[(i+1) % 8], .5) for i in range(8)]:
            B = [(f'{fam}_{a}', 1-w)]+([(f'{fam}_{b}', w)] if w else []); x, y = np.array(XY[a])*(1-w)+np.array(XY[b])*w
            lean = [] if fam == 'ability_flight' else [('loco_lean_'+('forward' if y > 0 else 'back'), None, abs(y)), ('loco_lean_'+('left' if x > 0 else 'right'), None, abs(x))]
            for pn, p in (('', 0), ('_up', .4), ('_down', .4)):
                for h in (0., .25, .5, .75, 1.):
                    cen = aim if fam == 'out_of_combat_run' else aim+'_center'; A = [(cen, h, 1-p)]+([(aim+pn, h, p)] if p else [])
                    yield f'{fam} {a}{"-"+b if w else ""} mira{pn or "_centro"} rumbo {h:.2f}', fam, B, lean+A+([('shoot_idle', None, 1.)] if fam != 'out_of_combat_run' else [])
if __name__ == '__main__':
    X = list(cases()); need = sorted({k for _, _, B, L in X for k, *_ in B+L}); out = {}
    with ProcessPoolExecutor(6) as ex: C = {k: (v, s) for k, v, s in ex.map(load, need)}
    for nm, fam, B, L in X:
        r = []
        for who in (0, 1): c, P, Q = compose(C, who, B, L); r.append((rifle(who, c, Q), *hold_left(c, P, Q), P[:, c.idx['weapon_bone']]-P[:, c.idx['root_motion']]))
        f = [qrot(x[0], rep([0, 0, 1.], N)) for x in r]; e = np.degrees(np.arccos(np.clip((f[0]*f[1]).sum(1), -1, 1))); jit = [ang(qmul(qinv(x[0]), np.roll(x[0], -1, 0))).max() for x in r]
        out.setdefault(fam, []).append((e.max(), ang(qmul(qinv(r[0][0]), r[1][0])).max(), r[0][1].max(), r[1][1].max(), r[1][2].max(), jit[0], jit[1], r[0][2].max(), nm))
    bad = 0   # fuera de combate no se apunta y la inclinacion (loco_lean_*) es la misma capa para las dos posturas: solo puede calzar exacta con la de combate, por eso ahi se tolera mas
    for fam, v in out.items():
        a = np.array([x[:8] for x in v], float); print(f'{fam:20s} {len(v)} casos | punteria del rifle contra Vindicta: tipico {np.median(a[:, 0]):.0f} max {a[:, 0].max():.0f} grados | giro total max {a[:, 1].max():.0f} | el juego mueve la mano izq: Vindicta {a[:, 2].max()*100:.0f} cm, Sniper {np.median(a[:, 3])*100:.0f} tipico, {a[:, 3].max()*100:.0f} max | le falta para llegar: Vindicta {a[:, 7].max()*100:.0f} cm, Sniper {np.percentile(a[:, 4], 95)*100:.0f} (95 %), {a[:, 4].max()*100:.0f} max | tiron por cuadro {a[:, 5].max():.0f} / {a[:, 6].max():.0f}')
        for x in sorted(v, key=lambda x: -x[0])[:3 if '-v' in sys.argv else 1]: print('      peor:', x[8], f'{x[0]:.0f} grados')
        bad += (a[:, 0].max() > (20 if fam == 'out_of_combat_run' else 3))+(a[:, 6].max() > a[:, 5].max()+3)+(np.percentile(a[:, 4], 95) > .06)
    sys.exit(bool(bad))
