"""Phase 10A. Never access ports or create physical records."""
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch

from wishield.research.collect import acquire, choose, convert
from wishield.research.train import check, balance, room_folds
from wishield.research.evaluate import trial, summary, compare, complete_edge
from wishield.ml.data import fixtures


def capture(task, seconds=5, keys=lambda:""):
    args = Namespace(mode="synthetic",out=Path("runs/10a/tests"),seconds=seconds,
                     room="room",participant="fixture",condition="dry",device="pair",
                     placement="a",port=None,fast=True,seed=21,task=task,kind="custom",link=1)
    with redirect_stdout(StringIO()):
        return list(convert(acquire(args,keys)))


class Research(unittest.TestCase):
    def test_ports(self):
        self.assertEqual(choose(None,["COM8"]),"COM8")
        self.assertEqual(choose("com4",["COM8","COM4"]),"COM4")
        with self.assertRaises(ValueError):
            choose(None,["COM4","COM8"])
        with patch("wishield.research.collect.discover") as scan:
            with self.assertRaises(ValueError):
                acquire(Namespace(mode="physical",authorized=False))
            scan.assert_not_called()

    def test_pause(self):
        keys = iter([""]*70+["p"]+[""]*8+["p","m"])
        rows = capture("walking",4,lambda:next(keys,""))
        self.assertEqual([len(r["frames"]) for r in rows],[70,121])
        self.assertIsNone(rows[1]["onset_us"])
        check(rows)
        with self.assertRaises(ValueError):
            check(rows+rows)
        with self.assertRaises(ValueError):
            check(rows+[dict(rows[0],source="invalid")])

    def test_holdout(self):
        for _,train,test in room_folds(list(fixtures(groups=3))):
            self.assertFalse({s.session for s in train}&{s.session for s in test})
            self.assertEqual(balance(train,17),balance(train,17))

    def test_pair(self):
        quiet = capture("empty_room")[0]
        row = capture("walking",2)[0]
        arms = compare(row,quiet,lambda x:[0,0,1,0,0,0,0,0])
        self.assertEqual([a["arm"] for a in arms],list("ABCD"))
        self.assertEqual(summary(arms)["tn"],4)
        with self.assertRaises(ValueError):
            compare(row,row,None)

    def test_edge_completeness(self):
        row = capture("walking",2)[0]
        row["edge"] = [dict(sequence=s,time_us=t,boot=row["boot"],model=901,
                            mode=3,state=1,lost=0) for s,t,_ in row["frames"][63::16]]
        self.assertTrue(complete_edge(row))
        row["edge"].pop()
        self.assertFalse(complete_edge(row))

    def test_delays(self):
        row = dict(source="simulated",session_id="s",segment="1",room_id="r",gap_fraction=0,
                   task="surrogate",frames=[[0,0],[100,2000000]],onset_us=500000,label="fall_like")
        stats = summary([trial(row,"A",[100,600000]),trial(row,"A",[])])
        self.assertEqual(stats["median_delay_ms"],100)
        self.assertEqual(stats["sensitivity"],.5)
        self.assertGreater(stats["false_alarms_per_hour"],0)
        self.assertIsNone(stats["specificity"])
