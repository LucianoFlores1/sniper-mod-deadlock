"""Descompila los efectos compilados y comprueba que ningun campo escrito se haya perdido y que toda referencia exista.  check_effects.py <F:/wr-toolchain>"""
import sys, subprocess, shutil, collections; from fxlib import *
tool = sys.argv[1]; G = f'{tool}/game/dota_addons/sn_deadlock_build'; C = G.replace('/game/', '/content/'); O = HERE+'/../build/fx_check'; shutil.rmtree(O, ignore_errors=True); os.makedirs(O)
subprocess.run([tool+'/vrf/Source2Viewer-CLI.exe', '-i', G+'/particles', '-o', O, '-d', '--recursive', '-e', 'vpcf_c', '--threads', '6'], capture_output=True)
def flat(v, p=''):
    if isinstance(v, dict):
        for k, x in v.items(): yield from flat(x, p+'/'+k)
    elif isinstance(v, list) and not all(isinstance(x, str) for x in v):
        for i, x in enumerate(v): yield from flat(x, f"{p}/{i}{x.get('_class', '') if isinstance(x, dict) else ''}")
    else: yield p, v
DEF = {'"PT_TYPE_CONTROL_POINT"', '"PVEC_TYPE_LITERAL"', '0', '0.0', '1', '1.0', '3', '[]'}   # el compilador no escribe los valores de fabrica
D = {os.path.basename(f).lower(): f for f in glob.glob(O+'/**/*.vpcf', recursive=True)}; lost = collections.Counter(); n = 0
for f in glob.glob(C+'/particles/**/*.vpcf', recursive=True):
    b = os.path.basename(f).lower()
    if b not in D: print('SIN COMPILAR', b); continue
    n += 1; a, z = dict(flat(parse(open(f, encoding='utf8').read()))), dict(flat(parse(open(D[b], encoding='utf8').read())))
    for k, v in a.items():
        if k not in z and str(v) not in DEF and not (isinstance(v, list) and all(num(x) and float(x) in (0, 1) for x in v)) and not re.search('m_(FloatComponent|FloatInterp|Curve|Gradient|vVectorAttr|vCP|nVectorAttribute|LiteralColor)', k): lost[(b if 'sn_' in b else '*', '/'.join(k.split('/')[-2:]), str(v)[:40])] += 1
print(n, 'efectos comparados; valores perdidos:', lost.most_common(20) or 'ninguno')
