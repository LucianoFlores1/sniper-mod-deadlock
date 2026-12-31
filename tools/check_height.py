"""Altura de la cabeza y de los hombros en cada postura, comparada con la de Vindicta.  check_height.py [clip ...]"""
import sys; from build_clips import *
KS = 'weapon_stand_idle weapon_crouch_idle weapon_run_n weapon_run_s weapon_run_e out_of_combat_stand_idle out_of_combat_run_n out_of_combat_crouch_idle ability_flight_center ability_flight_n zipline_attached_loop ui_hero_pose'.split()
if __name__ == '__main__':
    r = []
    for k in sys.argv[1:] or KS:
        if not os.path.exists(CL+k+'.glb'): print('no esta', k); continue
        g = Glb(CL+k+'.glb'); t = np.linspace(0, g.dur(), 12); A = g.fk(*g.sample(None, t))[0]; c, ts, T, R, PN, QN = convert(k); j = ci = c.idx; h = PN[:, j['head'], 1].mean(); a = A[:, g.idx['head'], 1].mean(); s = PN[:, j['spine_3'], 1].mean(); b = A[:, g.idx['spine_3'], 1].mean(); r.append(h/a)
        print(f'{k:28s} cabeza {h:.2f} de {a:.2f} = {h/a*100:3.0f} %   pecho {s:.2f} de {b:.2f} = {s/b*100:3.0f} %   cadera {PN[:, j["pelvis"], 1].mean():.2f} de {A[:, g.idx["pelvis"], 1].mean():.2f}')
    print('K', K, 'promedio de cabeza %.0f %%' % (np.mean(r)*100))
