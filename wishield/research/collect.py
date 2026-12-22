"""Windows keyboard collector with explicit provenance. Never probe serial devices on import."""
import argparse
from collections import deque
from contextlib import closing
import csv
import json
import os
from pathlib import Path
import sys
import time
import uuid

from ..acquisition.serial_io import WindowsSerial, MockSerial
from ..acquisition.stream import SerialSource
from ..acquisition.synthetic import packets
from ..live import mock_line, spark
from ..alerts.security import alias
from ..ml.data import LABELS, recording, validate
from ..acquisition.wire import parse
from ..calibration.profile import ROOMS
from ..edge.protocol import decode

TASKS=("empty_room","standing","walking","sitting","standing_up","lying_down","bending",
       "picking_up","rapid_sitting","inactivity","surrogate","running_water","door",
       "walking_water","surrogate_water","unknown")
KEYS=dict(zip("1234567890abcdef",TASKS))
MAP={**dict.fromkeys(TASKS,"unknown"),**{x:x for x in LABELS if x in TASKS},
     "surrogate":"fall_like","surrogate_water":"fall_like","walking_water":"walking",
     "rapid_sitting":"sitting"}
FIELDS="source session participant room task condition segment boot sequence device_us host_ns aligned_ns rssi dropped ws1".split()


def discover():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DEVICEMAP\SERIALCOMM") as key:
            return sorted({winreg.EnumValue(key,i)[1] for i in range(winreg.QueryInfoKey(key)[1])})
    except FileNotFoundError:
        return []


def choose(port,ports):
    if port:
        if port.upper() not in ports:
            raise ValueError("selected COM port unavailable")
        return port.upper()
    if len(ports)!=1:
        raise ValueError(f"select the approved receiver with --port from {ports}")
    return ports[0]


def keyboard():
    if os.name=="nt" and sys.stdin.isatty():
        import msvcrt
        if msvcrt.kbhit():
            return msvcrt.getwch().lower()
    return ""


def private_path(path):
    target=path.resolve()
    if Path(__file__).resolve().parents[3] in (target,*target.parents) or any(
            v.lower().startswith("onedrive") for v in target.parts):
        raise ValueError("use approved private storage outside workspace")


def acquire(args,keys=keyboard):
    physical=args.mode=="physical"
    if physical and not args.authorized:
        raise ValueError("physical access requires separate authorization")
    if not 1<=args.seconds<=3600:
        raise ValueError("duration out of range")
    for v in (args.room,args.participant,args.condition,args.device,args.placement):
        alias(v)
    if physical:
        private_path(args.out)
        port=choose(args.port,discover())
        connect=lambda:WindowsSerial(port)
    else:
        if args.port or args.task not in (*LABELS,"surrogate"):
            raise ValueError("synthetic mode needs an existing simulated activity and no port")
        task="environmental_noise" if args.task=="unknown" else MAP[args.task]
        def stream():
            for p in packets(count=args.seconds*50,rate_hz=50,bins=64,activity=task,seed=args.seed):
                if not args.fast:
                    time.sleep(.02)
                yield mock_line(p)
        connect=lambda:MockSerial(stream())
    session=uuid.uuid4().hex
    provenance="hardware" if physical else "simulated"
    folder=args.out/provenance/session
    folder.mkdir(parents=True,exist_ok=False)
    meta=dict(schema=1,source=provenance,session=session,room=args.room,kind=args.kind,
              participant=args.participant,condition=args.condition,device=args.device,
              placement=args.placement,task=args.task,seconds=args.seconds,link=args.link,
              seed=None if physical else args.seed,start_ns=time.time_ns())
    (folder/"manifest.json").write_text(json.dumps(meta,indent=2))
    trace=deque(maxlen=64)
    print(folder,KEYS,"p pause/resume, m mark onset, q stop")
    paused=False
    section=written=0
    current=args.task
    anchor=None
    started=time.monotonic()
    with (folder/"events.jsonl").open("x",buffering=1) as log,(folder/"frames.csv").open("x",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=FIELDS)
        writer.writeheader()
        def event(kind,**data):
            print(json.dumps(dict(event=kind,host_ns=time.time_ns(),**data)),file=log)
        def notify(msg):
            if msg.startswith("WE1,"):
                if not paused:
                    event("edge",**decode((msg+"\n").encode()))
            else:
                event("fault",reason=msg)
                print("link fault",msg)
        src=SerialSource(connect,simulated=not physical,notify=notify,
                         stop=lambda:physical and time.monotonic()-started>=args.seconds)
        try:
            with closing(iter(src)) as rows:
                for p in rows:
                    if physical and time.monotonic()-started>=args.seconds:
                        break
                    rec=src.previous
                    if p.link_id!=f"bench-{args.link}" or p.rate_hz!=50 or p.channel!=6:
                        raise ValueError("unexpected WS1 link or rate")
                    host=time.time_ns()
                    key=keys()
                    if key=="q":
                        break
                    if key=="p" or (physical and key in KEYS):
                        if key=="p":
                            paused=not paused
                        else:
                            current=KEYS[key]
                        section+=1
                        event("annotation",task=current,paused=paused,sequence=p.sequence)
                    segment=f"{src.segment}-{section}"
                    if anchor is None or anchor[0]!=segment:
                        anchor=(segment,host-p.timestamp_us*1000)
                        trace.clear()
                        event("anchor",segment=segment,boot=rec.boot,offset_ns=anchor[1],link=p.link_id)
                    if paused:
                        continue
                    if key=="m" and current in ("surrogate","surrogate_water"):
                        event("onset",segment=segment,device_us=p.timestamp_us)
                    writer.writerow(dict(source=provenance,session=session,participant=args.participant,
                        room=args.room,task=current,condition=args.condition,segment=segment,
                        boot=rec.boot,sequence=p.sequence,device_us=p.timestamp_us,host_ns=host,
                        aligned_ns=anchor[1]+p.timestamp_us*1000,rssi=p.rssi_dbm,dropped=rec.dropped,
                        ws1=rec.wire.decode("ascii").strip()))
                    written+=1
                    trace.append(abs(p.samples[0]))
                    if written%10==0:
                        print(f"\r{provenance} {p.link_id} boot={rec.boot} {current} {written} "
                              f"missing={src.counts['sequence_missing']} {spark(list(trace))}",end="",flush=True)
                        file.flush()
        except KeyboardInterrupt:
            event("interrupted")
        finally:
            gap=src.counts["sequence_missing"]
            summary=dict(written=written,counts=dict(src.counts),
                         gap_fraction=gap/max(1,gap+src.counts["accepted"]))
            event("end",**summary)
            print("\n",summary)
    return folder


def convert(folder:Path):
    meta=json.loads((folder/"manifest.json").read_text())
    if meta["source"]=="hardware":
        private_path(folder)
    marks={}
    reports=[]
    end=None
    for line in (folder/"events.jsonl").read_text().splitlines():
        entry=json.loads(line)
        if entry["event"]=="edge":
            reports.append(entry)
        if entry["event"]=="end":
            end=entry
        if entry["event"]=="onset":
            if entry["segment"] in marks:
                raise ValueError("split multiple events into separate trials")
            marks[entry["segment"]]=entry["device_us"]
    if not end or not end["written"]:
        raise ValueError("incomplete capture")
    def clip(values,tag):
        seg,task,boot=tag
        data=recording(values,meta["session"],meta["participant"],meta["room"],MAP[task])
        data.update(task=task,segment=seg,boot=int(boot),condition=meta["condition"],
                    gap_fraction=end["gap_fraction"],bandwidth=values[0].bandwidth_mhz,
                    edge=[e for e in reports if e["boot"]==int(boot) and
                          values[0].timestamp_us<=e["time_us"]<=values[-1].timestamp_us],
                    started_ns=meta["start_ns"],channel=values[0].channel,link=values[0].link_id,
                    placement=meta["placement"],device=meta["device"],kind=meta["kind"],
                    onset_us=marks.get(seg),min_rssi=min(p.rssi_dbm for p in values))
        validate(data)
        return data
    segment=[]
    prev=None
    with (folder/"frames.csv").open(newline="") as stream:
        count=0
        for row in csv.DictReader(stream):
            count+=1
            if any(row[k]!=meta[k] for k in ("source","session","participant","room","condition")):
                raise ValueError("manifest mismatch")
            rec=parse((row["ws1"]+"\n").encode(),simulated=meta["source"]=="simulated")
            if (rec.packet.source!=meta["source"] or str(rec.boot)!=row["boot"] or
                    rec.packet.sequence!=int(row["sequence"]) or rec.packet.timestamp_us!=int(row["device_us"])
                    or rec.packet.link_id!=f"bench-{meta['link']}"):
                raise ValueError("identity mismatch")
            tag=(row["segment"],row["task"],row["boot"])
            if prev and prev!=tag:
                if len(segment)>=64:
                    yield clip(segment,prev)
                else:
                    print("excluded short segment",prev,len(segment),file=sys.stderr)
                segment=[]
            segment.append(rec.packet)
            prev=tag
        if count!=end["written"]:
            raise ValueError("truncated recording")
    if len(segment)>=64:
        yield clip(segment,prev)
    elif segment:
        print("excluded short segment",prev,len(segment),file=sys.stderr)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("synthetic","physical"),required=True)
    parser.add_argument("--out",type=Path,required=True)
    for name in ("room","condition","device","placement","participant"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--kind",choices=ROOMS,required=True)
    parser.add_argument("--task",choices=TASKS,required=True)
    parser.add_argument("--seconds",type=int,default=30)
    parser.add_argument("--link",type=int,default=1)
    parser.add_argument("--seed",type=int,default=17)
    parser.add_argument("--port")
    parser.add_argument("--authorized",action="store_true")
    parser.add_argument("--fast",action="store_true")
    acquire(parser.parse_args())


if __name__=="__main__":
    main()
