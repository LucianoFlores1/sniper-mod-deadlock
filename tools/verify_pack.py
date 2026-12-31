"""Revisa el paquete: que cada archivo exista igual en disco y que todo lo que se referencia este en el paquete o en el juego. verify_pack.py <vpk> <lista de archivos del juego>"""
import sys, struct, zlib, re, collections; x = open(sys.argv[1], 'rb').read(); _, _, ts = struct.unpack_from('<3I', x); i = 12; F = {}
def s():
    global i; e = x.index(0, i); r = x[i:e].decode(); i = e+1; return r
while (ext := s()):
    while (d := s()):
        while (n := s()): c, pre, a, o, l, _ = struct.unpack_from('<IHHIIH', x, i); i += 18; b = x[12+ts+o:12+ts+o+l]; assert zlib.crc32(b) == c, n; F[f'{d}/{n}.{ext}'] = b
game = {l.split()[0].lower() for l in open(sys.argv[2], encoding='utf8', errors='replace') if l.strip()}; miss = collections.defaultdict(list); new = [f for f in F if f not in game]
for f, b in F.items():
    if f.endswith('.vpk'): assert b[:4] == b'\x34\x12\xaa\x55', f; continue   # un mapa es otro vpk: solo se mira la firma
    if not f.endswith('_c'): continue
    fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', b); assert fs <= len(b), f
    for k in range(bc):
        p = 8+bo+12*k; o, l = struct.unpack_from('<II', b, p+4)
        if b[p:p+4] == b'RERL':
            for r in re.findall(rb'[\w/.\-+]+\.v\w+', b[p+4+o:p+4+o+l]):
                r = r.decode().lower()+'_c'
                if r not in F and r not in game: miss[r].append(f)
print(len(F), 'archivos integros;', len(F)-len(new), 'reemplazan al juego;', len(new), 'nuevos'); print('por tipo', dict(collections.Counter(f.rsplit('.', 1)[1] for f in F))); print('nuevos que no son materiales:', [f for f in new if '/materials/' not in f][:10]); print('referencias que faltan:', len(miss), list(miss.items())[:8])
