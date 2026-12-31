"""Lector de KV3 binario v4/v5 (LZ4) que recuerda donde esta guardado cada numero, para cambiarlo sin mover nada."""
import struct
from s2res import lz4d, lz4c
SZ = {3: 8, 4: 8, 5: 8, 11: 4, 12: 4, 19: 4, 20: 2, 21: 2, 23: 1}; FM = {3: '<q', 4: '<Q', 5: '<d', 11: '<i', 12: '<I', 19: '<f', 20: '<h', 21: '<H', 23: '<B'}
CONST = {1: None, 13: True, 14: False, 15: 0, 16: 1, 17: 0., 18: 1., 26: 0}
class Num:
    __slots__ = ('v', 'b', 'o', 't')
    def __init__(s, v, b=None, o=0, t=0): s.v, s.b, s.o, s.t = v, b, o, t
class Buf:
    def __init__(s, data, n1, n2, n4, n8, start=0):
        s.d = data; p = start; s.p = {1: p}; p += n1; p += -p % 2 if n2 else 0; s.p[2] = p; p += 2*n2; p += -p % 4 if n4 else 0; s.p[4] = p; p += 4*n4; p += -p % 8 if n8 else 0; s.p[8] = p; p += 8*n8; s.end = p; s.lim = {1: start+n1, 2: s.p[2]+2*n2, 4: s.p[4]+4*n4, 8: s.p[8]+8*n8}
    def num(s, t): z = SZ[t]; o = s.p[z]; s.p[z] += z; return Num(struct.unpack_from(FM[t], s.d, o)[0], s.d, o, t)
    def i4(s): return s.num(11).v
    def done(s): return all(s.p[k] == s.lim[k] for k in s.p)
class KV3:
    def __init__(s, b):
        s.raw = b; s.ver = b[0]; assert b[1:4] == b'3VK' and struct.unpack_from('<I', b, 20)[0] == 1; h = struct.unpack_from('<4I2H6I', b, 28); n1, n4, n8, ntypes, nobj, narr, ut, ct, nblk, nblob, n2, _ = h; assert not nblob, 'con bloques binarios'   # los bloques vacios no guardan datos
        if s.ver == 4:
            s.bufs = [lz4d(b[72:72+ct], ut)]; B = Buf(s.bufs[0], n1, n2, n4, n8); s.A = s.B = B; ns = B.i4(); p = B.end; s.S = []
            for _ in range(ns): e = s.bufs[0].index(0, p); s.S.append(s.bufs[0][p:e].decode()); p = e+1
            s.t = p; s.tend = B.end+ntypes; s.ol = None; s.tail = b[72+ct:]
        else:
            u1, c1, u2, c2, m1, m2, m4, m8, _, mo, ma, _ = struct.unpack_from('<12I', b, 72); s.bufs = [lz4d(b[120:120+c1], u1), lz4d(b[120+c1:120+c1+c2], u2)]; s.A = Buf(s.bufs[0], n1, n2, n4, n8); ns = s.A.i4(); s.S = []; p = 0
            for _ in range(ns): e = s.bufs[0].index(0, p); s.S.append(s.bufs[0][p:e].decode()); p = e+1
            s.A.p[1] = p; s.ol = Buf(s.bufs[1], 0, 0, mo, 0); s.B = Buf(s.bufs[1], m1, m2, m4, m8, s.ol.end); s.t = s.B.end; s.tend = s.t+ntypes; s.tail = b[120+c1+c2:]
        s.root = s.val(s.B, s.typ()); s.ok = s.A.done() and s.B.done() and s.t == s.tend
    def typ(s):
        d = s.bufs[-1]; t = d[s.t]; s.tp = s.t; s.t += 1
        if t & 0x80: s.t += 1; t &= 0x3f
        return t
    def val(s, B, t):
        if t in CONST: return Num(CONST[t], None, s.tp, t)
        if t in SZ: return B.num(t)
        if t == 2: o = B.p[1]; B.p[1] += 1; return bool(B.d[o])
        if t == 6: i = B.i4(); return '' if i < 0 else s.S[i]
        if t == 7: return b''
        if t == 8: return [s.val(B, s.typ()) for _ in range(B.i4())]
        if t == 9: n = s.ol.i4() if s.ol else B.i4(); return {k: v for k, v in ((s.S[B.i4()], s.val(B, s.typ())) for _ in range(n))}
        if t in (10, 24, 25): n = B.i4() if t == 10 else B.num(23).v; u = s.typ(); X = s.A if t == 25 else B; return [s.val(X, u) for _ in range(n)]
        raise ValueError(f'tipo {t}')
    def put(s, n, v):
        if n.b is None: return n.v == v
        struct.pack_into(FM[n.t], n.b, n.o, v if n.t in (5, 19) else int(round(v))); return True
    def flag(s, n, v):   # verdadero/falso: el valor es el tipo mismo
        assert n.t in (13, 14); d = s.bufs[-1]; d[n.o] = d[n.o] & 0xc0 | (13 if v else 14); n.v, n.t = v, 13 if v else 14
    def out(s):
        c = [lz4c(x) for x in s.bufs]; h = bytearray(s.raw[:72 if s.ver == 4 else 120]); struct.pack_into('<I', h, 52, sum(map(len, c)))
        if s.ver == 5: struct.pack_into('<I', h, 76, len(c[0])); struct.pack_into('<I', h, 84, len(c[1]))
        return bytes(h)+b''.join(c)+s.tail
