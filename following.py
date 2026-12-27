"""Host-side encoder reference generator. Deliberately has no motor transport."""
import json,math,time,csv
from pathlib import Path
from collections import deque
import numpy as np

ROOT=Path(__file__).resolve().parent
MAP=json.loads((ROOT/'mapping16.json').read_text())
N=MAP['names']
ANCHOR=('JTA-001','JS-001','JS-002','JS-003')
ARM=tuple(n for n in N if n not in ANCHOR)
DEFAULT=dict(alpha=.2,deadband=.005,velocity=.6,increment=.012,error=.2,position=1.5708)
GATE='Hardware locked: gains, ownership, backdrivability and safe stop unverified'
def clean(x):
    if isinstance(x,list):return [clean(v) for v in x]
    if isinstance(x,float) and not math.isfinite(x):return None
    return x

class Following:
    timeout=.1  # shadow only
    def __init__(self):
        self.events=deque(maxlen=32)
        self.s='S0'
        self.reason=''
        self.seq=0
        self.selected=[]
        self.params=DEFAULT.copy()
        self.anchor={}
        self.cmd={}
        self.port=None
        self.hardware=False
        self.sent={}
        self.reset_source()
    def reset_source(self):
        if self.s in ('S1','S2') or self.anchor:self.stop('Source changed')
        self.q={}
        self.dq={}
        self.stamp=None
        self.times=deque(maxlen=100)
        self.rx=None
        self.last_device=None
    def event(self,reason):
        self.reason=reason
        self.events.append(dict(seq=self.seq,ns=time.monotonic_ns(),state=self.s,event=reason))
        if hasattr(self,'on_event'):self.on_event(self.events[-1])
    def stop(self,reason):
        self.s='S3'
        self.hardware=False
        self.sent.clear()
        self.cmd.clear()
        self.anchor.clear()
        self.event(reason)
    def check(self,now):
        if self.rx is None or now-self.rx>self.timeout:
            if self.s in ('S1','S2') or self.anchor:self.stop('Feedback timeout')
            return False
        return True
    def request(self,a,now):
        op=a['op']
        if op=='stop':return self.stop('Stopped by operator')
        if op=='estop':return self.stop('Operator stop')
        if op=='clear':
            self.stop('Read only')
            self.s='S0'
            self.selected=[]
            self.event('Read only')
            return
        hardware=a.get('mode')=='hardware'
        if op=='hardware' or hardware and (not self.port or op!='ready'):raise ValueError(GATE)
        if op=='release':
            self.anchor.pop(a['joint'],None)
            self.event('Anchor released '+a['joint'])
            return
        if not self.check(now):raise ValueError('Fresh feedback required')
        if self.s=='S3':raise ValueError('Reset to read only first')
        if op=='anchor':
            name,kind,val=a['joint'],a['kind'],float(a['value'])
            if name not in ANCHOR or kind not in ('pos','torque'):raise ValueError('Anchor only')
            if not math.isfinite(val) or abs(val)>(1.5708 if kind=='pos' else 10):raise ValueError('Outside preview bounds')
            self.anchor[name]=dict(kind=kind,value=val)
            self.event('Anchor preview '+name)
            return
        if op=='ready' and self.s=='S0' and a.get('mode') in ('shadow','hardware'):
            names=a['selected']
            if not names or len(set(names))!=len(names) or not set(names)<=set(ARM):raise ValueError('Select Reaching joints only')
            p={k:float(a['params'][k]) for k in DEFAULT}
            if not all(math.isfinite(v) for v in p.values()) or not (0<p['alpha']<=1 and 0<=p['deadband']<p['error']<=math.pi and 0<p['position']<=1.5708 and 0<p['velocity']<=10 and 0<p['increment']<=.25):raise ValueError('Invalid limits')
            if any(abs(self.q[k])>p['position'] for k in names):raise ValueError('Initial position outside range')
            if hardware and (set(names)!=set(self.port.names) or p['velocity']>self.port.speed or p['increment']>.012 or p['error']>.2):
                raise ValueError('Check hardware joint list and limits')
            self.hardware=hardware
            self.selected=list(names)
            self.params=p
            self.cmd={k:self.q[k] for k in names}
            self.s='S1'
            self.event('Position ready' if hardware else 'Shadow ready')
        elif op=='enable' and self.s=='S1':
            self.cmd={k:self.q[k] for k in self.selected}
            self.s='S2'
            self.event('HEBI POSITION' if self.hardware else 'Shadow following')
        else:raise ValueError('Invalid transition')
    def feed(self,f,now):
        self.check(now)
        self.seq+=1
        try:
            names=f['name']
            if len(names)!=16 or set(names)!=set(N) or len(f['position'])!=16:raise ValueError('Mapping mismatch')
            q={n:float(f['position'][names.index(n)]) for n in ARM}
            if not all(map(math.isfinite,q.values())):raise ValueError('Invalid reaching encoder')
            if f.get('sim_time') is not None:stamp=float(f['sim_time'])
            elif 't' in f:stamp=float(f['t'])
            else:
                clocks=np.asarray([f['receive_time'][names.index(n)] for n in ARM],float)
                if not np.isfinite(clocks).all() or (self.last_device is not None and (clocks<=self.last_device).any()):raise ValueError('Stale module timestamp')
                self.last_device=clocks
                stamp=float(clocks.min())
            if not math.isfinite(stamp):raise ValueError('Timestamp missing')
        except (ValueError,KeyError,TypeError,IndexError) as e:
            self.stop(str(e));self.rx=None
            raise ValueError('Invalid feedback') from e
        dt=stamp-self.stamp if self.stamp is not None else 0.
        if self.stamp is not None and not 0<dt<=self.timeout:
            if self.s in ('S1','S2') or self.anchor:self.stop('Source clock gap / replay restart')
            self.times.clear()
        self.q=q;self.stamp=stamp;self.rx=now;self.times.append(now)
        vel=f.get('velocity') or []
        self.dq=dict(zip(names,vel))
        if f.get('estop'):self.stop('Emergency input')
        if self.s not in ('S1','S2'):return
        p=self.params
        for n in self.selected:
            e=q[n]-self.cmd[n]
            if abs(q[n])>p['position']:return self.stop(n+' position limit')
            if abs(e)>p['error']:return self.stop(n+' tracking error')
            if self.s=='S2':
                cap=min(p['increment'],dt*p['velocity'])
                delta=math.copysign(min(cap,p['alpha']*max(0.,abs(e)-p['deadband'])),e)
                self.cmd[n]=max(-p['position'],min(p['position'],self.cmd[n]+delta))
    def snapshot(self):
        return dict(state=self.s,reason=self.reason,seq=self.seq,source_s=self.stamp,
                    selected=[n in self.selected for n in N],names=N,params=self.params,
                    shadow=dict(self.cmd),sent=dict(self.sent),hardware=self.hardware,available=self.port is not None,anchor=dict(self.anchor),events=list(self.events),
                    velocity=dict(self.dq),hz=(len(self.times)-1)/max(.00001,self.times[-1]-self.times[0]) if len(self.times)>1 else 0)

def export(path):
    with path.open(encoding='utf8') as src,path.with_suffix('.csv').open('w',newline='',encoding='utf8') as dst:
        w=csv.writer(dst)
        w.writerow('seq,t,source_s,monotonic_ns,name,q_rad,dq_rad_s,effort_Nm,selected,shadow_rad,anchor_mode,anchor_value,state'.split(','))
        for line in src:
            f=json.loads(line);s=f['following']
            for i,n in enumerate(f['name']):
                a=s['anchor'].get(n,{})
                def val(key):return f[key][i] if f.get(key) else None
                w.writerow([s['seq'],f['t'],s['source_s'],f['monotonic_ns'],n,val('position'),val('velocity'),val('effort'),s['selected'][N.index(n)],s['shadow'].get(n),a.get('kind'),a.get('value'),s['state']])
