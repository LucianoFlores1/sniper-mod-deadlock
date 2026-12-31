"""Muestra un efecto resumido (sin los valores por defecto).  fxshow.py nombre [nombre...]"""
import sys; from fxlib import *
F = {os.path.basename(f)[:-5]: f for f in glob.glob(FX+'/deadlock/**/*.vpcf', recursive=True)}; C = 'm_nControlPoint'
def cp(v):
    if isinstance(v, list): return '['+' '.join(str(cp(x)) for x in v)+']'
    if not isinstance(v, dict): return v.replace('resource:', '').split('/')[-1] if isinstance(v, str) else v
    t = v.get('m_nType', '').strip('"')
    if t in ('PF_TYPE_LITERAL', 'PVEC_TYPE_LITERAL'): return cp(v.get('m_flLiteralValue', v.get('m_vLiteralValue', '0')))
    if t == 'PF_TYPE_RANDOM_UNIFORM': return f"~{v.get('m_flRandomMin')}..{v.get('m_flRandomMax')}"
    if t.startswith(('PF_', 'PVEC_', 'PT_')):
        if 'm_spline' in v.get('m_Curve', {}) and v['m_Curve']['m_spline'] and v.get('m_nMapType') == '"PF_MAP_TYPE_CURVE"': return t[8:]+'('+' '.join(f"{p['x']}:{p['y']}" for p in v['m_Curve']['m_spline'])+')'
        k = {'PARTICLE': ('m_nScalarAttribute', 'm_flInput0', 'm_flInput1', 'm_flOutput0', 'm_flOutput1', 'm_flMultFactor'), 'CONTROL': (C, 'm_nVectorComponent', 'm_flMultFactor', 'm_vCPRelativePosition', 'm_vCPRelativeDir')}
        return t+'{'+', '.join(f'{a[2:]}={cp(v[a])}' for a in next((k[q] for q in k if q in t), ()) if a in v)+'}'
    return '{'+', '.join(f"{k[2:] if k[:2] == 'm_' else k}={cp(b)}" for k, b in v.items() if k != '_class')+'}'
if __name__ == '__main__':
    for n in sys.argv[1:]:
        r = parse(open(F[n], encoding='utf8').read()); print('#', n, {k[2:]: cp(v) for k, v in r.items() if k[2:] in ('nMaxParticles', 'flConstantRadius', 'ConstantColor', 'nInitialParticles', 'flConstantLifespan', 'nSequenceNumber', 'flCullRadius')})
        for k in ('m_PreEmissionOperators', 'm_Emitters', 'm_Initializers', 'm_Operators', 'm_Renderers', 'm_Children'):
            for x in r.get(k, []): print('  ', k[2:5], x.get('_class', '').strip('"').replace('C_OP_', '').replace('C_INIT_', ''), cp(x)[:620])
