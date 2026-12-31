"""Lee, escribe y convierte efectos de particulas de Dota 2 a Deadlock."""
import re, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); FX = HERE+'/../assets/fx'; HEAD = '<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:%s -->\n'; F65 = 'vpcf65:version{48e806a9-c210-4cd8-811a-38b5ef63b195}'; OUT = 'particles/sniper/'; SCALE = .5
TOK = re.compile(r'\s+|//[^\n]*|<!--.*?-->|(resource:"[^"]*"|"(?:[^"\\]|\\.)*"|[\[\]{}=,]|[^\s\[\]{}=,]+)', re.S)
def parse(t):
    T = [m.group(1) for m in TOK.finditer(t) if m.group(1)]; i = 0
    def val():
        nonlocal i; c = T[i]; i += 1
        if c == '{':
            d = {}
            while T[i] != '}':
                k = T[i]; assert T[i+1] == '=', T[i:i+4]; i += 2; d[k] = val()
                if T[i] == ',': i += 1
            i += 1; return d
        if c == '[':
            l = []
            while T[i] != ']':
                l.append(val())
                if T[i] == ',': i += 1
            i += 1; return l
        return c
    return val()
def text(v, n=0):
    p = '\t'*n
    if isinstance(v, dict): return '{\n'+''.join(f'{p}\t{k} = {text(b, n+1)}\n' for k, b in v.items())+p+'}'
    if isinstance(v, list): return '[ '+', '.join(v)+' ]' if all(isinstance(x, str) for x in v) else '[\n'+''.join(f'{p}\t{text(b, n+1)},\n' for b in v)+p+']'
    return v
def walk(v, f):
    if isinstance(v, dict):
        for k in list(v): v[k] = f(k, v[k], v); walk(v[k], f)
    elif isinstance(v, list): [walk(x, f) for x in v]
num = lambda s: isinstance(s, str) and re.fullmatch(r'-?\d+(\.\d+)?(e-?\d+)?', s) is not None
def mul(v, k): return [mul(x, k) for x in v] if isinstance(v, list) else {a: mul(b, k) if a in ('m_flLiteralValue', 'm_flRandomMin', 'm_flRandomMax', 'm_flOutput0', 'm_flOutput1', 'm_vLiteralValue') else b for a, b in v.items()} if isinstance(v, dict) else f'{float(v)*k:.6g}' if num(v) else v
DLL = set(json.load(open(FX+'/ops.json')))   # operaciones que conoce Deadlock
def bad(x): return isinstance(x, dict) and re.match(r'"C_(OP|INIT)_', x.get('_class', '')) and x['_class'].strip('"') not in DLL
LOST = set(); UGLY = set()
def ugly(x):
    """dibujos de Dota que se dejan afuera: los que multiplican el fondo o lo deforman (cambian como se ve el escenario) y los que no traen textura propia (solo suman un resplandor)"""
    if not x.get('_class', '').startswith('"C_OP_Render'): return False
    tx = x.get('m_vecTexturesInput'); s = x['_class'] in ('"C_OP_RenderSprites"', '"C_OP_RenderTrails"', '"C_OP_RenderRopes"') and not any(isinstance(q, dict) and 'm_hTexture' in q for q in tx or [])
    return s or 'MOD2X' in x.get('m_nOutputBlendMode', '') or 'm_flRefractAmount' in x
LEN = re.compile(r'm_flConstantRadius$|m_fRadius(Min|Max)$|m_flRadius(Min|Max)$|m_vecOutput(Min|Max)$|m_LocalCoordinateSystemSpeed(Min|Max)$|m_fSpeed(Min|Max)$|m_flInitialSpeed(Min|Max)$|m_Gravity$|m_(Max|Min)Force$|m_Offset(Min|Max)$|m_flRange$|m_flMaxLength$|m_flMinLength$|m_flTextureVWorldSize$|m_vecVelocity\w*|m_fForceAmount$|m_cubeWidth$|m_cutoffRadius$|m_renderRadius$|m_flMaxVelocity$')
import glob; DOTA = {os.path.basename(f)[:-5]: f for f in glob.glob(FX+'/dota/**/*.vpcf', recursive=True)}; DONE = {}; HD45 = {}
def port(name, cp, scale, tag, skip=()):
    key = name+tag
    if key in DONE: return OUT+key+'.vpcf'
    DONE[key] = None; s = open(DOTA[name], encoding='utf8').read(); r = parse(s); HD45[key] = re.search(r'format:(\S+) -->', s).group(1)
    for k in ('m_controlPointConfigurations', 'm_NamedValueLocals', 'm_bEnableNamedValues', 'm_NamedValueDomain'): r.pop(k, None)
    def modern(k, v, o):   # nombre viejo de la misma operacion
        if isinstance(v, dict) and v.get('_class') == '"C_INIT_CreateWithinSphere"': v['_class'] = '"C_INIT_CreateWithinSphereTransform"'; v['m_TransformInput'] = {'m_nType': '"PT_TYPE_CONTROL_POINT"', 'm_nControlPoint': v.pop('m_nControlPointNumber', '0')}
        return v
    for q in ('m_Initializers',): [modern(q, x, r) for x in r.get(q, [])]
    def keep(x):
        if bad(x): LOST.add(x['_class']); return False
        if not isinstance(x, dict): return True
        if x.get('_class') == '"C_OP_RenderCables"': return False   # el material es de Dota; las sogas hacen lo mismo
        if ugly(x): UGLY.add(name); return False
        c = x.get('m_ChildRef', ''); n = os.path.basename(c.split('"')[1])[:-5] if '"' in c else ''
        return not n or (n in DOTA and n not in skip)
    def f(k, v, o):
        if isinstance(v, list): v = [x for x in v if keep(x)]
        if k == 'm_ChildRef': return 'resource:"%s"' % port(os.path.basename(v.split('"')[1])[:-5], cp, scale, tag, skip)
        if k == 'm_nVectorComponent' and num(o.get('m_nControlPoint', '')) and o.get('m_nType') == '"PF_TYPE_CONTROL_POINT_COMPONENT"' and int(o['m_nControlPoint']) in RAD: return '0'
        if re.search(r'ControlPoint|CP', k) and num(v) and int(float(v)) in cp and 'Snapshot' not in k: return str(cp[int(float(v))])
        if LEN.match(k): return mul(v, scale)
        if k == 'm_InputValue' and o.get('_class') == '"C_INIT_InitFloat"' and o.get('m_nOutputField', '3') == '3' and o.get('m_nSetMethod', '') == '' and not (isinstance(v, dict) and 'CONTROL_POINT' in v.get('m_nType', '')): return mul(v, scale)
        return v
    RAD = {2, *[b for a, b in cp.items() if a == 2]}
    if 'm_PreEmissionOperators' in r: r['m_PreEmissionOperators'] = [x for x in r['m_PreEmissionOperators'] if keep(x)]
    walk(r, f); r.pop('m_Notes', None); [o.pop('m_nHSVShiftControlPoint', None) for o in r.get('m_Renderers', [])];   # tinte por punto de control que Deadlock no manda
    DONE[key] = r; return OUT+key+'.vpcf'
# ---- piezas propias
def L(x): return {'m_nType': '"PF_TYPE_LITERAL"', 'm_nMapType': '"PF_MAP_TYPE_DIRECT"', 'm_flLiteralValue': str(float(x))}
def R(a, b): return {'m_nType': '"PF_TYPE_RANDOM_UNIFORM"', 'm_nMapType': '"PF_MAP_TYPE_DIRECT"', 'm_flRandomMin': str(float(a)), 'm_flRandomMax': str(float(b)), 'm_nRandomMode': '"PF_RANDOM_MODE_CONSTANT"'}
def CP(n, m): return {'m_nType': '"PF_TYPE_CONTROL_POINT_COMPONENT"', 'm_nMapType': '"PF_MAP_TYPE_MULT"', 'm_nControlPoint': str(n), 'm_nVectorComponent': '0', 'm_flMultFactor': str(float(m))}
def CPR(n, a, b, c, d): return {'m_nType': '"PF_TYPE_CONTROL_POINT_COMPONENT"', 'm_nMapType': '"PF_MAP_TYPE_REMAP"', 'm_nControlPoint': str(n), 'm_nVectorComponent': '0', 'm_nInputMode': '"PF_INPUT_MODE_CLAMPED"', 'm_flInput0': str(a), 'm_flInput1': str(b), 'm_flOutput0': str(c), 'm_flOutput1': str(d)}
def CV(src, *p):
    sl = [(p[i+1][1]-p[i][1])/max(p[i+1][0]-p[i][0], 1e-6) for i in range(len(p)-1)]
    return {'m_nType': f'"PF_TYPE_{src}"', 'm_nMapType': '"PF_MAP_TYPE_CURVE"', 'm_nInputMode': '"PF_INPUT_MODE_CLAMPED"', 'm_Curve': {'m_spline': [{'x': str(float(x)), 'y': str(float(y)), 'm_flSlopeIncoming': f'{sl[max(i-1, 0)]:.5f}', 'm_flSlopeOutgoing': f'{sl[min(i, len(sl)-1)]:.5f}'} for i, (x, y) in enumerate(p)], 'm_tangents': [{'m_nIncomingTangent': '"CURVE_TANGENT_LINEAR"', 'm_nOutgoingTangent': '"CURVE_TANGENT_LINEAR"'} for _ in p], 'm_vDomainMins': [str(float(p[0][0])), str(float(min(y for _, y in p)))], 'm_vDomainMaxs': [str(float(p[-1][0])), str(float(max(y for _, y in p)))]}}
def op(c, **k): return {'_class': f'"{c}"', **{('m_'+a): b for a, b in k.items()}}
def cpt(n): return {'m_nType': '"PT_TYPE_CONTROL_POINT"', 'm_nControlPoint': str(n)}
ini = lambda f, v, **k: op('C_INIT_InitFloat', InputValue=v, nOutputField=str(f), **k); SM = '"PARTICLE_SET_SCALE_INITIAL_VALUE"'; EC = '"PARTICLE_ENDCAP_ENDCAP_ON"'
def lit(*v): return {'m_nType': '"PVEC_TYPE_LITERAL"', 'm_vLiteralValue': [str(float(x)) for x in v]}
def system(n, emit, init, ops, model, orientz=True, pre=(), maxp=None, **rk):
    return {'_class': '"CParticleSystemDefinition"', 'm_nBehaviorVersion': '12', 'm_nMaxParticles': str(maxp or n), 'm_bShouldHitboxesFallbackToRenderBounds': 'false', 'm_flConstantRadius': '1.0', **({'m_PreEmissionOperators': list(pre)} if pre else {}), 'm_Emitters': emit, 'm_Initializers': init, 'm_Operators': ops,
            'm_Renderers': [op('C_OP_RenderModels', ModelList=[{'m_model': f'resource:"{model}"'}], **({'bOrientZ': 'true'} if orientz else {}), bAnimated='true', bForceLoopingAnimation='true', modelInput={}, bAcceptsDecals='false', **rk)]}
burst = lambda n, t=0: [op('C_OP_InstantaneousEmitter', nParticlesToEmit=L(n), **({'flStartTime': L(t)} if t else {}))]
sphere = lambda cp=0, **k: op('C_INIT_CreateWithinSphereTransform', TransformInput=cpt(cp), **k)
