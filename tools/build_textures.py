"""Texturas de Sniper y de su mochila cohete para Deadlock: color, relieve hemi-octaedrico + rugosidad, brillo propio y tono de sombra.
blender -b --factory-startup --python build_textures.py -- <png de Dota> <salida> <parte>   (pack, rocket y harpoon usan los mapas horneados de assets/tex_src)"""
import sys, os, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, texlib as X; from texlib import *
D, O, part = sys.argv[sys.argv.index('--')+1:][:3]; D, O = os.path.abspath(D), os.path.abspath(O); X.O = O; os.makedirs(O, exist_ok=True)
B = {'body': 'sniper_body', 'bracer': 'sniper_bracer', 'cape': 'sniper_cape', 'hat': 'sniper_headitem', 'shoulder': 'sniper_shoulder', 'gun': 'sniper_gun', 'pack': 'pack', 'rocket': 'rocket', 'harpoon': 'harpoon'}[part]; OWN = part in ('pack', 'rocket', 'harpoon'); S_ = os.path.dirname(os.path.abspath(__file__))+f'/../assets/tex_src/{part}_'
def find(k): r = sorted(glob.glob(f'{D}/{B}_{k}*.png')) if not OWN else [S_+k+'.png']; assert r, (B, k); return r[0]
def rgba(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].copy()
def fit(a, H):
    while a.shape[0] < H: a = up(a, 2)
    return a if a.shape[0] == H else down(a, a.shape[0]//H)
def sm(a, lo, hi): t = np.clip((a-lo)/(hi-lo), 0, 1); return t*t*(3-2*t)
def save4(a, al, n):
    h, w = a.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; b = np.empty((h, w, 4), np.float32); b[..., :3] = np.clip(a, 0, 1); b[..., 3] = np.clip(al, 0, 1); im.pixels.foreach_set(b[::-1].ravel()); im.filepath_raw = O+'/'+n+'.png'; im.file_format = 'PNG'; im.save()
c0 = load(find('color')); H = max(1024, c0.shape[0])
while c0.shape[0] < H: X.S = 2; c0 = X.enlarge(c0)
c = c0; n = fit(load(find('normal'))*2-1, H); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); m2 = np.clip(fit(rgba(find('specmask')), H), 0, 1) if not OWN else np.dstack([fit(load(S_+k+'.png'), H)[..., 0] for k in ('metal', 'rough', 'ao', 'glow')]); L = c@LUM; sat = (c.max(2)-c.min(2))/np.maximum(c.max(2), .02)
sg = 1; spec = m2[..., 0]; warm = sm(c[..., 0]-c[..., 2], .05, .20)*sm(c[..., 1]-c[..., 2], .02, .10)*sm(c[..., 1]/np.maximum(c[..., 0], .02), .55, .75)   # dorado: rojo > verde > azul
hp = L-blur(L[..., None], 3)[..., 0]; gy, gx = np.gradient(hp*.6); m = np.dstack([n[..., 0]-gx*2, n[..., 1]+sg*gy*2, np.maximum(n[..., 2], .05)]); m /= np.linalg.norm(m, axis=2, keepdims=True)
rough = np.clip(({'gun': .56, 'shoulder': .62, 'hat': .62, 'body': .74}.get(part, .78)-.34*spec-hp*.4) if not OWN else m2[..., 1]*.95-hp*.25, .16, .95); X.FLIP = sg; X.save(X.enc(m, rough), part+'_n')
# color: Dota lo oscurece y satura con su luz; aca hay que darselo hecho
g_ = np.clip(c, 0, 1); Lk = (g_@LUM)[..., None]; Ln = np.where(Lk < .5, .5*np.power(Lk/.5, 1.10), Lk)*1.02; k = np.clip(Ln+(g_/np.maximum(Lk, .01)*Ln-Ln)*1.30, 0, 1)
grey = (1-sm(sat, .15, .35))*sm(L, .15, .4); metal = np.clip({'gun': grey*.85*sm(spec, .1, .4), 'hat': warm*sm(spec, .2, .6)*.6, 'bracer': np.maximum(grey, warm*.6)*sm(spec, .3, .7)*.6, 'body': warm*sm(spec, .35, .7)*.5, 'shoulder': grey*sm(spec, .3, .7)*.6}.get(part, L*0) if not OWN else m2[..., 0]*.72, 0, 1)
if OWN: k = np.clip(c*(1.08+.30*m2[..., :1])*(.72+.28*m2[..., 2:3]), 0, 1); k = np.where(m2[..., 3:] > .3, np.clip(c*1.1, 0, 1), k)
save4(k, metal, part+'_c'); Lk = (k@LUM)[..., None]
# sombra: el mismo color mas oscuro, casi sin tinte
X.save(np.clip((Lk+(k-Lk)*1.12)*np.array([.57, .56, .59], np.float32), 0, 1), part+'_t')
wide = L-blur(L[..., None], 24)[..., 0]; ao = np.clip(.86-np.maximum(-hp, 0)*3-np.maximum(-wide, 0)*1.6, .35, 1); ao = np.clip(m2[..., 2]*1.05, .25, 1) if OWN else ao; X.save(np.dstack([ao]*3), part+'_a')
X.save(np.dstack([m2[..., 3] if OWN else L*0]*3), part+'_e'); f = lambda a: a.reshape(-1, a.shape[-1]).mean(0).round(2).tolist(); print('RES', part, H, 'metal', round(float(metal.mean()), 2), 'rug', round(float(rough.mean()), 2), 'mascara', f(m2), 'color', f(c), '->', f(k))
