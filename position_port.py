"""Explicitly provisioned HEBI position-only output for the live reader."""
import math,time,json,os
from following import ARM,ROOT,N

class PositionPort:
    def __init__(self,sdk,lookup,feedback,family,config):
        self.names=list(config['serials'])
        if not self.names or not set(self.names)<=set(ARM) or family!=config['family']:
            raise ValueError('Invalid Reaching group')
        self.bounds=config['bounds_rad']
        self.speed=float(config['max_speed_rad_s'])
        if not 0<self.speed<=.6:raise ValueError('Invalid rate')
        for n in self.names:
            lo,hi=self.bounds[n]
            if not -1.5708<=lo<hi<=1.5708 or not config['serials'][n]:raise ValueError('Invalid joint config')
        self.sdk=sdk
        self.group=lookup.get_group_from_names([family],self.names)
        for g,names in [(feedback,N),(self.group,self.names)]:
            info=g.request_info(timeout_ms=500)
            if list(info.name)!=list(names) or list(info.family)!=[family]*len(names):
                raise ValueError('Module order mismatch')
            for n,s in zip(names,info.serial):
                if n in self.names and str(s)!=config['serials'][n]:raise ValueError('Serial mismatch')
        self.group.command_lifetime=50
        if self.group.command_lifetime!=50:raise ValueError('Command lifetime mismatch')
    def send(self,f,now,lease):
        if not f.hardware or f.s!='S2':return
        if not f.check(now) or now>=lease or set(f.cmd)!=set(self.names):
            return f.stop('Position output expired')
        for n in self.names:
            lo,hi=self.bounds[n]
            if not (lo<=f.q[n]<=hi and lo<=f.cmd[n]<=hi and math.isfinite(f.dq.get(n) or 0) and f.dq.get(n) is not None and abs(f.dq[n])<=self.speed):
                return f.stop(n+' output limit')
        cmd=self.sdk.GroupCommand(len(self.names))
        cmd.position=[f.cmd[n] for n in self.names]
        if not self.group.send_command(cmd):return f.stop('HEBI send failed')
        f.sent=dict(f.cmd)

def provision(sdk,lookup,group,family):
    if os.getenv('JSNAKE_POSITION_OUTPUT')!='1':return None
    return PositionPort(sdk,lookup,group,family,json.loads((ROOT/'hardware.local.json').read_text()))
