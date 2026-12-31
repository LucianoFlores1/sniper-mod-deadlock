"""Mete el audio de origen en los archivos de sonido de Vindicta (que sirven de molde), con el volumen del original.
blender -b --factory-startup --python build_sounds.py -- <audio de origen> <vsnd_c de Vindicta> <salida> [parte/partes]"""
import sys, os, re, glob, struct, tempfile, numpy as np, aud; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
from kv3bin import *; from sound_map import *
a_ = sys.argv[sys.argv.index('--')+1:]; RB, DL, OUT = a_[:3]; PT, NP = map(int, (a_[3] if len(a_) > 3 else '0/1').split('/')); TMP = tempfile.mkdtemp(prefix='rb_snd_')
rel = lambda f, d, e: os.path.relpath(f, d).replace('\\', '/')[7:-len(e)]   # sin 'sounds/'
def blocks(x):
    _, hv, ver, bo, bc = struct.unpack_from('<IHHII', x); E = 8+bo
    for i in range(bc): p = E+12*i; o, s = struct.unpack_from('<II', x, p+4); yield x[p:p+4], p+4+o, s, p
def loud(f):   # volumen medio de las partes que suenan
    a = aud.Sound(f); r, c = a.specs; d = a.data(); m = d.reshape(len(d), -1); n = max(int(r*.05), 1); k = max(len(m)//n, 1); e = np.sqrt((m[:k*n].reshape(k, -1)**2).mean(1)+1e-12); return float(np.sqrt((e[e > e.max()*.1]**2).mean())), float(np.abs(m).max()), len(m)/r
def frames(b):
    i = 10+((b[6]&127) << 21 | (b[7]&127) << 14 | (b[8]&127) << 7 | b[9]&127) if b[:3] == b'ID3' else 0; st = i; n = 0; BR = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]; ch = None
    while i+4 <= len(b) and b[i] == 255 and b[i+1]&0xfe == 0xfa: sr = [44100, 48000, 32000][b[i+2] >> 2 & 3]; ch = 1 if b[i+3] >> 6 == 3 else 2; i += 144000*BR[b[i+2] >> 4]//sr+(b[i+2] >> 1 & 1); n += 1
    return b[st:i], n*1152, sr, ch
src = {rel(f, RB, '.mp3'): f for e in ('mp3', 'wav') for f in glob.glob(f'{RB}/**/*.{e}', recursive=True)}; dst = {rel(f, DL, '.vsnd_c'): f for f in glob.glob(DL+'/**/*.vsnd_c', recursive=True)}
with ThreadPoolExecutor(3) as ex: L = dict(zip(src, ex.map(loud, src.values())))
P_ = pick(dst, src, {k: v[2] for k, v in L.items()})
for t, (o, m, g) in EXTRA.items(): P_[t] = (o, g); dst[t] = os.path.join(DL, '..', 'moldes', 'sounds', m+'.vsnd_c')
P_ = {t: v for t, v in P_.items() if re.search(os.environ.get('ONLY', ''), t)}
def one(it):
    i, (t, (s, g)) = it; x = open(dst[t], 'rb').read(); fs = struct.unpack_from('<I', x)[0]; q = f'{TMP}/{i}'; open(q+'_o.mp3', 'wb').write(x[fs:]); ro, _, _ = loud(q+'_o.mp3'); rs, pk, _ = L[s]
    def head(x): ct = next(b for b in blocks(x) if b[0] == b'CTRL'); k = KV3(x[ct[1]:ct[1]+ct[2]]); assert k.ok; return ct, k, k.root['m_vSound']
    ct, k, v = head(x); ch = v['m_nChannels'].v
    if v['m_flDuration'].t != 5:   # dura 1 s justo y el formato lo guarda como constante: se usa de molde un hermano con los mismos canales
        for u in sorted(glob.glob(os.path.dirname(dst[t])+'/*.vsnd_c')):
            y = open(u, 'rb').read(); c2, k2, v2 = head(y)
            if v2['m_flDuration'].t == 5 and v2['m_nChannels'].v == ch and v2['m_nLoopStart'].v == v['m_nLoopStart'].v: x, ct, k, v = y, c2, k2, v2; fs = struct.unpack_from('<I', x)[0]; break
    gain = min(ro/rs*10**(g/20), .97/pk); w = aud.Sound(src[s]).rechannel(ch).resample(44100, aud.RESAMPLE_QUALITY_HIGH if hasattr(aud, 'RESAMPLE_QUALITY_HIGH') else 2).volume(gain).data(); w = w.reshape(len(w), -1)
    # el codificador rellena con basura el ultimo bloque si queda incompleto (se oye un clic): se le dan bloques de 1152 enteros, con silencio al final o, si el sonido se repite, recortado
    w = w[:len(w)//1152*1152] if v['m_nLoopStart'].v >= 0 else np.concatenate([w, np.zeros((1152+-len(w) % 1152, w.shape[1]), w.dtype)]); aud.Sound.buffer(np.ascontiguousarray(w, np.float32), 44100).write(q+'.mp3', 44100, ch, aud.FORMAT_S16, aud.CONTAINER_MP3, aud.CODEC_MP3, 128000*ch)
    if v['m_nLoopStart'].v < 0: z = aud.Sound(q+'.mp3').data(); assert np.abs(z[-400:]).max() < .05, (t, 'clic al final')
    b, n, sr, c2 = frames(open(q+'.mp3', 'rb').read()); assert (sr, c2) == (44100, ch), (t, sr, c2)
    assert all([k.put(v['m_nSampleCount'], n), k.put(v['m_flDuration'], n/sr), k.put(v['m_nStreamingSize'], len(b))]), t
    if v['m_nLoopStart'].v == 0 and v['m_nLoopEnd'].v: assert k.put(v['m_nLoopEnd'], n-1), t
    d = k.out(); assert KV3(d).ok; o = ct[1]; assert o+ct[2] == fs, 'CTRL no es el ultimo bloque'; y = bytearray(x[:o]); struct.pack_into('<I', y, ct[3]+8, len(d)); y += d; struct.pack_into('<I', y, 0, len(y)); f = f'{OUT}/sounds/{t}.vsnd_c'; os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'wb').write(bytes(y)+b); return t, s, n/sr, 20*np.log10(gain)
with ThreadPoolExecutor(3) as ex: r = list(ex.map(one, [x for x in enumerate(P_.items()) if x[0] % NP == PT]))
print('RES', len(r), 'sonidos;', len({s for _, s, _, _ in r}), 'distintos; ganancia', round(min(x[3] for x in r), 1), 'a', round(max(x[3] for x in r), 1), 'dB')
for t, s, d, g in r[::max(len(r)//14, 1)]: print('RES ', t.split('/')[-1], '<-', s.split('/')[-1], round(d, 2), 's')
