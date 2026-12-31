"""Convierte y compila las animaciones de Sniper sobre las de Vindicta, con los mismos nombres.  build_clips.py <F:/wr-toolchain>  (CLIPS = filtro opcional)"""
import re, json, shutil, subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from retarget import *
HERE = os.path.dirname(os.path.abspath(__file__)); DEC = HERE+'/../assets/decompilado/'; M_ = 'models/heroes_staging/hornet_v3/'; ADDON = 'sn_deadlock_build'
ALL = sorted(f[:-8] for f in os.listdir(DEC+M_+'clips') if f.endswith('.vnmclip') and '+' not in f)
def doc(k): return open(DEC+M_+f'clips/{k}.vnmclip', encoding='utf8').read()
def loop(a, cyc=1): d = G.dur(a); return lambda ts: pose(a, ((ts/max(ts[-1], 1e-6)*cyc) % 1.)*d*(1-1e-6) if cyc else 0*ts)
# ---- clips con la pose de Dota; el resto sigue los movimientos de Vindicta
J = {'out_of_combat_stand_idle': (loop(CALM), dict(dur=G.dur(CALM)))}
# ---- mochila cohete: hacia donde vuela -> inclinacion de las alas (adelante, costado)
DIR = {'n': (0, 1), 'ne': (-.7, .7), 'e': (-1, 0), 'se': (-.7, -.7), 's': (0, -1), 'sw': (.7, -.7), 'w': (1, 0), 'nw': (.7, .7), 'center': (0, 0)}
FREE = 'mantle|rope|zipline|RopeClimb|ladder'   # aca cuelga o trepa: la mano tiene que quedar a la altura donde la tiene Vindicta
UIFLY = ('ui_hero_pose', 'ui_hero_pose_ag2', 'ui_hero_select_fly')   # menus donde flota: mochila abierta
HEAD = .95   # en el aire, altura de la cabeza respecto de la de Vindicta
def opts(k):
    """como se resuelve cada clip"""
    o = dict(air=bool(re.search(AIR, k)), up=0. if re.search('mantle|knockdown', k) else None); o['guard'] = 'calma' if 'out_of_combat' in k else 'arma'
    if re.search('shopping|zipline|ui_hero_pose|knockdown|melee|dash_ground|parry|sleep|mantle|lift', k): o['dodge'] = 'piso' if re.search('shopping|melee_[qhs]|dash_ground|parry|sleep|knockdown_[sml]', k) else 'cuerpo'
    if 'out_of_combat_run' in k: o['steady'] = float(os.environ.get('STEADY', .7))
    if re.search('melee|parry', k): o['dodge'] += ' golpe'   # el bloqueo es una guardia de bateador: el rifle va por atras del hombro, como el de Vindicta
    if k in DASH: e = DASH[k][1]/30; o.update(wings=lambda ts: ease(ts/.09)*(1-ease((ts-e*.75)/.28)), shake=.008)   # las alas se abren de golpe y se pliegan al terminar
    m = re.fullmatch('(aim_)?ability_flight_(\\w+)', k)
    if re.search(FREE, k): o['clamp'] = False
    if m or k in UIFLY or re.search('hornet_fly|into_fly', k):
        d = DIR.get(m and m.group(2), (0, 0)); o.update(air=True, wings=1., shake=.010, lean=(16*d[1], -13*d[0]))
        if k == 'ability_flight_jump': o.update(wings=lambda ts: ease((ts-.10)/.20), lean=lambda ts: np.stack([-24*np.exp(-((ts-.42)/.22)**2), 0*ts], 1))   # enciende, las alas se abren de golpe y se van hacia atras con el envion
        if k in UIFLY: o.update(shake=0.)
    return o
JET = {'L': 'attach_jetpack_left', 'R': 'attach_jetpack_right'}; DASH = {'dash_ground': ('piso', 17), 'dash_air_forward': ('adelante', 14), 'dash_air_back': ('atras', 14), 'dash_air_left': ('izquierda', 14), 'dash_air_right': ('derecha', 14)}   # para donde va cada dash y cuantos cuadros (de 30 por segundo) dura su evento
def dash_events(k, d):
    """cada dash enciende la mochila: un fuego por tobera y el golpe de propulsor. Es la misma via que usa Airheart, la heroina de Deadlock con mochila"""
    if k not in DASH: return d
    way, n = DASH[k]; tr = lambda c, body: '\n\t\t{\n\t\t\tm_type = "Duration"\n\t\t\tm_bIsSyncTrack = false\n\t\t\tm_eventClassName = "%s"\n\t\t\tm_events = \n\t\t\t[\n\t\t\t\t{\n\t\t\t\t\t_class = "%s"\n%s\t\t\t\t},\n\t\t\t]\n\t\t},' % (c, c, ''.join(f'\t\t\t\t\t{a} = {b}\n' for a, b in body))
    fire = lambda p: tr('CNmClipDocEvent_Particle', [('m_flStartTime', '0.0'), ('m_flDuration', f'{n}.0'), ('m_relevance', '"ServerOnly"'), ('m_type', '"Create"'), ('m_target', '"Self"'), ('m_particleSystem', f'resource:"particles/sniper/sn_dash_{way}.vpcf"'), ('m_tags', '""'), ('m_bStopImmediately', 'false'), ('m_bDetachFromOwner', 'false'), ('m_bPlayEndCap', 'false'), ('m_attachmentPoint0', f'"{p}"'), ('m_attachmentType0', '"PATTACH_POINT_FOLLOW"'), ('m_attachmentPoint1', '""'), ('m_attachmentType1', '"PATTACH_INVALID"'), ('m_config', '""'), ('m_effectForConfig', '""')])
    snd = tr('CNmClipDocEvent_TaggedSound', [('m_flStartTime', '1.0'), ('m_flDuration', '0.0'), ('m_relevance', '"ClientAndServer"'), ('m_bContinuePlayingSoundAtDurationEnd', 'false'), ('m_flDurationInterruptionThreshold', '0.9'), ('m_position', '"None"'), ('m_attachmentName', '""'), ('m_name', '"dash_jet"')])
    i = d.index('[', d.index('m_eventTracks'))+1; return d[:i]+fire(JET['L'])+fire(JET['R'])+snd+d[i:]
_ROOT = lambda P, i: P[:, i['root_motion'], 1]
def flat(o, ts): return {k: v(ts) if callable(v) else v for k, v in o.items()}
def finish(k, c, ts, T, R, o):
    """segunda vuelta: en el aire sube el cuerpo hasta la altura que corresponde"""
    o = flat(o, ts); r = solve(c, ts, T, R, **o)
    if not o.get('air'): return r
    Pp, _ = c.fk(T, R); PN, i = r[4], c.idx; o['clamp'] = o.get('clamp', True)
    if re.search(FREE, k): d = Pp[:, i['hand_L'], 1]-PN[:, i['hand_L'], 1] if re.search('zipline|rope|RopeClimb|ladder', k) else HEAD*(Pp[:, i['head'], 1]-_ROOT(Pp, i))-(PN[:, i['head'], 1]-_ROOT(PN, i))
    else:
        low = np.minimum(Pp[:, i['ankle_L'], 1], Pp[:, i['ankle_R'], 1])-_ROOT(Pp, i)-vb['ankle_L'][1]; w = ease(low/.45); d = np.maximum(HEAD*(Pp[:, i['head'], 1]-_ROOT(Pp, i))-(PN[:, i['head'], 1]-_ROOT(PN, i)), 0)*w
    if len(d) > 4: e = np.pad(d, 2, 'edge'); d = (e[:-4]+2*e[1:-3]+3*e[2:-2]+2*e[3:-1]+e[4:])/9
    return solve(c, ts, T, R, **{**o, 'lift': d})
def convert(k):
    if k in J: b, kw = J[k]; return run(CL+k+'.glb', b, **kw)
    return finish(k, *tracks(CL+k+'.glb'), opts(k))
# ---- clips que se suman a otros (apuntar, inclinarse, golpes, retroceso): se arma la pose entera de Vindicta, se convierte y se le resta la de base
ADDS = [k for k in ALL if 'm_additiveType' in doc(k)]
def based(k): return 'ability_flight_center' if 'flight' in k else 'item_stand_idle' if 'item' in k else 'out_of_combat_stand_idle' if 'out_of_combat' in k else 'weapon_crouch_idle' if 'crouch' in k else 'weapon_stand_idle'
def additive(k):
    """(c, ts, T, R de base, dT, dR): lo que hay que sumarle a la pose de Sniper. Cada hueso suma el mismo giro que el de Vindicta, llevado a sus ejes: asi la suma da bien sobre cualquier clip"""
    b = based(k); o = Glb(CL+b+'.glb'); a = Glb(CL+k+'.glb'); D = a.dur(); n = max(int(round(D*30))+1, 1); ts = np.linspace(0, D, n); TA, RA = a.sample(None, ts); TB, RB = o.sample(None, [0.]); _, Qb = o.fk(TB, RB); kw = opts(b); kw['shake'] = 0.
    c, _, TN, RN, PN, QN = solve(o, np.zeros(1), TB, RB, **flat(kw, np.zeros(1))); m = len(o.names); dT = np.zeros((n, m, 3)); dR = np.tile([0., 0, 0, 1], (n, m, 1)); ci = {x: i for x, i in c.idx.items() if x}
    for x, i in ci.items():
        j = a.idx.get(x)
        if j is None or x.startswith('hornet') or x in FOL or x in WING.values() or i not in o.par: continue
        h = ONE if x.startswith(('leg_', 'ankle', 'ball', 'arm_upper_L', 'arm_lower_L', 'hand_L')) else qmul(qinv(Qb[0, i]), QN[0, i]); dR[:, i] = norm(qmul(qmul(rep(qinv(h), n), RA[:, j]), rep(h, n)))
        if x == 'pelvis': dT[:, i] = TA[:, j]*RAT
    for x, y in FOL.items():   # guias de pies: el mismo corrimiento, a su escala
        i, j = ci.get(x), a.idx.get(x)
        if i is not None and j is not None and 'ankle' in y and i in o.par: h = qmul(qinv(Qb[0, i]), QN[0, i]); dT[:, i] = TA[:, j]*RAT; dR[:, i] = norm(qmul(qmul(rep(qinv(h), n), RA[:, j]), rep(h, n)))
    P, Q = c.fk(rep(TN[0], n)+dT, norm(qmul(rep(RN[0], n), dR)))
    for x, y in (('hand_R_IK_target', 'hand_R'), ('hand_L_IK_target', 'hand_L')):   # guias de manos: van con la mano
        if x not in ci: continue
        i, p, h = ci[x], c.par[ci[x]], ci[y]; rel = qmul(qinv(QN[0, h]), QN[0, i]); q = qmul(Q[:, h], rep(rel, n)); t = qrot(qinv(Q[:, p]), P[:, h]-P[:, p]); dT[:, i] = t-TN[0, i]; dR[:, i] = norm(qmul(rep(qinv(RN[0, i]), n), qmul(qinv(Q[:, p]), q)))
    return c, ts, TN[0], RN[0], dT, dR
def job(a):
    k, C = a; d = dash_events(k, doc(k)); f = re.search(r'm_sourceFilename = "([^"]+)"', d).group(1); o = M_+f'dmx/sn/{k}.dmx'; tpl = DEC+f
    if k in ADDS:   # se guardan como pose entera y el compilador le resta la de base, que viaja en otro archivo
        c, ts, T0, R0, dT, dR = additive(k); n = len(ts); tpl = DEC+M_+f'clips/{k}.vnmclip+non_additive.dmx'; TN = T0[None]+dT; RN = norm(qmul(np.repeat(R0[None], n, 0), dR)); b = M_+f'dmx/sn/_{k}.dmx'; write_dmx(tpl, f'{C}/{b}', c, np.array([0., 1/30]), np.repeat(T0[None], 2, 0), np.repeat(R0[None], 2, 0))
        d = re.sub(r'\tm_additive\w+ = [^\n]+\n|\tm_nAdditive\w+ = [^\n]+\n', '', d); d = re.sub(r'(\tm_sourceFilename = [^\n]+\n)', lambda m: m.group(1)+f'\tm_additiveType = "RelativeToAnimationFrame"\n\tm_additiveBaseFilename = "{b}"\n\tm_additiveBaseFrame = "FirstFrame"\n', d)
    else: c, ts, TN, RN, PN, QN = convert(k)
    assert np.isfinite(TN).all() and np.isfinite(RN).all(), k
    write_dmx(tpl, f'{C}/{o}', c, ts, TN, RN); d = re.sub(r'm_sourceFilename = "[^"]+"', f'm_sourceFilename = "{o}"', d); open(f'{C}/{M_}clips/{k}.vnmclip', 'w', encoding='utf8').write(d); return k
if __name__ == '__main__':
    tool = sys.argv[1]; C = f'{tool}/content/dota_addons/{ADDON}'; rc = tool+'/game/bin/win64/resourcecompiler.exe'; flt = os.environ.get('CLIPS', ''); todo = [k for k in ALL if re.search(flt, k)]
    for x in ('dmx/sn', 'dmx/mesh', 'clips'): os.makedirs(f'{C}/{M_}{x}', exist_ok=True)
    os.makedirs(f'{tool}/game/dota_addons/{ADDON}', exist_ok=True); shutil.copy(DEC+M_+'dmx/mesh/hornet_skel.dmx', f'{C}/{M_}dmx/mesh/'); shutil.copy(DEC+M_+'hornet.vnmskel', f'{C}/{M_}')
    with ProcessPoolExecutor(6) as ex: ok = list(ex.map(job, [(k, C) for k in todo]))
    print(len(ok), 'convertidos,', sum(k in J for k in ok), 'de Dota,', sum(k in ADDS for k in ok), 'que se suman', flush=True)
    def comp(k): p = f'{C}/{M_}clips/{k}.vnmclip'; r = subprocess.run([rc, '-f', '-i', os.path.normpath(p)], capture_output=True, text=True, errors='replace'); return k, bool(re.search(r'[1-9]\d* compiled, 0 failed', r.stdout)), r.stdout[-700:]
    res = [comp(ok[0])]
    with ThreadPoolExecutor(6) as ex: res += list(ex.map(comp, ok[1:]))
    res = [r if r[1] else comp(r[0]) for r in res]
    for k, o, l in res:
        if not o: print('FALLO', k, l)
    print(sum(o for _, o, _ in res), 'de', len(todo), 'compilados')
