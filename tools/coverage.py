"""Cuanto tapa el modelo visto desde la camara del juego (atras, sobre el hombro). blender -b --factory-startup --python coverage.py -- salida.png modelo.glb carpeta_clips clip:u ..."""
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); src = open(H_+'/view_mod.py', encoding='utf8').read().rsplit('grid(a[0]', 1)[0]; __file__ = H_+'/view_mod.py'
if 'MESH' not in os.environ: os.environ['MESH'] = '*'
exec(src); import bpy, mathutils; R = 420; cells = []
print('RES mallas', [p[0] for p in parts(w)])
for q in a[3:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; lo, hi = 9, -9; wd = [9, -9]
    for P, N, U, F, _ in pose(q):
        V = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); me = bpy.data.meshes.new('x'); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); sc.collection.objects.link(bpy.data.objects.new('x', me)); X = P[np.unique(F)]; lo = min(lo, X[:, 1].min()); hi = max(hi, X[:, 1].max()); wd = [min(wd[0], X[:, 0].min()), max(wd[1], X[:, 0].max())]
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = 24; co.location = (-.55, 3.4, 2.3); co.rotation_euler = (mathutils.Vector((-.45, 0, 1.5))-co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.show_cavity = True; sc.render.resolution_x = sc.render.resolution_y = R; sc.render.film_transparent = True; f = a[0]+'.tmp.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); p = np.array(im.pixels[:], np.float32).reshape(R, R, 4); m = p[..., 3] > .5; yy, xx = np.nonzero(m); k = R//2; z = m[k-R//10:k+R//10, k-R//10:k+R//10].mean()
    print('RES', os.path.basename(a[1]), q, 'cobertura %.1f %%; centro tapado %.0f %%; alto %.2f m; ancho %.2f m' % (m.mean()*100, z*100, hi-lo, wd[1]-wd[0])); p[..., :3] = p[..., :3]*p[..., 3:]+.3*(1-p[..., 3:]); p[..., 3] = 1; p[k, k-6:k+7, :3] = [1, 0, 0]; p[k-6:k+7, k, :3] = [1, 0, 0]; cells.append(p); os.remove(f)
G_ = np.hstack(cells); o = bpy.data.images.new('o', G_.shape[1], G_.shape[0]); o.pixels = G_.ravel(); o.filepath_raw = a[0]; o.file_format = 'PNG'; o.save()
