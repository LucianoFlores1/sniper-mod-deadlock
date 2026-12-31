"""Mochila cohete: diseno propio, hecho desde cero. Dos cohetes esmaltados con bandas de bronce, caldera central con manometro, toberas con brasa y alas que se abren al volar.
Modela en unidades de Dota sobre el reposo de Sniper, hornea las texturas y deja la malla lista para refit_mesh.py.
blender -b --factory-startup --python make_jetpack.py -- <jetpack.npz> <carpeta de texturas> [tamano] [mapas separados por coma, o -]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np, mathutils; from sniper_map import HINGE, NOZ, PARTS
a = sys.argv[sys.argv.index('--')+1:]; OUT, TX = os.path.abspath(a[0]), os.path.abspath(a[1]); SZ = int(a[2]) if len(a) > 2 else 2048; os.makedirs(TX, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; V = mathutils.Vector; b_ = lambda p: V((p[0], -p[2], p[1])); OB = []   # (objeto, hueso)
# ---- materiales: color, metal, rugosidad, relieve, desgaste
def material(n, col, col2, metal, rough, wear=.0, wcol=(.95, .85, .6), bump=.0, scale=9., glow=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; T = m.node_tree; N, L = T.nodes, T.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); pr = N.new('ShaderNodeBsdfPrincipled'); em = N.new('ShaderNodeEmission'); geo = N.new('ShaderNodeNewGeometry'); co = N.new('ShaderNodeTexCoord')
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = scale; ns.inputs['Detail'].default_value = 8; ns.inputs['Roughness'].default_value = .62; L.new(co.outputs['Object'], ns.inputs['Vector']); fine = N.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = scale*7; fine.inputs['Detail'].default_value = 4; L.new(co.outputs['Object'], fine.inputs['Vector'])
    rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .36; rp.color_ramp.elements[1].position = .66; rp.color_ramp.elements[0].color = (*col2, 1); rp.color_ramp.elements[1].color = (*col, 1); L.new(ns.outputs['Fac'], rp.inputs['Fac']); c = rp.outputs['Color']
    bv = N.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = .011
    dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; L.new(bv.outputs['Normal'], dp.inputs[0]); L.new(geo.outputs['Normal'], dp.inputs[1]); ed = N.new('ShaderNodeMapRange'); ed.inputs['From Min'].default_value = .995; ed.inputs['From Max'].default_value = .90; L.new(dp.outputs['Value'], ed.inputs['Value'])   # canto vivo: donde el bisel se aparta de la cara
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(ed.outputs['Result'], mu.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .40; mr.inputs['From Max'].default_value = .55; L.new(fine.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], mu.inputs[1]); w = N.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = wear; L.new(mu.outputs['Value'], w.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(w.outputs['Value'], mx.inputs['Factor']); L.new(c, mx.inputs[6]); mx.inputs[7].default_value = (*wcol, 1); c = mx.outputs[2]
    r = N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough-.12; r.inputs['To Max'].default_value = rough+.12; L.new(ns.outputs['Fac'], r.inputs['Value']); L.new(r.outputs['Result'], pr.inputs['Roughness'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .01; L.new(fine.outputs['Fac'], bp.inputs['Height']); L.new(bv.outputs['Normal'], bp.inputs['Normal']); L.new(bp.outputs['Normal'], pr.inputs['Normal'])
    mt = N.new('ShaderNodeMix'); mt.data_type = 'RGBA'; L.new(w.outputs['Value'], mt.inputs['Factor']); mt.inputs[6].default_value = (metal,)*3+(1,); mt.inputs[7].default_value = (1, 1, 1, 1)
    g = N.new('ShaderNodeRGB'); g.outputs[0].default_value = (*(glow or (0, 0, 0)), 1); im = N.new('ShaderNodeTexImage'); N.active = im; m['x'] = 1
    PASS[n] = dict(T=T, out=out, pr=pr, em=em, im=im, color=c, metal=mt.outputs[2], glow=g.outputs[0]); return m
PASS = {}; M = {
    'esmalte': material('esmalte', (.035, .30, .31), (.015, .17, .20), .0, .34, .95, (.62, .42, .17), .06, 6), 'bronce': material('bronce', (.62, .38, .12), (.36, .20, .06), 1., .34, .8, (1., .78, .42), .10, 12), 'cobre': material('cobre', (.55, .23, .10), (.30, .12, .06), 1., .38, .7, (.95, .55, .32), .10, 11),
    'acero': material('acero', (.115, .115, .125), (.05, .05, .06), .9, .46, .8, (.55, .55, .58), .16, 14), 'cuero': material('cuero', (.20, .095, .045), (.095, .045, .022), .0, .74, .5, (.42, .25, .14), .75, 16), 'lona': material('lona', (.60, .20, .045), (.40, .11, .025), .0, .82, .3, (.8, .45, .2), .6, 20),
    'hollin': material('hollin', (.030, .026, .024), (.012, .010, .010), .5, .75, .0, bump=.4), 'brasa': material('brasa', (1., .42, .08), (.9, .20, .02), .0, .6, glow=(1., 1., 1.)), 'esfera': material('esfera', (.80, .74, .58), (.66, .58, .42), .0, .35), 'aguja': material('aguja', (.55, .03, .02), (.45, .02, .02), .0, .4), 'vidrio': material('vidrio', (.55, .95, .30), (.40, .80, .20), .0, .12, glow=(.55, .55, .55))}
# ---- piezas
def add(me, mt, bone=0, smooth=40, bevel=0.):
    o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); me.materials.append(M[mt]); OB.append((o, bone))
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'; md.angle_limit = np.radians(35)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=np.radians(smooth)); return o
def mesh(vs, fs): me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def lathe(c, prof, seg=28, axis=(0, 1, 0), closed=False):
    """gira un perfil [(radio, altura)] alrededor de axis en c"""
    ax_ = V(b_(axis)).normalized(); q = V((0, 0, 1)).rotation_difference(ax_); o = b_(c); vs = []; fs = []; n = len(prof)
    for r, h in prof:
        for k in range(seg): t = 2*np.pi*k/seg; vs.append(o+q@V((r*np.cos(t), r*np.sin(t), h)))
    for i in range(n if closed else n-1):
        for k in range(seg): j = (i+1) % n; fs.append((i*seg+k, i*seg+(k+1) % seg, j*seg+(k+1) % seg, j*seg+k))
    if not closed: fs += [tuple(range(seg)), tuple((n-1)*seg+k for k in range(seg))]
    return mesh(vs, fs)
def ring(c, R_, r, axis=(0, 1, 0), seg=22, m=6, flat=1.): return lathe(c, [(R_+r*np.cos(t), r*flat*np.sin(t)) for t in np.linspace(0, 2*np.pi, m, endpoint=False)], seg, axis, True)
def box(c, s, taper=1.): x, y, z = np.array(s)/2; P = [(sx*x*(taper if sy > 0 else 1), sy*y, sz*z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; return mesh([b_(np.array(c)+p) for p in P], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
def tube(pts, r, seg=8):
    P = [b_(p) for p in pts]; n = len(P)*4; Q = []
    for i in range(n+1):   # curva suave por los puntos
        t = i/n*(len(P)-1); k = min(int(t), len(P)-2); f = t-k; p0, p1, p2, p3 = P[max(k-1, 0)], P[k], P[k+1], P[min(k+2, len(P)-1)]; Q.append(.5*((2*p1)+(p2-p0)*f+(2*p0-5*p1+4*p2-p3)*f*f+(3*p1-p0-3*p2+p3)*f**3))
    vs, fs = [], []; up = V((.13, .2, 1)).normalized()
    for i, p in enumerate(Q):
        d = (Q[min(i+1, n)]-Q[max(i-1, 0)]).normalized(); u = d.cross(up).normalized(); w = d.cross(u); rr = r*(1+.10*(i % 2))   # manguera corrugada
        vs += [p+(u*float(np.cos(t))+w*float(np.sin(t)))*rr for t in np.linspace(0, 2*np.pi, seg, endpoint=False)]
    for i in range(n):
        for k in range(seg): fs.append((i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k))
    return mesh(vs, fs+[tuple(range(seg)), tuple(n*seg+k for k in range(seg))])
def rivets(c, R_, n, r=.012, axis=(0, 1, 0), bone=0, mt='bronce', t0=0.):
    ax_ = np.array(axis, float); u = np.cross(ax_, [0, 0, 1.]) if abs(ax_[2]) < .9 else np.array([1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(ax_, u)
    for t in np.linspace(0, 2*np.pi, n, endpoint=False)+t0: d = np.cos(t)*u+np.sin(t)*w; add(lathe(np.array(c)+d*R_, [(r, -.004), (r, .005), (r*.45, .012)], 5, d), mt, bone, 60)
# respaldo acolchado y armazon
add(box((0, 2.02, -.655), (.62, .98, .085), .86), 'cuero', bevel=.03)
for y in (1.70, 2.02, 2.34): add(box((0, y, -.705), (.60, .055, .035)), 'acero', bevel=.008); [rivets((x, y, -.722), 0., 1, .014, (0, 0, -1)) for x in (-.25, -.12, .12, .25)]
# caldera central
cz = -.86; add(lathe((0, 0, cz), [(.02, 1.50), (.09, 1.505), (.135, 1.54), (.155, 1.60), (.158, 2.34), (.150, 2.40), (.115, 2.47), (.05, 2.505), (.045, 2.53)], 28), 'cobre')
for y in (1.62, 1.92, 2.32): add(lathe((0, y, cz), [(.158, -.026), (.176, -.022), (.176, .022), (.158, .026)], 28, closed=True), 'bronce'); rivets((0, y, cz), .176, 10)
add(lathe((0, 2.53, cz), [(.034, 0), (.034, .05), (.058, .055), (.058, .085), (.03, .10), (.012, .105)], 16), 'bronce'); add(ring((0, 2.66, cz), .042, .011, (0, 0, 1), 20, 8), 'acero')   # valvula y argolla
g = np.array([0, 2.12, cz-.168]); n_ = (0, .10, -1); add(lathe(g, [(.118, -.03), (.118, .030), (.108, .040), (.092, .040), (.092, .022)], 30, n_), 'bronce', bevel=.003); add(lathe(g, [(.0925, .020), (.0925, .024), (.001, .0245)], 30, n_), 'esfera'); rivets(g+np.array([0, .003, -.032]), .107, 8, .007, (0, .10, -1))
for k, t in enumerate(np.radians(np.linspace(-130, 130, 11))): d = np.array([np.sin(t), np.cos(t), 0]); add(box(g+d*.072+np.array([0, .006, -.0265]), (.006, .006+.006*(k % 5 == 0), .003)), 'aguja' if k > 7 else 'hollin')
t = np.radians(38); add(mesh([b_(g+np.array(p)+[0, .0035, -.0285]) for p in ((np.sin(t)*.074, np.cos(t)*.074, 0), (np.cos(t)*.009, -np.sin(t)*.009, 0), (-np.sin(t)*.02, -np.cos(t)*.02, 0), (-np.cos(t)*.009, np.sin(t)*.009, 0))], [(0, 1, 2, 3)]), 'aguja'); add(lathe(g+np.array([0, .003, -.026]), [(.013, 0), (.013, .008), (.006, .010)], 12, n_), 'bronce')
for x in (-.052, .052): add(lathe((x, 1.76, cz-.150), [(.030, -.02), (.030, .012), (.022, .018)], 14, (0, 0, -1)), 'bronce'); add(lathe((x, 1.76, cz-.166), [(.021, 0), (.019, .008), (.010, .014), (.001, .015)], 14, (0, 0, -1)), 'vidrio')   # testigos
# cohetes
for s, bone in (('L', 1), ('R', 2)):
    sg = 1 if s == 'L' else -1; x, _, z = NOZ[s]; x, z = x+sg*.02, z+.005
    add(lathe((x, 0, z), [(.03, 1.44), (.11, 1.45), (.150, 1.50), (.158, 1.56), (.158, 2.30), (.152, 2.36)], 26), 'esmalte'); add(lathe((x, 0, z), [(.156, 2.34), (.160, 2.36), (.150, 2.44), (.122, 2.54), (.080, 2.63), (.036, 2.69), (.010, 2.705)], 26), 'bronce')   # cuerpo y ojiva
    add(lathe((x, 2.70, z), [(.012, 0), (.012, .035), (.022, .045), (.022, .062), (.004, .074)], 12), 'acero')
    for y, h in ((1.58, .030), (1.98, .018), (2.35, .024)): add(lathe((x, y, z), [(.156, -h), (.175, -h*.8), (.175, h*.8), (.156, h)], 30, closed=True), 'bronce'); rivets((x, y, z), .175, 12, .011)
    for k in range(3): add(box((x+sg*.112, 1.72+k*.055, z-.112), (.05, .020, .05)), 'hollin', bevel=.004)   # rejillas
    for y in (1.72, 2.20): add(tube([(x-sg*.13, y, z+.02), (x-sg*.17, y+.03, z-.05), (sg*.13, y+.02, cz-.05)], .024), 'acero')
    add(tube([(x-sg*.02, 1.47, z-.12), (x-sg*.06, 1.36, z-.20), (sg*.10, 1.38, cz-.18), (sg*.04, 1.52, cz-.12)], .021), 'cuero')
    add(box((x-sg*.06, 1.60, -.745), (.12, .07, .13)), 'acero', bevel=.01); add(box((x-sg*.06, 2.24, -.745), (.12, .07, .13)), 'acero', bevel=.01)
    # tobera: campana por fuera, hollin por dentro y brasa al fondo; va fija a la mochila
    c = NOZ[s]+np.array([sg*.02, 0, .005]); add(lathe((c[0], 0, c[2]), [(.090, 1.46), (.098, 1.44), (.070, 1.41), (.066, 1.39), (.088, 1.34), (.118, 1.28), (.142, 1.21), (.150, 1.175), (.142, 1.172), (.130, 1.21), (.106, 1.28), (.076, 1.34), (.050, 1.385), (.048, 1.46)], 26, closed=True), 'acero'); add(ring((c[0], 1.183, c[2]), .148, .012, seg=24), 'cobre'); add(ring((c[0], 1.40, c[2]), .072, .014, seg=20), 'bronce')
    add(lathe((c[0], 0, c[2]), [(.128, 1.214), (.104, 1.283), (.074, 1.342), (.052, 1.383)], 26), 'hollin'); add(lathe((c[0], 1.33, c[2]), [(.080, 0), (.062, .02), (.02, .026)], 22, (0, 1, 0)), 'brasa')
    # ala: costillas de bronce y pano de lona; se dibuja abierta y las animaciones la pliegan
    h = HINGE[s]; O = lambda u, v, w=0.: h+np.array([sg*u, v, w]); add(lathe(O(.0, -.16), [(.034, 0), (.034, .32)], 14), 'acero', bone); [add(ring(O(0, v), .036, .010, seg=16), 'bronce', bone) for v in (-.12, 0, .12)]
    tips = [(.70, .20), (.80, .03), (.66, -.16), (.42, -.27)]; roots = [(.03, .12), (.03, .04), (.03, -.04), (.03, -.12)]
    for (u0, v0), (u1, v1) in zip(roots, tips): add(tube([O(u0, v0, 0), O((u0+u1)/2, (v0+v1)/2+.03, -.035), O(u1, v1, -.02)], .0135, 7), 'bronce', bone); add(lathe(O(u1, v1, -.02), [(.017, -.012), (.022, 0), (.004, .035)], 9, (sg*(u1-u0), v1-v0, 0)), 'bronce', bone)
    for i in range(3):   # pano entre costillas, combado y con el borde en curva
        g_ = []; NU, NV = 6, 4
        for a_ in range(NU+1):
            for q in range(NV+1): u, v = a_/NU, q/NV; A_, B_ = [np.array(roots[j])*(1-u)+np.array(tips[j])*u+[0, .03*4*u*(1-u)] for j in (i, i+1)]; p = A_*(1-v)+B_*v; k = 1-.13*u*4*v*(1-v); p = np.array(roots[i])*(1-v)+np.array(roots[i+1])*v+(p-(np.array(roots[i])*(1-v)+np.array(roots[i+1])*v))*k; g_.append(O(p[0], p[1], -.035*4*u*(1-u)*.9-.02*u-.020*np.sin(np.pi*v)*np.sin(np.pi*u)))
        W_ = NV+1; fr = [b_(p) for p in g_]; bk = [b_(p+np.array([0, 0, .008])) for p in g_]; nn = len(fr); fs = []
        for a_ in range(NU):
            for q in range(NV): f = (a_*W_+q, a_*W_+q+1, (a_+1)*W_+q+1, (a_+1)*W_+q); fs += [f, tuple(nn+t for t in reversed(f))]
        ed = [q for q in range(NV+1)]+[a_*W_+NV for a_ in range(1, NU+1)]+[NU*W_+q for q in range(NV-1, -1, -1)]+[a_*W_ for a_ in range(NU-1, 0, -1)]; fs += [(ed[j], ed[(j+1) % len(ed)], nn+ed[(j+1) % len(ed)], nn+ed[j]) for j in range(len(ed))]; add(mesh(fr+bk, fs), 'lona' if i != 1 else 'esmalte', bone, 60)
# rollo de lona atado arriba
add(lathe((-.33, 2.52, -.70), [(.020, 0), (.066, .004), (.072, .02), (.072, .64), (.066, .656), (.020, .66)], 20, (1, 0, 0)), 'lona'); [add(ring((x, 2.52, -.70), .073, .012, (1, 0, 0), 20, 6, 1.6), 'cuero') for x in (-.19, .19)]
# correas: siguen la piel del torso por el hombro y el pecho; en refit_mesh.py copian el peso del cuerpo
bp_ = PARTS['body']; from mathutils.bvhtree import BVHTree; BV = BVHTree.FromPolygons([tuple(b_(p)) for p in bp_['P']], [tuple(int(i) for i in f) for f in bp_['F']])
def strap(sg, wd=.040, th=.018):
    H = []
    for t in np.linspace(0, 1, 34):
        a_ = np.interp(t, [0, .3, .62, 1], [138, 88, 8, -62]); sx = np.interp(t, [0, .3, .62, 1], [.20, .30, .34, .56]); yw = np.interp(t, [0, .62, .8, 1], [0, 0, 26, 152]); o = np.array([sg*sx*.55, 2.12, -.08]); q = np.radians(a_); w = np.radians(yw)
        d = np.array([sg*(.10+np.sin(w)*np.cos(q)), np.sin(q), np.cos(q)*np.cos(w)]); d /= np.linalg.norm(d); h = BV.ray_cast(b_(o), V(tuple(b_(d))), 2.)
        if h[0] is not None: nr = h[1] if h[1].dot(b_(d)) > 0 else -h[1]; H.append((h[0], nr))
    Pn = np.array([h[0][:] for h in H]); Nn = np.array([h[1][:] for h in H])
    for _ in range(3): Pn[1:-1] = (Pn[:-2]+2*Pn[1:-1]+Pn[2:])/4; Nn[1:-1] = (Nn[:-2]+2*Nn[1:-1]+Nn[2:])/4
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True); T_ = np.gradient(Pn, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); S_ = np.cross(T_, Nn); S_ /= np.linalg.norm(S_, axis=1, keepdims=True); vs, fs = [], []; n = len(Pn)
    for i in range(n): c = Pn[i]+Nn[i]*.022; vs += [V(c+S_[i]*wd), V(c+S_[i]*wd*.92+Nn[i]*th), V(c-S_[i]*wd*.92+Nn[i]*th), V(c-S_[i]*wd)]
    for i in range(n-1): fs += [(i*4+k, i*4+(k+1) % 4, i*4+4+(k+1) % 4, i*4+4+k) for k in range(4)]
    add(mesh(vs, fs+[(0, 1, 2, 3), tuple((n-1)*4+k for k in range(4))]), 'cuero', 3)
    i = int(n*.60); c, u, w, nn_ = Pn[i]+Nn[i]*.048, S_[i], T_[i], Nn[i]; K_ = lambda a_, b, h_: V(c+u*a_+w*b+nn_*h_)   # hebilla
    ou, inn = [(-.062, -.045), (.062, -.045), (.062, .045), (-.062, .045)], [(-.040, -.024), (.040, -.024), (.040, .024), (-.040, .024)]; vs = [K_(*q, h_) for h_ in (-.010, .010) for l in (ou, inn) for q in l]; fs = []
    for k in range(4): j = (k+1) % 4; fs += [(8+k, 8+j, 12+j, 12+k), (k, 4+k, 4+j, j), (k, j, 8+j, 8+k), (4+k, 12+k, 12+j, 4+j)]
    add(mesh(vs, fs), 'bronce', 3); return n
print('RES correas, puntos', strap(1), strap(-1))
# ---- una sola malla con un solo desplegado
dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = list(M); bl = bm.verts.layers.int.new('hueso')
for o, bone in OB:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); i0 = len(bm.verts); f0 = len(bm.faces); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); k = mats.index(o.data.materials[0].name)
    for v in bm.verts[i0:]: v[bl] = bone
    for f in bm.faces[f0:]: f.material_index = k
for o, _ in OB: bpy.data.objects.remove(o)
me = bpy.data.meshes.new('mochila'); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('mochila', me); sc.collection.objects.link(ob); [me.materials.append(M[k]) for k in mats]; bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=.0025, area_weight=.35); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=.0025); bpy.ops.object.mode_set(mode='OBJECT')
# ---- horneado
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'; sc.render.bake.margin = 8; sc.world = bpy.data.worlds.new('w')
def bake(name, kind, what=None, samples=24, linear=True):
    im = bpy.data.images.new(name, SZ, SZ, float_buffer=False); im.colorspace_settings.name = 'Non-Color' if linear else 'sRGB'; sc.cycles.samples = samples
    for p in PASS.values():
        p['im'].image = im; T = p['T']; T.nodes.active = p['im']; [T.links.remove(l) for l in list(p['out'].inputs['Surface'].links)]
        if what: [T.links.remove(l) for l in list(p['em'].inputs['Color'].links)]; T.links.new(p[what], p['em'].inputs['Color']); T.links.new(p['em'].outputs[0], p['out'].inputs['Surface'])
        else: T.links.new(p['pr'].outputs[0], p['out'].inputs['Surface'])
    bpy.ops.object.bake(type=kind); im.filepath_raw = f'{TX}/pack_{name}.png'; im.file_format = 'PNG'; im.save(); print('RES horneado', name, flush=True)
ALL = dict(color=('EMIT', 'color', 16, False), metal=('EMIT', 'metal', 8), glow=('EMIT', 'glow', 1), rough=('ROUGHNESS', None, 8), normal=('NORMAL', None, 16), ao=('AO', None, 48))
for k in (a[3].split(',') if len(a) > 3 else ALL):   # '-' = solo la malla
    if k in ALL: bake(k, *ALL[k])
# ---- malla
me.calc_loop_triangles(); lv = np.array([l.vertex_index for l in me.loops]); co = np.array([v.co[:] for v in me.vertices]); no = np.array([n.vector[:] for n in me.corner_normals]); uv = np.array([d.uv[:] for d in me.uv_layers.active.data]); bn = np.array([d.value for d in me.attributes['hueso'].data]); tri = np.array([t.loops[:] for t in me.loop_triangles])
yup = lambda p: np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1); key = np.round(np.hstack([lv[:, None], no*200, uv*8192])).astype(np.int64); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); np.savez(OUT, P=yup(co)[lv[fi]], N=yup(no)[fi], U=np.stack([uv[fi][:, 0], 1-uv[fi][:, 1]], 1), F=inv.ravel()[tri], B=bn[lv[fi]]); P = yup(co)
print('RES mochila', len(tri), 'triangulos', len(fi), 'vertices; caja', P.min(0).round(2), P.max(0).round(2))
