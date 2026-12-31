"""Saca archivos de un vpk propio. unpack_vpk.py <vpk> <salida> <regex>"""
import sys, os, re, struct; x = open(sys.argv[1], 'rb').read(); _, _, ts = struct.unpack_from('<3I', x); i = 12; n = 0
def s():
    global i; e = x.index(0, i); r = x[i:e].decode(); i = e+1; return r
while (ext := s()):
    while (d := s()):
        while (f := s()):
            _, pre, a, o, l, _ = struct.unpack_from('<IHHIIH', x, i); i += 18; k = f'{d}/{f}.{ext}'.replace(' /', '')   # ' ' es la raiz
            if re.search(sys.argv[3], k): p = f'{sys.argv[2]}/{k}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(x[12+ts+o:12+ts+o+l]); n += 1
print(n, 'archivos')
