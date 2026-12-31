"""Sigue la cadena del dash sobre lo ya compilado: clip -> tobera del modelo -> efecto, y clip -> etiqueta -> evento -> audio.  check_dash.py <paquete desarmado> <paquete descompilado>"""
import sys, os, re; from build_clips import *; from fxlib import parse
P, D = sys.argv[1:3]; M = D+'/'+M_; rd = lambda f: open(f, encoding='utf8').read(); has = lambda f: os.path.exists(f'{P}/{f}_c'); bad = []
def ok(c, t): bad.append(t) if not c else None; return c
v = rd(M+'hornet.vmdl'); AT = {m[0]: (m[1], [float(x) for x in m[2].split(',')], [float(x) for x in m[3].split(',')]) for m in re.findall(r'_class = "Attachment"\s+name = "([^"]+)".*?parent_bone = "([^"]*)"\s+relative_origin = \[([^\]]+)\]\s+relative_angles = \[([^\]]+)\]', v, re.S)}
def q_(a): p, y, r = np.radians(a)/2; f = lambda x, k: np.array([*(np.eye(3)[k]*np.sin(x)), np.cos(x)]); return qmul(qmul(f(y, 2), f(p, 1)), f(r, 0))
import dmxgen as dg; sp, sq = dg.world(*GB['spine_3'])
for s in 'LR':
    b, o, an = AT[JET[s]]; w = sp+qrot(sq, np.array(o)); q = qmul(sq, q_(an)); n = dg.world(NOZ[s]*0+warp(NOZ[s]), np.array([0, 0, 0, 1.]))[0]; e = np.linalg.norm(w-n); t = np.degrees(2*np.arccos(min(1, abs(q[3])))); print(JET[s], 'en', b, '| a', round(float(e), 1), 'pulgadas del centro de la tobera | girado', round(float(t), 2), 'grados respecto del cuerpo'); ok(b == 'spine_3' and e < 3 and t < 1, JET[s])
ev, tg = parse(rd(D+'/soundevents/hero/hornet.vsndevts')), parse(rd(D+'/scripts/tagged_sounds/vindicta_anim_sounds.vdata'))
for k, (way, nf) in DASH.items():
    s = rd(M+f'clips/{k}.vnmclip'); E = [parse(s[s.rindex('{', 0, m.start()):]) for m in re.finditer(r'\t_class = "CNmClipDocEvent_(Particle|TaggedSound)"', s)]; F = [e for e in E if 'm_particleSystem' in e]; T = [e for e in E if e.get('m_name') == '"dash_jet"']
    ok(len(F) == 2 and len(T) == 1, k+' eventos'); ok({e['m_attachmentPoint0'].strip('"') for e in F} == set(JET.values()), k+' toberas'); last = 0
    for e in F:
        f = e['m_particleSystem'].split('"')[1]; ok(has(f), f); r = parse(rd(f'{D}/{f}'))
        for c in [r]+[parse(rd(D+'/'+c['m_ChildRef'].split('"')[1])) for c in r['m_Children']]:
            em = c['m_Emitters'][0]; d = float(em['m_flEmissionDuration']['m_flLiteralValue']) if 'm_flEmissionDuration' in em else 0; ok(d > 0 or 'Instantaneous' in em['_class'], f+' no se corta solo')
            lf = [x['m_InputValue'] for x in c['m_Initializers'] if x['_class'] == '"C_INIT_InitFloat"' and x.get('m_nOutputField') == '1']; last = max(last, d+max((max(float(x.get('m_flRandomMax', 0)) if 'RANDOM' in x['m_nType'] else 0, float(x['m_flLiteralValue']) if 'LITERAL' in x['m_nType'] else 0) for x in lf), default=0))
        for c in r['m_Children']: ok(has(c['m_ChildRef'].split('"')[1]), c['m_ChildRef'])
    ok(last <= 1.001, f'{k}: dura {last:.2f} s'); print(f'{k:17s} fuego en las dos toberas, sentido "{way}", evento {nf/30:.2f} s, lo ultimo del humo se va a los {last:.2f} s; sonido al cuadro', T[0]['m_flStartTime'] if T else '-')
a = tg['dash_jet']['m_soundEvent'].split('"')[1]; ok(a in ev, a); L = [x.strip('"') for x in ev[a]['vsnd_files']]; [ok(has(x), x) for x in L]; print('dash_jet ->', a, '->', len(L), 'sonidos;', len(ev), 'eventos de Vindicta y', len(tg)-1, 'etiquetas en total')
print('MAL: '+'; '.join(bad) if bad else 'cadena completa'); sys.exit(bool(bad))
