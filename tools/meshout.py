import bpy, bmesh, numpy as np
def emit(out, names, tag, V, N, U, D, F, ratio):
    """pasa una malla por Blender: tangentes, reduccion y 4 pesos por vertice"""
    me = bpy.data.meshes.new(tag); me.from_pydata(V.tolist(), [], F.tolist()); uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', U[F.ravel()].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.normals_split_custom_set_from_vertices((N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)).tolist())
    ob = bpy.data.objects.new(tag, me); bpy.context.scene.collection.objects.link(ob)
    for n in names: ob.vertex_groups.new(name=n)
    for v, c in zip(*np.nonzero(D > 1e-4)): ob.vertex_groups[int(c)].add([int(v)], float(D[v, c]), 'REPLACE')
    if ratio < 1:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bm.to_mesh(me); bm.free(); md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
    m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m2.calc_loop_triangles(); m2.calc_tangents(uvmap='UV'); vw = np.zeros((len(m2.vertices), len(names)))
    for v in m2.vertices:
        for g in v.groups: vw[v.index, g.group] = g.weight
    lv = np.array([l.vertex_index for l in m2.loops]); ln = np.array([n.vector[:] for n in m2.corner_normals]); lt = np.array([l.tangent[:]+(l.bitangent_sign,) for l in m2.loops]); lu = np.array([d.uv[:] for d in m2.uv_layers['UV'].data]); co = np.array([v.co[:] for v in m2.vertices])
    key = np.round(np.hstack([lv[:, None], lu*4096, ln*100, lt[:, 3:]]), 0).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); T = inv[np.array([t.loops[:] for t in m2.loop_triangles])]; vv = lv[first]; ww = vw[vv]; o = np.argsort(-ww, 1)[:, :4]; w4 = np.take_along_axis(ww, o, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-9); k = tag+(('_lo' if ratio > .3 else '_lo2') if ratio < 1 else '')
    out.update({k+'_P': co[vv], k+'_N': ln[first], k+'_T': lt[first], k+'_U': lu[first], k+'_F': T, k+'_J': o, k+'_W': w4}); print('RES', k, 'tri', len(T), 'vert', len(vv), 'min', co.min(0).round(2), 'max', co.max(0).round(2), 'sin peso', int((ww.sum(1) < .5).sum())); bpy.data.objects.remove(ob)
