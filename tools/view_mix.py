"""Mira a Sniper como lo arma el juego al moverse: corrida (mezcla de dos direcciones) + inclinacion + apuntado + disparo + mano izquierda y pies llevados a sus guias.
blender -b --factory-startup --python view_mix.py -- salida.png familia:dirA:dirB:mezcla:altura:rumbo:fase ...   altura -1..1 (1 = todo arriba), rumbo 0..1 (.5 = al frente). familia weapon_run, weapon_crouch_run, out_of_combat_run, ability_flight; 'quieto:clip:::altura:rumbo:fase' para uno solo"""
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
from view_sn import *; import sim_move as M
def limb(P, Q, i, a, k, f, t):   # dos huesos hasta la guia, sin cambiar el plano del codo
    A, K_, F_, G_ = (P[:, i[x]] for x in (a, k, f, t)); L1, L2 = np.linalg.norm(K_-A, axis=1), np.linalg.norm(F_-K_, axis=1); d = G_-A; r = np.linalg.norm(d, axis=1); u = d/r[:, None]; rc = np.clip(r, abs(L1-L2)+1e-4, (L1+L2)*.9999); turn = qbt(F_-A, d); w = qrot(turn, K_-A); w = w-u*(w*u).sum(1, keepdims=True); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-6)
    x = (L1**2-L2**2+rc**2)/(2*rc); E_ = A+u*x[:, None]+w*np.sqrt(np.maximum(L1**2-x**2, 0))[:, None]; H_n = A+u*rc[:, None]; return E_, H_n
def finish_pose(c, P, Q, feet):
    i = c.idx; T, R = [np.zeros_like(P), np.zeros_like(Q)]
    for j in c.order:
        p = c.par.get(j)
        if p is None: T[:, j], R[:, j] = P[:, j], Q[:, j]; continue
        iq = qinv(Q[:, p]); T[:, j], R[:, j] = qrot(iq, P[:, j]-P[:, p]), norm(qmul(iq, Q[:, j]))
    for a, k, f, t in [('arm_upper_L', 'arm_lower_L', 'hand_L', 'weaponHand_L')]+([(f'leg_upper_{s}', f'leg_lower_{s}', f'ankle_{s}', f'leg_{s}_IKTARGET') for s in 'LR'] if feet else []):
        E_, H_n = limb(P, Q, i, a, k, f, t); qa = norm(qmul(qbt(P[:, i[k]]-P[:, i[a]], E_-P[:, i[a]]), Q[:, i[a]])); v = qrot(qa, T[:, i[k]]); k1 = P[:, i[a]]+v; qk0 = qmul(qa, R[:, i[k]]); qk = norm(qmul(qbt(qrot(qk0, T[:, i[f]]), H_n-k1), qk0)); R[:, i[a]] = norm(qmul(qinv(Q[:, c.par[i[a]]]), qa)); R[:, i[k]] = norm(qmul(qinv(qa), qk)); R[:, i[f]] = norm(qmul(qinv(qk), Q[:, i[t]]))
    return c.fk(T, R)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; S, need = [], set()
    for q in a[1:]:
        f, d, e, w, p, h, u = q.split(':'); w, p, h, u = float(w or 0), float(p or 0), float(h or .5), float(u or 0)
        if f == 'quieto': B, x, y, fam = [(d, 1.)], 0, 0, d
        else: B = [(f'{f}_{d}', 1-w)]+([(f'{f}_{e}', w)] if w else []); x, y = np.array(M.XY[d])*(1-w)+(np.array(M.XY[e])*w if w else 0); fam = f
        fly = 'flight' in fam; ooc = 'out_of' in fam; aim = 'aim_ability_flight' if fly else 'aim_out_of_combat_idle' if ooc else 'aim_item_idle' if 'item' in fam else 'aim_weapon_idle'; L = [] if fly or f == 'quieto' else [('loco_lean_'+('forward' if y > 0 else 'back'), None, abs(y)), ('loco_lean_'+('left' if x > 0 else 'right'), None, abs(x))]
        L += [(aim if ooc else aim+'_center', h, 1-abs(p))]+([(aim+('_up' if p > 0 else '_down'), h, abs(p))] if p else []); S.append((B, L, u, not fly)); need |= {k for k, _ in B}|{k for k, *_ in L}
    C = {k: M.load(k)[1:] for k in need}; O = []
    for B, L, u, feet in S: c, P, Q = M.compose(C, 1, B, L); P, Q = finish_pose(c, P, Q, feet); O.append(cell(P, Q, c.idx, int(u*(M.N-1))))
    grid(a[0], O, E.get('CAM', 'tresd'), float(E.get('D', 4.2)), float(E.get('Y', 1.1)), float(E.get('HT', 1.8)), cols=int(E.get('COLS', 6)), W=int(E.get('W', 330)), H=int(E.get('W', 330)))
