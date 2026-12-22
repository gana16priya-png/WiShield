"""Synthetic acquisition and trusted bridge to Phase 7. Single event loop owner."""
from dataclasses import asdict
from pathlib import Path
import json
import secrets
from statistics import fmean
import time

from wishield.alerts.service import Service, Policy
from wishield.alerts.security import Access, Command
from wishield.alerts.channels import simulated
from wishield.alerts.bridge import ingest
from wishield.bathroom.monitor import replay, Mode
from wishield.bathroom.simulation import scenario
from wishield.calibration.engine import Engine
from wishield.calibration.evaluate import fixture
from wishield.calibration.profile import Link, Settings
from wishield.ml.data import validate
from wishield.ml.run import restore
from . import store as s

ROOT=Path(__file__).resolve().parents[1]
DEMO=ROOT/"backend/demo"
PATTERNS={"walking":"clean","empty_room":"clean","sitting":"clean","lying_down":"clean",
          "standing":"clean","inactivity":"clean","water":"shower","fall":"shower","poor":"unstable"}


def benchmarks():
    return json.loads((DEMO/"metrics.json").read_text())


class Runtime:
    def __init__(self,folder):
        self.online=True
        self.net=simulated(lambda:self.online)
        self.access=Access({},{})
        self.alerts=Service(folder/"emergency.sqlite",self.net,self.access)
        self.predict=restore(DEMO/"cnn.json")
        self.live={}
        self.engines={}
        self.pattern={}
        self.offset=0

    def configure(self,db):
        cfg=db.get(s.Config,"settings").data
        contacts=sorted(db.query(s.Caregiver),key=lambda c:c.data["priority"])
        recipients=[(c.id,c.data) for c in contacts]
        def by_room(room):
            if not recipients:
                return dict.fromkeys(("primary","secondary"),cfg["channel"])
            return {name:data["channel"] for name,data in recipients if room in data["rooms"]}
        self.alerts.recipients=by_room
        self.alerts.policy=Policy(contacts=tuple(c.id for c in contacts) or ("primary","secondary"),
                                  ack_s=cfg["ack"],channels=tuple(dict.fromkeys(
                                      [cfg["channel"],*[c.data["channel"] for c in contacts],"sms"])))
        return cfg

    def action(self,eid,user,action):
        key=secrets.token_bytes(32)
        self.access.keys[user.id]=key
        self.access.roles[user.id]="operator" if user.data["role"]=="admin" else "caregiver"
        cmd=Command(eid,user.id,action,self.alerts.now(),secrets.token_hex(16))
        return self.alerts.command(cmd,cmd.sign(key))

    def project(self,db):
        for seq,eid,at,detail in self.alerts.changes(self.offset):
            e=self.alerts.get(eid)
            if e:
                put=dict(e,history=self.alerts.history(eid))
                s.put(db,s.Fall,eid,put,e["room"])
                for job in e["jobs"]:
                    s.put(db,s.Notification,job["key"],job,e["room"])
            self.offset=seq

    def frame(self,db,room,pattern=None,recording=None,recalibrate=False):
        key=room.id
        cfg=self.configure(db)
        devices=db.query(s.Device).filter_by(room=key).all()
        pair={d.data["role"]:d for d in devices}
        if len(pair)!=2 or not all(d.data["enabled"] for d in pair.values()) or pair["tx"].data["channel"]!=pair["rx"].data["channel"]:
            if self.live.get(key,{}).get("status")!="Offline":
                self.alerts.detect(secrets.token_hex(10),int(time.time()*1e6),key,key,0,0,0,True,"monitoring_degraded")
            self.live[key]=dict(status="Offline",activity="Unavailable",quality=0,calibrated=False)
            return
        if pattern:
            self.pattern[key]=pattern
        pattern=self.pattern.get(key,"walking" if key=="living_room" else "empty_room")
        seed=secrets.randbelow(10000000)
        link=Link(key,room.data["kind"],pair["tx"].id,"fixture","synthetic-01",setup=pair["rx"].id)
        engine=self.engines.get(key)
        if not engine or engine.link!=link or recalibrate:
            engine=Engine(link,Settings(seconds=cfg["seconds"]))
            prior=db.get(s.Calibration,key)
            if prior:
                engine.version=prior.data["version"]
            profile=engine.calibrate(fixture(link,620000,count=max(240,cfg["seconds"]*50)),vacant=True)
            self.engines[key]=engine
            s.put(db,s.Calibration,key,asdict(profile),key)
        activity={"inactivity":"lying_down","fall":"fall_like","water":"empty_room","poor":"empty_room"}.get(pattern,pattern)
        row=recording or scenario(link,activity,PATTERNS[pattern],630024 if pattern=="fall" else seed)
        if row.get("link_metadata")!=asdict(link) or row.get("room_id")!=key:
            raise ValueError("link mismatch")
        start=time.perf_counter()
        result=replay(row,self.predict,engine,mode=Mode(confidence=cfg["confidence"]))
        elapsed=round((time.perf_counter()-start)*1000,1)
        session=secrets.token_hex(12)
        if recording or pattern=="fall" or result["events"] or (
                not result["timeline"] and self.live.get(key,{}).get("status")!="Degraded"):
            ingest(self.alerts,row["session_id"] if recording else session,key,pair["rx"].id,result)
        if pattern=="fall":
            self.pattern[key]="lying_down"
        frames=row["frames"]
        loss=1-len(frames)/max(1,frames[-1][0]-frames[0][0]+1)
        meta=dict(scenario=pattern if not recording else "replay",at=int(time.time()),room=key,device=pair["rx"].id,packets=len(frames),
                  loss=loss,latency=elapsed,rssi=row.get("min_rssi"),version=engine.profile.version,
                  calibrated=not result["recalibrate"])
        traces={}
        if result["timeline"]:
            line=result["timeline"]
            last=line[-1]
            x=validate(row)
            meta.update(activity=last["raw"]["label"],confidence=last["raw"].get("confidence",0),
                        interference=last["stats"]["likelihood"],quality=last["stats"]["quality"],
                        status="Degraded" if last["degraded"] or result["recalibrate"] else "Monitoring")
            if cfg["traces"]:
                traces=dict(raw=list(map(fmean,x)),bins=list(zip(*x)),
                            filtered=line[0]["trace"]+sum([v["trace"][-16:] for v in line[1:]],[]),
                            power=list(zip(*(v["stats"]["power"] for v in line))))
        else:
            meta.update(activity="Unavailable",status="Degraded",quality=0)
        # A manual time jump is explicit, never inferred from missing data.
        if pattern=="inactivity" and not recording and meta["status"]=="Monitoring":
            meta["simulated_quiet_s"]=180
            if self.live.get(key,{}).get("scenario")!="inactivity":
                self.alerts.detect(session,int(time.time()*1e6),key,pair["rx"].id,
                                   0,meta["quality"],meta["interference"],True,"prolonged_inactivity")
        self.live[key]=dict(meta,**traces)
        s.put(db,s.Activity,session,meta,key)
        s.put(db,s.Health,session,dict(status=meta["status"],quality=meta["quality"]),key)
