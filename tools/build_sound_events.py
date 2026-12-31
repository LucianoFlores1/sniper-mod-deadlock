"""Agrega a Vindicta el sonido de dash de la mochila: el evento de sonido y la etiqueta con que lo llaman los clips.  build_sound_events.py <F:/wr-toolchain> <carpeta citadel de Deadlock>
Parte de los archivos del juego instalado; si Deadlock se actualiza y cambian, hay que volver a correrlo."""
import sys, os, re, subprocess, tempfile; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from sound_map import EXTRA
tool, cit = sys.argv[1:3]; ADDON = 'sn_deadlock_build'; EV, TG = 'soundevents/hero/hornet.vsndevts', 'scripts/tagged_sounds/vindicta_anim_sounds.vdata'; T = tempfile.mkdtemp(prefix='sn_ev_')
subprocess.run([tool+'/vrf/Source2Viewer-CLI.exe', '-i', cit+'/pak01_dir.vpk', '-o', T, '-d', '--vpk_filepath', f'{EV}_c,{TG}_c'], check=True, capture_output=True)
def last(s, new): i = s.rstrip().rindex('}'); return s[:i]+new+s[i:]
ev = open(f'{T}/{EV}', encoding='utf8').read(); tg = open(f'{T}/{TG}', encoding='utf8').read(); assert 'Vindicta.Leap.Cast' in ev and 'mvmt_short' in tg and 'dash_jet' not in tg
ev = last(ev, '\tVindicta.Dash.Jet = \n\t{\n\t\tbase = "Base.Movement"\n\t\tvolume = 2.5\n\t\tpitch_rand_min = -0.04\n\t\tpitch_rand_max = 0.04\n\t\tvsnd_files = \n\t\t[\n'+''.join(f'\t\t\t"sounds/{k}.vsnd",\n' for k in EXTRA)+'\t\t]\n\t\tvsnd_duration = 0.81\n\t}\n')
tg = last(tg, '\tdash_jet = \n\t{\n\t\tm_soundEvent = soundevent:"Vindicta.Dash.Jet"\n\t\tm_tags = ""\n\t}\n')
for f, s in ((EV, ev), (TG, tg)):
    p = f'{tool}/content/dota_addons/{ADDON}/{f}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(s)
    r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(p)], capture_output=True, text=True, errors='replace').stdout; assert re.search(r'[1-9]\d* compiled, 0 failed', r), r[-600:]; print('compilado', f)
