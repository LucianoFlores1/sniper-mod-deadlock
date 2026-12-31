"""Sniper -> esqueleto de Vindicta (hornet). Los huesos se llevan a las proporciones de Sniper, asi la malla no se deforma.
Las alas de la mochila cohete usan bell_0 y bell_1 (los cascabeles de la falda), que cuelgan de la espalda y Sniper no necesita."""
from sniper import *
K, ZO = float(os.environ.get('K_', .70)), .05   # metros por unidad de Dota; corrimiento hacia adelante para que quede centrado
VI = Glb(A_+'glb/vindicta.glb'); VB = {k: v for k, v in VI.bind().items() if k}; vb = {k: v[0] for k, v in VB.items()}; sb = {k: v[0] for k, v in BD.items()}
_P, _Q = VI.fk(VI.T[None], VI.R[None])
UP = {VI.names[c]: VI.names[p] for c, p in VI.par.items()}; UPD = {G.names[c]: G.names[p] for c, p in G.par.items()}; ONE = np.array([0, 0, 0, 1.])
def mat(q): return np.stack([qrot(q, e) for e in np.eye(3)], 1)
def base(f, up): f = f/np.linalg.norm(f); x = np.cross(up, f); x /= np.linalg.norm(x); return np.stack([x, np.cross(f, x), f], 1)
def ax(axis, deg): h = np.radians(np.asarray(deg, float))/2; a = np.asarray(axis, float); a = a/np.linalg.norm(a); return np.concatenate([np.sin(h)[..., None]*a, np.cos(h)[..., None]], -1)
def warp(p): return np.asarray(p, float)*K+[0, 0, ZO]
MAP = {'pelvis': 'root', 'spine_1': 'Spine_0', 'spine_2': 'Spine_1', 'spine_3': 'Spine_2', 'neck_0': 'neck_1', 'head': 'head'}   # hueso del juego -> hueso de Dota
for s in 'LR':
    MAP.update({f'clavicle_{s}': f'clavicle_{s}', f'arm_upper_{s}': f'bicep_{s}', f'arm_lower_{s}': f'elbow_{s}', f'hand_{s}': f'wrist_{s}', f'leg_upper_{s}': f'hip_{s}', f'leg_lower_{s}': f'knee_{s}', f'ankle_{s}': f'ankle_{s}', f'ball_{s}': f'toe_{s}'})
    f, t = ('Mid', 'Index') if s == 'L' else ('Index', 'Thumb'); MAP.update({**{f'finger_middle_{i}_{s}': f'{f}_{i}_{s}' for i in range(3)}, f'finger_thumb_0_{s}': f'{t}_0_{s}', f'finger_index_meta_{s}': f'{t}_1_{s}'})
FNG = ('finger_middle_0', 'finger_middle_1', 'finger_middle_2', 'finger_thumb_0', 'finger_index_meta'); BODY = list(MAP)
TURN = {}; D_YAW = lambda v: np.arctan2(v[0], v[2])
for s in 'LR':
    c = lambda n: sb[MAP[f'{n}_{s}']]; t = lambda n: vb[f'{n}_{s}']
    for a, b in (('arm_upper', 'arm_lower'), ('arm_lower', 'hand'), ('leg_upper', 'leg_lower'), ('leg_lower', 'ankle'), ('clavicle', 'arm_upper')): TURN[f'{a}_{s}'] = qbetween(t(b)-t(a), c(b)-c(a))
    y = np.degrees(D_YAW(c('ball')-c('ankle'))-D_YAW(t('ball')-t('ankle')))*.6; TURN[f'ankle_{s}'] = TURN[f'ball_{s}'] = ax([0, 1, 0], y)
    H = base(c('finger_middle_0')-c('hand'), c('finger_thumb_0')-c('finger_middle_0'))@base(t('finger_middle_0')-t('hand'), t('finger_thumb_0')-t('finger_middle_0')).T; Hq = TURN[f'hand_{s}'] = m2q(H)
    for a, b in (('finger_middle_0', 'finger_middle_1'), ('finger_middle_1', 'finger_middle_2')): r = qmul(qbetween(H@(t(b)-t(a)), c(b)-c(a)), Hq); TURN[f'{a}_{s}'] = r
    TURN[f'finger_middle_2_{s}'] = TURN[f'finger_middle_1_{s}']; TURN[f'finger_thumb_0_{s}'] = TURN[f'finger_index_meta_{s}'] = Hq
GB = {}   # reposo nuevo de cada hueso del juego
for n, o in MAP.items(): GB[n] = (warp(sb[o]), norm(qmul(TURN[n], VB[n][1])) if n in TURN else VB[n][1])
GB['spine_0'] = (warp(sb['root']*.82+sb['Spine_0']*.18), VB['spine_0'][1])
# ---- rifle: descansa en el origen, con el canon hacia +z y la mira hacia +x (asi viene de Dota); su hueso apunta igual que el de Vindicta
_f = vb['muzzle_fx']-vb['weapon_bone']; _f = _f/np.linalg.norm(_f); _u = np.array([0, 0, 1.])-_f*_f[2]; _u = _u/np.linalg.norm(_u)
GV = m2q(np.stack([_u, np.cross(_f, _u), _f], 1)); IGV = qinv(GV)   # de los ejes del rifle de Sniper a los del rifle de Vindicta en reposo
GB['weapon_bone'] = (np.zeros(3), norm(qmul(IGV, VB['weapon_bone'][1]))); MUZ = np.array([.02, 0., 1.86])*K; GB['muzzle_fx'] = (MUZ, norm(qmul(IGV, VB['muzzle_fx'][1])))
_p, _q = at('sniper_idle_aggressive', 0.); _i = G.idx; _d = lambda n: norm(qmul(_q[_i[n]], qinv(BD[n][1]))); _w = _d('WeaponRoot_0'); _iw = qinv(_w); _pw = _p[_i['WeaponRoot_0']]
GRIP = {s: (qrot(_iw, _p[_i[f'wrist_{s}']]-_pw)*K, norm(qmul(_iw, _d(f'wrist_{s}')))) for s in 'LR'}   # muneca respecto del rifle: lugar y giro (respecto del reposo de Dota)
FIST = {f'{f}_{s}': norm(qmul(qmul(qinv(_d(f'wrist_{s}')), _d(MAP[f'{f}_{s}'])), GB[f'{f}_{s}'][1])) for f in FNG for s in 'LR'}   # dedos cerrados sobre el rifle, respecto de la mano
SHO = qrot(_iw, _p[_i['bicep_R']]-_pw)*K   # hombro derecho visto desde el rifle, con la culata apoyada
GB['lefthand_ik_target'] = GB['weaponHand_L'] = (GRIP['L'][0], GB['weapon_bone'][1])
# ---- mochila cohete: medidas en unidades de Dota, en el reposo de Sniper
PACK = np.array([.0, 2.02, -.83]); HINGE = {'L': np.array([.36, 2.02, -.93]), 'R': np.array([-.36, 2.02, -.93])}; NOZ = {'L': np.array([.30, 1.24, -.90]), 'R': np.array([-.30, 1.24, -.90])}
PACKP = [warp([x, y, z]) for x in (-.45, .45) for y, z in ((1.17, -1.03), (1.6, -1.07), (2.35, -1.07), (2.62, -.95))]   # contorno de la mochila, para que no atraviese el piso
WING = {'L': 'bell_0', 'R': 'bell_1'}
for s in 'LR': GB[WING[s]] = (warp(HINGE[s]), VB[WING[s]][1])
FOL = {'hand_R_IK_target': 'hand_R', 'weaponHand_R': 'hand_R', 'hand_L_IK_target': 'hand_L', **{f'{a}_{s}{b}': f'ankle_{s}' for s in 'LR' for a, b in (('foot', '_IK_target'), ('leg', '_IKTARGET'))}}
def ref(n):   # reposo de los que faltan: el mismo lugar respecto del padre que en el juego
    if n in GB: return GB[n]
    if n not in VB: VB[n] = (_P[0, VI.idx[n]], _Q[0, VI.idx[n]]); vb[n] = VB[n][0]
    p = UP.get(n)
    if p is None or p not in VI.idx or p.startswith('hornet') or n in ('root_motion', 'attachWorld'): GB[n] = VB[n]; return GB[n]
    a, q = ref(p); iq = qinv(VB[p][1]); GB[n] = (a+qrot(q, qrot(iq, VB[n][0]-VB[p][0])*.8), norm(qmul(q, qmul(iq, VB[n][1])))); return GB[n]
for x, a in FOL.items(): GB[x] = (GB[a][0], VB[x][1])
for n in VI.names:
    if n and n in VB and not n.startswith(('hornet', '$')): ref(n)
# ---- adornos: huesos nuevos con fisica
NEW, PAR, ENDS, MAPN = {}, {}, {}, {}
def chain(ids, parent, end):
    for i, n in enumerate(ids): t = 'sn_'+n.lower().replace('cloth_test_', 'cape_'); NEW[t] = warp(sb[n]); PAR[t] = parent if i == 0 else MAPN[ids[i-1]]; MAPN[n] = t
    ENDS[MAPN[ids[-1]]] = warp(end)
for c in range(3): e = sb[f'Cloth_test_R4C{c}']; chain([f'Cloth_test_R{r}C{c}' for r in (2, 3, 4)], 'spine_3', e+(e-sb[f'Cloth_test_R3C{c}'])*.35)
chain(['beard2_0'], 'head', sb['beard2_0']+[0, -.42, .05]); chain(['bag1_1'], 'pelvis', sb['bag1_1']+[.03, -.45, 0])
INV = {o: n for n, o in MAP.items()}
def spread(b):
    """hueso de Dota -> [(hueso del juego, parte)]"""
    if b in MAPN: return [(MAPN[b], 1.)]
    if b.startswith('Cloth_test_R'): return [('spine_3', 1.)]
    if b in ('WeaponRoot_0', 'Gun_cock_0'): return [('weapon_bone', 1.)]
    while b not in INV: b = UPD[b]
    return [(INV[b], 1.)]
gb = {k: v[0] for k, v in GB.items()}
if __name__ == '__main__':
    L = lambda B, s: sum(np.linalg.norm(B[a+s][0]-B[b+s][0]) for a, b in (('leg_upper', 'leg_lower'), ('leg_lower', 'ankle'))); A = lambda B, s: sum(np.linalg.norm(B[a+s][0]-B[b+s][0]) for a, b in (('arm_upper', 'arm_lower'), ('arm_lower', 'hand')))
    np.set_printoptions(precision=3, suppress=True); print('cabeza', gb['head'], 'Vindicta', vb['head'], 'pierna', round(L(GB, '_L'), 3), round(L(VB, '_L'), 3), 'brazo', round(A(GB, '_L'), 3), round(A(VB, '_L'), 3)); print('agarre', GRIP, 'hombro', SHO); print(len(GB), 'huesos', len(NEW), 'nuevos', {b: spread(b)[0][0] for b in G.names if b in BD and b not in INV and not b.startswith('sniper')})
