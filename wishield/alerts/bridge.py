"""Trusted local integration boundary. No raw CSI or contact information stored."""
from dataclasses import dataclass

from .security import alias


@dataclass(frozen=True)
class Health:
    esp32: bool
    last_packet_s: int
    heartbeat_s: int
    quality: float
    calibrated: bool
    services: bool

    def assess(self,service,session,room,device,timeout_s=5,minimum=.75):
        now=service.now()
        net=service.net.sample()
        net["routes"]=[c for c in service.policy.channels if c in net["routes"]]
        net["all_unavailable"]=not net["routes"] and not net["local"]
        checks=dict(esp32=self.esp32,packets=0<=now-self.last_packet_s<timeout_s,
                    heartbeat=0<=now-self.heartbeat_s<timeout_s,signal=minimum<=self.quality<=1,
                    calibration=self.calibrated,internet=net["internet"],
                    cellular=net["cellular"]=="registered",services=self.services,
                    external=any(c in service.policy.channels for c in net["routes"]),
                    local=net["local"])
        faults=[k for k,v in checks.items() if v is not True]
        if any(service.get(eid)["state"] in ("delivery_failed","escalation_required")
               for eid, in service.db.execute("SELECT id FROM events")):
            faults.append("outstanding_delivery")
        eid=None
        source="/".join(map(alias,(session,room,device)))
        previous=service.db.execute("SELECT started,active FROM faults WHERE source=?",(source,)).fetchone()
        timestamp=previous[0] if previous and previous[1] else max(
            now*1_000_000,previous[0]+1 if previous else 0)
        if faults:
            eid=service.detect(session,timestamp,room,device,0,self.quality,0,True,"monitoring_degraded")
        with service.db:
            service.db.execute("INSERT OR REPLACE INTO faults VALUES(?,?,?)",
                               (source,timestamp,int(bool(faults))))
        return dict(state="monitoring_degraded" if faults else "available",faults=faults,
                    event=eid,network=net)


def ingest(service,session: str,room: str,device: str,result: dict) -> list:
    """Translate one complete Phase 6 replay, merging paired detector evidence."""
    alias(session)
    ids=[]
    pending=None
    last=None
    for w in result["timeline"]:
        raw=w["raw"]
        confirmed=w["state"]=="temporally_confirmed_potential_fall" or "event" in raw
        suspected=w["state"]=="suspected_fall" or raw["state"]=="pending"
        if not (confirmed or suspected):
            continue
        if last is not None and w["t"]-last<15_000_000:
            continue
        if pending is None or w["t"]-pending>4_000_000:
            pending=w["t"]
        stats=w["stats"]
        eid=service.detect(session,pending,room,device,w["confidence"],
                           0 if w["degraded"] else stats["quality"],stats["likelihood"],confirmed)
        if eid not in ids:
            ids.append(eid)
        if confirmed:
            last=w["t"]
            pending=None
    if (not result["timeline"] or result.get("recalibrate")
            or any(w["degraded"] for w in result["timeline"])):
        timestamp=result["timeline"][0]["t"] if result["timeline"] else 0
        ids.append(service.detect(session,timestamp,room,device,0,0,0,True,"monitoring_degraded"))
    return ids


def synchronize(service, after: int, publish) -> int:
    """Injected trusted sink must durably deduplicate sequence numbers before ACK."""
    for seq,eid,at,detail in service.changes(after):
        if publish(seq,eid,at,detail) is not True:
            break
        after=seq
    return after
