"""Trae archivos compilados de un .vpk a una carpeta.  fetch.py <pak01_dir.vpk> <salida> <lista.json, lista.txt o ruta> ..."""
import sys, os, json, struct
def lookup(pak, names):
    b = open(pak, 'rb').read(); p = 28; r = {}
    def z():
        nonlocal p; e = b.index(0, p); s = b[p:e].decode('latin1'); p = e+1; return s
    while (x := z()):
        while (d := z()):
            while (n := z()):
                crc, pre, ar, off, ln, _ = struct.unpack_from('<IHHIIH', b, p); p += 18; f = f'{d}/{n}.{x}'
                if f in names: r[f] = (b[p:p+pre], ar, off, ln)
                p += pre
    return r
def fetch(pak, out, L):
    F = lookup(pak, L)
    for f, (pre, ar, off, ln) in F.items():
        b = pre
        if ln: h = open(pak if ar == 0x7fff else pak.replace('_dir', f'_{ar:03d}'), 'rb'); h.seek(off); b += h.read(ln)
        os.makedirs(os.path.dirname(f'{out}/{f}'), exist_ok=True); open(f'{out}/{f}', 'wb').write(b)
    return set(F)
if __name__ == '__main__':
    pak, out = sys.argv[1:3]; L = [y for x in sys.argv[3:] for y in (json.load(open(x)) if x.endswith('.json') else [l.strip() for l in open(x) if l.strip()] if x.endswith('.txt') else [x])]; L = {x if x.endswith('_c') else x+'_c' for x in L}
    F = fetch(pak, out, L); print(len(F), 'de', len(L), 'faltan', sorted(L-F)[:10])
