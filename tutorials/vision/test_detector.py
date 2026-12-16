"""Replay archived frames. Invalid measurements must fail before motion."""
import pathlib,sys,json
import cv2
import numpy as np
from camera import locate
root=pathlib.Path(sys.argv[1])
for p in sorted(root.glob('*/result.json')):
    rec=json.loads(p.read_text())
    rgb=cv2.imread(str(p.parent/'color.png'))
    depth=np.load(p.parent/'depth.npy')
    calibration=p.parent/'calibration.npz'
    if calibration.exists():
        c=np.load(calibration)
        args=c['K'],c['R'],c['origin']
    else:
        # Initial test archive, fixed OpenNI CameraInfo and static TF.
        f=320/np.tan(.44)
        args=np.array([[f,0,320.5],[0,f,240.5],[0,0,1]]),np.diag([1,-1,-1]),np.array([.46,0,1.1])
    est,_=locate(rgb,depth,*args)
    np.testing.assert_allclose(est,rec['estimate'],atol=1e-6)
    for im,d in [(np.zeros_like(rgb),depth),(rgb,np.full_like(depth,np.nan)),(rgb,depth+.02)]:
        try: locate(im,d,*args)
        except RuntimeError: continue
        raise AssertionError('invalid frame accepted')
    print('replay PASS',p.parent)
