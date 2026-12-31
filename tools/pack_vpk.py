"""Empaqueta carpetas en un VPK v1 de un solo archivo. Uso: pack_vpk.py <salida.vpk> <carpeta> [carpeta...]  (las ultimas pisan a las primeras)"""
import sys, os, struct, zlib, collections
out, F = sys.argv[1], {}
for r in sys.argv[2:]:
    for d,_,fs in os.walk(r):
        for f in fs: p = os.path.join(d,f); F[os.path.relpath(p,r).replace(os.sep,'/').lower()] = p
tree = collections.defaultdict(lambda: collections.defaultdict(list)); data = bytearray()
for k in sorted(F):
    d,f = k.rsplit('/',1) if '/' in k else (' ',k); n,_,e = f.rpartition('.'); b = open(F[k],'rb').read()
    tree[e][d].append((n,zlib.crc32(b),len(data),len(b))); data += b
z = lambda s: s.encode()+b'\0'; t = b''
for e in tree:
    t += z(e)
    for d in tree[e]:
        t += z(d)+b''.join(z(n)+struct.pack('<IHHIIH',c,0,0x7fff,o,l,0xffff) for n,c,o,l in tree[e][d])+b'\0'
    t += b'\0'
t += b'\0'
open(out,'wb').write(struct.pack('<III',0x55aa1234,1,len(t))+t+data); print(len(F),'archivos',os.path.getsize(out),'bytes')
