"""Busca recursos del juego que el mod usa pero que otro mod instalado esta cambiando.
overlaps.py <carpeta game de Deadlock> <mi paquete .vpk> <salida.txt> <raices del juego, separadas por coma>
Sigue las referencias desde todo lo que trae el paquete (y desde las raices que se le pasen) y anota en la salida lo que hay que restaurar con el archivo original del juego."""
import sys, struct, re, os, glob
def index(p):
    with open(p, 'rb') as h: _, v, ts = struct.unpack('<3I', h.read(12)); b = 12 if v == 1 else 28; h.seek(b); x = h.read(ts)
    i = 0; D = {}
    def s():
        nonlocal i; e = x.index(0, i); r = x[i:e].decode('utf8', 'replace'); i = e+1; return r
    while (ext := s()):
        while (d := s()):
            while (f := s()): _, pre, a, o, l, _ = struct.unpack_from('<IHHIIH', x, i); i += 18; D[f'{d}/{f}.{ext}'.replace(' /', '')] = (p, x[i:i+pre], a, o, l, b+ts); i += pre
    return D
def read(e):
    p, pre, a, o, l, base = e
    if not l: return pre
    with open(p if a == 0x7fff else p.replace('_dir', f'_{a:03d}'), 'rb') as h: h.seek(o+(base if a == 0x7fff else 0)); return pre+h.read(l)
def block(b, name):
    _, hv, ver, bo, bc = struct.unpack_from('<IHHII', b); E = 8+bo
    for i in range(bc):
        p = E+12*i
        if b[p:p+4] == name: o, s = struct.unpack_from('<II', b, p+4); return p+4+o, s
def refs(b):
    q = block(b, b'RERL')
    if not q: return []
    q = q[0]; ro, n = struct.unpack_from('<II', b, q); r = []
    for j in range(n): e = q+ro+16*j; z = e+8+struct.unpack_from('<q', b, e+8)[0]; r.append(b[z:b.index(0, z)].decode())
    return r
def tex(b): q = block(b, b'DATA')[0]; return struct.unpack_from('<4f', b, q+4)   # color y opacidad promedio
if __name__ == '__main__':
    G_, mine, out, roots = sys.argv[1:5]; G = index(G_+'/core/pak01_dir.vpk'); G.update(index(G_+'/citadel/pak01_dir.vpk')); M = index(mine); O = {}
    for p in sorted(glob.glob(G_+'/citadel/addons/pak*_dir.vpk'), reverse=True):   # el numero mas chico manda
        if not re.search(r'pak0[12]_dir', p): O.update(index(p))
    R = [r for r in roots.split(',') if r]; st = [*M, *(k for k in G if any(k.startswith(r) for r in R))]; seen = set(); need = []; same = 0
    while st:
        k = st.pop()
        if k in seen or (k not in M and k not in G): continue
        seen.add(k)
        if re.search(r'\.(vpcf|vmat|vmdl|vsnap|vmesh|vnmclip|vnmgraph)_c$', k): st += [r+'_c' for r in refs(read(M.get(k) or G[k]))]
        if k in O and k not in M and k in G:
            a, b = read(G[k]), read(O[k])
            if k.endswith('vtex_c') and max(abs(x-y) for x, y in zip(tex(a), tex(b))) < .01: same += 1; continue   # misma imagen, otra compresion
            if a == b: same += 1; continue
            need.append(k); print(os.path.basename(O[k][0])[:5], k, *(['original', [round(x, 2) for x in tex(a)], 'ajeno', [round(x, 2) for x in tex(b)]] if k.endswith('vtex_c') else []))
    open(out, 'w').write('\n'.join(sorted(need))+'\n'); print(len(seen), 'recursos revisados;', len(need), 'cambiados por otro mod;', same, 'pisados pero iguales')
