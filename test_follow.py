import unittest,time,json,tempfile,csv
from following import *
from backend import Bench
class Test(unittest.TestCase):
    def setUp(self):
        self.c=Following()
        self.t=1.
        self.n=ARM[0]
        self.frame(.1)
    def frame(self,v,step=.01):
        self.t+=step
        self.c.feed(dict(name=N,position=[v]+[0.]*15,sim_time=self.t),self.t)
    def prepare(self,**kw):
        self.c.request(dict(op='ready',mode='shadow',selected=[self.n],params=dict(DEFAULT,**kw)),self.t)
        self.assertEqual(self.c.s,'S1')
        self.c.request(dict(op='enable'),self.t)
    def test_math(self):
        self.prepare(alpha=.5,velocity=5,increment=.1,deadband=.01)
        self.assertEqual(self.c.cmd,{self.n:.1})
        self.frame(.105);self.assertEqual(self.c.cmd[self.n],.1)
        self.frame(.15);self.assertAlmostEqual(self.c.cmd[self.n],.12)
        self.frame(.07);self.assertAlmostEqual(self.c.cmd[self.n],.10)
    def test_limits(self):
        self.prepare(alpha=1,velocity=.3,increment=.004)
        self.frame(.18);self.assertAlmostEqual(self.c.cmd[self.n],.103)
        self.frame(.18,.02);self.assertAlmostEqual(self.c.cmd[self.n],.107)
        self.frame(.4);self.assertEqual(self.c.s,'S3')
        self.frame(.1);self.assertFalse(self.c.cmd)
    def test_selection(self):
        for selection in [[],[ANCHOR[0]],['x'],[self.n,self.n]]:
            with self.assertRaises(ValueError):self.c.request(dict(op='ready',mode='shadow',params=DEFAULT,selected=selection),self.t)
        with self.assertRaises(ValueError):self.c.request(dict(op='hardware'),self.t)
        self.prepare()
        for n in ANCHOR:self.c.request(dict(op='anchor',joint=n,kind='pos',value=.1),self.t)
        self.c.request(dict(op='anchor',joint=ANCHOR[0],kind='torque',value=-1),self.t)
        self.assertEqual(len(self.c.anchor),4)
        self.assertEqual(set(self.c.cmd),{self.n})
        self.c.request(dict(op='estop'),self.t)
        self.assertFalse(self.c.anchor or self.c.cmd)
    def test_watchdog(self):
        self.prepare()
        self.c.check(self.t+.11)
        self.assertEqual(self.c.s,'S3')
        with self.assertRaises(ValueError):self.c.request(dict(op='enable'),self.t)
    def test_invalid(self):
        self.prepare()
        with self.assertRaises(ValueError):self.frame(float('nan'))
        self.assertEqual(self.c.s,'S3')
    def test_anchor_ignored(self):
        self.prepare()
        for i in range(3):
            self.t+=.01
            self.c.feed(dict(name=N,position=[.12]*12+[None,5.,-9.,None],
                receive_time=[self.t]*12+[0.]*4,effort=[10.]*16),self.t)
            self.assertEqual(self.c.s,'S2')
        self.assertEqual(list(self.c.cmd),[self.n])
    def test_position(self):
        self.prepare(position=.14)
        self.frame(.15)
        self.assertEqual(self.c.s,'S3')
    def test_clock(self):
        self.prepare()
        self.frame(.11,0)
        self.assertEqual(self.c.s,'S3')
    def test_archive(self):
        b=Bench()
        with tempfile.TemporaryDirectory() as folder:
            b.session=Path(folder)
            from backend import demo_frames
            b.data=demo_frames()
            b.change('archive')
            b.log('hebi',True)
            b.push(b.data[0])
            b.follow.request(dict(op='ready',mode='shadow',params=DEFAULT,selected=ARM),time.monotonic())
            b.follow.request(dict(op='enable'),time.monotonic())
            for f in b.data[1:]:
                b.push(f)
                self.assertEqual(b.follow.s,'S2')
                self.assertFalse(set(b.follow.cmd)&set(ANCHOR))
            self.assertEqual(len(b.overlay()),17)
            b.log('hebi',False)
            for i in range(200):
                if b.state['export']!='Exporting...':break
                time.sleep(.01)
            with open(b.state['export']) as h:self.assertEqual(len(list(csv.DictReader(h))),326*16)
            data=[json.loads(x) for x in next(b.session.glob('*.jsonl')).read_text().splitlines()]
            self.assertEqual(data[-1]['raw'],b.data[-1])
            self.assertFalse(data[-1]['following']['sent'])
            b.push(b.data[0]);self.assertEqual(b.follow.s,'S3')
            b.close()
if __name__=='__main__':unittest.main()

