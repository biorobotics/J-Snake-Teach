from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,threading,time,webbrowser,sys,math
from backend import Bench,ROOT
b=Bench()
class Page(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,data,kind='application/json',code=200):
        buf=data if isinstance(data,bytes) else json.dumps(data,allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(buf)))
        self.end_headers()
        self.wfile.write(buf)
    def do_GET(self):
        if self.headers.get('Host')!=host:return self.send_error(403)
        if self.path=='/':return self.reply((ROOT/'index.html').read_bytes(),'text/html')
        if self.path=='/following.js':return self.reply((ROOT/'following.js').read_bytes(),'text/javascript')
        if self.path!='/state':return self.send_error(404)
        with b.lock:
            data=dict(b.state,age=time.monotonic()-b.state['ts'],clock=time.monotonic_ns(),folder=str(b.session))
            data['ati']=dict(b.state['ati'])
            data['count']=dict(b.state['count'])
            data['following']=b.follow.snapshot()
            data['overlay']=b.overlay()
        self.reply(data)
    def do_POST(self):
        if self.headers.get('Origin')!=url or self.headers.get('Host')!=host or self.path!='/action':return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<2048:raise ValueError('Invalid size')
            a=json.loads(self.rfile.read(n))
            with b.lock:
                op=a['op']
                if op=='heartbeat':
                    if a.get('owner') and a['owner']==getattr(b,'owner',None) and time.monotonic()<b.lease:b.lease=time.monotonic()+2.
                elif op in ('stop','clear','estop','ready','enable','hardware','anchor','release'):
                    if op not in ('stop','clear','estop','release'):
                        if not a.get('owner'):raise ValueError('Missing operator session')
                        if (b.follow.cmd or b.follow.anchor) and a['owner']!=b.owner:raise ValueError('Another page owns this session')
                        b.owner=a['owner']
                        b.lease=time.monotonic()+2.
                    b.follow.request(a,time.monotonic())
                elif op=='mode':b.change(a['mode'],a.get('family','J-Snake'),a.get('ips',''))
                elif op in ('hebi','ati'):b.log(op,a['on'] is True)
                elif b.state['mode']!='sim':raise ValueError('Read-only')
                elif op=='reset':
                    if b.files:raise ValueError('Stop logging first')
                    b.reset()
                elif op=='pull':
                    v=a['force']
                    if len(v)!=3 or not all(abs(x)<=4 for x in v):raise ValueError('Force')
                    b.pull[:]=v;b.until=time.monotonic()+.18 if any(v) else 0
                elif op=='gains':
                    if not 0<=a['K']<=30 or not .1<=a['D']<=4:raise ValueError('Gains')
                    b.state.update(K=a['K'],D=a['D'],gc=bool(a['gc']))
                else:raise ValueError('Invalid action')
            self.reply({})
        except Exception as e:self.reply({'error':str(e)},code=400)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0 if '--auto' in sys.argv else 28717),Page)
    host='127.0.0.1:'+str(server.server_port)
    url='http://'+host
    print(url,flush=True)
    threading.Thread(target=b.run,daemon=True).start()
    if '--open' in sys.argv:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:b.close();server.server_close()
