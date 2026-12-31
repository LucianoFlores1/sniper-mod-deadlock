"""Ampliacion y codificacion de texturas (corre dentro de Blender)."""
import bpy, os, glob, numpy as np
D = O = None
LUM = np.array([.3, .59, .11], np.float32)
S = 4


def load(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()


def save(a, n):
    h, w = a.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    b = np.ones((h, w, 4), np.float32); b[..., :3] = np.clip(a, 0, 1); im.pixels.foreach_set(b[::-1].ravel())
    im.filepath_raw = O+'/'+n+'.png'; im.file_format = 'PNG'; im.save(); print('RES', n, w, h)


def filt(a, ax, n_out, scale, kernel, radius):
    """remuestreo separable generico a lo largo de un eje"""
    n = a.shape[ax]; x = (np.arange(n_out)+.5)/scale-.5; i0 = np.floor(x).astype(int); r = None; tot = 0
    sh = [1]*a.ndim; sh[ax] = -1
    for k in range(-radius+1, radius+1):
        w = kernel(x-(i0+k)).astype(np.float32).reshape(sh); v = np.take(a, np.clip(i0+k, 0, n-1), ax)*w
        r = v if r is None else r+v; tot = tot+w
    return r/tot


def lanczos(x, a=3):
    return np.sinc(x)*np.sinc(x/a)*(np.abs(x) < a)


def up(a, s=None):
    s = s or S
    for ax in (0, 1): a = filt(a, ax, a.shape[ax]*s, s, lanczos, 3)
    return a


def down(a, s=None):
    s = s or S
    h, w = a.shape[:2]; return a.reshape(h//s, s, w//s, s, -1).mean((1, 3))


def blur(a, r):
    k = np.exp(-.5*(np.arange(-3*r, 3*r+1)/r)**2).astype(np.float32); k /= k.sum()
    for ax in (0, 1):
        n = a.shape[ax]; idx = np.arange(n); a = sum(w*np.take(a, np.clip(idx+o, 0, n-1), ax) for w, o in zip(k, range(-3*r, 3*r+1)))
    return a


def deblock(a):
    """suaviza los cuadraditos de la compresion sin tocar los bordes"""
    r = np.zeros_like(a); t = 0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            v = np.roll(a, (dy, dx), (0, 1)); w = np.exp(-((v-a)**2).sum(2, keepdims=True)/(2*.045**2))*(1 if dx == dy == 0 else .6); r += v*w; t = t+w
    return r/t


def enlarge(a):
    src = deblock(a); hi = up(src)
    for _ in range(4):                                  # el resultado reducido debe volver a dar el original
        hi = hi+up(src-down(hi)); lo = blur(hi, 1); hi = hi+(hi-lo)*.35
        mn, mx = np.minimum.reduce, np.maximum.reduce   # recorta halos con el rango local del original
        nb = [np.roll(src, (y, x), (0, 1)) for y in (-1, 0, 1) for x in (-1, 0, 1)]
        rep = lambda q: np.repeat(np.repeat(q, S, 0), S, 1)
        hi = np.clip(hi, rep(mn(nb))-.02, rep(mx(nb))+.02)
    return np.clip(hi, 0, 1)


def one(pat): return sorted(glob.glob(D+'/'+pat))[0]


def normal(pat):
    n = load(one(pat))*2-1; return n/np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)


def curl(n, s):
    """si el signo del verde es el correcto, el relieve es integrable"""
    z = np.maximum(n[..., 2], .2); p, q = -n[..., 0]/z, s*n[..., 1]/z
    return float(np.mean(np.abs(np.gradient(p, axis=0)-np.gradient(q, axis=1))))


FLIP = 1


def enc(n, rough):
    """relieve hemi-octaedrico en RG y rugosidad en B, como lo lee pbr.vfx"""
    x, y, z = n[..., 0], n[..., 1]*FLIP, np.maximum(n[..., 2], .02); s = np.abs(x)+np.abs(y)+z; px, py = x/s, y/s
    return np.dstack([(px+py+1.003922)/2, (px-py+1.003922)/2, rough])
