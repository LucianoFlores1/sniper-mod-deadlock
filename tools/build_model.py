"""Escribe las mallas de Sniper y hornet.vmdl con el esqueleto en sus proporciones, y compila.  build_model.py <F:/wr-toolchain>"""
import sys, os, re, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from build_clips import *; import dmxgen as dg
tool = sys.argv[1]; A = HERE+'/../assets'; REL = M_[:-1]; SRC = DEC+REL; AD = f'{tool}/content/dota_addons/{ADDON}/{REL}'; z = np.load(A+'/refit.npz'); names = z['names'].tolist(); INCH = dg.IN
v = open(SRC+'/hornet.vmdl', encoding='utf8').read(); mt = lambda k: (lambda s: s+'_'*(52-len(s)))(REL+'/sniper/sn_'+k)
def block(v, i):   # limites { ... } del bloque que contiene la posicion i
    a = v.rindex('{', 0, i); n = 0; k = a
    while True:
        n += (v[k] == '{')-(v[k] == '}'); k += 1
        if n == 0: return a, k
def cut(v, marker): a, k = block(v, v.index(marker)); return v[:a]+(v[k:].lstrip(',') if v[k] == ',' else v[k:])
# ---- jerarquia: la del juego mas los huesos nuevos
a, k = block(v, v.index('_class = "Skeleton"')); sk = v[a:k]; par, st, order = {}, [], []
for m in re.finditer(r'name = "([^"]+)"\s+origin = \[([^\]]+)\]\s+angles = \[([^\]]+)\]|([{}])', sk):
    if m.group(4) == '{': st.append(None)
    elif m.group(4) == '}': st and st.pop()
    else: n = m.group(1); par[n] = next((x for x in reversed(st[:-1]) if x), None); st[-1] = n; order.append(n)
bones = {n: (par[n], *GB[n]) for n in order}; old = {n: (par[n], *VB[n]) for n in order}; CH = {p: c for c, p in PAR.items() if p in NEW}; LEN = {}
def add(n):
    if n in bones: return
    if PAR[n] not in bones: add(PAR[n])
    e = NEW[CH[n]] if n in CH else ENDS.get(n, NEW[n]); f = e-NEW[n]; L = np.linalg.norm(f)
    if L < .01: f = NEW[n]-(GB[PAR[n]][0] if PAR[n] in GB else NEW[PAR[n]]); L = .12
    f = f/np.linalg.norm(f); u = np.array([1., 0, 0]) if abs(f[0]) < .9 else np.array([0, 0, 1.]); s = np.cross(u, f); s /= np.linalg.norm(s); bones[n] = (PAR[n], NEW[n], norm(m2q(np.stack([f, s, np.cross(f, s)], 1)))); LEN[n] = L*INCH
for n in NEW: add(n)
LO = dg.locals_(bones)
def eul(q): m = mat(q); return np.degrees([np.arcsin(np.clip(-m[2, 0], -1, 1)), np.arctan2(m[1, 0], m[0, 0]), np.arctan2(m[2, 1], m[2, 2])])
def tree(p): return '\n'.join('{ _class = "Bone" name = "%s" origin = [ %f, %f, %f ] angles = [ %f, %f, %f ] do_not_discard = true %s },' % (n, *LO[n][0], *eul(LO[n][1]), 'children = [\n'+tree(n)+'\n]' if any(b[0] == n for b in bones.values()) else '') for n in bones if bones[n][0] == p)
# ---- mallas
def nr(x):   # sin normales nulas
    x = np.nan_to_num(np.array(x, float)); l = np.linalg.norm(x[:, :3], axis=1); x[l < .5, :3] = [0, 1, 0]; x[:, :3] /= np.maximum(np.linalg.norm(x[:, :3], axis=1, keepdims=True), 1e-6); return x
def pt(k, lo='', m=None): F = z[k+lo+'_F']; return (mt(m or k), z[k+lo+'_P'], nr(z[k+lo+'_N']), z[k+lo+'_T'], z[k+lo+'_U'], names, z[k+lo+'_J'], z[k+lo+'_W'], F)
for g in ('ghost_glow_lod1', 'ghost_glow'):   # el halo de fantasma de Vindicta no va
    a, k = block(v, v.index(f'name = "{g}"')); v = v[:a]+v[k:].lstrip(','); a, k = block(v, v.index(f'mesh_name = "{g}"')); v = v[:a]+v[k:].lstrip(',')
os.makedirs(AD, exist_ok=True); i0 = v.index('_class = "RenderMeshList"'); FILES = dict(re.findall(r'name = "(\w+)"\s+filename = "models/heroes_staging/hornet_v3/(\w+\.dmx)"', v[i0:block(v, i0)[1]]))
for x in os.listdir(SRC):
    if x.endswith('.dmx') and x not in FILES.values(): shutil.copy(SRC+'/'+x, AD+'/'+x)
for nm, f in FILES.items():
    lo = {'1': '_lo', '2': '_lo2', '3': '_lo2'}.get(nm[-1], ''); L = [pt('gun', lo)] if nm.startswith('gun') else [pt('body', lo), pt('head', lo, 'body'), *(pt(k, lo) for k in ('bracer', 'cape', 'hat', 'shoulder', 'pack'))]
    print(nm, *dg.mesh(f'{AD}/{f}', re.sub(r'_lod\d$', '', nm), bones, L))
# ---- vmdl
for m in ('Softbody', 'ClothChain', 'ClothProxyMeshList'):
    while f'_class = "{m}"' in v: v = cut(v, f'_class = "{m}"')
a, k = block(v, v.index('_class = "Skeleton"')); v = v[:a]+'{ _class = "Skeleton" children = [\n'+tree(None)+'\n] }'+v[k:]
def rel(pa, c, B_): p, q = dg.world(*B_[pa]); return qrot(qinv(q), dg.world(*B_[c])[0]-p)   # articulaciones del cuerpo caido: el eje se corre lo mismo que el hueso
def jnt(m): pa, c = m.group(2), m.group(4); o = np.array([float(x) for x in m.group(6).split(',')])+rel(pa, c, GB)-rel(pa, c, VB); return m.group(1)+pa+m.group(3)+c+m.group(5)+' %f, %f, %f ' % tuple(o)+']'
v, nj = re.subn(r'(parent_body = ")([^"]+)("\s+child_body = ")([^"]+)("\s+anchor_origin = \[)([^\]]+)\]', jnt, v)
# (masa, rigidez, freno, angulo, giro, inclinacion)
JIG = {'cape': (60, 70, 6, 26, 20, 26), 'beard': (70, 90, 6, 24, 20, 22), 'bag': (130, 130, 8, 16, 14, 14)}
def jig(n): m, s, d, al, y, p = next(x for k, x in JIG.items() if n[3:].startswith(k)); return f'{{ _class = "JiggleBone" name = "jiggle_{n}" jiggle_root_bone = "{n}" jiggle_type = 1 has_yaw_constraint = true has_pitch_constraint = true has_angle_constraint = true has_base_spring = false allow_flex_length = false\n length = {LEN[n]:.2f} tip_mass = {m} yaw_stiffness = {s} yaw_damping = {d} pitch_stiffness = {s} pitch_damping = {d} angle_limit = {al} min_yaw = -{y} max_yaw = {y} min_pitch = -{p} max_pitch = {p} yaw_friction = 0.0 pitch_friction = 0.0 }},'
a, _ = block(v, v.index('_class = "PhysicsShapeList"')); v = v[:a]+'{ _class = "JiggleBoneList" children = [\n'+'\n'.join(jig(n) for n in NEW)+'\n] },\n'+v[a:]
# zona de las toberas: de aca salen las llamas mientras vuela
sp, sq = dg.world(*GB['spine_3']); noz = [qrot(qinv(sq), dg.world(warp(NOZ[s_]+np.array([.02 if s_ == 'L' else -.02, -.06, .005])), ONE)[0]-sp) for s_ in 'LR']
hb = lambda p, s_: '{ _class = "Hitbox" hitbox_mins = [ %f, %f, %f ] hitbox_maxs = [ %f, %f, %f ] name = "jetpack_%s" parent_bone = "spine_3" surface_property = "" translation_only = false group_id = 0 },' % (*(p-1.1), *(p+1.1), s_)
sets = [('jetpack', list(zip(noz, 'LR'))), ('jetpack_l', [(noz[0], 'L')]), ('jetpack_r', [(noz[1], 'R')])]   # las dos toberas juntas y cada una por separado, para el fuego
i = v.index('[', v.index('children', v.index('_class = "HitboxSetList"')))+1; v = v[:i]+''.join('\n{ _class = "HitboxSet" name = "%s" children = [\n%s\n] },' % (n, '\n'.join(hb(p, s_) for p, s_ in q)) for n, q in sets)+v[i:]
# un punto de enganche por tobera, mirando como el cuerpo (x adelante, z arriba): de ahi sale el fuego del dash, que lo dispara el propio clip
at = lambda p, s_: '\n{ _class = "Attachment" name = "%s" ignore_rotation = false parent_bone = "spine_3" relative_origin = [ %f, %f, %f ] relative_angles = [ %f, %f, %f ] weight = 1.0 },' % (JET[s_], *p, *eul(qinv(sq)))
i = v.index('[', v.index('children', v.index('_class = "AttachmentList"')))+1; v = v[:i]+''.join(at(p, s_) for p, s_ in zip(noz, 'LR'))+v[i:]
# mira del rifle: el brillo va en la lente
g = PARTS['gun']['P']; o = g[g[:, 0] > .30].mean(0)*K; q = GB['muzzle_fx'][1]; lens = qrot(qinv(q), o-MUZ)*INCH; v, nl = re.subn(r'(name = "attach_scope_fx".*?relative_origin = \[)[^\]]+', lambda m: m.group(1)+' %f, %f, %f ' % tuple(lens), v, count=1, flags=re.S); print('mira', lens.round(1), nl)
open(AD+'/hornet.vmdl', 'w', encoding='utf8').write(v); print('toberas', np.round(noz, 1).tolist()); print(len(bones), 'huesos,', len(NEW), 'con fisica,', nj, 'articulaciones')
r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(AD+'/hornet.vmdl')], capture_output=True, text=True, errors='replace', timeout=290).stdout
print('\n'.join(l for l in r.splitlines() if re.search('compiled,|ERROR|rror:|iggle|nknown|issing|warn', l, re.I))[:3500])
