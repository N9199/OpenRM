import json
import unittest
from pathlib import Path as File

import geographic as g
from rm import Store


def fixture():
    return json.loads(File(__file__).with_name("sidewalk.jsonl").read_text())


class Selector(unittest.TestCase):
    def resolve(self, source, paths, **kw):
        return g.decide(
            g.candidates(source, {i: g.Path(v) for i, v in enumerate(paths)}, **kw)
        )

    def test_reversal(self):
        t = fixture()
        db = Store()
        self.addCleanup(db.db.close)
        db.append(t)
        a, b, o = db.export()[0]["add"]
        r = g.locate(a, o["selector"], {"new": g.path_of(b)})
        hit = r["alternatives"][0]
        self.assertEqual(r["state"], "proposal")
        self.assertEqual((hit["side"], hit["direction"], hit["error_mm"]), (-1, -1, 0))
        self.assertEqual(db.query("2024-01-01", 1), {"curb": []})
        self.assertEqual(db.export(), [t])

    def test_v1_reject(self):
        with self.assertRaises(ValueError):
            g.path_of(dict(fixture()["add"][0], crs="OGC:CRS84"))
        with self.assertRaises(ValueError):
            Store().append(dict(fixture(), v=1))

    def test_bad_selector(self):
        for field, value in [
            ("to_mm", 900000),
            ("ring", 2),
            ("side", True),
            ("intent", "guess"),
            ("from_mm", -2),
        ]:
            t = fixture()
            t["add"][2]["selector"][field] = value
            db = Store()
            with self.assertRaises(ValueError):
                db.append(t)
            self.assertEqual(db.export(), [])
            db.db.close()

    def test_do_not_snap(self):
        a, b, o = fixture()["add"]
        for intent, state in [("fixed", "fixed"), ("measure", "needs_calibration")]:
            self.assertEqual(
                g.locate(a, dict(o["selector"], intent=intent), {"b": g.path_of(b)})[
                    "state"
                ],
                state,
            )

    def test_parallel(self):
        self.assertEqual(
            self.resolve([(1, 0), (9, 0)], [[(0, 1), (10, 1)], [(0, -1), (10, -1)]])[
                "state"
            ],
            "ambiguous",
        )

    def test_polygon_sides(self):
        ring = [(0, 1), (10, 1), (10, -1), (0, -1), (0, 1)]
        self.assertEqual(self.resolve([(2, 0), (8, 0)], [ring])["state"], "ambiguous")

    def test_seam(self):
        p = [(5, 0), (10, 0), (10, 8), (0, 8), (0, 0), (5, 0)]
        ans = self.resolve([(1, 0), (9, 0)], [p])
        self.assertEqual(ans["state"], "proposal")
        self.assertTrue(ans["alternatives"][0]["wrap"])

    def test_revisited(self):
        self.assertEqual(
            self.resolve(
                [(1, 0), (4, 0)], [[(0, 0), (5, 0), (5, 5), (0, 5), (0, 0), (5, 0)]]
            )["state"],
            "ambiguous",
        )

    def test_shortcut(self):
        src = [(0, 0), (5, 7), (10, 0)]
        self.assertEqual(
            self.resolve(src, [src, [(0, 0), (10, 0)]], method="endpoints")["state"],
            "ambiguous",
        )
        self.assertEqual(
            self.resolve(src, [src, [(0, 0), (10, 0)]])["state"], "proposal"
        )

    def test_frechet(self):
        a = [(0, 0), (5, 2), (10, 0)]
        b = [(0, 0), (5, -2), (10, 0)]
        self.assertGreater(g.frechet(a, b), 2)
        self.assertEqual(self.resolve(a, [b])["state"], "unresolved")

    def test_split(self):
        parts = [(g.Path([(0, 0), (4, 0)]), 1), (g.Path([(10, 0), (4, 0)]), -1)]
        q = g.join(parts)
        self.assertEqual(self.resolve([(1, 0), (9, 0)], [q.p])["state"], "proposal")
        with self.assertRaises(ValueError):
            g.join([(p, 1) for p, _ in parts])

    def test_measure(self):
        self.assertEqual(g.transfer(2, 6, [(0, 20), (4, 12), (8, 8)]), (16, 10))
        for controls in [[(3, 3), (9, 5)], [(0, 0), (4, 9), (9, 8)]]:
            with self.assertRaises(ValueError):
                g.transfer(2, 6, controls)

    def test_simplification(self):
        self.assertEqual(
            self.resolve([(1, 0), (3, 0.1), (5, 0)], [[(0, 0), (6, 0)]])["state"],
            "proposal",
        )

    def test_no_match(self):
        self.assertEqual(
            self.resolve([(0, 0), (4, 0)], [[(0, 6), (4, 6)]])["state"], "unresolved"
        )

    def test_interior(self):
        a = g.Path([(0, 0), (5, 0), (10, 0)])
        b = g.Path([(10, 3), (5, 3), (0, 3)])
        self.assertEqual(g.bracket(a, 1, b, 2, 0)["one_interior"], 5)

    def test_capture_polygon(self):
        a, _b, o = fixture()["add"]
        a["shape"] = {
            "type": "Polygon",
            "coordinates": [[(0, 0), (100, 0), (0, 100), (0, 0)]],
        }
        self.assertEqual(
            g.capture(a, dict(o["selector"], ring=0)), [(20.0, 0.0), (40.0, 0.0)]
        )
