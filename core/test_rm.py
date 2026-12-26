import json
import tempfile
import unittest
from pathlib import Path

from demo import commit, demo, link, observation, span
from rm import Live, Model, Store, compose, encode

D = "2026-12-26"


class TestRM(unittest.TestCase):
    def setUp(self):
        self.s = Store()
        for t in demo():
            self.s.append(t)
        self.addCleanup(self.s.db.close)

    def test_fixture(self):
        self.assertEqual(
            [
                json.loads(s)
                for s in Path(__file__).with_name("demo.jsonl").read_text().splitlines()
            ],
            list(demo()),
        )

    def test_correction(self):
        self.assertEqual(self.s.query(D, 2)["field"], [("original", "A")])
        self.assertEqual(self.s.query(D, 5)["field"], [("new", "B")])
        self.assertEqual(
            self.s.query("2027-01-01", 5)["field"], [("new", "B"), ("original", "A")]
        )
        self.assertEqual(self.s.model.obj["field"]["record"], "r0")

    def test_conflict(self):
        a, b = self.s.view(D, 3)["rows"]
        self.assertEqual(a["state"], "conflict")
        self.assertEqual(a["alternatives"][0]["roots"], {"survey1": ["copy", "field"]})
        self.assertEqual(b["state"], "single_value")

    def test_ambiguity(self):
        self.assertEqual(self.s.view(D, 4)["pending"]["field"]["state"], "ambiguous")
        self.assertEqual(self.s.view(D, 4)["rows"][0]["alternatives"][0]["value"], 9000)

    def test_split_no_inheritance(self):
        d = "2027-01-03"
        self.assertIn("split", self.s.view(d, 6)["context"])
        self.assertEqual(self.s.query(d, 5), self.s.query(d, 6))
        self.assertNotIn("split", self.s.view("2027-01-04", 6)["context"])

    def test_group_withdrawal(self):
        self.s.append(commit(7, "withdraw", [], [dict(target="candidate", **span)]))
        self.assertEqual(self.s.view(D, 7)["context"], {})
        self.assertEqual(self.s.query(D, 6), self.s.query(D, 7))

    def test_unassigned(self):
        self.s.append(commit(7, "evidence", [observation("unlinked", 1, "extra")]))
        self.assertEqual(
            self.s.view(D, 7)["pending"]["unlinked"]["state"], "unassigned"
        )

    def test_duplicate_support(self):
        self.s.append(commit(7, "same", [link("aux", "field", "B")]))
        self.assertEqual(self.s.view(D, 7)["pending"], {})
        self.assertEqual(len(self.s.query(D, 7)["field"]), 2)

    def test_boundary(self):
        self.assertEqual(self.s.query(span["end"], 6), {})
        self.assertEqual(self.s.query(D, 1), {})
        self.assertEqual(self.s.query(D, 0), {})

    def test_interleaving(self):
        a = commit(7, "add", [link("extra", "field", "C")])
        b = dict(commit(7, "remove", [], [dict(target="new", **span)]), id="other")
        m = Model()
        for t in [*demo(), a, b]:
            m.append(t)
        for t in (b, a):
            self.s.append(t)
        self.assertEqual(m.edges(D, 8), self.s.query(D, 8))
        self.assertNotEqual(m.edges(D, 7), self.s.query(D, 7))

    def test_atomic(self):
        before = self.s.export()
        for bad in [
            commit(
                7,
                "dangling",
                [link("ok", "field", "A"), link("bad", "field", "missing")],
            ),
            commit(
                7, "invalid", [link("bad", "field", "A", dict(span, end="2027-01-06"))]
            ),
            commit(7, "reuse", [link("original", "field", "B")]),
            commit(7, "cut", [], [dict(target="r0", **span)]),
            dict(commit(7, "unknown", [link("aux", "field", "A")]), v=4),
            dict(before[-1], why="collision"),
        ]:
            with self.assertRaises(ValueError):
                self.s.append(bad)
            self.assertEqual(before, self.s.export())
            self.assertEqual(before, self.s.model.log)

    def test_withdraw_evidence(self):
        l = Live(D)
        for t in demo():
            l.append(t)
        t = commit(7, "instrument error", [], [dict(target="field", **span)])
        self.s.append(t)
        l.append(t)
        self.assertEqual(l.view(), self.s.view(D, 7))
        self.assertNotIn("field", l.edges)
        self.assertIn("field", self.s.query(D, 6))
        self.assertIn("field", l.model.obj)

    def test_distinct_scopes(self):
        x = dict(observation("another", 12, "r"), scope="wall-2")
        self.s.append(
            commit(7, "separate wall", [x, link("another-A", "another", "A")])
        )
        self.assertTrue(
            all(r["state"] == "single_value" for r in self.s.view(D, 7)["rows"])
        )

    def test_real_history(self):
        db = Store()
        self.addCleanup(db.db.close)
        for line in Path(__file__).with_name("osm.jsonl").read_text().splitlines():
            db.append(json.loads(line))
        for d, expected in [
            ("2024-01-01", [5, 5]),
            ("2025-01-01", [5, 4]),
            ("2026-01-01", [13, 4]),
            ("2026-12-25", [13, 4]),
            ("2025-07-01", []),
        ]:
            self.assertEqual(
                [r["alternatives"][0]["value"] for r in db.view(d, 4)["rows"]], expected
            )
        self.assertEqual(db.query("2026-12-25", 3), {})
        for i in ("40223284", "41546811"):
            self.assertEqual(
                *[
                    db.model.obj["osm:way:" + i + "@" + d]["shape"]
                    for d in ("2024-01-01", "2026-12-25")
                ]
            )

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "copy.db"
            store = Store(path)
            for t in self.s.export() * 2:
                store.append(t)
            store.db.close()
            store = Store(path)
            self.assertEqual(encode(store.export()), encode(list(demo())))
            for day in ("2026-12-24", D, "2027-01-01", "2027-01-03", "2027-01-05"):
                live = Live(day)
                for n in range(7):
                    ref = Model()
                    for t in list(demo())[:n]:
                        ref.append(t)
                    if n:
                        live.append(list(demo())[n - 1])
                    view = dict(compose(ref, ref.edges(day, n)), context=ref.at(day, n))
                    self.assertEqual(view, store.view(day, n))
                    self.assertEqual(view, live.view())
            store.db.close()


if __name__ == "__main__":
    unittest.main()
