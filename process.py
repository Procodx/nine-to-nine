"""Blender's PNGs in out/final -> light WebP in webp/. The evening stretch is turned down a little so pale text reads on it."""
import cv2, glob, os, numpy as np
os.makedirs('webp', exist_ok=True); me = os.path.getmtime(__file__)
for p in glob.glob('out/final/*.png'):
    n = os.path.basename(p)[:-4]; o = f'webp/{n}.webp'; f = int(n[1:])
    if os.path.exists(o) and os.path.getmtime(o) > max(me, os.path.getmtime(p)): continue
    g = 1-.19*float(np.interp(f, [80, 90, 112, 126], [0, 1, 1, 0])); cv2.imwrite(o, cv2.convertScaleAbs(cv2.imread(p), alpha=g), [cv2.IMWRITE_WEBP_QUALITY, 80])
