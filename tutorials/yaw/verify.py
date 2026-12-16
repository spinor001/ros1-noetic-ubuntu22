"""Recompute metrics for an archived RGB-D run. Usage: python3 verify.py results/<batch> ..."""
import sys, json, csv, math, pathlib
import cv2, numpy as np
from camera import locate

def wrap(a,period=360):
    return (a+period/2)%period-period/2

def check(p):
    rec=json.loads((p/'result.json').read_text())
    if 'error' in rec: raise RuntimeError(rec['error'])
    color=cv2.imread(str(p/'color.png'))
    depth=np.load(p/'depth.npy')
    with np.load(p/'calibration.npz') as c:
        args=c['K'],c['R'],c['origin']
    pos,_=locate(color,depth,*args)
    np.testing.assert_allclose(pos,rec['estimate'],atol=1e-6)
    hsv=cv2.cvtColor(color,cv2.COLOR_BGR2HSV)
    blank=color.copy()
    blank[cv2.inRange(hsv,(88,140,130),(116,255,255))>0]=(11,101,255)
    for im,d in ((blank,depth),(color,np.full_like(depth,np.nan)),(color,depth+.02)):
        try: locate(im,d,*args)
        except RuntimeError: continue
        raise AssertionError('invalid input accepted')
    with open(p/'trace.csv') as f:
        rows=list(csv.DictReader(f))
    flight=[r for r in rows if r['stage']=='carry']
    rest=[r for r in rows if r['stage']=='settle']
    assert len(flight)==rec['carry_samples'] and len(flight)>20
    assert all(r['left']==r['right']=='1' and r['table']=='0' and float(r['z'])>.25 for r in flight)
    assert len(rest)>20 and all(r['left']==r['right']=='0' and r['table']=='1' for r in rest)
    errors=[math.dist(pos[:2],rec['truth'][:2])*1000,abs(wrap(pos[6]-rec['truth_yaw'])),
        abs(wrap(rec['gripper_yaw']-rec['truth_yaw'],90)),
        math.dist(rec['end'][:2],(.46,.13))*1000,abs(wrap(rec['final_yaw'],90))]
    np.testing.assert_allclose(errors,[rec[k] for k in ['vision_mm','yaw_error','grasp_error','place_mm','place_angle']],atol=1e-6)
    print(rec['trial'],rec['truth_yaw'],pos[6],rec['gripper_yaw'],rec['final_yaw'],np.round(errors,3),len(flight))
    return errors

metrics=[check(p.parent) for root in sys.argv[1:] for p in sorted(pathlib.Path(root).glob('*/result.json'))]
if not metrics: raise SystemExit('specify completed check directories')
print('mean',np.mean(metrics,axis=0),'max',np.max(metrics,axis=0))
