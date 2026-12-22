"""🧠 2.23 neural engine: MediaPipe face landmarks of every frame -> npz. usage: nl_lmk.py video.mp4 out.npz"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, nl_lp
l = nl_lp.landmarks(sys.argv[1])
np.savez(sys.argv[2], lmk=np.concatenate([l, np.zeros(l.shape[:2] + (1,), np.float32)], 2), fps=25.0)
print("ok", l.shape)
