"""Junta todo el mod en un paquete. assemble.py <F:/wr-toolchain> <carpeta citadel de Deadlock> <salida.vpk>
Agrega los archivos originales del juego que otro mod instalado podria estar pisando (lista en assets/trabajo/restaurar.txt), para que no se mezclen."""
import sys, os, shutil, subprocess; H = os.path.dirname(os.path.abspath(__file__)); from fetch import fetch
tool, cit, out = sys.argv[1:4]; T = H+'/../assets/trabajo/restaurar.txt'; O = H+'/../build/orig'; shutil.rmtree(O, ignore_errors=True); os.makedirs(O)
L = {x.strip() for x in open(T) if x.strip()} if os.path.exists(T) else set(); F = fetch(cit+'/pak01_dir.vpk', O, L) if L else set(); assert F == L, L-F
AD = tool+'/game/dota_addons/sn_deadlock_build'; M = H+'/../build/mod'; shutil.rmtree(M, ignore_errors=True)
# el esqueleto no se toca (el juego ya lo tiene) y los archivos sueltos del compilador no van
shutil.copytree(AD, M, ignore=lambda d, fs: [f for f in fs if os.path.isfile(d+'/'+f) and (not f.endswith('_c') or f.endswith('.vnmskel_c'))])
subprocess.run([sys.executable, H+'/pack_vpk.py', out, O, H+'/../assets/tr', H+'/../build/snd', H+'/../build/graf', M], check=True)
