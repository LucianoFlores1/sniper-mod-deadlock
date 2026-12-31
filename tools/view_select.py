"""La pantalla de seleccion de heroe con la camara del mapa del juego (maps/ui/hero_prefabs/hornet.vpk) y cuanto ocupa el personaje.
blender -b --factory-startup --python view_select.py -- salida.png animacion_vieja ...   ('=' delante: la malla de Vindicta; '@animacion de Dota:segundo:opciones' para probar menu())"""
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); from view_sn import *; import bpy, mathutils
CAM, CANG, FOV, ORG, R = (17.340124, 99.424271, 91.428223), (-7.57516, 272.937531, .615868), 60., np.array([0, 0, 32.]), 620
def rot(a): p, y, r = np.radians(a); Rz = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]]); Ry = np.array([[np.cos(p), 0, np.sin(p)], [0, 1, 0], [-np.sin(p), 0, np.cos(p)]]); Rx = np.array([[1, 0, 0], [0, np.cos(r), -np.sin(r)], [0, np.sin(r), np.cos(r)]]); return Rz@Ry@Rx
def vind(P, Q, ix, f):   # malla original, para comparar tamanos
    O = []
    for n in VI.g['nodes']:
        if 'mesh' not in n or 'lod' in n.get('name', '') or 'ghost' in n.get('name', ''): continue
        J = VI.g['skins'][n['skin']]['joints']; nm = [VI.names[j] for j in J]
        for p in VI.g['meshes'][n['mesh']]['primitives']:
            a = p['attributes']; ac = lambda i, t, k: np.frombuffer(VI.B, t, VI.g['accessors'][i]['count']*k, VI.g['bufferViews'][VI.g['accessors'][i]['bufferView']].get('byteOffset', 0)+VI.g['accessors'][i].get('byteOffset', 0)).reshape(-1, k); X = VI.acc(a['POSITION']); ct = lambda i: {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[VI.g['accessors'][i]['componentType']]
            j = ac(a['JOINTS_0'], ct(a['JOINTS_0']), 4); w = ac(a['WEIGHTS_0'], ct(a['WEIGHTS_0']), 4).astype(float); w = w/w.sum(1, keepdims=True); F = ac(p['indices'], ct(p['indices']), 1).reshape(-1, 3).astype(int); V = np.zeros_like(X)
            for c in range(4):
                for b in np.unique(j[:, c]):
                    s = (j[:, c] == b) & (w[:, c] > 0); x = nm[b]
                    if x in ix and x in VB and s.any(): V[s] += w[s, c, None]*(P[f, ix[x]]+qrot(qmul(Q[f, ix[x]], qinv(VB[x][1])), X[s]-VB[x][0]))
                    elif s.any(): V[s] += w[s, c, None]*(P[f, ix['head']]+X[s]-VB['head'][0])
            O.append((V, X*0, np.zeros((len(X), 2)), F, (.5, .5, .6)))
    return O
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; M = rot(CANG); GA = np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]); cells = []
    for q in a[1:]:
        if q[0] == '@': g = q[1:].split(':'); kw = eval('dict('+(g[2] if len(g) > 2 else '')+')'); r = menu(g[0], float(g[1]), **kw); G_ = cell(r[4], r[5], r[0].idx, 0)
        else: k = q.lstrip('='); c, ts, T, R_ = tracks_dmx(f'{DEC}{M_}hornet_{k}.dmx')
        if q[0] == '@': pass
        elif q[0] == '=': P_, Q_ = c.fk(T, R_); G_ = vind(P_, Q_, c.idx, 0)
        else: r = finish(k, c, ts, T, R_, opts(k)); G_ = cell(r[4], r[5], c.idx, 0)
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
        for P, N, U, F, t in G_:
            V = (P@GA.T)*39.3701+ORG; me = bpy.data.meshes.new('x'); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); uv = me.uv_layers.new(name='UV'); uu = U[F.ravel()].copy(); uu[:, 1] = 1-uu[:, 1]; uv.data.foreach_set('uv', uu.astype(np.float32).ravel()); m = bpy.data.materials.new('m'); m.use_nodes = True
            if isinstance(t, str): n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(t); n.image.alpha_mode = 'CHANNEL_PACKED'; m.node_tree.nodes.active = n
            else: m.diffuse_color = (*t, 1)
            me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('x', me))
        cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.angle = np.radians(FOV); cd.clip_end = 2000; X = np.eye(4); X[:3, 0], X[:3, 1], X[:3, 2], X[:3, 3] = -M[:, 1], M[:, 2], -M[:, 0], CAM; co.matrix_world = mathutils.Matrix(X.tolist())
        sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'; sc.display.shading.show_cavity = True; sc.render.resolution_x = sc.render.resolution_y = R; sc.render.film_transparent = True; f = a[0]+'.tmp.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); p = np.array(im.pixels[:], np.float32).reshape(R, R, 4); yy, xx = np.where(p[..., 3] > .5)
        print('RES', q, 'ocupa %.1f %%; arriba %.0f %%, abajo %.0f %%; de %.0f a %.0f %% del ancho' % ((p[..., 3] > .5).mean()*100, yy.max()/R*100, yy.min()/R*100, xx.min()/R*100, xx.max()/R*100)); p[..., :3] = p[..., :3]*p[..., 3:]+.3*(1-p[..., 3:]); p[..., 3] = 1; cells.append(p); os.remove(f)
    G_ = np.hstack(cells); o = bpy.data.images.new('o', G_.shape[1], G_.shape[0]); o.pixels = G_.ravel(); o.filepath_raw = a[0]; o.file_format = 'PNG'; o.save()
