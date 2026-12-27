"""Build torque-only variants without editing the archived models."""
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj

ROOT=Path(__file__).resolve().parent
def vec(x): return ' '.join(map(str,x))
def arr(e,k,v='0 0 0'): return np.fromstring(e.get(k,v),sep=' ')
def quat(R):
    q=np.zeros(4)
    mj.mju_mat2Quat(q,np.ascontiguousarray(R).ravel())
    return q
def rot(q):
    a=np.zeros(9)
    mj.mju_quat2Mat(a,q/np.linalg.norm(q))
    return a.reshape(3,3)
def exp(v):
    a=np.linalg.norm(v)
    return rot(np.r_[np.cos(a/2),np.array(v)*np.sinc(a/(2*np.pi))/2])
def log(R):
    q=quat(R)
    if q[0]<0: q=-q
    return q[1:]*2*np.arctan2(np.linalg.norm(q[1:]),q[0])/max(1e-14,np.linalg.norm(q[1:]))
def put(e,p,R):
    e.set('pos',vec(p))
    e.set('quat',vec(quat(R)))

def reroot(w,chain,p,R):
    # Reverse the head-side chain. A positive hinge angle now turns the parent about -a.
    root=chain[0]
    for e in list(root):
        if e.tag=='freejoint' or e.get('type')=='free': root.remove(e)
    w.remove(root)
    edges=[]
    for a,b in zip(chain,chain[1:14]):
        j=b.find('joint')
        a.remove(b)
        b.remove(j)
        edges.append((a,b,j,arr(b,'pos'),rot(arr(b,'quat','1 0 0 0'))))
    for a,b,j,x,U in edges:
        put(a,-U.T@x,U.T)
        j.set('axis',vec(-U@arr(j,'axis')))
        j.set('pos',vec(x+U@arr(j,'pos')))
        a.append(j)
        b.append(a)
    put(chain[13],p,R)
    w.append(chain[13])
