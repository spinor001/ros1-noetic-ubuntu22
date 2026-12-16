"""Plot measured model paths, not command paths, for one verification batch."""
import csv, json, pathlib, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
root=pathlib.Path(sys.argv[1])
data=[]
for folder in sorted((p for p in root.iterdir() if p.is_dir()),key=lambda p:int(p.name)):
    rec=json.loads((folder/'result.json').read_text())
    if 'error' in rec: raise RuntimeError(rec['error'])
    with open(folder/'trace.csv') as f:
        samples=[r for r in csv.DictReader(f) if r['stage']=='carry']
    assert len(samples)==rec['carry_samples'] and all(r['left']==r['right']=='1' and r['table']=='0' for r in samples)
    track=np.array([[float(r[k]) for k in ['x','y','z']] for r in samples])*1000
    err=np.linalg.norm(np.subtract(rec['truth'][:2],rec['estimate'][:2]))*1000
    place=np.linalg.norm(np.subtract(rec['end'][:2],[.46,.13]))*1000
    assert abs(err-rec['vision_mm'])<1e-6 and abs(place-rec['place_mm'])<1e-6
    data.append((rec,track))
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':11})
fig,(a,b)=plt.subplots(1,2,figsize=(10,5.1),layout='constrained')
fig.suptitle('Panda   /   RGB-D 视觉抓放验证',fontsize=16)
a.set_title('Gazebo 盒子实际搬运轨迹')
a.add_patch(Rectangle((405,-185),110,110,fc='#eef2f8',ec='#9baebf',ls='--'))
a.add_patch(Rectangle((415,85),90,90,fc='#d2f4e4',ec='#309277'))
a.text(460,149,'放置区',ha='center',color='#155c4b')
for i,(rec,path) in enumerate(data):
    a.plot(*path[:,:2].T,lw=1.6,color='#177aad',alpha=.8)
    x,y=np.array(rec['truth'][:2])*1000
    a.scatter(x,y,color='#be5207',s=23,zorder=4)
    a.annotate(str(i+1),(x,y),xytext=(6,4) if x>=460 else (-13,-9),textcoords='offset points')
    print(i+1,'x,y',round(x,2),round(y,2),'errors',round(rec['vision_mm'],3),round(rec['place_mm'],3),'lift',round(rec['lift_mm'],2),'contacts',len(path))
a.set(xlim=(305,615),ylim=(-215,190),xlabel='世界坐标 X (mm)',ylabel='世界坐标 Y (mm)',aspect='equal')
ii=np.arange(1,len(data)+1)
for off,k,c,label in [(-.18,'vision_mm','#177aad','视觉定位'),(.18,'place_mm','#be5207','最终落点')]:
    vals=[r[k] for r,_ in data]
    bars=b.barh(ii+off,vals,.32,label=label,color=c)
    b.bar_label(bars,fmt='%.2f',padding=4)
    print(k,'mean/max',np.mean(vals),max(vals))
b.set_yticks(ii,[f'第 {i} 轮' for i in ii])
b.set_xlim(0,max(1,b.get_xlim()[1]*1.25))
b.invert_yaxis()
b.set_title('水平误差')
b.set_xlabel('误差 (mm)')
b.legend(loc='lower right',bbox_to_anchor=(1,1.06),ncol=2,frameon=False,fontsize=9)
for ax in (a,b):
    ax.spines[['right','top']].set_visible(False)
    ax.grid(axis='x',alpha=.14)
fig.savefig(root/'summary.png',dpi=125)
