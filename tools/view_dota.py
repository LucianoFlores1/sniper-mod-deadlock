"""Hoja de poses de Sniper tal como es en Dota. blender -b --factory-startup --python view_dota.py -- salida.png clip:t ...   (variables CAM, D, Y, HT, COLS)"""
import sys, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from sniper import *; from view import grid
a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; C = []
for s in a[1:]: c, t = s.rsplit(':', 1); P, Q = at(c, float(t)); C.append([(deform(p, P, Q), p['N'], p['U'], p['F'], tx(TEX[k])) for k, p in PARTS.items()])
grid(a[0], C, E.get('CAM', 'tres'), float(E.get('D', 7)), float(E.get('Y', 1.6)), float(E.get('HT', 2.4)), cols=int(E.get('COLS', 5)))
