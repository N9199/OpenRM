import json
import unittest
from pathlib import Path

from rm import Live, Store
from role_demo import scenario
from roles import resolve
from topology import Graph, between, context_match


class Roles(unittest.TestCase):
    def setUp(self):
        self.s = Store()
        self.addCleanup(self.s.db.close)
        for t in scenario():
            self.s.append(t)

    def at(self, n=2, release="areas", d="2024-06-01"):
        return resolve(self.s.model, "width", d, n, release)

    def test_fixtures(self):
        self.assertEqual(
            [json.loads(s) for s in Path("roles.jsonl").read_text().splitlines()],
            self.s.export(),
        )

    def test_across(self):
        for typ, k in [("lines", "line"), ("areas", "area"), ("faces", "face")]:
            r = self.at(2, typ)
            self.assertEqual((r["state"], r["eligible"]), ("proposal", [k]))

    def test_explicit_reasons(self):
        for k, reason in [
            ("opposite", "side"),
            ("partial", "bracket"),
            ("bridge", "level"),
            ("ramp", "property_role"),
            ("edge", "scope"),
        ]:
            self.assertEqual(self.at()["candidates"][k]["contradictions"], [reason])

    def test_bitemporal(self):
        self.assertEqual(
            [self.at(i)["state"] for i in range(1, 6)],
            ["unresolved", "proposal", "ambiguous", "proposal", "review"],
        )
        self.assertEqual(self.at(4, d="2024-07-01")["state"], "ambiguous")
        self.assertEqual(self.at(5)["candidates"]["unknown"]["missing"], ["level"])

    def test_replay(self):
        live = Live("2024-06-01")
        for i, t in enumerate(self.s.export(), 1):
            live.append(t)
            self.assertEqual(self.s.view(live.d, i), live.view())
            self.assertEqual(
                resolve(live.model, "width", live.d, i, "areas"), self.at(i)
            )

    def test_no_extension(self):
        with self.assertRaises(ValueError):
            self.at(d="2025-01-01")

    def test_reverse(self):
        a, b, *_ = scenario()
        b["add"][1]["side"] = "left"
        s = Store()
        s.append(a)
        s.append(b)
        self.assertEqual(
            resolve(s.model, "width", "2024-02-01", 2, "lines")["state"], "unresolved"
        )
        s.db.close()

    def test_bad(self):
        for key, value in [
            ("carrier", "kerb_line"),
            ("last", "west"),
            ("side", "neither"),
        ]:
            a = next(scenario())
            a["add"][1][key] = value
            db = Store()
            with self.assertRaises(ValueError):
                db.append(a)
            self.assertEqual(db.export(), [])
            db.db.close()

    def test_cut_source(self):
        t = self.s.export()[-1]
        self.s.append(
            dict(
                t,
                id="now",
                add=[],
                cut=[{"target": "road", "start": "2024-01-01", "end": "2025-01-01"}],
            )
        )
        with self.assertRaises(ValueError):
            self.at(6)

    def test_property(self):
        a = next(scenario())
        a["add"][-1]["property"] = "ramp_slope"
        s = Store()
        with self.assertRaises(ValueError):
            s.append(a)
        s.db.close()


def graph(edges, kerbs=()):
    ctx = {}
    ways = {}
    for i, nodes in enumerate(edges):
        ways[str(i)] = (nodes, [(n, 0) for n in nodes])
        for n in nodes:
            ctx[n] = {
                "edges": [],
                "tags": {"kerb": "lowered"} if n in kerbs else {},
                "roads": [],
            }
    for i, nodes in enumerate(edges):
        for a, b in zip(nodes, nodes[1:]):
            ctx[a]["edges"].append(("sidewalk", b, i))
            ctx[b]["edges"].append(("sidewalk", a, i))
    return Graph(ways, ctx)


class Network(unittest.TestCase):
    def test_reversal_split(self):
        a = between(graph([[2, 1], [3, 2]]), 1, 3)
        self.assertEqual(a["node"], 2)
        self.assertEqual([e[-1] for e in a["paths"][0][1]], [-1, -1])

    def test_branch(self):
        self.assertEqual(
            between(graph([[1, 2, 3], [1, 4, 3]]), 1, 3)["state"], "ambiguous"
        )

    def test_parallel(self):
        self.assertEqual(
            between(graph([[1, 2], [1, 2], [2, 3]]), 1, 3)["state"], "ambiguous"
        )

    def test_anchor_missing(self):
        self.assertEqual(between(graph([[1, 2]]), 1, 3)["state"], "unresolved")

    def test_budget(self):
        self.assertEqual(
            between(graph([[1, 2, 3]]), 1, 3, budget=1)["state"], "incomplete"
        )

    def test_role(self):
        self.assertEqual(between(graph([[1, 2, 3, 4]], {3}), 1, 4, "kerb")["node"], 3)

    def test_ambiguity(self):
        self.assertEqual(
            between(graph([[1, 2, 3, 4]], {2, 3}), 1, 4, "kerb")["state"], "ambiguous"
        )

    def test_distractor(self):
        s = graph([[1, 3, 5]], {3})
        d = graph([[1, 3, 5], [1, 4, 5]], {4})
        self.assertEqual(context_match(s, d, 3, "nearest")["node"], 3)
        self.assertEqual(context_match(s, d, 3, "two")["node"], 4)

    def test_no_rewrite(self):
        self.assertEqual(
            context_match(graph([[1, 2, 3]], {2}), graph([[1, 2, 3]]), 2, "guard")[
                "state"
            ],
            "unresolved",
        )


class Snapshots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = Graph.load("240101")
        cls.b = Graph.load("261225")
        cls.t = json.loads(Path("network.jsonl").read_text())

    def test_revisit(self):
        from topology import revisit

        s = Store()
        self.addCleanup(s.db.close)
        s.append(self.t)
        x, y, z, w = s.export()[0]["add"]
        for record, o, state in [(x, y, "proposal"), (z, w, "review")]:
            self.assertEqual(
                revisit(record, o["selector"], self.a, self.b)["state"], state
            )
        self.assertEqual(self.t, s.export()[0])

    def test_tamper(self):
        from topology import revisit

        x, y, *_ = self.t["add"]
        with self.assertRaises(ValueError):
            revisit(dict(x, key="way/000"), y["selector"], self.a, self.b)

    def test_out_of_bounds(self):
        from topology import validate_between

        x, y, *_ = self.t["add"]
        with self.assertRaises(ValueError):
            validate_between(x, dict(y["selector"], index=999))

    def test_guard(self):
        a = graph([[1, 3, 5]], {3})
        b = graph([[1, 3, 5], [1, 4, 5]], {4})
        self.assertEqual(context_match(a, b, 3, "cautious")["state"], "review")
