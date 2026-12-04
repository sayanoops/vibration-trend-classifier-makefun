import glob,json,os
from statistics import median

f=glob.glob(os.getenv('MAKEFUN_INPUT_DIR','/input')+'/*.in')[0]
d=json.load(open(f))
s=sorted(d['values'])
t,y=zip(*(p for p in zip(d['timestamps'],d['values']) if p[1]>s[len(s)//2]/2))
n=len(t)
label,onset='insufficient_data',None
if n>=15 and t[-1]-t[0]>=14:
    label='no_change'
    k=n//6
    a,b=median(y[:n//2]),median(y[-k:])
    for i in range(6,n-1):
        if t[i]-t[0]>=10 and median(y[i-2:i+3])>1.16*a:
            if n-i<=5 and t[-1]-(t[i-1]+t[i])/2<7:
                label='insufficient_data'
            if i<n-6 and t[-1]-t[i]>=14:
                if s[-max(3,n//16)]>1.35*max(a,b):
                    label,onset='spike_recovery',t[i]
                elif b>1.16*a:
                    label='sustained_rise' if b>1.18*median(y[-2*k:-k]) else 'step_stable'
                    onset=t[i]
            break
o=os.getenv('MAKEFUN_OUTPUT_DIR','/output')
print(json.dumps(dict(label=label,onset_time=onset)),file=open(o+f[f.rindex('/'):-2]+'out','w'))
