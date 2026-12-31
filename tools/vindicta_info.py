"""Mide el esqueleto y los clips de Vindicta.  vindicta_info.py [clip ...]"""
import sys, os, glob; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from rig import *
A = H+'/../assets/'; g = Glb(glob.glob(A+'glb/hornet/**/hornet.glb', recursive=True)[0]); B = g.bind(); np.set_printoptions(precision=3, suppress=True)
for i in g.order:
    n = g.names[i]
    if n in B: print(f"{n:24s} padre {str(g.names[g.par[i]]) if i in g.par else '-':22s}", B[n][0])
for k in sys.argv[1:]:
    c = Glb(glob.glob(A+f'clips_glb/**/{k}.glb', recursive=True)[0]); D = c.dur(); P, Q = c.fk(*c.sample(None, np.linspace(0, D, 5))); r = P[:, c.idx['root_motion']]
    print(k, round(D, 2), *(f"{n} {P[2, c.idx[n]]-r[2]}" for n in ('pelvis', 'head', 'hand_L', 'hand_R', 'weapon_bone', 'muzzle_fx', 'ankle_L', 'ankle_R') if n in c.idx))
