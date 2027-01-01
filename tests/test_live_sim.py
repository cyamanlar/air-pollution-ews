# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Offline tests of pipeline/live_sim.py. The service itself is not contacted.

Run: python -m unittest tests/test_live_sim.py
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import live_sim  # noqa: E402

SG = "575665d7-e92d-4a1c-bc0d-ea9d5dcc5ed9"


def payload(rows):
    return {"Result": True, "Object": {"Data": rows}}


class LiveSim(unittest.TestCase):
    def test_parse_time_and_missing(self):
        d = live_sim.parse(payload([{"Stationid": SG, "ReadTime": "2027-01-01T02:00:00", "NO2": 61.5, "PM25": None},
                                    {"Stationid": "other", "ReadTime": "2027-01-01T02:00:00", "NO2": 1.0}]))
        self.assertEqual(len(d), 1)
        r = d.iloc[0]
        self.assertEqual((r["station"], r["pollutant"], r["value"]), ("SIM Sultangazi", "no2", 61.5))
        self.assertEqual(r["time_utc"], pd.Timestamp("2026-12-31T23:00:00Z"))

    def test_errors_are_loud(self):
        for bad in ({"Result": False, "FeedBack": "x"}, payload([])):
            with self.assertRaises(RuntimeError):
                live_sim.parse(bad)

    def test_freshness_window(self):
        now = pd.Timestamp("2027-01-01T10:05:00Z")
        t = pd.date_range(end="2027-01-01T07:00:00Z", periods=40, freq="h")
        d = pd.DataFrame({"station": "SIM Sultangazi", "pollutant": "no2", "time_utc": t, "value": 1.0})
        r = live_sim.freshness(d, now).iloc[0]
        self.assertEqual((r["hours_before_issue"], r["enough"]), (22, True))

    def test_request(self):
        s = mock.MagicMock()
        s.__enter__.return_value = s
        s.get.return_value.text = '<input name="__RequestVerificationToken" type="hidden" value="T" />'
        s.post.return_value.json.return_value = payload([{"Stationid": SG, "ReadTime": "2027-01-01T02:00:00", "NO2": 5}])
        with mock.patch.object(live_sim.requests, "Session", return_value=s), mock.patch.object(live_sim.time, "sleep"):
            d = live_sim.sim_hours(pd.Timestamp("2026-12-30").date(), pd.Timestamp("2027-01-01").date())
        sent = s.post.call_args.kwargs["data"]
        self.assertIn(("__RequestVerificationToken", "T"), sent)
        self.assertIn(("StartDateTime", "30.12.2026 00:00"), sent)
        self.assertEqual(len(d), 1)

    def test_fault(self):
        t = pd.date_range("2027-01-01T10:00:00Z", periods=24, freq="h")
        ok = pd.Series([20.0 + (i * 7) % 11 for i in range(24)], index=t)
        why = lambda v: live_sim.fault(v, highest=100.0, peak=40.0)
        self.assertIsNone(why(ok))
        self.assertIsNone(why(ok + 110))  # a new record alone is not a fault
        self.assertIn("hours", why(ok.iloc[:17]))
        stuck = ok.copy(); stuck.iloc[5:11] = 30.0
        self.assertIn("same value", why(stuck))
        high = ok.copy(); high.iloc[3:6] = [151.0, 152.0, 153.0]
        self.assertIn("value far above", why(high))
        peak = ok.copy(); peak.iloc[8] = 95.0
        self.assertIn("one-hour peak", why(peak))
        gap = ok.copy(); gap.iloc[9] = None
        self.assertIsNone(why(gap))

    def test_a_gap_does_not_join_two_runs(self):
        t = pd.date_range("2027-01-01T10:00:00Z", periods=24, freq="h")
        v = pd.Series([20.0 + i for i in range(24)], index=t)
        v.iloc[4:10] = 30.0
        self.assertIsNone(live_sim.fault(v.drop(t[7]), 100.0, 40.0))


if __name__ == "__main__":
    unittest.main()
