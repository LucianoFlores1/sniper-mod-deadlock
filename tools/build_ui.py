"""Ajusta el retrato y el arma de Sniper (archivos de Dota 2 instalados) a la interfaz de Deadlock; los iconos salen de la silueta de los modelos propios (mochila, cohete, arpon).
blender -b --factory-startup --python build_ui.py -- <F:/wr-toolchain>"""
import bpy, sys, os, struct, subprocess, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from s2res import VT
tool = sys.argv[sys.argv.index('--')+1]; U = HERE+'/../assets/ui/panorama/images/'; C = tool+'/content/dota_addons/sn_deadlock_build/'; H = 'panorama/images/heroes/'; A = 'panorama/images/hud/abilities/hornet/'
def load(p): im = bpy.data.images.load(U+p+'.png'); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
def fit(a, w, h, top=0.):   # recorta a la proporcion pedida y escala con interpolacion bicubica suave
    q, r = a.shape[:2]; cw = min(r, q*w/h); ch = cw*h/w; x0 = (r-cw)/2; y0 = (q-ch)*top
    def ax(n, o, s, m): c = o+(np.arange(n)+.5)*s/n-.5; i = np.floor(c).astype(int); f = c-i; k = lambda t: np.where(np.abs(t) < 1, 1.5*np.abs(t)**3-2.5*t**2+1, np.where(np.abs(t) < 2, -.5*np.abs(t)**3+2.5*t**2-4*np.abs(t)+2, 0)); return np.clip(i[:, None]+np.arange(-1, 3), 0, m-1), np.stack([k(f+1), k(f), k(f-1), k(f-2)], 1)
    iy, wy = ax(h, y0, ch, q); ix, wx = ax(w, x0, cw, r); t = (a[iy]*wy[:, :, None, None]).sum(1); return np.clip((t[:, ix]*wx[None, :, :, None]).sum(2), 0, 1).astype(np.float32)
def portrait(W, H, z=1., cx=.5, cy=.5, tint=(1, 1, 1), sat=1., rim=0.):
    """retrato sin el fondo verdoso: se quita lo oscuro y verdoso que toca el borde"""
    a = load('heroes/selection/npc_dota_hero_sniper_png')[2:-2, 2:-2]; h, w = a.shape[:2]; c = a[..., :3]; bg = (c[..., 0] < np.minimum(c[..., 1], c[..., 2])*.80) & (c.max(-1) < .62); g = np.zeros((h, w), bool); g[0] = g[:h*2//3, 0] = g[:h*2//3, -1] = True; g &= bg
    for _ in range(300):
        n = g.copy(); n[1:] |= g[:-1]; n[:-1] |= g[1:]; n[:, 1:] |= g[:, :-1]; n[:, :-1] |= g[:, 1:]; n &= bg
        if (n == g).all(): break
        g = n
    al = np.clip((smooth(1-g.astype(np.float32), 3)-.35)/.5, 0, 1); q = np.dstack([c*al[..., None], al]); p = max(int(h*.12), 1); q = np.pad(q, ((p, 0), (0, 0), (0, 0))); h2, w2 = q.shape[:2]; cw = min(w2, h2*W/H)/z; ch = cw*H/W; x0, y0 = int(np.clip(cx*w2-cw/2, 0, w2-cw)), int(np.clip(cy*h2-ch/2, 0, h2-ch))
    r = fit(q[y0:y0+int(ch), x0:x0+int(cw)], W, H); r[..., :3] = np.clip(r[..., :3]/np.maximum(r[..., 3:], 1e-3), 0, 1); bl = np.dstack([smooth(r[..., i], 5) for i in range(3)]); m = np.clip(r[..., :3]+.45*(r[..., :3]-bl), 0, 1); l = m.mean(-1, keepdims=True); r[..., :3] = np.clip((l+(m-l)*sat)*np.array(tint), 0, 1)
    if rim: y, x = np.mgrid[-1:1:H*1j, -1:1:W*1j]; r[..., 3] *= np.clip((1.-np.hypot(x/.93, (y+.02)/.94)**2.6)/.10, 0, 1); k = np.clip(smooth(np.pad(r[..., 3], 0), 2*int(rim)+1)*3, 0, 1); r = np.dstack([r[..., :3]*r[..., 3:], np.maximum(k, r[..., 3])]); r[..., :3] /= np.maximum(r[..., 3:], 1e-3)   # borde negro, como los iconos del mapa
    return r.astype(np.float32)
def shape(npz, R, zoom=.92, S=137, ss=4, off=(0, 0), th=.45, extra=None):
    """silueta blanca de un modelo, con las uniones entre piezas marcadas como lineas"""
    z = np.load(HERE+f'/../assets/{npz}.npz'); P, N, F_ = z['P']@R.T, z['N']@R.T, z['F']; n = S*ss; lo, hi = P[:, :2].min(0), P[:, :2].max(0); k = n*zoom/(hi-lo).max(); Q = (P[:, :2]-(lo+hi)/2)*[k, -k]+n/2+np.array(off)*n; D = np.full((n, n), -1e9); G = np.zeros((n, n, 3))
    for t in F_:
        q = Q[t]; x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int)+1, n); d = (q[1, 0]-q[0, 0])*(q[2, 1]-q[0, 1])-(q[2, 0]-q[0, 0])*(q[1, 1]-q[0, 1])
        if x1 <= x0 or y1 <= y0 or abs(d) < 1e-9: continue
        Y, X = np.mgrid[y0:y1, x0:x1]+.5; u = ((X-q[0, 0])*(q[2, 1]-q[0, 1])-(q[2, 0]-q[0, 0])*(Y-q[0, 1]))/d; v = ((q[1, 0]-q[0, 0])*(Y-q[0, 1])-(X-q[0, 0])*(q[1, 1]-q[0, 1]))/d; w = 1-u-v; ok = (u >= -.01) & (v >= -.01) & (w >= -.01); dz = w*P[t[0], 2]+u*P[t[1], 2]+v*P[t[2], 2]; s = D[y0:y1, x0:x1]; ok &= dz > s; s[ok] = dz[ok]; G[y0:y1, x0:x1][ok] = (w[..., None]*N[t[0]]+u[..., None]*N[t[1]]+v[..., None]*N[t[2]])[ok]
    m = D > -1e8; e = np.zeros((n, n)); dd = np.where(m, D, D[m].min()); sz = np.ptp(P[:, 2])
    for ax in (0, 1): e = np.maximum(e, np.linalg.norm(G-np.roll(G, 3, ax), axis=-1)*.8); e = np.maximum(e, np.abs(dd-np.roll(dd, 3, ax))/sz*9)
    ln = smooth(np.clip((e-th)/.25, 0, 1).astype(np.float32), 5); inner = smooth(m.astype(np.float32), 13) > .97; al = m*(1-np.clip(ln*2.2, 0, 1)*inner)
    if extra is not None: al = np.maximum(al, extra(n)*(smooth(m.astype(np.float32), 15) < .02))
    return np.dstack([np.ones((S, S, 3)), al.reshape(S, ss, S, ss).mean((1, 3))]).astype(np.float32)
def rot(*s):   # giros sucesivos en grados: ('x', 20), ('z', 45)...
    M = np.eye(3)
    for ax, d in s: c, q = np.cos(np.radians(d)), np.sin(np.radians(d)); M = {'x': np.array([[1, 0, 0], [0, c, -q], [0, q, c]]), 'y': np.array([[c, 0, q], [0, 1, 0], [-q, 0, c]]), 'z': np.array([[c, -q, 0], [q, c, 0], [0, 0, 1]])}[ax]@M
    return M
def drops(*L):   # llamas o estelas: (x, y, largo, ancho, angulo) en fracciones del icono; punta hacia el angulo
    def f(n):
        Y, X = np.mgrid[0:n, 0:n]/n; o = np.zeros((n, n))
        for x, y, l, w, a in L: a = np.radians(a); u = (X-x)*np.cos(a)+(Y-y)*np.sin(a); v = -(X-x)*np.sin(a)+(Y-y)*np.cos(a); t = np.clip(u/l, 0, 1); r = w*np.where(t < .3, np.sqrt(np.clip(t/.3, 0, 1)), 1-((t-.3)/.7)**1.4); o = np.maximum(o, np.clip((r-np.abs(v))*n/2+.5, 0, 1)*(u > 0)*(u < l))
        return o
    return f
def rope(*p):   # soga curva por puntos (x, y)
    def f(n):
        q = np.array(p); t = np.linspace(0, 1, 400); k = len(q)-1; c = sum(np.outer(__import__('math').comb(k, i)*t**i*(1-t)**(k-i), q[i]) for i in range(k+1)); Y, X = np.mgrid[0:n, 0:n]/n; d = np.full((n, n), 9.)
        for x, y in c: d = np.minimum(d, np.hypot(X-x, Y-y))
        return np.clip((.022-d)*n/2+.5, 0, 1)
    return f
def smooth(a, n):   # promedio en una ventana de n pixeles
    for x in (0, 1): p = np.pad(a, [(n//2+1, n//2) if y == x else (0, 0) for y in (0, 1)], 'edge').cumsum(x); a = (np.take(p, range(n, p.shape[x]), x)-np.take(p, range(p.shape[x]-n), x))/n
    return a
def item(p, W, H):
    """objeto sobre fondo gris degradado: el fondo se estima fila por fila desde los bordes y se resta"""
    a = load(p)[7:-7, 7:-7, :3]; h, w = a.shape[:2]; L, R = np.median(a[:, :10], 1), np.median(a[:, -10:], 1); t = np.linspace(0, 1, w)[None, :, None]; d = np.abs(a-(L[:, None]*(1-t)+R[:, None]*t)).max(-1); lu = a.mean(-1); gr = smooth(np.hypot(np.gradient(lu, axis=0), np.gradient(lu, axis=1)).astype(np.float32), 3); m = smooth(np.clip((d-.045)/.06, 0, 1).astype(np.float32), 3); soft = (gr < .012) & (np.ptp(a, axis=-1) < .05); ok = m > .35; g = np.zeros((h, w), bool); g[np.unravel_index(smooth(m, 21).argmax(), m.shape)] = True
    def grow(g, ok):
        while True:
            n = g.copy(); n[1:] |= g[:-1]; n[:-1] |= g[1:]; n[:, 1:] |= g[:, :-1]; n[:, :-1] |= g[:, 1:]; n &= ok
            if (n == g).all(): return g
            g = n
    e = np.zeros((h, w), bool); e[0] = e[-1] = e[:, 0] = e[:, -1] = True; bk = grow(e & soft, soft); bk = smooth(bk.astype(np.float32), 5) > .45; ok &= ~bk; m = m*~bk; g &= ok; g[np.unravel_index((smooth(m, 21)*ok).argmax(), m.shape)] = True   # el fondo es un degradado suave que llega al borde
    g = grow(g, ok); o = np.zeros((h, w), bool); o[0] = o[-1] = o[:, 0] = o[:, -1] = True; o = grow(o & ~g, ~g); lab = ~g & ~o; big = smooth(lab.astype(np.float32), 9) > .75; g |= lab & ~grow(big, lab)   # se tapan los agujeros chicos, no el del gatillo
    al = np.clip((smooth(g.astype(np.float32), 3)-.30)/.5, 0, 1); y, x = np.where(al > .2); s_ = np.s_[max(y.min()-2, 0):y.max()+3, max(x.min()-2, 0):x.max()+3]; b = np.dstack([a*al[..., None], al])[s_]; h, w = b.shape[:2]; k = min(W*.92/w, H*.94/h); w2, h2 = int(w*k), int(h*k); r = fit(b, w2, h2); r[..., :3] /= np.maximum(r[..., 3:], 1e-3); o = np.zeros((H, W, 4), np.float32); o[(H-h2)//2:(H-h2)//2+h2, (W-w2)//2:(W-w2)//2+w2] = np.clip(r, 0, 1); return o
F = {H+'hornet_card_psd': portrait(280, 380), H+'hornet_card_gloat_psd': portrait(280, 380, 1.08, .5, .42, (1.06, 1.02, .92), 1.12), H+'hornet_card_critical_psd': portrait(280, 380, 1., .5, .5, (.92, .70, .68), .72), H+'hornet_vertical_psd': portrait(120, 200, 1.12, .52, .42), H+'hornet_sm_png': portrait(128, 128, 1.05, .5, .36, rim=3), H+'hornet_sm_psd_d09ce06e': portrait(128, 128, 1.05, .5, .36, rim=3), H+'hornet_mm_psd': portrait(50, 50, 1.12, .5, .34, rim=1), H+'guns/hornet_gun_psd': item('econ/heroes/sniper/weapon_png', 600, 300),
     A+'vindicta_flight_psd': shape('jetpack', rot(('y', 180), ('x', 14)), .70, off=(0, -.13), extra=drops((.36, .66, .32, .075, 90), (.64, .66, .32, .075, 90), (.20, .70, .20, .03, 90), (.80, .70, .20, .03, 90))),
     A+'hornet_crow_psd': shape('rocket', rot(('z', 45), ('y', 90), ('z', 38)), .80, off=(.06, -.06), extra=drops((.30, .72, .27, .06, 142), (.20, .62, .16, .03, 142), (.40, .84, .16, .03, 142))), A+'vindicta_stake_psd': shape('harpoon', rot(('y', 90), ('z', 40)), .80, off=(.07, -.06), extra=rope((.20, .72), (-.05, .98), (.45, 1.05), (.62, .80), (.95, .75)))}
def save(k, a): h, w = a.shape[:2]; os.makedirs(os.path.dirname(C+k), exist_ok=True); im = bpy.data.images.new('x', w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels = a[::-1].ravel(); im.filepath_raw = C+k+'.png'; im.file_format = 'PNG'; im.save(); open(C+k+'.vtex', 'w').write((VT % (k+'.png', 'srgb', 'srgb')).replace('"m_bNoLod" "bool" "0"', '"m_bNoLod" "bool" "1"'))
for k, a in F.items(): save(k, a)
def mips(a, w, h, n):   # del mas chico al mas grande, BGRA de 8 bits, como los guarda el juego
    return b''.join((np.clip(fit(a, max(w >> m, 1), max(h >> m, 1)) if m else a, 0, 1)*255+.5).astype(np.uint8)[..., [2, 1, 0, 3]].tobytes() for m in reversed(range(n)))
def put(k):
    """cambia solo los pixeles del archivo original del juego"""
    f = HERE+'/../assets/ui_src/'+k+'.vtex_c'; x = open(f, 'rb').read(); fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', x)
    for i in range(bc):
        p = 8+bo+12*i
        if x[p:p+4] == b'DATA': w, h, d, fm, n = struct.unpack_from('<HHHBB', x, p+4+struct.unpack_from('<I', x, p+4)[0]+20)
    a = F[k]; assert a.shape[:2] == (h, w), (k, a.shape, w, h); o = f'{tool}/game/dota_addons/sn_deadlock_build/{k}.vtex_c'; os.makedirs(os.path.dirname(o), exist_ok=True)
    if fm != 28: r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(C+k+'.vtex')], capture_output=True, text=True, errors='replace').stdout; return 'OK: 1 compiled' in r
    b = mips(a, w, h, n); assert len(b) == len(x)-fs, k; open(o, 'wb').write(x[:fs]+b); return True
R = {k: put(k) for k in F}; print('RES imagenes listas', sum(R.values()), 'de', len(F), [k for k in R if not R[k]])

def name(txt, font, W=1883, H=703):
    """el nombre como dibujo vectorial, dentro del archivo de Vindicta"""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load(font); cu.space_character = .96; o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); c = o.to_curve(bpy.context.evaluated_depsgraph_get()); P = np.array([list(p.co[:2]) for s_ in c.splines for p in (s_.bezier_points if s_.type == 'BEZIER' else s_.points)]); a, b = P.min(0), P.max(0); k = min(W*.97/(b[0]-a[0]), H*.62/(b[1]-a[1])); f = lambda v: '%.2f %.2f' % (W/2+(v[0]-(a[0]+b[0])/2)*k, H/2-(v[1]-(a[1]+b[1])/2)*k); d = ''
    for s_ in c.splines:
        p = s_.bezier_points; d += 'M'+f(p[0].co)
        for i in range(len(p)): q = p[(i+1) % len(p)]; d += 'C'+' '.join(f(v) for v in (p[i].handle_right, q.handle_left, q.co))
        d += 'Z'
    return f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">\n<path fill-rule="evenodd" clip-rule="evenodd" d="{d}" fill="white"/>\n</svg>\n'
svg = name('Sniper', 'C:/Windows/Fonts/georgiab.ttf').encode()
for n in ('vindicta', 'vindicta_localized'):
    k = H+'hero_names/'+n+'.vsvg_c'; x = open(HERE+'/../assets/ui_src/'+k, 'rb').read(); fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', x); p = 8+bo+12*(bc-1); assert x[p:p+4] == b'DATA'; o = p+4+struct.unpack_from('<I', x, p+4)[0]; i = x.index(b'<svg', o); y = bytearray(x[:i]+svg); struct.pack_into('<I', y, p+8, len(y)-o)
    if i > o: print('RES encabezado propio de', i-o, 'bytes:', bytes(x[o:i]).hex())
    struct.pack_into('<I', y, 0, len(y)); g = f'{tool}/game/dota_addons/sn_deadlock_build/{k}'; os.makedirs(os.path.dirname(g), exist_ok=True); open(g, 'wb').write(y); print('RES nombre', n, len(svg))
