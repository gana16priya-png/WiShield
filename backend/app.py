"""Loopback only, single process demo server."""
import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import hmac
import os
from pathlib import Path
import secrets
import time
from typing import Literal, Annotated

from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy.orm import Session
from . import store as s
from .runtime import Runtime, ROOT, DEMO, benchmarks, PATTERNS
from wishield.ml.data import validate

Alias=Annotated[str,Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")]
Channel=Literal["https","mqtt","push","email"]


class Login(BaseModel):
    name: Alias
    password: SecretStr = Field(min_length=12,max_length=128)


class Contact(Login):
    rooms: list[Alias] = Field(min_length=1,max_length=16)
    priority: int = Field(ge=1,le=20)
    ack: bool
    channel: Channel


class Room(BaseModel):
    id: Alias
    name: str = Field(pattern=r"^[a-zA-Z][a-zA-Z0-9 _-]{0,39}$")
    kind: Literal["bedroom","washroom","living_room","corridor","custom"]


class Device(BaseModel):
    id: Alias
    room: Alias
    role: Literal["tx","rx"]
    channel: int = Field(ge=1,le=11)
    enabled: bool
    firmware: Alias


class Settings(BaseModel):
    confidence: float = Field(ge=.1,le=1)
    ack: int = Field(ge=5,le=600)
    days: int = Field(ge=1,le=365)
    seconds: int = Field(ge=4,le=30)
    traces: bool
    channel: Channel


def create(folder=None):
    folder=Path(folder or os.getenv("WISHIELD_DATA",ROOT/"runs/dashboard"))
    folder.mkdir(exist_ok=True,parents=True)
    engine=s.migrate(os.getenv("WISHIELD_DATABASE_URL","sqlite:///"+str(folder/"demo.sqlite")))
    rt=None
    tokens={}
    rates=defaultdict(deque)
    origins={"http://127.0.0.1:8000","http://localhost:8000","http://127.0.0.1:5173"}
    with Session(engine) as db,db.begin():
        if not db.get(s.User,"admin"):
            pwd=os.getenv("WISHIELD_ADMIN_PASSWORD","")
            if not 12<=len(pwd)<=128:
                raise RuntimeError("Set WISHIELD_ADMIN_PASSWORD for the first launch (12-128 characters)")
            s.put(db,s.User,"admin",dict(role="admin",**s.password(pwd)))

    def cycle():
        with Session(engine) as db,db.begin():
            cfg=rt.configure(db)
            rt.alerts.tick()
            for room in db.query(s.Room):
                rt.frame(db,room)
            rt.project(db)
            s.expire(db,cfg["days"])
        for key in list(tokens):
            if tokens[key][1]<=time.time():
                tokens.pop(key,None)

    async def worker():
        while True:
            await asyncio.sleep(6)
            try:
                cycle()
            except Exception:
                rt.live.clear()
                rt.offset=0
                import logging
                logging.exception("demo cycle failed")

    @asynccontextmanager
    async def lifespan(app):
        nonlocal rt
        rt=Runtime(folder)
        cycle()
        task=asyncio.create_task(worker())
        yield
        task.cancel()
        rt.alerts.db.close()
        engine.dispose()

    app=FastAPI(title="WiShield | Simulation",lifespan=lifespan,redoc_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])

    def identity(conn):
        user,expiry=tokens.get(conn.cookies.get("wsid"),(None,0))
        return user if time.time()<expiry else None

    @app.middleware("http")
    async def guard(req:Request,call_next):
        path=req.url.path
        if req.headers.get("content-length","0").isdigit() and int(req.headers.get("content-length","0"))>262144:
            return Response(status_code=413)
        if req.method=="POST" and not req.headers.get("content-length","").isdigit():
            return Response(status_code=411)
        if path.rstrip("/") in ("/docs","/openapi.json","/docs/oauth2-redirect") and identity(req)!="admin":
            return Response(status_code=403)
        if req.headers.get("origin") and req.headers["origin"] not in origins:
            return Response(status_code=403)
        if req.method=="POST" and req.headers.get("x-wishield")!="demo":
            return Response(status_code=403)
        if path.startswith("/api/") and path!="/api/login" and not identity(req):
            return Response(status_code=401)
        if path.startswith("/api/"):
            q=rates[(req.client.host,path=="/api/login")]
            while q and time.time()-q[0]>60:
                q.popleft()
            if len(q)>=(10 if path=="/api/login" else 180):
                return Response(status_code=429)
            q.append(time.time())
        response=await call_next(req)
        if not path.startswith("/docs"):
            response.headers["Content-Security-Policy"]=(
                "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; "
                "style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:8000 ws://localhost:8000")
        response.headers.update({"Cache-Control":"no-store","X-Frame-Options":"DENY",
                                 "X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"})
        return response

    from fastapi.exceptions import RequestValidationError
    @app.exception_handler(RequestValidationError)
    async def invalid(req,exc):
        return JSONResponse({"detail":"Invalid request fields"},422)

    def audit(db,user,action):
        s.put(db,s.Audit,secrets.token_hex(12),dict(user=user,action=action))

    def admin(req):
        if identity(req)!="admin":
            raise HTTPException(403)

    @app.post("/api/login")
    async def login(req:Request,data:Login,response:Response):
        with Session(engine) as db,db.begin():
            u=db.get(s.User,data.name)
            candidate=await asyncio.to_thread(s.password,data.password.get_secret_value(),
                                              u.data["salt"] if u else None)
            ok=u and hmac.compare_digest(candidate["digest"],u.data["digest"])
            audit(db,data.name,"login" if ok else "denied")
        if not ok:
            raise HTTPException(401)
        tokens.pop(req.cookies.get("wsid"),None)
        token=secrets.token_urlsafe(32)
        tokens[token]=(data.name,time.time()+900)
        response.set_cookie("wsid",token,httponly=True,samesite="strict",max_age=900)
        return {"demo":True}

    @app.post("/api/logout")
    async def logout(req:Request,response:Response):
        tokens.pop(req.cookies.get("wsid"),None)
        response.delete_cookie("wsid")

    def allowed(db,user):
        return [r.id for r in db.query(s.Room)] if user=="admin" else db.get(s.Caregiver,user).data["rooms"]

    def snapshot(user):
        with Session(engine) as db:
            ids=allowed(db,user)
            def rows(model):
                return [dict(r.data,id=r.id,room=r.room) for r in db.query(model).filter(model.room.in_(ids))]
            live={k:v for k,v in rt.live.items() if k in ids}
            for k,v in live.items():
                if time.time()-v.get("at",0)>15:
                    live[k]=dict(status="Offline",quality=0,activity="Unavailable",calibrated=False)
            inference=dict(mode="Host simulation",model="Phase 4 CNN v1",
                           bytes=(DEMO/"cnn.json").stat().st_size,
                           edge=False,firmware=None,device_us=None,heap=None)
            return dict(inference=inference,user=user,admin=user=="admin",rooms=rows(s.Room),live=live,devices=rows(s.Device),
                        events=sorted(rows(s.Fall),key=lambda v:-v["created"]),
                        contacts=[c.data for c in db.query(s.Caregiver)] if user=="admin" else [],
                        ack=user=="admin" or db.get(s.Caregiver,user).data["ack"],
                        settings=db.get(s.Config,"settings").data,network=rt.net.sample(),demo=True,
                        now=int(time.time()))

    @app.get("/api/state")
    async def state(req:Request):
        return snapshot(identity(req))

    @app.get("/api/health")
    async def health(req:Request):
        data=snapshot(identity(req))
        return dict(demo=True,network=data["network"],rooms={k:v["status"] for k,v in data["live"].items()})

    @app.get("/api/history")
    async def history(req:Request,start:int=0,end:int=2147483647):
        with Session(engine) as db:
            return [v.data for v in db.query(s.Activity).filter(s.Activity.room.in_(allowed(db,identity(req))),
                    s.Activity.at.between(start,end)).order_by(s.Activity.at.desc()).limit(3000)]

    @app.get("/api/models")
    async def models(req:Request):
        admin(req)
        return benchmarks()

    @app.websocket("/stream")
    async def stream(ws:WebSocket):
        if ws.headers.get("origin") not in origins or not identity(ws):
            return await ws.close(code=1008)
        await ws.accept()
        try:
            while identity(ws):
                await ws.send_json(snapshot(identity(ws)))
                await asyncio.sleep(2)
            await ws.close(code=1008)
        except (WebSocketDisconnect,OSError,RuntimeError):
            return

    @app.post("/api/settings")
    async def settings(req:Request,data:Settings):
        admin(req)
        with Session(engine) as db,db.begin():
            s.put(db,s.Config,"settings",data.model_dump())
            audit(db,"admin","settings "+data.model_dump_json())
            if not data.traces:
                rt.live.clear()
        cycle()

    @app.post("/api/contacts")
    async def contacts(req:Request,data:Contact):
        admin(req)
        with Session(engine) as db,db.begin():
            if data.name=="admin" or not set(data.rooms)<=set(allowed(db,"admin")):
                raise HTTPException(400)
            s.put(db,s.User,data.name,dict(role="caregiver",**s.password(data.password.get_secret_value())))
            s.put(db,s.Caregiver,data.name,data.model_dump(exclude={"password"}))
            for token in list(tokens):
                if tokens[token][0]==data.name:
                    tokens.pop(token)
            audit(db,"admin","contact "+data.name)
        with Session(engine) as db:
            rt.configure(db)

    @app.post("/api/rooms")
    async def rooms(req:Request,data:Room):
        admin(req)
        with Session(engine) as db,db.begin():
            if not db.get(s.Room,data.id) and db.query(s.Room).count()>=16:
                raise HTTPException(409)
            s.put(db,s.Room,data.id,data.model_dump(),data.id)
            audit(db,"admin","room "+data.id)
        cycle()

    @app.post("/api/devices")
    async def devices(req:Request,data:Device):
        admin(req)
        with Session(engine) as db,db.begin():
            if not db.get(s.Room,data.room):
                raise HTTPException(404)
            if any(d.id!=data.id and d.data["role"]==data.role for d in db.query(s.Device).filter_by(room=data.room)):
                raise HTTPException(409,"Edit the existing alias or choose an empty room slot")
            s.put(db,s.Device,data.id,data.model_dump(),data.room)
            audit(db,"admin","device "+data.id)
        cycle()

    @app.post("/api/events/{eid}/{action}")
    async def act(req:Request,eid:str,action:Literal["ack","resolve","false_alarm","cancel"]):
        with Session(engine) as db,db.begin():
            user=identity(req)
            e=db.get(s.Fall,eid)
            if not e or e.room not in allowed(db,user):
                raise HTTPException(404)
            if user!="admin" and (action!="ack" or not db.get(s.Caregiver,user).data["ack"]):
                raise HTTPException(403)
            if not rt.action(eid,db.get(s.User,user),action):
                raise HTTPException(409)
            rt.project(db)
            audit(db,user,action+" "+eid)

    @app.post("/api/ingest/{room}")
    async def capture(req:Request,room:str,row:dict):
        admin(req)
        with Session(engine) as db,db.begin():
            r=db.get(s.Room,room)
            try:
                if not r or row["source"]!="simulated" or len(row["frames"])!=256:
                    raise ValueError()
                validate(row)
                from wishield.alerts.security import alias
                alias(row["session_id"])
                rt.frame(db,r,recording=row)
                rt.project(db)
            except (ValueError,TypeError,IndexError,KeyError):
                raise HTTPException(422,"Expected 256-frame simulated recording with matching link metadata")

    @app.post("/api/demo/{room}/{action}")
    async def demo(req:Request,room:str,action:str):
        admin(req)
        with Session(engine) as db,db.begin():
            r=db.get(s.Room,room)
            if not r:
                raise HTTPException(404)
            if action in PATTERNS or action=="calibrate":
                devices={d.data["role"]:d.data for d in db.query(s.Device).filter_by(room=room)}
                if (len(devices)!=2 or not all(d["enabled"] for d in devices.values())
                        or devices["tx"]["channel"]!=devices["rx"]["channel"]):
                    raise HTTPException(409,"Reconnect both devices on the same channel first")
                if action=="calibrate" and any(v.data["kind"]=="potential_fall" and
                        v.data["state"]!="emergency_resolved" for v in db.query(s.Fall).filter_by(room=room)):
                    raise HTTPException(409,"Resolve the open potential fall before recalibration")
                rt.frame(db,r,action if action in PATTERNS else "empty_room",recalibrate=action=="calibrate")
            elif action in ("offline","cellular","restore"):
                rt.online=action=="restore"
                rt.net.modem.port.present=action!="offline"
            elif action=="disconnect":
                rx=next((d for d in db.query(s.Device).filter_by(room=room)
                         if d.data["role"]=="rx"),None)
                if not rx:
                    raise HTTPException(409,"Configure a receiver first")
                rx.data=dict(rx.data,enabled=not rx.data["enabled"])
                rt.frame(db,r)
            elif action in ("escalate","ack"):
                e=next((v for v in db.query(s.Fall).filter_by(room=room).order_by(s.Fall.at.desc())
                        if v.data["kind"]=="potential_fall" and not v.data["acknowledged"]
                        and v.data["state"] not in ("emergency_resolved","suspected_fall")),None)
                if not e:
                    raise HTTPException(409,"Trigger a fall first")
                if action=="ack":
                    rt.action(e.id,db.get(s.User,"admin"),"ack")
                else:
                    event=rt.alerts.get(e.id)
                    event["due"]=rt.alerts.now()
                    with rt.alerts.db:
                        rt.alerts.save(event)
            else:
                raise HTTPException(404)
            rt.alerts.tick()
            rt.project(db)
            audit(db,"admin","demo "+room+" "+action)
    if (ROOT/"frontend/dist").exists():
        app.mount("/",StaticFiles(directory=ROOT/"frontend/dist",html=True))
    return app
