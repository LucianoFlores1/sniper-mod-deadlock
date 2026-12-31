"""Cohete guiado (en lugar del cuervo) y arpon de bronce (en lugar de la estaca), con los materiales y las piezas de la mochila. Medidas en metros, adelante = +z.
blender -b --factory-startup --python make_props.py -- <rocket|harpoon> <malla.npz> <carpeta de texturas> [tamano]"""
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[sys.argv.index('--')+1:]; KIND = a[0]; sys.argv = sys.argv[:sys.argv.index('--')+1]+a[1:]
src = open(H_+'/make_jetpack.py', encoding='utf8').read(); top, rest = src.split('# respaldo acolchado y armazon', 1); end = rest[rest.index('# ---- una sola malla'):]; __file__ = H_+'/make_jetpack.py'; exec(top); Z = (0, 0, 1); up = np.array([0, .5, 0])
def Lz(prof, seg=22, c=(0, .5, 0), **k): return lathe(c, prof, seg, Z, **k)
def band(z, r, h=.018, seg=22): add(Lz([(r-.004, z-h), (r+.013, z-h*.8), (r+.013, z+h*.8), (r-.004, z+h)], seg, closed=True), 'bronce'); [add(lathe(up+np.array([np.cos(t)*(r+.013), np.sin(t)*(r+.013), z]), [(.010, -.003), (.010, .004), (.004, .009)], 5, (np.cos(t), np.sin(t), 0)), 'bronce') for t in np.linspace(0, 2*np.pi, 8, endpoint=False)]
def fin(t, pts, th, mt):   # aleta: poligono (radio, z) con espesor, girado t
    u, w = np.array([np.cos(t), np.sin(t), 0]), np.array([-np.sin(t), np.cos(t), 0]); n = len(pts); vs = [b_(up+u*r+np.array([0, 0, z])+w*s*th*(.35 if i in (1, 2) else 1)) for s in (-1, 1) for i, (r, z) in enumerate(pts)]; add(mesh(vs, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]), mt)
if KIND == 'rocket':
    add(Lz([(.03, -.52), (.13, -.50), (.165, -.42), (.172, -.10), (.172, .34)]), 'esmalte'); add(Lz([(.170, .33), (.174, .35), (.160, .46), (.128, .58), (.085, .68), (.05, .735)]), 'bronce'); add(Lz([(.052, .73), (.045, .765), (.022, .80), (.004, .815)], 16), 'aguja')
    for z in (-.40, -.04, .32): band(z, .170)
    add(Lz([(.085, -.50), (.075, -.56), (.105, -.63), (.138, -.70), (.130, -.705), (.095, -.63), (.060, -.56), (.055, -.50)], closed=True), 'acero'); add(ring(up+np.array([0, 0, -.70]), .135, .010, Z), 'cobre'); add(Lz([(.092, -.64), (.058, -.57), (.02, -.555)], 18), 'brasa')
    for k in range(4):
        t = np.pi/4+k*np.pi/2; fin(t, [(.165, -.16), (.36, -.42), (.38, -.62), (.165, -.46)], .012, 'lona'); u = np.array([np.cos(t), np.sin(t), 0]); add(tube([up+u*.165+np.array([0, 0, -.15]), up+u*.27+np.array([0, 0, -.285]), up+u*.365+np.array([0, 0, -.42])], .014, 6), 'bronce'); add(tube([up+u*.365+np.array([0, 0, -.42]), up+u*.383+np.array([0, 0, -.52]), up+u*.383+np.array([0, 0, -.63])], .013, 6), 'bronce'); fin(t, [(.165, .30), (.25, .20), (.25, .15), (.165, .16)], .009, 'bronce')
    for sx in (-1, 1): d = np.array([sx*.62, .55, .56]); d /= np.linalg.norm(d); c = up+np.array([sx*.085, .085, .50]); add(lathe(c, [(.050, -.03), (.050, .035), (.036, .045), (.036, .02)], 18, d), 'bronce'); add(lathe(c+d*.018, [(.037, 0), (.033, .014), (.018, .022), (.001, .024)], 16, d), 'vidrio')   # visores
    add(box(up+np.array([0, .185, .12]), (.05, .04, .26)), 'cobre', bevel=.01)
else:   # arpon: la punta va hacia +z, como la estaca original (abajo esta dibujado al reves y se da vuelta)
    s = .0254; c0 = (0, 0, 0); Lh = lambda prof, seg=14, **k: lathe(c0, [(r*s, -z*s) for r, z in prof], seg, Z, **k)
    add(Lh([(.05, -8.05), (.30, -7.2), (.62, -5.9), (.50, -5.6), (.36, -5.4)], 8), 'acero'); add(Lh([(.36, -5.6), (.34, 0), (.40, 5.8)], 12), 'acero')
    for k in range(3):   # garfios
        t = k*2*np.pi/3; u = np.array([np.cos(t), np.sin(t), 0]); add(tube([u*.3*s+np.array([0, 0, 6.6*s]), u*.95*s+np.array([0, 0, 5.6*s]), u*1.35*s+np.array([0, 0, 4.2*s])], .14*s, 6), 'acero')
    for z in (-4.6, -1.5, 1.6, 4.4): add(Lh([(.34, z-.28), (.60, z-.22), (.60, z+.22), (.34, z+.28)], 14, closed=True), 'bronce')
    add(Lh([(.40, 5.2), (.95, 5.4), (1.05, 6.2), (.95, 7.0), (.55, 7.3), (.45, 7.5)], 16), 'esmalte'); add(ring((0, 0, -7.6*s), .75*s, .17*s, (1, 0, 0), 18, 6), 'cobre'); add(Lh([(.98, 6.0), (1.15, 6.05), (1.15, 6.35), (.98, 6.4)], 16, closed=True), 'bronce')
exec(end.replace('/pack_', f'/{KIND}_'))
