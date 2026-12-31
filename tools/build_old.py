"""Convierte las animaciones viejas que Vindicta trae dentro del modelo (la pantalla de seleccion usa una). Va antes que build_model.py.  build_old.py <F:/wr-toolchain>"""
from build_clips import *
SRC = DEC+M_[:-1]; AD = f'{sys.argv[1]}/content/dota_addons/{ADDON}/{M_[:-1]}'
def old_job(a):
    n, f = a; src, dst = f'{SRC}/{f}', f'{AD}/{f}'
    if n == 'ui_hero_pose_ag2': c, ts, T, R, _, _ = menu('sniper_portrait', sec=90., yaw=26, at_=(-.62, 1.45, .12)); write_dmx(src, dst, c, ts, T, R, old=True); return n, 'seleccion'   # pantalla de seleccion
    c, ts, T, R = tracks_dmx(src); P_, _ = c.fk(T, R); i = c.idx; h = (P_[:, i['head'], 1]-P_[:, i['root_motion'], 1]).max()
    if n in ('ref', 'bindpose') or h < .5:   # reposo, o las que se suman a otra: el reposo de Sniper o el archivo original
        if n not in ('ref', 'bindpose'): return n, 'suma'
        PN, QN = P_.copy(), c.fk(T, R)[1]
        for x in c.idx:
            if x in GB: PN[:, i[x]] = GB[x][0]; QN[:, i[x]] = GB[x][1]
        for x, y in c.par.items(): q = qinv(QN[:, y]); T[:, x] = qrot(q, PN[:, x]-PN[:, y]); R[:, x] = norm(qmul(q, QN[:, x]))
        write_dmx(src, dst, c, ts, T, R, old=True); return n, 'reposo'
    r = finish(n, c, ts, T, R, opts(n)); assert np.isfinite(r[2]).all() and np.isfinite(r[3]).all(), n; write_dmx(src, dst, c, ts, r[2], r[3], old=True); return n, 'convertida'
if __name__ == '__main__':
    v = open(SRC+'/hornet.vmdl', encoding='utf8').read(); os.makedirs(AD, exist_ok=True)
    L = re.findall(r'_class = "AnimFile"\s+name = "([^"]+)"\s+source_filename = "models/heroes_staging/hornet_v3/([^"]+\.dmx)"', v); L.sort(key=lambda x: x[0] != 'ui_hero_pose_ag2')
    with ProcessPoolExecutor(8) as ex: r = list(ex.map(old_job, L, chunksize=3))
    print('animaciones viejas:', {k: sum(x == k for _, x in r) for k in {x for _, x in r}}, '; se suman:', [n for n, x in r if x == 'suma'])
