import json,threading,time,math,socket,struct,ipaddress
from following import Following,clean,export,MAP
from chain import ROOT,np,mj,ET,reroot
N=json.loads((ROOT/'mapping16.json').read_text())['names']
def build():
    tree=ET.parse(ROOT/'replay.xml')
    w=tree.find('worldbody')
    chain=list(w.iter('body'))
    assert [b.get('name') for b in chain[1:]]==[n+'_link' for n in N]
    # JS-003 is the reference. Tail flange points up in the straight pose.
    reroot(w,chain,np.zeros(3),np.array([[-1.,0,0],[0,0,1],[0,1,0]]))
    tree.find('compiler').set('meshdir',str(ROOT/'STL'))
    ET.SubElement(tree.getroot(),'option',timestep='.002',integrator='implicitfast')
    for j in tree.iter('joint'):
        j.set('armature','.012')
        j.set('frictionloss','0')
    return mj.MjModel.from_xml_string(ET.tostring(tree.getroot(),encoding='unicode'))

def ati_packet(data):
    rdt,seq,status,*raw=struct.unpack('>3I6i',data)
    return dict(seq=seq,rdt=rdt,status=status,counts=raw)

def demo_frames():
    # Synthetic replay only. No measured robot data is distributed.
    return [dict(t=i/50,name=N,source='Synthetic demo',position=[.08*math.sin(2*math.pi*i/325)]+[0.]*15,
                 velocity=[.08*2*math.pi*50/325*math.cos(2*math.pi*i/325)]+[0.]*15,
                 effort=[0.]*16,accelerometer=[[0,0,9.81]]*16,gyro=[[0,0,0]]*16) for i in range(326)]

class Bench:
    def __init__(self):
        self.m=build()
        self.follow=Following()
        self.lease=0.
        self.follow.on_event=self.write_event
        self.preview=mj.MjData(self.m)
        self.d=mj.MjData(self.m)
        self.idx=np.array([self.m.joint(n).qposadr[0] for n in N])
        self.ids=[self.m.body(n+'_link').id for n in N[::-1]]+[self.m.body('head_link').id]
        capture=ROOT/'feedback.jsonl'
        self.data=([json.loads(s) for s in capture.read_text().splitlines() if s.strip()] if capture.exists() else []) or demo_frames()
        self.lock=threading.RLock()
        self.files={}
        self.session=ROOT/'feedback_logs'/time.strftime('%Y%m%d_%H%M%S')
        self.state={'mode':'sim','K':3.,'D':.7,'gc':True,'error':'','ati':{},'hebi':'','count':{},'logs':[]}
        self.group=None
        self.halt=threading.Event()
        self.workers=[]
        self.reset()
    def reset(self):
        self.follow.reset_source()
        self.last=-1
        mj.mj_resetData(self.m,self.d)
        self.d.qpos[self.idx[-4:]]=[0,-.65,0,-.325]
        self.ref=self.d.qpos.copy()
        self.pull=np.zeros(3)
        self.was_pulling=False
        self.until=0
        self.start=time.monotonic()
        self.state.update(ati={},error='',hebi='',joints=[],points=[],imu=[],count={},ts=0)
    def write_event(self,event):
        if 'hebi' in self.files:
            path=ROOT/self.files['hebi'].name
            with path.with_suffix('.events.ndjson').open('a') as f:f.write(json.dumps(event)+'\n')
    def log(self,key,on):
        with self.lock:
            if on and key not in self.files:
                if key=='hebi' and self.state['mode']=='live' and self.group is None:raise ValueError('HEBI offline')
                if key=='ati' and not self.state['ati']:raise ValueError('No ATI data')
                self.session.mkdir(parents=True,exist_ok=True)
                name=f"{self.state['mode']}_{key}_{time.time_ns()}"
                f=(self.session/(name+'.jsonl')).open('x',buffering=1)
                try:
                    if key=='hebi' and self.group is not None:
                        self.group.start_log(str(self.session),name)
                except Exception:
                    f.close();raise
                if key=='hebi':
                    self.zero=time.monotonic()
                    (self.session/(name+'.json')).write_text(json.dumps(MAP))
                self.files[key]=f
                self.state['count'][key]=0
            elif not on and key in self.files:
                file=self.files.pop(key)
                file.close()
                self.state['logs']=list(self.files)
                if key=='hebi' and self.group is not None:self.group.stop_log()
                if key=='hebi':
                    path=ROOT/file.name
                    self.state['export']='Exporting...'
                    def finish():
                        try:
                            export(path)
                            self.state['export']=str(path.with_suffix('.csv'))
                        except Exception as e:self.state['export']=str(e)
                    threading.Thread(target=finish).start()
            self.state['logs']=list(self.files)
    def save(self,key,row):
        if key in self.files:
            self.files[key].write(json.dumps(row,allow_nan=False)+'\n')
            self.state['count'][key]+=1
    def push(self,f):
        with self.lock:
            now=time.monotonic()
            f={k:clean(v) for k,v in f.items()}
            self.follow.feed(f,now)
            if self.follow.hardware and self.state['mode']=='live' and f['source']=='HEBI SDK':
                self.follow.port.send(self.follow,now,self.lease)
            q=np.array(f['position'],float)[ [f['name'].index(n) for n in N] ]
            complete=np.isfinite(q).all()
            if self.state['mode']!='sim':
                if complete:self.d.qpos[self.idx]=q
            mj.mj_forward(self.m,self.d)
            pts=self.d.xpos[self.ids].copy()
            pts[-1]=self.d.xipos[self.ids[-1]]
            self.state.update(points=pts.tolist() if complete else [],joints=clean(np.degrees(q).tolist()),ts=now,hebi=f['source'])
            self.state['imu']=[]
            for n in N[::-1][:5]:
                i=f['name'].index(n)
                def norm(k):
                    try:return clean(float(np.linalg.norm(f[k][i]))) if k in f and f[k][i] is not None else None
                    except (IndexError,TypeError,ValueError):return None
                self.state['imu'].append([n,clean(float(np.degrees(q[N.index(n)]))),f['effort'][i] if f.get('effort') else None,norm('accelerometer'),norm('gyro')])
            if 'hebi' in self.files:
                self.save('hebi',dict(f,raw=f,t=now-self.zero,seq=self.follow.seq,following=self.follow.snapshot(),monotonic_ns=int(now*1e9),unix_ns=time.time_ns()))
    def overlay(self):
        if not self.follow.cmd and not self.follow.anchor:return []
        q=self.d.qpos.copy()
        for i,n in enumerate(N):
            a=self.follow.anchor.get(n,{})
            if a.get('kind')=='pos':q[self.idx[i]]=a['value']
            elif n in self.follow.cmd:q[self.idx[i]]=self.follow.cmd[n]
        self.preview.qpos[:]=q
        mj.mj_forward(self.m,self.preview)
        pts=self.preview.xpos[self.ids].copy()
        pts[-1]=self.preview.xipos[self.ids[-1]]
        return pts.tolist()
    def ati(self,ip,row):
        with self.lock:
            row=dict(row,ip=ip,monotonic_ns=time.monotonic_ns(),unix_ns=time.time_ns())
            self.state['ati'][ip]=row
            self.save('ati',row)
    def step(self):
        d,m=self.d,self.m
        s=self.state
        pulling=time.monotonic()<self.until
        force=self.pull if pulling else np.zeros(3)
        if pulling:
            a=self.idx[:12]
            self.ref[a]+=.012*(d.qpos[a]-self.ref[a])
        elif getattr(self,'was_pulling',False):
            self.ref[self.idx[:12]]=d.qpos[self.idx[:12]]
        self.was_pulling=pulling
        d.xfrc_applied[self.ids[-1],:3]=force
        tau=s['K']*(self.ref-d.qpos)-s['D']*d.qvel
        if s['gc']:tau+=d.qfrc_bias
        # Ideal locked anchor coordinates, no real actuator outputs.
        d.qfrc_applied[:]=tau
        mj.mj_step(m,d)
        a=self.idx[12:]
        d.qpos[a]=self.ref[a];d.qvel[a]=0
        return force
    def run(self):
        next_tick=time.monotonic()
        while not self.halt.is_set():
            try:
                with self.lock:
                    mode=self.state['mode']
                    now=time.monotonic()
                    self.follow.check(now)
                    if (self.follow.cmd or self.follow.anchor) and now>self.lease:
                        self.follow.stop('Operator connection lost')
                    if mode=='sim':
                        for _ in range(5):force=self.step()
                        self.push(dict(source='MuJoCo',name=N,position=self.d.qpos[self.idx].tolist(),velocity=self.d.qvel[self.idx].tolist(),effort=self.d.qfrc_applied[self.idx].tolist(),K=self.state['K'],D=self.state['D'],gc=self.state['gc'],sim_time=self.d.time))
                        self.ati('SIM',dict(status=0,head_force_N=force.tolist()))
                    elif mode=='archive':
                        i=int((time.monotonic()-self.start)*50)%len(self.data)
                        if i!=getattr(self,'last',-1):
                            self.push(self.data[i]);self.last=i
            except Exception as e:
                self.follow.stop('Backend failure')
                self.state['error']=str(e);self.state['mode']='fault'
            next_tick=max(next_tick+.01,time.monotonic())
            self.halt.wait(max(0,next_tick-time.monotonic()))
    def read_hebi(self,stop,family):
        try:
            import hebi
            lookup=hebi.Lookup()
            if stop.wait(2):return
            group=lookup.get_group_from_names([family],N)
            if group is None:raise RuntimeError('16 modules not found')
            from position_port import provision
            port=provision(hebi,lookup,group,family)
            group.feedback_frequency=100
            with self.lock:
                if stop.is_set():return
                self.group=group
                self.follow.port=port
            while not stop.is_set():
                f=group.get_next_feedback(timeout_ms=100)
                if f is None:continue
                received=time.monotonic()
                packet={k:getattr(f,k).tolist() for k in ['position','velocity','effort','accelerometer','gyro','orientation','receive_time'] if getattr(f,k,None) is not None}
                with self.lock:
                    if stop.is_set():return
                    if time.monotonic()-received>.04:
                        self.follow.stop("Delayed feedback")
                        continue
                    self.push(dict(packet,source='HEBI SDK',name=N))
        except Exception as e:
            with self.lock:
                if not stop.is_set():
                    self.follow.port=None
                    self.follow.stop('HEBI disconnected')
                    self.state['error']='HEBI: '+str(e)
    def read_ati(self,stop,ip):
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                sock.settimeout(.15)
                sock.connect((ip,49152))
                while not stop.is_set():
                    sock.send(struct.pack('>HHI',0x1234,2,1))
                    try:row=ati_packet(sock.recv(4096))
                    except (TimeoutError,socket.timeout):continue
                    with self.lock:
                        if stop.is_set():return
                        self.ati(ip,row)
                    stop.wait(.01)
        except Exception as e:
            if not stop.is_set():self.state['error']='ATI: '+str(e)
    def change(self,mode,family='',ips=''):
        if mode not in ('sim','archive','live','off'):raise ValueError('Mode')
        addresses=list(dict.fromkeys(str(ipaddress.IPv4Address(a.strip())) for a in ips.split(',') if a.strip())) if mode=='live' else []
        with self.lock:
            if self.files:raise ValueError('Stop logging first')
            for event in self.workers:event.set()
            self.workers.clear()
            self.follow.port=None
            self.group=None
            self.reset()
            self.state['mode']=mode
            if mode=='live':
                for fn,arg in [(self.read_hebi,family)]+[(self.read_ati,a) for a in addresses]:
                    stop=threading.Event()
                    self.workers.append(stop)
                    threading.Thread(target=fn,args=(stop,arg),daemon=True).start()
    def close(self):
        self.follow.stop('Shutdown')
        self.halt.set()
        for e in self.workers:e.set()
        for k in list(self.files):self.log(k,False)


