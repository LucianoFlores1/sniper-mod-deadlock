"""Cuanto del rifle queda metido en el torso, en poses ya combinadas como en el juego.  check_inside.py [clips...]"""
from sim_move import *; from torso import AXIS, SEG, LV, EL, ZS, depth
def inside(c, P, Q):
    """para cada cuadro, largo (m) del eje del rifle que cae adentro del torso (elipses al 85 %)"""
    i = c.idx; w = qmul(Q[:, i['weapon_bone']], rep(qinv(GB['weapon_bone'][1]), len(P))); return (depth(P, Q, i, P[:, i['weapon_bone']], w, AXIS) > 0).sum(1)*SEG
def rostro(c, P, Q):
    i = c.idx; w = qmul(Q[:, i['weapon_bone']], rep(qinv(GB['weapon_bone'][1]), len(P))); a, b = (depth(P, Q, i, P[:, i['weapon_bone']], w, AXIS, head=h) for h in (True, False)); return (a > b).sum(1)*SEG   # lo que pasa por la cabeza
if __name__ == '__main__':
    print('torso', [(round(float(h), 2), e[1].round(2).tolist()) for h, e in list(zip(LV, EL))[::3]], 'rifle z', ZS[[0, -1]].round(2), 'manos', GRIP['R'][0][2].round(2), GRIP['L'][0][2].round(2))
    K = sys.argv[1:] or [f'{f}_{d}' for f in ('weapon_run', 'out_of_combat_run', 'weapon_crouch_run', 'ability_flight', 'item_run') for d in D8]+['weapon_stand_idle', 'weapon_crouch_idle', 'out_of_combat_stand_idle', 'out_of_combat_crouch_idle', 'item_stand_idle', 'ability_flight_center']
    with ProcessPoolExecutor(6) as ex: C = {k: (v, s) for k, v, s in ex.map(load, K)}
    fam = {}
    for k in K: c, T, R = C[k][1]; P, Q = c.fk(T, R); v = inside(c, P, Q); fam.setdefault(re.sub('_(n|ne|e|se|s|sw|w|nw)$', '', k), []).append((v.mean(), v.max()))
    for f, v in fam.items(): v = np.array(v)*100; print(f'{f:28s} rifle dentro del torso: medio {v[:, 0].mean():.0f} cm, max {v[:, 1].max():.0f} cm')
