"""Exercise the capture-to-report workflow with generated serial input only."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from uuid import uuid4

from .collect import acquire
from .train import prepare, fit


def main():
    root = Path("runs/10a")/uuid4().hex
    print(root,flush=True)
    quiet, activity = [], []
    for i in range(5):
        for j,task in enumerate(("empty_room","empty_room","walking","standing","sitting",
                                 "lying_down","running_water","unknown","surrogate")):
            args = argparse.Namespace(mode="synthetic",out=root,seconds=5 if j==0 else 2,
                room=f"room{i}",participant=f"fixture{i}",condition="dry",device="pair",
                placement="P01",port=None,fast=True,seed=270+i*10+j,task=task,kind="custom",link=1)
            keys = iter([""]*50+["m"])
            with redirect_stdout(StringIO()):
                folder = acquire(args,lambda:next(keys,""))
            (activity if j else quiet).append(folder)
    prepare(quiet,root/"quiet")
    prepare(activity,root/"data")
    fit(root/"data/clips.jsonl",root/"v1",epochs=2,loro=True)


if __name__=="__main__":
    main()
