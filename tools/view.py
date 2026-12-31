"""Mirador rapido: posa la malla con numpy y dibuja muchas poses de una vez en Blender (importar los glb de Dota con sus 100 clips tarda demasiado).
uso desde otro script: grid(salida, [celda...]) con celda = lista de (P, N, U, F, imagen o color)"""
import sys, os, numpy as np
def grid(out, cells, cam='tres', D=3.2, Y=1.1, HT=1.5, W=330, H=330, cols=5, lens=35, gap=60.):
    import bpy, mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mats = {}
    def mat(im):
        if im in mats: return mats[im]
        m = bpy.data.materials.new('m'); m.use_nodes = True
        if isinstance(im, str):
            n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(im); n.image.alpha_mode = 'CHANNEL_PACKED'; m.node_tree.nodes.active = n
        else: m.diffuse_color = (*im, 1)
        mats[im] = m; return m
    for i, c in enumerate(cells):
        for P, N, U, F, im in c:
            Q = np.stack([P[:, 0]+i*gap, -P[:, 2], P[:, 1]], 1); me = bpy.data.meshes.new('x'); me.vertices.add(len(Q)); me.vertices.foreach_set('co', Q.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True)
            uv = me.uv_layers.new(name='UV'); uu = U[F.ravel()].copy(); uu[:, 1] = 1-uu[:, 1]; uv.data.foreach_set('uv', uu.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.materials.append(mat(im)); o = bpy.data.objects.new('x', me); sc.collection.objects.link(o)
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
    ca = bpy.data.cameras.new('c'); ca.lens = lens; ca.clip_end = 40; co = bpy.data.objects.new('c', ca); sc.collection.objects.link(co); sc.camera = co; R = []; cov = []
    for i in range(len(cells)):
        cm = cam[i] if isinstance(cam, (list, tuple)) else cam; p = {'atras': (-.55, D, HT), 'frente': (0, -D, HT), 'lado': (D, 0, HT), 'der': (-D, 0, HT), 'tres': (D*.7, -D*.7, HT), 'tresd': (-D*.7, -D*.7, HT)}[cm]; co.location = mathutils.Vector(p)+mathutils.Vector((i*gap, 0, 0)); t = mathutils.Vector((i*gap-(.45 if cm == 'atras' else 0), 0, Y)); co.rotation_euler = (t-co.location).to_track_quat('-Z', 'Y').to_euler()
        f = f'{out}.{i}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); px = np.array(im.pixels[:]).reshape(H, W, 4); cov.append(round(float((px[..., 3] > .5).mean()*100), 1)); a = px[..., 3:]; px[..., :3] = px[..., :3]*a+np.array([.30, .33, .38])*(1-a); px[..., 3] = 1; R.append(px); os.remove(f)
    while len(R) % cols: R.append(np.full((H, W, 4), .2))
    G = np.vstack([np.hstack(R[i:i+cols]) for i in range(0, len(R), cols)][::-1]).astype(np.float32); im = bpy.data.images.new('o', G.shape[1], G.shape[0]); im.pixels.foreach_set(G.ravel()); im.filepath_raw = out; im.file_format = 'PNG'; im.save(); print('RES', out, 'cobertura %', cov)
