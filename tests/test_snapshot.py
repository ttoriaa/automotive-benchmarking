import copy
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import local_snapshot as snapshot


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime.now(snapshot.ZONE)
        self.sample = {"collected_at": self.now.isoformat(), "tables": [
            {"series": sid, "models": [f"测试{sid} A", f"测试{sid} B"],
             "fields": {"能源类型": ["纯电动", "纯电动"], "官方指导价": ["21万", "35.5万"],
                        "充电时间": ["快充10.5分钟 慢充9小时", "快充20分钟"],
                        "高压快充平台": ["900V", "800V"], "快充电量(%)": ["10-80", "20-80"],
                        "纯电续航里程(km)CLTC": ["701", "650"]}}
            for sid in snapshot.series_ids()]}

    def test_reject_invalid(self):
        for change in ("duplicate", "missing", "stale", "columns", "extra", "no_data"):
            batch = copy.deepcopy(self.sample)
            tables = batch["tables"]
            if change == "duplicate":
                tables[1] = tables[0]
            if change == "missing":
                tables.pop()
            if change == "stale":
                batch["collected_at"] = (self.now - dt.timedelta(days=1)).isoformat()
            if change == "columns":
                tables[0]["fields"]["充电时间"].pop()
            if change == "extra":
                tables[0]["extra"] = "unexpected"
            if change == "no_data":
                for table in tables:
                    table["fields"]["充电时间"] = ["", ""]
            with self.subTest(change=change), self.assertRaises(ValueError):
                snapshot.validate(batch, self.now)

    def test_build(self):
        self.assertEqual(snapshot.validate(self.sample, self.now), 60)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "report"
            snapshot.generate(self.sample["tables"], output, self.now.date().isoformat())
            rows = json.loads((output / "filtered.json").read_text())
            self.assertEqual(len(rows), 60)
            self.assertEqual({r["价格(万元)"] for r in rows}, {"21.00", "35.50"})
            self.assertEqual({r["快充时间(分钟)"] for r in rows}, {"10.5", "20.0"})
