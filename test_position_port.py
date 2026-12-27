import unittest, types
from following import Following,N,ARM,DEFAULT
from position_port import PositionPort

class Group:
    def __init__(self,names):
        self.names=names
        self.out=[]
    def request_info(self,**kw):
        return types.SimpleNamespace(name=self.names,family=['test']*len(self.names),serial=self.names)
    def send_command(self,c):
        self.out.append(vars(c))
        return True

class TestPos(unittest.TestCase):
    def setUp(self):
        self.names=list(ARM[:2])
        self.g=Group(self.names)
        self.cfg=dict(family='test',serials={n:n for n in self.names},bounds_rad={n:[-.5,.5] for n in self.names},max_speed_rad_s=.6)
        self.f=Following()
        self.f.port=self.make()
        self.frame=dict(name=N,position=[0.]*16,velocity=[0.]*16,t=0.)
        self.f.feed(self.frame,0)
        self.f.request(dict(op='ready',mode='hardware',selected=self.names,params=DEFAULT),0)
        self.f.request(dict(op='enable'),0)
        self.frame.update(t=.01,position=[.02,-.02]+[0.]*14)
        self.f.feed(self.frame,.01)
    def make(self):
        return PositionPort(types.SimpleNamespace(GroupCommand=lambda n:types.SimpleNamespace()),types.SimpleNamespace(get_group_from_names=lambda *a:self.g),Group(N),'test',self.cfg)
    def test_pos_only(self):
        f=self.f
        f.port.send(f,.011,1)
        self.assertEqual(self.g.out,[dict(position=[.003,-.003])])
        f.stop('operator')
        f.port.send(f,.012,1)
        self.assertEqual(len(self.g.out),1)
    def test_clock(self):
        self.f.port.send(self.f,.2,1)
        self.assertFalse(self.g.out)
    def test_lease(self):
        self.f.port.send(self.f,.02,.015)
        self.assertFalse(self.g.out)
    def test_order(self):
        self.g.names=self.names[::-1]
        with self.assertRaises(ValueError):self.make()
    def test_id(self):
        self.cfg['serials'][self.names[0]]='wrong'
        with self.assertRaises(ValueError):self.make()
    def test_rate(self):
        self.f.dq[self.names[0]]=1.
        self.f.port.send(self.f,.011,1)
        self.assertFalse(self.g.out)
