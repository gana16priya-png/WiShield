"""Single-worker SQLite event store, escalation scheduler and audit feed."""
from dataclasses import dataclass
import json
import sqlite3
from string import Formatter
import time
import uuid

from .channels import CHANNELS
from .security import Access, Command, alias


@dataclass(frozen=True)
class Policy:
    contacts: tuple = ("primary","secondary")
    channels: tuple = ("https","mqtt","email","push","sms")
    ack_s: int = 60
    retry_s: int = 5
    attempts: int = 3
    timeout_s: int = 3
    per_minute: int = 12
    template: str = "{status} {time} {room} {device}"

    def __post_init__(self):
        if (not self.contacts or len(set(self.contacts)) != len(self.contacts)
                or not self.channels or any(c not in CHANNELS or c == "buzzer" for c in self.channels)
                or any(type(v) != int or v < 1 for v in
                       (self.ack_s,self.retry_s,self.attempts,self.timeout_s,self.per_minute))):
            raise ValueError("invalid policy")
        for contact in self.contacts:
            alias(contact)
        if len(self.template)>200 or not self.template.isprintable():
            raise ValueError("unsafe template")
        for _,name,spec,conversion in Formatter().parse(self.template):
            if name is not None and (name not in ("time","room","device","status") or spec or conversion):
                raise ValueError("unsafe field")


class Service:
    def __init__(self, path, network, access: Access, policy=Policy(), clock=time.time):
        self.net, self.access, self.policy, self.clock = network, access, policy, clock
        self.recipients = None
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, body TEXT);
        CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, id TEXT, at INTEGER, detail TEXT);
        CREATE TABLE IF NOT EXISTS nonces(actor TEXT, nonce TEXT, PRIMARY KEY(actor,nonce));
        CREATE TABLE IF NOT EXISTS sends(at INTEGER, recipient TEXT);
        CREATE TABLE IF NOT EXISTS faults(source TEXT PRIMARY KEY, started INTEGER, active INTEGER);
        """)

    def now(self):
        return int(self.clock())

    def log(self, eid, detail):
        self.db.execute("INSERT INTO audit(id,at,detail) VALUES(?,?,?)",(eid,self.now(),detail))

    def save(self, event, state=None):
        if state and event["state"] != state:
            event["state"] = state
            self.log(event["id"],state)
        self.db.execute("INSERT OR REPLACE INTO events VALUES(?,?)",
                        (event["id"],json.dumps(event,allow_nan=False)))

    def get(self, eid: str):
        row = self.db.execute("SELECT body FROM events WHERE id=?",(eid,)).fetchone()
        return json.loads(row[0]) if row else None

    def changes(self, after=0):
        return list(self.db.execute("SELECT * FROM audit WHERE seq>? ORDER BY seq",(after,)))

    def history(self, eid):
        return list(self.db.execute("SELECT at,detail FROM audit WHERE id=? ORDER BY seq",(eid,)))

    def detect(self, session: str, detected_us: int, room: str, device: str,
               confidence: float, quality: float, interference: float,
               confirmed=False, kind="potential_fall") -> str:
        if (type(detected_us) != int or detected_us < 0 or type(confirmed) != bool
                or kind not in ("potential_fall","monitoring_degraded","prolonged_inactivity")
                or any(type(x) not in (int,float) or not 0 <= x <= 1
                       for x in (confidence,quality,interference))):
            raise ValueError("invalid detection")
        source = [alias(session),detected_us,alias(room),alias(device),kind]
        eid = uuid.uuid5(uuid.NAMESPACE_OID,json.dumps(source)).hex
        with self.db:
            e = self.get(eid)
            if not e:
                e = dict(id=eid,session=session,detected_us=detected_us,room=room,device=device,
                         confidence=confidence,quality=quality,interference=interference,
                         severity="warning" if kind!="potential_fall" else "urgent",
                         kind=kind,state="",acknowledged=False,notification="none",jobs=[],
                         created=self.now(),next_contact=0,due=self.now())
                self.save(e,"suspected_fall" if kind=="potential_fall" else kind)
            if confirmed and e["state"] in ("suspected_fall","monitoring_degraded","prolonged_inactivity"):
                e.update(confidence=confidence,quality=quality,interference=interference)
                if kind=="potential_fall":
                    self.save(e,"potential_fall_confirmed")
                e["notification"]="pending"
                e["jobs"].append(self.job(e,"local",True))
                e["due"]=self.now()
                self.save(e,"alert_pending")
        if confirmed:
            self.tick()
        return eid

    def job(self,e,recipient,local=False):
        return dict(key=e["id"]+("-local" if local else "-to-"+recipient),recipient=recipient,
                    local=local,status="pending",tries=0,due=self.now(),channel=None)

    def tick(self):
        """Call periodically and immediately after restart or connectivity changes."""
        sample = self.net.sample()
        sample["routes"]=[c for c in self.policy.channels if c in sample["routes"]]
        sample["all_unavailable"]=not sample["routes"] and not sample["local"]
        for eid, in self.db.execute("SELECT id FROM events ORDER BY rowid").fetchall():
            e = self.get(eid)
            if e["acknowledged"] or e["state"]=="emergency_resolved" or not e["jobs"]:
                continue
            p = self.policy
            contacts = tuple(self.recipients(e["room"])) if self.recipients else p.contacts
            with self.db:
                i = e["next_contact"]
                if self.now() >= e["due"]:
                    if i:
                        self.save(e,"escalation_required")
                    if i < len(contacts):
                        self.log(eid,"queue "+contacts[i])
                        e["jobs"].append(self.job(e,contacts[i]))
                        e.update(next_contact=i+1,due=self.now()+p.ack_s)
                    else:
                        e["due"]=2**62
                    self.save(e)
            for job in e["jobs"]:
                self.dispatch(e,job,sample)
        return sample

    def dispatch(self,e,j,sample):
        p, now = self.policy,self.now()
        if j["status"]=="sending":
            with self.db:
                j["status"]="unknown"
                self.log(e["id"],"interrupted "+j["key"])
                e["notification"]="unknown"
                self.save(e,"delivery_failed")
        if j["status"] not in ("pending","offline","retry") or now < j["due"]:
            return
        routes = (["buzzer"] if sample["local"] else []) if j["local"] else [
            c for c in p.channels if c in sample["routes"]]
        if self.recipients and not j["local"]:
            preference=self.recipients(e["room"]).get(j["recipient"])
            routes=[c for c in (preference,"sms") if c in sample["routes"]] if preference else []
        if not routes:
            if j["status"]!="offline":
                with self.db:
                    j["status"]="offline"
                    self.log(e["id"],"offline "+j["recipient"])
                    if not j["local"]:
                        e["notification"]="offline"
                    self.save(e,"delivery_failed")
            return
        count = self.db.execute("SELECT COUNT(*) FROM sends WHERE recipient=? AND at>?",
                                (j["recipient"],now-60)).fetchone()[0]
        if not j["local"] and count>=p.per_minute:
            with self.db:
                j["due"]=now+p.retry_s
                self.log(e["id"],"rate_limited "+j["recipient"])
                self.save(e)
            return
        channel = routes[0]
        if j["tries"] and "sms" in routes and j["channel"]!="sms":
            channel="sms"
        elif j["tries"]:
            channel=routes[j["tries"]%len(routes)]
        text = p.template.format(status=e["kind"],time=e["detected_us"],room=e["room"],device=e["device"])
        with self.db:
            j.update(status="sending",tries=j["tries"]+1,channel=channel)
            self.db.execute("INSERT INTO sends VALUES(?,?)",(now,j["recipient"]))
            self.log(e["id"],f"attempt {j['key']} {channel} {j['tries']}")
            self.save(e)
        status=self.net.send(channel,j["key"],j["recipient"],text,p.timeout_s)
        with self.db:
            self.log(e["id"],f"{channel} {j['recipient']} {status}")
            j["status"]=status
            if status=="failed" and j["tries"]<p.attempts:
                j.update(status="retry",due=now+p.retry_s)
            if not j["local"]:
                e["notification"]=status
                self.save(e,"alert_dispatched" if status in ("accepted","delivered") else "delivery_failed")
            else:
                self.save(e)

    def receipt(self,eid,key,status):
        """Trusted adapter boundary only. Never expose as an unauthenticated endpoint."""
        if status not in ("delivered","failed"):
            raise ValueError("invalid receipt")
        e=self.get(eid)
        j=next(j for j in e["jobs"] if j["key"]==key)
        if j["status"] not in ("accepted","unknown","sending"):
            return
        with self.db:
            j["status"]=status
            self.log(eid,"receipt "+key+" "+status)
            active=not e["acknowledged"] and e["state"]!="emergency_resolved"
            if status=="failed" and active and j["tries"]<self.policy.attempts:
                j.update(status="retry",due=self.now()+self.policy.retry_s)
            if not j["local"]:
                e["notification"]=status
            self.save(e,"delivery_failed" if active and status=="failed" else None)

    def command(self,cmd: Command,signature: str):
        allowed=self.access.check(cmd,signature,self.now())
        with self.db:
            e=self.get(cmd.event)
            if allowed:
                allowed=self.db.execute("INSERT OR IGNORE INTO nonces VALUES(?,?)",
                                        (cmd.actor,cmd.nonce)).rowcount==1
            if not allowed or not e or e["state"]=="emergency_resolved":
                self.log(cmd.event,"denied "+cmd.actor)
                return False
            if cmd.action=="ack" and e["state"]=="suspected_fall":
                self.log(cmd.event,"denied "+cmd.actor)
                return False
            self.log(cmd.event,cmd.action+" "+cmd.actor)
            if cmd.action=="ack":
                e["acknowledged"]=True
                e.update(acknowledged_at=self.now(),acknowledged_by=cmd.actor)
                self.save(e,"caregiver_acknowledged")
            else:
                e.update(resolution=cmd.action,resolved_at=self.now(),resolved_by=cmd.actor)
                self.save(e,"emergency_resolved")
            return True
