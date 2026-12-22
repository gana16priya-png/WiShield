import os
import secrets
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from backend.app import create
from backend.store import password
from wishield.bathroom.simulation import scenario
from wishield.calibration.profile import Link

URL="http://127.0.0.1:8000"


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.secret=secrets.token_urlsafe()
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        with patch.dict(os.environ,WISHIELD_ADMIN_PASSWORD=self.secret):
            app=create(temp.name)
        self.c=self.enterContext(TestClient(app,base_url=URL,headers={"X-WiShield":"demo","origin":URL}))

    def login(self,name="admin"):
        return self.c.post("/api/login",json=dict(name=name,password=self.secret))

    def test_auth(self):
        self.assertNotEqual(password(self.secret),password(self.secret))
        self.assertEqual(self.c.get("/api/state").status_code,401)
        with self.assertRaises(WebSocketDisconnect):
            with self.c.websocket_connect("ws://127.0.0.1:8000/stream"):
                pass
        self.assertEqual(self.login("nobody").status_code,401)
        self.assertIn("HttpOnly",self.login().headers["set-cookie"])
        self.assertEqual(self.c.post("/api/logout",headers={"origin":"https://invalid.example"}).status_code,403)
        self.c.post("/api/logout")
        self.assertEqual(self.c.get("/api/models").status_code,401)

    def test_stream(self):
        self.login()
        with self.c.websocket_connect("ws://127.0.0.1:8000/stream") as ws:
            data=ws.receive_json()
            self.assertTrue(data["demo"])
            self.assertFalse(data["inference"]["edge"])
            self.assertIsNone(data["inference"]["device_us"])
            self.assertIsNone(data["inference"]["heap"])
            self.assertEqual(len(data["live"]["living_room"]["raw"]),256)

    def test_scope(self):
        self.login()
        r=self.c.post("/api/contacts",json=dict(name="helper",password=self.secret,rooms=["bedroom"],
                    priority=1,channel="email",ack=True))
        self.assertEqual(r.status_code,200)
        self.c.post("/api/demo/bedroom/fall")
        self.login("helper")
        data=self.c.get("/api/state").json()
        self.assertEqual(list(data["live"]),["bedroom"])
        self.assertEqual(self.c.post("/api/demo/bedroom/fall").status_code,403)
        e=next(e for e in data["events"] if e["kind"]=="potential_fall")
        self.assertEqual(e["jobs"][1]["channel"],"email")
        url="/api/events/"+e["id"]
        self.assertEqual(self.c.post(url+"/resolve").status_code,403)
        self.assertEqual(self.c.post(url+"/ack").status_code,200)

    def test_demo(self):
        self.login()
        for a in ("walking","empty_room","sitting","lying_down","water","poor","calibrate",
                  "cellular","fall","escalate","ack","offline","restore","disconnect"):
            self.assertEqual(self.c.post("/api/demo/washroom/"+a).status_code,200,a)
        data=self.c.get("/api/state").json()
        self.assertEqual(data["live"]["washroom"]["status"],"Offline")
        self.assertTrue(any(j["channel"]=="sms" for e in data["events"] for j in e["jobs"]))
        self.assertTrue(self.c.get("/api/history").json())

    def test_review_and_permissions(self):
        self.login()
        self.assertEqual(self.c.post("/api/demo/bedroom/standing").status_code,200)
        self.assertEqual(self.c.get("/api/state").json()["live"]["bedroom"]["scenario"],"standing")
        for _ in range(2):
            self.assertEqual(self.c.post("/api/demo/bedroom/inactivity").status_code,200)
        state=self.c.get("/api/state").json()
        self.assertEqual(state["live"]["bedroom"]["simulated_quiet_s"],180)
        events=[e for e in state["events"] if e["kind"]=="prolonged_inactivity"]
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["severity"],"warning")
        self.assertEqual(self.c.post("/api/contacts",json=dict(name="reviewer",password=self.secret,
            rooms=["bedroom"],priority=1,channel="email",ack=False)).status_code,200)
        self.login("reviewer")
        for action in ("cancel","ack","resolve","false_alarm"):
            self.assertEqual(self.c.post("/api/events/"+events[0]["id"]+"/"+action).status_code,403)
        self.assertEqual(self.c.get("/api/models").status_code,403)

    def test_ingest(self):
        self.login()
        link=Link("bedroom","bedroom","bedroom-tx","fixture","synthetic-01",setup="bedroom-rx")
        row=scenario(link,"walking","clean",5)
        self.assertEqual(self.c.post("/api/ingest/bedroom",json=row).status_code,200)
        row["frames"].pop()
        self.assertEqual(self.c.post("/api/ingest/bedroom",json=row).status_code,422)

    def test_offline_and_alert_target(self):
        self.login()
        def trigger(action):
            return self.c.post("/api/demo/bedroom/"+action).status_code
        self.assertEqual(trigger("disconnect"),200)
        self.assertEqual(trigger("fall"),409)
        self.assertEqual(trigger("ack"),409)
        self.assertEqual(trigger("disconnect"),200)
        self.assertEqual(trigger("fall"),200)
        self.assertEqual(trigger("calibrate"),409)
        self.assertEqual(trigger("ack"),200)
        events=self.c.get("/api/state").json()["events"]
        self.assertTrue(any(e["kind"]=="potential_fall" and e["acknowledged"] for e in events))
        self.assertFalse(any(e["kind"]=="monitoring_degraded" and e["acknowledged"] for e in events))

    def test_database(self):
        self.login()
        self.assertEqual(self.c.post("/api/rooms",json=dict(id="lab",name="Lab",kind="custom")).status_code,200)
        for role in ("tx","rx"):
            self.assertEqual(self.c.post("/api/devices",json=dict(id="lab-"+role,room="lab",role=role,
                channel=6,enabled=True,firmware="Demo")).status_code,200)
        cfg=self.c.get("/api/state").json()["settings"]
        self.assertEqual(self.c.post("/api/settings",json=dict(cfg,days=-1)).status_code,422)
        self.c.post("/api/settings",json=dict(cfg,traces=False))
        self.assertNotIn("raw",self.c.get("/api/state").json()["live"]["lab"])
