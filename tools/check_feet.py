"""Pies al correr, ya combinados como en el juego: patinada (velocidad del pie apoyado contra la de Vindicta), pierna que no llega a su guia y altura.  check_feet.py"""
from sim_move import *
if __name__ == '__main__':
    F = ('weapon_run', 'out_of_combat_run', 'weapon_crouch_run', 'item_run'); L = ['loco_lean_'+x for x in ('forward', 'back', 'left', 'right')]
    with ProcessPoolExecutor(6) as ex: C = {k: (v, s) for k, v, s in ex.map(load, [f'{f}_{d}' for f in F for d in D8]+L)}
    print('largo de pierna', round(RAT, 2), 'paso', STEP)
    for f in F:
        sl, need, low, sk = [], [], [], []
        for d in D8:
            x, y = XY[d]; B = [(f'{f}_{d}', 1.)]; A = [('loco_lean_'+('forward' if y > 0 else 'back'), None, abs(y)), ('loco_lean_'+('left' if x > 0 else 'right'), None, abs(x))]; o = []
            for w in (0, 1):
                c, P, Q = compose(C, w, B, A); i = c.idx; v = {}
                for s in 'LR':
                    t = P[:, i[f'leg_{s}_IKTARGET']]-P[:, i['root_motion']]; hip = P[:, i[f'leg_upper_{s}']]-P[:, i['root_motion']]; full = sum(LEGL['v' if w == 0 else 'n']); v[s] = (t, np.linalg.norm(t-hip, axis=1)/full, np.linalg.norm(P[:, i[f'ankle_{s}']]-P[:, i[f'leg_{s}_IKTARGET']], axis=1))
                o.append(v)
            for s in 'LR':
                tv, tn = o[0][s][0], o[1][s][0]; h = tv[:, 1]-tv[:, 1].min(); g = (h < .05) & (np.roll(h, -1) < .05); dv = np.linalg.norm((np.roll(tv, -1, 0)-tv)[g][:, [0, 2]], axis=1); dn = np.linalg.norm((np.roll(tn, -1, 0)-tn)[g][:, [0, 2]], axis=1)
                if g.any(): sl.append(np.median(dn)/max(np.median(dv), 1e-6))
                need.append((o[0][s][1].max(), o[1][s][1].max())); sk.append((o[0][s][2].max(), o[1][s][2].max())); low.append(tn[:, 1].min()-gb['ankle_L'][1])
        need, sk = np.array(need), np.array(sk); print(f'{f:18s} pie apoyado va a {np.mean(sl)*100:.0f} % de la velocidad de Vindicta (min {np.min(sl)*100:.0f}) | pierna estirada: Vindicta {need[:, 0].max()*100:.0f} %, Sniper {np.median(need[:, 1])*100:.0f} tipico, {need[:, 1].max()*100:.0f} max | el juego corrige el pie: Vindicta {sk[:, 0].max()*100:.0f} cm, Sniper {sk[:, 1].max()*100:.0f} cm | mas bajo que el piso {min(low)*100:.1f} cm')
