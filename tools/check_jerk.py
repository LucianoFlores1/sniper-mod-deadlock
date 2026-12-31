"""Tirones en los clips sueltos: cuanto gira el rifle y cuanto se mueve la mano derecha de un cuadro al siguiente, contra Vindicta, y si los que repiten cierran bien.  check_jerk.py"""
from sim_move import *
def job(k):
    g = Glb(CL+k+'.glb'); c, ts, TN, RN, PN, QN = convert(k)
    if len(ts) < 3: return k, 0, 0, 0, 0, 0
    P, Q = g.fk(*g.sample(None, ts)); r = [rifle(0, g, Q), rifle(1, c, QN)]; a = [ang(qmul(qinv(x[:-1]), x[1:])) for x in r]
    h = [p[:, i['hand_R']]-p[:, i['root_motion']] for p, i in ((P, g.idx), (PN, c.idx))]; m = [np.linalg.norm(np.diff(x, axis=0), axis=1)*100 for x in h]; loop = re.search('loop|run|idle', k)
    return k, a[0].max(), a[1].max(), m[0].max(), m[1].max(), max(0, ang(qmul(qinv(r[1][0]), r[1][-1]))-ang(qmul(qinv(r[0][0]), r[0][-1]))) if loop else 0
if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex: R_ = list(ex.map(job, [k for k in ALL if k not in ADDS], chunksize=3))
    J = sorted((r for r in R_ if r[2] > r[1]+8 or r[4] > r[3]+8), key=lambda r: r[1]-r[2]); print(len(R_), 'clips; con mas tiron que Vindicta:', len(J))
    for k, a, b, m, n, _ in J: print(f'   {k:34s} rifle {a:.0f} -> {b:.0f} grados por cuadro | mano {m:.0f} -> {n:.0f} cm')
    print('no cierran:', [(k, round(l)) for k, *_, l in R_ if l > 3])
