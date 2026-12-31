"""Arma el despegue y el apagado de la mochila superponiendo sonidos de propulsor del propio juego.  blender -b --factory-startup --python mix_sounds.py -- <carpeta de origen>"""
import sys, os, wave, numpy as np, aud
R = sys.argv[sys.argv.index('--')+1]; J = R+'/sounds/abilities/deadpack/deadpack_'; os.makedirs(R+'/sounds/mezcla', exist_ok=True)
def get(n): a = aud.Sound(J+n+'.mp3').resample(44100, 2).rechannel(2); d = a.data(); return d.reshape(len(d), -1)
def mix(o, parts, tail=.4):
    L = [(int(t*44100), get(n)*g) for n, t, g in parts]; N = max(t+len(d) for t, d in L); m = np.zeros((N, 2))
    for t, d in L: m[t:t+len(d)] += d
    k = int(tail*44100); m[-k:] *= np.linspace(1, 0, k)[:, None]**1.5; m *= .95/np.abs(m).max(); w = wave.open(f'{R}/sounds/mezcla/{o}.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes((m*32767).astype('<i2').tobytes()); w.close(); print('RES', o, round(N/44100, 2), 's')
mix('despegue', [('rocketeer_launching_start_01', 0, .8), ('rocketeer_launch_ground_01', .22, 1.), ('chimera_boost_start_01', .30, .75), ('rocketeer_launching_start_03', .75, .35)]); mix('apagado', [('rocketeer_launching_stop_01', 0, 1.), ('overheat_start_01', .15, .35)])
