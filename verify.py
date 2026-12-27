"""Offline acceptance tests. Does not import the HEBI SDK or send UDP packets."""
import tempfile,json,struct,threading,urllib.request,time
from pathlib import Path
from backend import *
import serve
b=serve.b
with tempfile.TemporaryDirectory() as tmp:
    b.session=Path(tmp)/'logs'
    b.change('sim')
    b.step()
    p=b.d.xipos[b.ids[-1]].copy()
    b.pull[2]=1.5;b.until=time.monotonic()+5
    for _ in range(250):b.step()
    dz=b.d.xipos[b.ids[-1],2]-p[2]
    assert dz>.02
    b.until=0
    for _ in range(1500):b.step()
    assert np.max(abs(b.d.qvel))<.1
    print('pull dz',round(dz,3),'m; release max dq',np.max(abs(b.d.qvel)))
    b.data=demo_frames()
    b.change('archive')
    b.log('hebi',True)
    for i,f in enumerate(b.data):
        if i==20:b.log('ati',True)
        if i==100:b.log('ati',False)
        b.push(f)
        b.ati('mock',ati_packet(struct.pack('>3I6i',0,i,0,1,2,3,-1,-2,-3)))
    b.log('hebi',False)
    assert b.state['count']==dict(hebi=326,ati=80)
    assert np.allclose(b.state['points'][-1],[.91528,0,0],atol=2e-5)
    print('FK / IMU / logs OK',b.state['count'])
    srv=serve.ThreadingHTTPServer(('127.0.0.1',0),serve.Page)
    serve.host='127.0.0.1:'+str(srv.server_port)
    serve.url='http://'+serve.host
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    def post(op,**a):
        req=urllib.request.Request(serve.url+'/action',json.dumps(dict(op=op,**a)).encode(),headers={'Origin':serve.url})
        return urllib.request.urlopen(req).read()
    try:
        post('gains',K=4,D=1,gc=False)
        raise AssertionError('non-simulation gains accepted')
    except urllib.error.HTTPError as e:assert e.code==400
    post('mode',mode='sim')
    post('gains',K=4,D=1,gc=True)
    assert json.load(urllib.request.urlopen(serve.url+'/state'))['K']==4
    print('HTTP controls OK')
    srv.shutdown();srv.server_close();b.close()

