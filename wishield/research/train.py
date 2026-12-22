"""Strict preflight, grouped fitting and versioned post-training exports."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random

from ..ml import cnn, forest
from ..ml.data import Sample, LABELS, SIZE, HOP, validate, load, split
from ..ml.run import write, evaluate, PREPROCESS, metrics
from ..signal_processing.filters import windows
from .collect import convert, MAP, private_path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(folders,output):
    rows=[]
    inventory=[]
    for folder in folders:
        clips=list(convert(folder))
        if not clips:
            raise ValueError("no valid segment in "+folder.name)
        rows.extend(clips)
        inventory.append(dict(session=clips[0]["session_id"],files={
            name:digest(folder/name) for name in ("manifest.json","frames.csv","events.jsonl")}))
    check(rows)
    if rows[0]["source"]=="hardware":
        private_path(output)
    output.mkdir(parents=True,exist_ok=False)
    dataset=output/"clips.jsonl"
    with dataset.open("x") as stream:
        for row in rows:
            print(json.dumps(row,allow_nan=False),file=stream)
    write(output/"manifest.json",dict(schema=1,source=rows[0]["source"],sessions=inventory,
                                      sha256=digest(dataset),counts=dict(Counter(r["label"] for r in rows))))


def check(rows):
    if not rows or len({r["source"] for r in rows})!=1:
        raise ValueError("empty or mixed sources")
    seen=set()
    owners={}
    for r in rows:
        x=validate(r)
        if "task" in r and (r["task"] not in MAP or MAP[r["task"]]!=r["label"]):
            raise ValueError("annotation mismatch")
        ident=(r["room_id"],r["participant_id"])
        if owners.setdefault(r["session_id"],ident)!=ident:
            raise ValueError("inconsistent session")
        if r["source"]=="hardware":
            if r.get("min_rssi",-200)<-85 or "task" not in r:
                raise ValueError("unreviewed quality or annotation")
            if r["label"]=="fall_like" and not (r.get("onset_us") is not None and
                    r["frames"][0][1]<=r["onset_us"]<=r["frames"][-1][1]):
                raise ValueError("surrogate onset required")
        for i,_ in windows(range(len(x)),SIZE,HOP):
            key=tuple(map(tuple,x[i:i+SIZE]))
            if key in seen:
                raise ValueError("duplicate window")
            seen.add(key)


def balance(train,seed):
    rng=random.Random(seed)
    groups=[[s for s in train if s.label==i] for i in range(len(LABELS))]
    if not all(groups):
        raise ValueError("missing training class")
    target=max(map(len,groups))
    result=[sample for group in groups for sample in group+rng.choices(group,k=target-len(group))]
    rng.shuffle(result)
    return result


def localize(samples,rows):
    # Preserve the whole recording for event evaluation. Only score positive
    # classification windows that contain the independent observer marker.
    marked={r["session_id"]:[(v["frames"][0][1],v["frames"][-1][1],v["onset_us"])
             for v in rows if v["session_id"]==r["session_id"] and v.get("onset_us") is not None]
             for r in rows if r["label"]=="fall_like"}
    return [s for s in samples if LABELS[s.label]!="fall_like" or not marked[s.session]
            or any(lo<=s.start_us<=t<=s.start_us+1260000 and t<=hi
                   for lo,hi,t in marked[s.session])]


def room_folds(rows):
    check(rows)
    rooms=sorted({r["room_id"] for r in rows})
    if len(rooms)<3:
        raise ValueError("need at least three rooms")
    for room in rooms:
        held=[r for r in rows if r["room_id"]==room]
        people={r["participant_id"] for r in held}
        train=[r for r in rows if r["room_id"]!=room and r["participant_id"] not in people]
        def samples(group):
            result=[]
            for r in group:
                x=validate(r)
                for i,_ in windows(range(len(x)),SIZE,HOP):
                    result.append(Sample(r["session_id"],LABELS.index(r["label"]),x[i:i+SIZE],
                                         r["frames"][i][1]))
            return localize(result,group)
        yield room,samples(train),samples(held)


def fit(data,out,seed=17,epochs=24,authorized=False,loro=False):
    rows=load(data)
    check(rows)
    source=rows[0]["source"]
    if source=="hardware" and not authorized:
        raise ValueError("authorization required")
    if source=="hardware":
        private_path(data)
        private_path(out)
        manifest=json.loads((data.parent/"manifest.json").read_text())
        if manifest["source"]!=source or manifest["sha256"]!=digest(data):
            raise ValueError("dataset manifest mismatch")
    folds={k:localize(v,rows) for k,v in split(rows,seed).items()}
    for group in folds.values():
        if len({v.label for v in group})!=len(LABELS):
            raise ValueError("incomplete fold after onset alignment")
    out.mkdir(parents=True,exist_ok=False)
    train=balance(folds["train"],seed)
    def save(kind,w):
        write(out/(kind+".json"),dict(version=out.name,kind=kind,source=source,labels=LABELS,
                                      preprocess=PREPROCESS,weights=w))
    save("forest",forest.train(train,seed))
    history,best=cnn.train(train,folds["validation"],seed,lambda w,e:save("cnn",w),epochs=epochs)
    results={k:evaluate(out/(k+".json"),folds["test"]) for k in ("forest","cnn")}
    from ..edge.export import convert as lite, quantize, interpreter
    weights=json.loads((out/"cnn.json").read_text())["weights"]
    q=quantize(weights,folds["train"])
    blob=lite(weights,q)
    (out/"candidate.tflite").write_bytes(blob)
    def score(predict,test):
        scores=[predict(s.x) for s in test]
        return metrics([s.label for s in test],[v.index(max(v)) for v in scores])
    results["int8"]=score(interpreter(blob),folds["test"])
    cross={}
    if loro:
        for room,training,test in room_folds(rows):
            model=forest.train(balance(training,seed),seed)
            cross[room]=score(lambda x:forest.predict(model,x),test)
    write(out/"run.json",dict(version=out.name,source=source,seed=seed,epochs=epochs,
          dataset_sha256=digest(data),history=history,best_epoch=best,results=results,
          room_holdouts=cross,balanced_counts=dict(Counter(s.label for s in train)),
          sessions={k:sorted({s.session for s in v}) for k,v in folds.items()},
          artifacts={p.name:digest(p) for p in out.iterdir() if p.is_file()}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sessions",nargs="+",type=Path)
    group.add_argument("--data",type=Path)
    parser.add_argument("--seed",type=int,default=17)
    parser.add_argument("--epochs",type=int,default=24)
    parser.add_argument("--authorized-data",action="store_true")
    parser.add_argument("--loro",action="store_true")
    args=parser.parse_args()
    if args.sessions:
        prepare(args.sessions,args.out)
    else:
        fit(args.data,args.out,args.seed,args.epochs,args.authorized_data,args.loro)


if __name__=="__main__":
    main()
