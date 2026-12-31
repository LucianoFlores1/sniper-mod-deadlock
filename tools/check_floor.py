"""Altura minima de la punta del rifle (y de la culata) sobre el piso, clip por clip y con la inclinacion sumada.  check_floor.py [filtro]"""
from sim_move import *
def job_(k):
    c, ts, TN, RN, PN, QN = convert(k); i = c.idx; n = len(ts); w = qmul(QN[:, i['weapon_bone']], rep(qinv(GB['weapon_bone'][1]), n)); h = lambda z: (PN[:, i['weapon_bone']]+qrot(w, rep([0, 0, z], n)))[:, 1]-PN[:, i['root_motion'], 1]; return k, h(1.29).min()-.08, h(-.9).min()
if __name__ == '__main__':
    f = sys.argv[1] if len(sys.argv) > 1 else 'run|walk|idle|turn|dash_ground|reload|cast|throw|parry|melee_[hqs]|shopping'
    with ProcessPoolExecutor(6) as ex: R_ = [r for r in ex.map(job_, [k for k in ALL if k not in ADDS and re.search(f, k)], chunksize=3)]
    bad = [(k, a, b) for k, a, b in R_ if min(a, b) < 0]; print(len(R_), 'clips; se clavan en el piso:', len(bad), ' '.join(f'{k}:{min(a, b)*100:.0f}cm' for k, a, b in bad)); print('mas bajo fuera de combate', min((a, k) for k, a, b in R_ if 'out_of' in k) if any('out_of' in r[0] for r in R_) else '')
