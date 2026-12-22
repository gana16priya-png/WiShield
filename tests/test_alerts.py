"""Local synthetic events, random in-memory credentials and virtual time only."""
from dataclasses import replace
import secrets
import ssl
import unittest

from wishield.alerts.bridge import Health, ingest, synchronize
from wishield.alerts.channels import Adapter, CHANNELS, simulated
from wishield.alerts.security import Access, Command
from wishield.alerts.service import Policy, Service


class Alerts(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.online=True
        self.keys={a:secrets.token_bytes(32) for a in ("care","owner")}
        self.access=Access({"care":"caregiver","owner":"operator"},self.keys)
        self.net=simulated(lambda:self.online)
        self.policy=Policy(ack_s=10,retry_s=2)
        self.s=self.open()

    def open(self):
        s=Service(":memory:",self.net,self.access,self.policy,lambda:self.now)
        self.addCleanup(s.db.close)
        return s

    def detect(self,t=10,confirmed=True):
        return self.s.detect("session",t,"room","device",.9,.8,.7,confirmed)

    def command(self,eid,action,actor="owner"):
        c=Command(eid,actor,action,self.now,secrets.token_hex(12))
        return c,c.sign(self.keys[actor])

    def test_immediate(self):
        eid=self.detect(confirmed=False)
        self.assertEqual(self.s.get(eid)["state"],"suspected_fall")
        self.assertEqual(eid,self.detect())
        self.assertEqual(self.s.get(eid)["state"],"alert_dispatched")
        self.assertEqual(len(self.net.providers["buzzer"].accepted),1)
        self.assertEqual(len(self.net.providers["https"].accepted),1)
        self.assertFalse(self.s.get(eid)["acknowledged"])

    def test_escalation(self):
        eid=self.detect()
        self.now+=9
        self.s.tick()
        self.assertEqual(len(self.s.get(eid)["jobs"]),2)
        self.now+=1
        self.s.tick()
        self.assertEqual(self.s.get(eid)["jobs"][-1]["recipient"],"secondary")
        self.now+=10
        self.s.tick()
        self.assertEqual(self.s.get(eid)["state"],"escalation_required")

    def test_ack_then_resolve(self):
        eid=self.detect()
        pair=self.command(eid,"ack","care")
        self.assertTrue(self.s.command(*pair))
        self.assertFalse(self.s.command(*pair))
        self.now+=60
        self.s.tick()
        self.assertEqual(self.s.get(eid)["state"],"caregiver_acknowledged")
        self.assertTrue(self.s.command(*self.command(eid,"resolve")))
        self.assertEqual(self.s.get(eid)["state"],"emergency_resolved")

    def test_cancel_auth(self):
        eid=self.detect()
        self.assertFalse(self.s.command(*self.command(eid,"cancel","care")))
        cmd,sig=self.command(eid,"cancel")
        self.assertFalse(self.s.command(replace(cmd,action="ack"),sig))
        self.now+=61
        self.assertFalse(self.s.command(cmd,sig))
        self.assertTrue(self.s.command(*self.command(eid,"cancel")))
        self.assertEqual(self.s.get(eid)["resolution"],"cancel")

    def test_false_alarm(self):
        eid=self.detect()
        self.assertTrue(self.s.command(*self.command(eid,"false_alarm")))
        self.assertEqual(self.s.get(eid)["resolution"],"false_alarm")

    def test_cellular(self):
        self.online=False
        eid=self.detect()
        j=self.s.get(eid)["jobs"][1]
        self.assertEqual(j["channel"],"sms")
        self.s.receipt(eid,j["key"],"delivered")
        self.assertFalse(self.s.get(eid)["acknowledged"])
        self.assertEqual(self.s.get(eid)["notification"],"delivered")

    def test_failure_fallback(self):
        self.net.providers["https"].failures=1
        eid=self.detect()
        self.assertEqual(self.s.get(eid)["state"],"delivery_failed")
        self.now+=2
        self.s.tick()
        self.assertEqual(self.s.get(eid)["jobs"][1]["channel"],"sms")

    def test_bounded(self):
        for p in self.net.providers.values():
            p.failures=20
        eid=self.detect()
        for _ in range(4):
            self.now+=2
            self.s.tick()
        self.assertEqual(self.s.get(eid)["jobs"][1]["tries"],3)

    def test_complete_outage(self):
        self.online=False
        self.net.modem.port.registration=2
        self.net.providers["buzzer"].available=False
        eid=self.detect()
        self.assertTrue(self.s.tick()["all_unavailable"])
        self.assertEqual(self.s.get(eid)["notification"],"offline")
        self.net.providers["buzzer"].available=True
        self.s.tick()
        self.assertEqual(len(self.net.providers["buzzer"].accepted),1)

    def test_restart(self):
        self.online=False
        self.net.modem.port.present=False
        eid=self.detect()
        self.assertEqual(self.s.tick()["cellular"],"serial_error")
        fresh=self.open()
        self.s.db.backup(fresh.db)
        self.s.db.close()
        self.s=fresh
        self.online=True
        fresh.tick()
        self.assertEqual(self.detect(),eid)
        self.assertEqual(len(self.net.providers["https"].accepted),1)
        self.assertEqual(self.s.get(eid)["notification"],"accepted")

    def test_interrupted(self):
        eid=self.detect()
        e=self.s.get(eid)
        e["jobs"][1]["status"]="sending"
        with self.s.db:
            self.s.save(e)
        self.s.tick()
        self.assertEqual(self.s.get(eid)["notification"],"unknown")
        self.assertEqual(len(self.net.providers["https"].accepted),1)

    def test_sync(self):
        self.detect()
        self.assertEqual(synchronize(self.s,0,lambda *_:False),0)
        ack=synchronize(self.s,0,lambda *_:True)
        self.assertGreater(ack,0)
        self.assertEqual(self.s.changes(ack),[])

    def test_concurrent_incidents_and_limits(self):
        self.s.policy=replace(self.policy,per_minute=1)
        first,second=self.detect(1),self.detect(2)
        self.assertNotEqual(first,second)
        self.assertEqual(len(self.net.providers["https"].accepted),1)
        self.assertEqual(len(self.net.providers["buzzer"].accepted),2)
        self.now+=61
        self.s.tick()
        self.assertEqual(self.s.get(second)["jobs"][1]["status"],"accepted")

    def test_health(self):
        h=Health(True,100,100,.9,True,True)
        poll=lambda:h.assess(self.s,"health","room","device")
        self.assertEqual(poll()["state"],"available")
        self.now+=6
        r=poll()
        self.assertIn("packets",r["faults"])
        self.assertEqual(r["event"],poll()["event"])
        self.assertIn("heartbeat",r["faults"])
        self.assertIn("esp32",replace(h,esp32=False).assess(self.s,"health","room","device")["faults"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.detect(-1)
        with self.assertRaises(ValueError):
            Policy(template="{room.__class__}")
        with self.assertRaises(ValueError):
            Policy(attempts=0)

    def test_adapters(self):
        def transport(name,key,alias,payload,timeout,tls):
            self.assertTrue(payload)
            if name not in ("buzzer","sms"):
                self.assertTrue(tls.check_hostname)
                self.assertEqual(tls.verify_mode,ssl.CERT_REQUIRED)
                self.assertIn("signature",payload)
            return "accepted"
        for channel in CHANNELS:
            adapter=Adapter(channel,transport,secret=secrets.token_bytes(32))
            self.assertEqual(adapter.submit("id","alias","test",3),"accepted")

    def test_missing_transport_key(self):
        with self.assertRaises(ValueError):
            Adapter("mqtt",None).submit("id","alias","test",3)

    def test_detector_bridge(self):
        from wishield.bathroom.monitor import replay
        from wishield.bathroom.simulation import scenario
        from wishield.calibration.engine import Engine
        from wishield.calibration.evaluate import fixture
        from wishield.calibration.profile import Link
        link=Link("room","washroom","stim","fixture","synthetic-01")
        engine=Engine(link)
        engine.calibrate(fixture(link,620000),vacant=True)
        row=scenario(link,"fall_like","shower",630024)
        r=replay(row,lambda _: [0]*5+[1,0,0],engine)
        ids=ingest(self.s,"session","room","fixture",r)
        self.assertTrue(ids)
        self.assertEqual(ids,ingest(self.s,"session","room","fixture",r))
        self.assertEqual(self.s.get(ids[0])["notification"],"accepted")
