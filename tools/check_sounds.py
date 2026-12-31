"""Comprueba los sonidos hechos: que esten todos los del mapa, que el encabezado coincida con el audio y que conserven canales y repeticion.  check_sounds.py"""
import sys, os, glob, struct; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from kv3bin import *; from sound_map import MAP, EXTRA; import re
A, B = H+'/../assets/snd/vindicta/', H+'/../build/snd/'; rel = lambda f, d: os.path.relpath(f, d).replace('\\', '/')
def info(f):
    x = open(f, 'rb').read(); fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', x)
    for i in range(bc):
        p = 8+bo+12*i; o, s = struct.unpack_from('<II', x, p+4)
        if x[p:p+4] == b'CTRL': v = KV3(x[p+4+o:p+4+o+s]).root['m_vSound']; return {q: v[q].v for q in ('m_nChannels', 'm_nSampleCount', 'm_flDuration', 'm_nStreamingSize', 'm_nLoopStart', 'm_nLoopEnd')}, len(x)-fs, x[fs:fs+2]
a = {rel(f, A): f for f in glob.glob(A+'**/*.vsnd_c', recursive=True)}; b = {rel(f, B): f for f in glob.glob(B+'**/*.vsnd_c', recursive=True)}
want = {k for k in a if any(re.search(m[0], k[7:-7]) for m in MAP)}; X = {f'sounds/{t}.vsnd_c': f'{H}/../assets/snd/moldes/sounds/{m}.vsnd_c' for t, (_, m, _) in EXTRA.items()}; a.update(X); want |= set(X); bad = []
for k, f in b.items():
    n, size, magic = info(f); o = info(a[k])[0]
    if n['m_nStreamingSize'] != size or n['m_nChannels'] != o['m_nChannels'] or (n['m_nLoopStart'] >= 0) != (o['m_nLoopStart'] >= 0) or abs(n['m_nSampleCount']/44100-n['m_flDuration']) > .01 or magic[0] != 255: bad.append((k, n, size, o))
print('hechos', len(b), 'de', len(want), '; faltan', sorted(want-set(b))[:5], '; de mas', sorted(set(b)-want)[:5], '; con problemas', len(bad), bad[:2]); print('quedan como en Vindicta:', sorted({re.sub(r'_?\d*\.vsnd_c$', '', k.split('/')[-1]) for k in set(a)-want}))
