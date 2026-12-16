import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
with open('trace.csv') as f:
    rows=list(csv.DictReader(f))
t,y,z,l,r,b=np.array([[float(d[k]) for k in ['sim_s','y','z','left','right','table']] for d in rows]).T
t-=t[0]
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':11})
fig,(a,c,d)=plt.subplots(3,1,sharex=True,figsize=(10,5),layout='constrained',gridspec_kw={'height_ratios':[1,1,.85]})
fig.suptitle('Panda   /   Gazebo 盒子位移与接触记录',fontsize=16)
a.plot(t,1000*(z-.15),lw=2.3,color='#067f78')
a.set_ylabel('提升高度 (mm)')
c.plot(t,1000*y,lw=2.3,color='#154f91')
c.set_ylabel('横向位置 (mm)')
for n,v,color in [(2,l,'#ae5310'),(1,r,'#d88619'),(0,b,'#4c6579')]:
    d.fill_between(t,n,n+.65,where=v>0,step='mid',color=color)
d.set_yticks([.32,1.32,2.32],['工作台','右指','左指'])
d.set_xlabel('仿真时间 (s)')
for ax in (a,c,d):
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='x',alpha=.22)
    ax.margins(x=.01)
fig.savefig('pick.png',dpi=140)
