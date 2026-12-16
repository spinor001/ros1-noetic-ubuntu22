import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
with open('gazebo-feedback.csv') as f:
    table=list(csv.reader(f))[1:]
labels=[r[0] for r in table]
data=np.array([r[1:] for r in table],float)
t=data[:,0]-data[0,0]
ref,actual=data[:,1:8],data[:,8:]
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':11})
fig,(a,b)=plt.subplots(2,1,figsize=(11,5.5),sharex=True,gridspec_kw={'height_ratios':[2,1]},layout='constrained')
fig.suptitle('Panda   /   Gazebo 轨迹跟踪',fontsize=17)
for i,name in enumerate(dict.fromkeys(labels)):
    sel=np.array(labels)==name
    x=t[sel]
    a.text(x.mean(),1.03,name,ha='center',transform=a.get_xaxis_transform())
    a.plot(x,ref[sel,3],lw=3,color='#145583',label='关节 4 目标' if not i else None)
    a.plot(x[::2],actual[sel,3][::2],'o',ms=4,mfc='white',mec='#c74619',label='关节 4 反馈' if not i else None)
    b.plot(x,np.max(abs(ref[sel]-actual[sel]),axis=1)*1000,color='#00766c',lw=2)
    for ax in (a,b):
        ax.axvspan(x.min(),x.max(),color='#eaf2f8',zorder=-1)
a.set_ylabel('角度 (rad)')
a.legend(loc='lower left',ncol=2,fontsize=9)
b.set_ylabel('七关节最大绝对误差\n(mrad)')
b.set_xlabel('距首个反馈的仿真时间 (s)')
for ax in (a,b):
    ax.grid(axis='y',alpha=.25)
    ax.spines[['top','right']].set_visible(False)
    ax.margins(x=.02)
fig.savefig('gazebo-tracking.png',dpi=135)
