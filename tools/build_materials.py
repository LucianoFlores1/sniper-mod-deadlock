"""Compila texturas y crea los materiales de Sniper a partir de un material de Valve (mina_umbrella) cambiando rutas de igual largo.
build_materials.py <png> <plantilla.vmat_c> <F:/wr-toolchain>"""
import sys, os, re, struct, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from s2res import *
tex, tpl, tool = sys.argv[1:4]; AD = 'dota_addons/sn_deadlock_build/'; AC, AG = tool+'/content/'+AD, tool+'/game/'+AD; REL = 'models/heroes_staging/hornet_v3/sniper/'
OM = b'models/heroes_wip/vampirebat/materials/mina_umbrella'
SL = {'a': b'_ao_tga_74c6bf5c', 'c': b'_color_tga_198fc582', 'e': b'_selfillumask_tga_922ed376', 'n': b'_vmat_g_tnormalroughness_d52512a9', 't': b'_vmat_g_tnprtransmissivecolor_e0e2a62f'}
PARTS = tuple(os.environ.get('PARTS', 'body bracer cape hat shoulder gun pack').split()); NM = {'a': 'ao', 'c': 'color', 'e': 'glow', 'n': 'normalrough', 't': 'shade'}
def name(p, s): n = f'{REL}sn_{p}_{NM[s]}_'; return n+'0'*(len(OM)+len(SL[s])-len(n))
def comp(it):
    k, n, cs = it; os.makedirs(os.path.dirname(AC+n), exist_ok=True); shutil.copy(f'{tex}/{k}.png', AC+n+'.png'); open(AC+n+'.vtex', 'w').write(VT % (n+'.png', cs, cs))
    r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', (AC+n+'.vtex').replace('/', '\\')], capture_output=True, text=True, errors='replace', timeout=110).stdout; return k, '1 compiled, 0 failed' in r, r[-400:]
if __name__ == '__main__':
    os.makedirs(AG+REL, exist_ok=True)
    with ThreadPoolExecutor(5) as ex:
        for k, ok, log in ex.map(comp, [(f'{p}_{s}', name(p, s), 'srgb' if s in 'ct' else 'linear') for p in PARTS for s in SL]):
            if not ok: print('FALLO', k, log)
    for p in PARTS:
        vm = (REL+'sn_'+p); vm = (vm+'_'*(len(OM)-len(vm))).encode(); rep = {OM+SL[s]+b'.vtex': (name(p, s)+'.vtex').encode() for s in SL}; rep[OM+b'.vmat'] = vm+b'.vmat'; cnt = {}; vals = []
        for a, b in rep.items(): assert len(a) == len(b), (a, b)
        glow = 1.6 if p == 'pack' else 0.   # brasas y testigos de la mochila
        def fn(b):
            for a, c in rep.items():
                i = b.find(a)
                while i >= 0: b[i:i+len(a)] = c; cnt[a] = cnt.get(a, 0)+1; i = b.find(a, i+1)
            for i in range(0, len(b)-7, 1):
                v = struct.unpack_from('<d', b, i)[0]
                if abs(v-.637) < 1e-3: b[i:i+8] = struct.pack('<d', glow); vals.append('glow')
                elif abs(v-.780392) < 1e-4: b[i:i+8] = struct.pack('<d', .02); vals.append('contorno R')
                elif abs(v-.023529) < 1e-5: b[i:i+8] = struct.pack('<d', .035); vals.append('contorno GB')
        def rr(b):
            b = bytearray(b)
            for a, c in rep.items():
                h = struct.pack('<Q', mm64(a)); i = b.find(h)
                if i < 0: assert a.endswith(b'.vmat'), a; continue
                b[i:i+8] = struct.pack('<Q', mm64(c)); j = b.find(a); assert j >= 0; b[j:j+len(a)] = c
            return bytes(b)
        d = res(tpl, fn, rr); open(AG+vm.decode()+'.vmat_c', 'wb').write(d); print(vm.decode(), 'rutas', sum(cnt.values()), vals)
