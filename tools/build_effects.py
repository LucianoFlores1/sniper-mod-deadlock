"""Efectos: el fuego de la mochila (solo mientras vuela), el cohete guiado en lugar del cuervo y el resto de Vindicta en bronce y fuego.  build_effects.py <F:/wr-toolchain>  (FX_ = filtro opcional)"""
import sys, colorsys, copy, subprocess; from concurrent.futures import ThreadPoolExecutor
from fxlib import *
DL = FX+'/deadlock/'; F = {os.path.basename(f)[:-5]: f for f in glob.glob(DL+'**/*.vpcf', recursive=True)}; NEW = {}; ADDON = 'sn_deadlock_build'; MD = 'models/heroes_staging/hornet_v3/sniper/'
BLOOD = re.compile(r'blood|gush|droplet|drips|spurt|splatter|_lv'); KEEP = re.compile(r'laser')   # la sangre queda como sangre y la mira laser, roja como la de Sniper
def tone(r, g, b):
    """rojos, violetas, celestes y verdes de Vindicta -> fuego y bronce"""
    h, s, v = colorsys.rgb_to_hsv(r/255, g/255, b/255); d = (h*360+60) % 360-60   # -60..300
    if s < .15 or 25 < d < 62: return r, g, b
    d = 27+max(-30, min(24, d))*.15 if d <= 25 else 24 if d > 235 or d < -30 else 40
    q = colorsys.hsv_to_rgb(d/360, min(1, s*.95), min(1, v*1.12)); return tuple(round(c*255) for c in q)
def recolor(k, v, o):
    if 'olor' in k and isinstance(v, list) and len(v) in (3, 4) and all(num(x) and '.' not in x for x in v): return [str(c) for c in tone(*map(int, v[:3]))]+v[3:]
    return v
def base(n): s = open(F[n], encoding='utf8').read(); r = parse(s); r['_f'] = re.search(r'format:(\S+) -->', s).group(1); return r
def pick(n, sec, cls, i=0): return copy.deepcopy([x for x in base(n).get(sec, []) if x['_class'].strip('"') in (cls, 'C_OP_'+cls, 'C_INIT_'+cls)][i])
def new(n, r): NEW[n] = r; return OUT+n+'.vpcf'
def child(r, *p, **k): r.setdefault('m_Children', []).extend({'m_ChildRef': f'resource:"{x}"', **{'m_'+a: b for a, b in k.items()}} for x in p)
def S(n, emit, init, ops, ren, color=None, pre=()):
    d = {'_class': '"CParticleSystemDefinition"', 'm_nBehaviorVersion': '12', 'm_nMaxParticles': str(n), 'm_bShouldHitboxesFallbackToRenderBounds': 'false'}
    if color: d['m_ConstantColor'] = [str(c) for c in color]+['255']
    if pre: d['m_PreEmissionOperators'] = list(pre)
    return {**d, 'm_Emitters': emit, 'm_Initializers': init, 'm_Operators': [op('C_OP_Decay')]+ops, 'm_Renderers': ren}
def rate(v, **k): d = op('C_OP_ContinuousEmitter', flEmitRate=v if isinstance(v, dict) else L(v), **k); return [d]
def burst_(n): return [op('C_OP_InstantaneousEmitter', nParticlesToEmit=n if isinstance(n, dict) else L(n))]
on = lambda s='jetpack': op('C_INIT_CreateOnModel', HitboxSetName=f'"{s}"'); lock = lambda s='jetpack', **k: op('C_OP_LockToBone', HitboxSetName=f'"{s}"', **k)
vel = lambda a, b: op('C_INIT_VelocityRandom', LocalCoordinateSystemSpeedMin=lit(*a), LocalCoordinateSystemSpeedMax=lit(*b))
off = lambda a, b=None, **k: op('C_INIT_PositionOffset', OffsetMin=lit(*a), OffsetMax=lit(*(b or a)), **k)
life, size, roll, alpha, tail = (lambda a, b, f=f: ini(f, R(a, b)) for f in (1, 3, 4, 7, 10)); AGE = 'PARTICLE_AGE_NORMALIZED'
over = lambda f, *p: op('C_OP_SetFloat', InputValue=CV(AGE, *p), nOutputField=str(f), nSetMethod=SM)
move = lambda g=(0, 0, 0), drag=0: op('C_OP_BasicMovement', Gravity=lit(*g), fDrag=str(drag)); end = lambda t=.15: op('C_OP_EndCapTimedDecay', flDecayTime=L(t))
hue = lambda a, b: op('C_INIT_RandomColor', ColorMin=[str(x) for x in a], ColorMax=[str(x) for x in b]); fade = lambda c, a=0, b=1: op('C_OP_ColorInterpolate', ColorFade=[str(x) for x in c], flFadeStartTime=str(a), flFadeEndTime=str(b))
def grad(x, *st):   # degradado de una textura que usa tabla de color
    for t in x.get('m_vecTexturesInput', []):
        if 'm_Gradient' in t and t.get('m_nTextureType'): t['m_Gradient']['m_Stops'] = [{'m_flPosition': str(p), 'm_Color': [str(c) for c in q]} for p, q in st]
    return x
FIRE = ((0, (190, 30, 6)), (.35, (255, 96, 14)), (.72, (255, 178, 60)), (1, (255, 246, 214)))
def set_(x, **k): x.update({'m_'+a: b for a, b in k.items()}); return x
# ---- piezas del juego que se reutilizan (dibujos y luces)
flame = lambda: [grad(pick('airheart_overheat_flames', 'm_Renderers', 'RenderSprites', i), (.45, (255, 74, 0)), (.80, (255, 168, 30)), (1, (255, 240, 190))) for i in (0, 1)]
jet = lambda ln=1.: [set_(grad(pick('airheart_jetpack_ambient_thrust_constant_stylized', 'm_Renderers', 'RenderTrails', i), *FIRE), flMaxLength=str(17.*ln), flMinLength=str(6.*ln)) for i in (0, 1)]
spark = lambda: [pick('airheart_overheat_sparks', 'm_Renderers', 'RenderTrails')]
puff = lambda: [pick('airheart_jetpack_thruster_smoke', 'm_Renderers', 'RenderSprites')]
glow = lambda s=1.: [op('C_OP_RenderSprites', vecTexturesInput=[{'m_hTexture': 'resource:"materials/particle/glows/glow07.vtex"'}], nOutputBlendMode='"PARTICLE_OUTPUT_BLEND_MODE_ADD"', flRadiusScale=L(s), bSaturateColorPreAlphaBlend='false', flOverbrightFactor=L(2), flDepthBias='6.0')]
def light(lum, rad, n, init, ops): r = base('airheart_jetpack_thruster_light'); x = r['m_Renderers'][0]; x['m_flBrightnessLumens'] = L(lum); return {**S(n, burst_(n), init, ops, [x]), 'm_flConstantRadius': str(float(rad))}
CPV = lambda m: CP(6, m)   # punto 6: rapidez del vuelo (0 quieto, 1 en movimiento), lo calcula el efecto original
def jets(t, k, rt, sp=1., bk=1.):
    """los dos chorros enganchados a las toberas; k tamano, rt cantidad, sp largo, bk cuanto se inclina hacia atras"""
    d = [on(), vel((-46*sp*bk, -7, -200*sp), (-26*sp*bk, 7, -135*sp))]
    return [new(f'sn_jet_core{t}', S(40, rate(rt*34 if not isinstance(rt, dict) else CPV(40)), [life(.10, .20), size(4.2*k, 6.*k), tail(4, 18), alpha(.8, 1)]+d+[op('C_INIT_RandomYawFlip')], [move(), lock(), over(3, (0, .75), (.3, 1), (1, .35)), over(7, (0, 1), (.6, 1), (1, 0)), end(.12)], jet(sp))),
            new(f'sn_jet_flame{t}', S(40, rate(rt*30 if not isinstance(rt, dict) else CPV(34)), [life(.17, .27), size(6.5*k, 9.5*k), roll(168, 192), op('C_INIT_RandomYawFlip'), op('C_INIT_RandomSequence', nSequenceMax='1')]+d, [move(drag=.05), lock(), over(3, (0, .35), (.25, 1), (1, .55)), over(7, (0, 1), (.55, .9), (1, 0)), end(.15)], flame()))]
def build_new():
    J = jets('', 1., 1.); B = jets('_boost', 1.25, CPV(1), 1.45, 1.7)
    J.append(new('sn_jet_glow', S(8, rate(16), [life(.16, .24), size(11, 15), on(), hue((255, 120, 30), (255, 176, 80))], [lock(), over(7, (0, 0), (.4, 1), (1, 0)), end(.1)], glow(1.2))))
    J.append(new('sn_jet_sparks', S(40, rate(22), [life(.35, .8), size(.7, 1.2), tail(.05, .16), hue((255, 193, 78), (255, 124, 37)), on(), vel((-90, -45, -260), (10, 45, -90))], [move((0, 0, -160), .03), over(3, (0, .4), (.1, 1), (.75, 1), (1, 0)), fade((174, 40, 0))], spark())))
    J.append(new('sn_jet_smoke', S(28, rate(13), [life(.7, 1.2), size(6, 9), roll(0, 360), alpha(.10, .20), op('C_INIT_RandomSequence', nSequenceMax='9'), hue((96, 84, 70), (142, 128, 112)), on(), vel((-50, -14, -190), (-20, 14, -120)), off((0, 0, -16))], [move((0, 0, 40), .09), over(3, (0, .6), (.4, 1.7), (1, 2.9)), over(7, (0, 0), (.15, 1), (.5, .6), (1, 0)), fade((60, 54, 48))], puff())))
    J.append(new('sn_jet_light', light(22, 170, 1, [life(1, 1), sphere(0), off((-22, 0, 26), bLocalCoords='true')], [op('C_OP_PositionLock', bLockRot='true')])))
    for x in NEW['sn_jet_light']['m_Operators']:   # queda prendida mientras dure el vuelo
        if x['_class'] == '"C_OP_Decay"': x['m_nOpEndCapState'] = EC
    # estelas de calor, una por tobera
    rp = pick('hornet_leap_buff_trail_leg_right', 'm_Renderers', 'RenderRopes'); T = []
    for s in 'lr':
        q = base('hornet_leap_buff_trail_leg_right'); I = [x for x in q['m_Initializers'] if x['_class'].strip('"') not in ('C_INIT_CreateWithinSphereTransform', 'C_INIT_PositionOffset', 'C_INIT_InheritVelocity')]
        for x in I:
            if x['_class'] == '"C_INIT_InitFloat"' and x.get('m_nOutputField', '3') == '3': x['m_InputValue'] = L(4.2)
            if x['_class'] == '"C_INIT_InitFloat"' and x.get('m_nOutputField') == '1': x['m_InputValue'] = L(.55)
        for x in q['m_Operators']:
            if x['_class'] == '"C_OP_SetVec"': x['m_InputValue']['m_Gradient'] = {'m_Stops': [{'m_flPosition': p, 'm_Color': c} for p, c in (('0.0', ['255', '176', '70']), ('0.18', ['236', '92', '20']), ('0.5', ['112', '62', '40']), ('1.0', ['54', '48', '44']))]}
        q['m_Initializers'] = [on('jetpack_'+s)]+I; f = q.pop('_f'); T.append(new('sn_jet_trail_'+s, {**q, '_f': f}))
    T.append(new('sn_jet_trail_smoke', S(60, rate(CPV(30)), [life(.9, 1.7), size(8, 12), roll(0, 360), ini(5, R(-25, 25)), alpha(.13, .26), op('C_INIT_RandomSequence', nSequenceMax='9'), hue((104, 90, 74), (150, 134, 116)), on(), vel((-60, -12, -150), (-20, 12, -80)), off((0, 0, -22))], [move((0, 0, 26), .08), op('C_OP_SpinUpdate'), over(3, (0, .5), (.35, 1.8), (1, 3.4)), over(7, (0, 0), (.12, 1), (.5, .55), (1, 0)), fade((58, 52, 48))], puff())))
    T.append(new('sn_jet_trail_embers', S(40, rate(CPV(18)), [life(.6, 1.2), size(.7, 1.3), tail(.04, .12), hue((255, 193, 78), (255, 110, 30)), on(), vel((-90, -50, -180), (0, 50, -60))], [move((0, 0, -60), .05), over(3, (0, .4), (.1, 1), (.7, 1), (1, 0)), fade((150, 34, 0))], spark())))
    # despegue: anillo de polvo, fogonazo y chispas en el piso
    D = [new('sn_takeoff_dust', S(30, burst_(28), [life(1.1, 1.9), size(16, 26), alpha(.35, .60), op('C_INIT_RandomSequence', nSequenceMax='9'), roll(0, 360), ini(5, R(-35, 35)), op('C_INIT_RingWave', flParticlesPerOrbit=L(28), flInitialRadius=L(16), flInitialSpeedMin=L(190), flInitialSpeedMax=L(330), bEvenDistribution='true'), hue((118, 104, 88), (164, 148, 128)), off((0, 0, 4), (0, 0, 14))], [move((0, 0, 24), .085), op('C_OP_SpinUpdate'), over(3, (0, .5), (.3, 1.5), (1, 2.5)), over(7, (0, 0), (.06, 1), (.45, .6), (1, 0)), fade((86, 78, 70))], puff())),
         new('sn_takeoff_column', S(20, burst_(16), [life(.6, 1.1), size(12, 18), alpha(.35, .65), op('C_INIT_RandomSequence', nSequenceMax='9'), roll(0, 360), sphere(0, fRadiusMax=L(14)), off((0, 0, 6), (0, 0, 60)), vel((-30, -30, 40), (30, 30, 210)), hue((130, 104, 78), (176, 150, 122))], [move((0, 0, 30), .08), over(3, (0, .5), (.4, 1.5), (1, 2.4)), over(7, (0, 0), (.08, 1), (.4, .6), (1, 0)), fade((70, 62, 56))], puff())),
         new('sn_takeoff_fire', S(20, burst_(18), [life(.25, .42), size(14, 24), roll(-18, 18), op('C_INIT_RandomYawFlip'), op('C_INIT_RandomSequence', nSequenceMax='1'), op('C_INIT_RingWave', flParticlesPerOrbit=L(18), flInitialRadius=L(8), flInitialSpeedMin=L(90), flInitialSpeedMax=L(230), bEvenDistribution='true'), off((0, 0, 4), (0, 0, 12))], [move((0, 0, 60), .09), over(3, (0, .4), (.25, 1), (1, .7)), over(7, (0, 1), (.5, .9), (1, 0))], flame())),
         new('sn_takeoff_flash', S(2, burst_(2), [life(.14, .22), size(70, 95), sphere(0), off((0, 0, 22)), hue((255, 150, 60), (255, 196, 110))], [over(3, (0, .4), (.3, 1), (1, 1.1)), over(7, (0, 1), (.4, .8), (1, 0))], glow(1.5))),
         new('sn_takeoff_sparks', S(48, burst_(44), [life(.4, 1.), size(.9, 1.7), tail(.05, .18), hue((255, 200, 90), (255, 124, 37)), op('C_INIT_RingWave', flParticlesPerOrbit=L(44), flInitialRadius=L(8), flInitialSpeedMin=L(120), flInitialSpeedMax=L(420), bEvenDistribution='true'), vel((0, 0, 40), (0, 0, 330))], [move((0, 0, -420), .035), over(3, (0, .4), (.08, 1), (.7, 1), (1, 0)), fade((174, 40, 0))], spark())),
         new('sn_takeoff_light', light(60, 260, 1, [life(.45, .45), sphere(0), off((0, 0, 30))], [over(16, (0, 1), (.3, .8), (1, 0))]))]
    # encendido mientras se prepara
    C = jets('_cast', .8, .8, .55)+[new('sn_cast_smoke', S(24, rate(32), [life(.6, 1.1), size(8, 13), roll(0, 360), alpha(.22, .42), op('C_INIT_RandomSequence', nSequenceMax='9'), hue((120, 104, 88), (170, 152, 132)), on(), vel((-60, -40, -190), (-10, 40, -110))], [move((0, 0, 30), .09), over(3, (0, .5), (.4, 1.7), (1, 2.6)), over(7, (0, 0), (.12, 1), (.5, .6), (1, 0)), fade((76, 68, 60))], puff())), new('sn_cast_sparks', S(40, rate(50), [life(.25, .6), size(.8, 1.4), tail(.05, .15), hue((255, 200, 90), (255, 124, 37)), on(), vel((-140, -110, -260), (40, 110, 30))], [move((0, 0, -260), .03), over(3, (0, .4), (.1, 1), (.75, 1), (1, 0)), fade((174, 40, 0))], spark()))]
    # dash: un golpe de propulsor por tobera (punto 0 = la tobera). Se corta solo a los .40 s; lo ultimo que se ve es el humo
    hold = op('C_OP_PositionLock', bLockRot='true'); src = lambda r=1.: sphere(0, fRadiusMax=L(r)); go = lambda v: rate(v, flEmissionDuration=L(.40)); Z = []
    for w, (x, y) in dict(piso=(.1, 0), adelante=(-1, 0), atras=(.55, 0), izquierda=(-.25, -.75), derecha=(-.25, .75)).items():   # el chorro se inclina para el lado contrario al que va
        j = lambda q: vel(*((min(x*165*q, x*110*q)-12, min(y*165*q, y*110*q)-12, -330*q), (max(x*165*q, x*110*q)+12, max(y*165*q, y*110*q)+12, -225*q)))
        c = [new(f'sn_dash_core_{w}', S(30, go(46), [life(.09, .18), size(5.2, 7.4), tail(5, 20), alpha(.85, 1), src(), j(1), op('C_INIT_RandomYawFlip')], [move(), hold, over(3, (0, .8), (.3, 1), (1, .35)), over(7, (0, 1), (.6, 1), (1, 0)), end(.1)], jet(1.5))),
             new(f'sn_dash_flame_{w}', S(30, go(40), [life(.15, .25), size(8, 11.5), roll(168, 192), op('C_INIT_RandomYawFlip'), op('C_INIT_RandomSequence', nSequenceMax='1'), src(), j(.8)], [move(drag=.05), hold, over(3, (0, .4), (.25, 1), (1, .5)), over(7, (0, 1), (.55, .9), (1, 0)), end(.12)], flame()))]
        Z.append((w, c))
    com = [new('sn_dash_glow', S(8, go(18), [life(.14, .20), size(13, 18), src(0), hue((255, 120, 30), (255, 176, 80))], [hold, over(7, (0, 0), (.3, 1), (1, 0)), end(.1)], glow(1.2))),
           new('sn_dash_sparks', S(30, go(46), [life(.25, .55), size(.8, 1.3), tail(.05, .15), hue((255, 193, 78), (255, 124, 37)), src(), vel((-120, -70, -300), (30, 70, -110))], [move((0, 0, -200), .03), over(3, (0, .4), (.1, 1), (.75, 1), (1, 0)), fade((174, 40, 0))], spark())),
           new('sn_dash_smoke', S(16, go(24), [life(.35, .60), size(6, 9), roll(0, 360), alpha(.14, .26), op('C_INIT_RandomSequence', nSequenceMax='9'), hue((104, 90, 74), (150, 134, 116)), src(), vel((-50, -16, -150), (-10, 16, -90))], [move((0, 0, 30), .09), over(3, (0, .6), (.4, 1.6), (1, 2.4)), over(7, (0, 0), (.15, 1), (.5, .6), (1, 0)), fade((60, 54, 48))], puff())),
           new('sn_dash_light', light(26, 180, 1, [life(.45, .45), src(0)], [hold, over(16, (0, 1), (.7, .8), (1, 0))]))]
    for w, c in Z: r = S(1, burst_(1), [life(.13, .13), size(26, 26), src(0), hue((255, 150, 60), (255, 196, 110))], [hold, over(3, (0, .5), (.3, 1), (1, 1.1)), over(7, (0, 1), (.4, .8), (1, 0))], glow(1.4)); child(r, *c, *com); new(f'sn_dash_{w}', r)   # el efecto madre es el fogonazo
    # escape del cohete guiado: sale por la cola (eje -x del proyectil)
    lk = op('C_OP_PositionLock', bLockRot='true'); back = lambda a, b, r=1.: sphere(0, bLocalCoords='true', fRadiusMax=L(r), LocalCoordinateSystemSpeedMin=lit(*a), LocalCoordinateSystemSpeedMax=lit(*b))
    K = [new('sn_rocket_jet', S(24, rate(60), [life(.10, .20), size(5, 7.5), tail(4, 18), back((-240, 0, 0), (-340, 0, 0)), off((-24, 0, 0), bLocalCoords='true'), op('C_INIT_RandomYawFlip')], [lk, over(3, (0, .8), (.3, 1), (1, .35)), over(7, (0, 1), (.6, 1), (1, 0)), end(.08)], jet(1.5))),
         new('sn_rocket_glow', S(6, rate(20), [life(.12, .18), size(16, 22), back((0, 0, 0), (0, 0, 0)), off((-27, 0, 0), bLocalCoords='true'), hue((255, 120, 30), (255, 176, 80))], [lk, over(7, (0, 0), (.4, 1), (1, 0)), end(.08)], glow(1.2))),
         new('sn_rocket_smoke', S(70, rate(55), [life(.6, 1.1), size(5, 8), roll(0, 360), ini(5, R(-25, 25)), alpha(.22, .42), op('C_INIT_RandomSequence', nSequenceMax='9'), hue((150, 134, 116), (196, 182, 166)), back((-40, 0, 0), (-90, 0, 0), 2), off((-30, 0, 0), bLocalCoords='true')], [move((0, 0, 14), .08), op('C_OP_SpinUpdate'), over(3, (0, .6), (.4, 1.7), (1, 2.7)), over(7, (0, 0), (.06, 1), (.5, .5), (1, 0)), fade((82, 74, 68))], puff())),
         new('sn_rocket_sparks', S(40, rate(46), [life(.25, .6), size(.6, 1.1), tail(.05, .14), hue((255, 193, 78), (255, 124, 37)), back((-260, -40, -40), (-90, 40, 40), 2), off((-26, 0, 0), bLocalCoords='true')], [move((0, 0, -120), .03), over(3, (0, .4), (.1, 1), (.75, 1), (1, 0)), fade((174, 40, 0))], spark()))]
    H = [new('sn_hit_fire', S(16, burst_(14), [life(.25, .45), size(13, 22), roll(0, 360), op('C_INIT_RandomYawFlip'), op('C_INIT_RandomSequence', nSequenceMax='1'), sphere(0, fRadiusMax=L(6), fSpeedMin=L(40), fSpeedMax=L(190))], [move((0, 0, 50), .09), over(3, (0, .4), (.25, 1), (1, .75)), over(7, (0, 1), (.5, .9), (1, 0))], flame())),
         new('sn_hit_flash', S(2, burst_(2), [life(.12, .2), size(46, 64), sphere(0), hue((255, 150, 60), (255, 200, 120))], [over(3, (0, .5), (.3, 1), (1, 1.1)), over(7, (0, 1), (.4, .8), (1, 0))], glow(1.4))),
         new('sn_hit_smoke', S(14, burst_(12), [life(.7, 1.3), size(12, 18), roll(0, 360), alpha(.3, .5), op('C_INIT_RandomSequence', nSequenceMax='9'), sphere(0, fRadiusMax=L(8), fSpeedMin=L(30), fSpeedMax=L(130)), hue((104, 90, 76), (150, 134, 118))], [move((0, 0, 30), .09), over(3, (0, .5), (.4, 1.5), (1, 2.3)), over(7, (0, 0), (.08, 1), (.45, .6), (1, 0)), fade((62, 56, 52))], puff())),
         new('sn_hit_sparks', S(40, burst_(34), [life(.3, .8), size(.9, 1.6), tail(.05, .16), hue((255, 200, 90), (255, 124, 37)), sphere(0, fRadiusMax=L(4), fSpeedMin=L(120), fSpeedMax=L(420))], [move((0, 0, -380), .035), over(3, (0, .4), (.08, 1), (.7, 1), (1, 0)), fade((174, 40, 0))], spark()))]
    return dict(hornet_leap_buff=J+B, hornet_leap_buff_trail=T, hornet_leap=D, hornet_leap_cast=C, hornet_dagger=K, hornet_dagger_splash=H)
DROP = re.compile(r'miasma_(world|player_view|opponent_view)|buff_trail_|leap_(swirl|feathers)|cast_(smoke|rings|swirl)|feathers|splash_dust')   # hijos originales que se reemplazan
def build():
    G = build_new(); par, same = {}, []
    for f in sorted(F.values()):
        p = os.path.relpath(f, DL).replace('\\', '/'); n = os.path.basename(p)[:-5]
        if 'hornet' not in n: continue
        s = open(f, encoding='utf8').read(); r = parse(s); a = text(r)
        if not BLOOD.search(n) and not KEEP.search(n): walk(r, recolor)
        if n in G:
            r['m_Children'] = [c for c in r.get('m_Children', []) if not DROP.search(c['m_ChildRef'])]; child(r, *G[n])
            if n == 'hornet_leap_buff_trail':   # era una soga propia: queda solo como contenedor
                for k in ('m_Emitters', 'm_Initializers', 'm_Operators', 'm_Renderers'): r.pop(k, None)
                r['m_nMaxParticles'] = '0'
        t = text(r)
        if 'crow_open_wing' in t:   # cuervo -> cohete (sin aleteo)
            r['m_Initializers'] = [x for x in r['m_Initializers'] if 'RandomNamedModelSequence' not in x['_class']]
            for x in r['m_Renderers']:
                if x['_class'] == '"C_OP_RenderModels"': [x.pop(k, None) for k in ('m_bAnimated', 'm_SequenceName', 'm_bManualAnimFrame', 'm_nManualFrameField', 'm_nAnimationField', 'm_bForceLoopingAnimation')]
            for x in r['m_Initializers']:   # un poco mas chico que el cuervo
                if x['_class'] == '"C_INIT_InitFloat"' and x.get('m_nOutputField', '3') == '3': x['m_InputValue'] = mul(x['m_InputValue'], .8 if n == 'hornet_crow_model' else 1.15)
                if n == 'hornet_crow_model' and x['_class'] == '"C_INIT_PositionOffset"': x['m_OffsetMin'] = x['m_OffsetMax'] = lit(0, 0, -16)
            t = text(r).replace('models/heroes_staging/vindicta/crow/crow_open_wing.vmdl', MD+'rocket.vmdl')
        t = t.replace('models/abilities/vindicta_nail_model_fx.vmdl', MD+'harpoon.vmdl')
        if t != a: par[p] = HEAD % re.search(r'format:(\S+) -->', s).group(1)+t
        else: same.append(p+'_c')
    par.update({OUT+k+'.vpcf': HEAD % v.pop('_f', F65)+text(v) for k, v in NEW.items()}); return par, same
if __name__ == '__main__':
    par, same = build(); tool = sys.argv[1]; C = f'{tool}/content/dota_addons/{ADDON}/'; ref = {x for v in par.values() for x in re.findall(r'resource:"([^"]+)"', v)}; dl = {l.split()[0].lower() for q in ('dl', 'core') for l in open(f'{HERE}/../assets/trabajo/{q}.txt', errors='replace') if l.strip()}
    need = sorted(x for x in ref if x not in par and x.lower()+'_c' not in dl and MD not in x); print(len(par), 'efectos;', len(NEW), 'propios;', len(same), 'sin cambios; referencias que el juego no tiene:', need)
    json.dump(same, open(FX+'/iguales.json', 'w'))
    for q in [y.replace('\\', '/') for y in glob.glob(C+'particles/**/*.vpcf', recursive=True)]:   # restos de versiones anteriores
        if q[len(C):] not in par: [os.remove(x) for x in (q, q.replace('/content/', '/game/')+'_c') if os.path.exists(x)]
    for f, v in par.items(): os.makedirs(os.path.dirname(C+f), exist_ok=True); open(C+f, 'w', encoding='utf8').write(v)
    rc = tool+'/game/bin/win64/resourcecompiler.exe'
    def comp(f): r = subprocess.run([rc, '-f', '-i', os.path.normpath(C+f)], capture_output=True, text=True, errors='replace').stdout; return f, 'OK: 1 compiled' in r, [l[:200] for l in r.split('\n') if re.search('error|unknown|warn', l, re.I)][:3]
    with ThreadPoolExecutor(8) as ex: R_ = list(ex.map(comp, [f for f in par if re.search(os.environ.get('FX_', ''), f)]))
    print(sum(o for _, o, _ in R_), 'de', len(R_), 'compilados'); [print(f, o, l) for f, o, l in R_ if not o or l][:15]
