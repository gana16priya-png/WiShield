"""Versioned dashboard read models. Emergency writes stay in Phase 7."""
import hashlib
import secrets
import time
from sqlalchemy import Column, String, Integer, JSON, create_engine, delete
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


class Record(Base):
    __abstract__ = True
    id = Column(String(128), primary_key=True)
    room = Column(String(80), index=True)
    at = Column(Integer, index=True, nullable=False)
    data = Column(JSON, nullable=False)


class User(Record):
    __tablename__ = "users"


class Caregiver(Record):
    __tablename__ = "caregivers"


class Individual(Record):
    __tablename__ = "individuals"


class Room(Record):
    __tablename__ = "rooms"


class Device(Record):
    __tablename__ = "devices"


class Activity(Record):
    __tablename__ = "activities"


class Fall(Record):
    __tablename__ = "falls"


class Notification(Record):
    __tablename__ = "notifications"


class Calibration(Record):
    __tablename__ = "profiles"


class Health(Record):
    __tablename__ = "health"


class Audit(Record):
    __tablename__ = "audit"


class Config(Record):
    __tablename__ = "config"


def put(db, model, key, data, room=None):
    obj = model(id=key,room=room,at=int(time.time()),data=data)
    db.merge(obj)


def password(value, salt=None):
    salt = salt or secrets.token_hex(16)
    return dict(salt=salt, digest=hashlib.scrypt(value.encode(), salt=bytes.fromhex(salt),
                n=32768,r=8,p=1,maxmem=67108864).hex())


def migrate(url):
    engine = create_engine(url)
    Config.__table__.create(engine,checkfirst=True)
    with Session(engine) as db, db.begin():
        version = db.get(Config,"schema")
        if version and version.data != 1:
            raise RuntimeError("unknown schema")
        if not version:
            Base.metadata.create_all(engine)
            put(db,Config,"schema",1)
            put(db,Individual,"demo",dict(name="Demo resident"))
            put(db,Config,"settings",dict(confidence=.55,ack=60,days=30,seconds=4,
                                         traces=True,channel="https"))
            for room in ("bedroom","living_room","washroom","corridor"):
                put(db,Room,room,dict(name=room.replace("_"," ").title(),kind=room),room)
                for role in ("tx","rx"):
                    key=room+"-"+role
                    put(db,Device,key,dict(role=role,enabled=True,firmware="Simulator",channel=11),room)
    return engine


def expire(db,days):
    for model in (Activity,Health):
        db.execute(delete(model).where(model.at<int(time.time())-days*86400))
