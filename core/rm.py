"""RM identity kernel. Days are civil dates. Knowledge is a commit prefix."""

import argparse
import json
import sqlite3
from datetime import date
from pathlib import Path

import geographic as geo
import roles
import topology


def encode(x):
    return json.dumps(
        x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def day(x):
    check(
        type(x) == str and date.fromisoformat(x).isoformat() == x, "expected YYYY-MM-DD"
    )
    return x


def fields(x, s):
    check(type(x) == dict and set(x) == set(s.split()), f"expected {s}")
    for k, v in x.items():
        if k not in ["v", "add", "cut", "left", "right", "members", "value", "shape"]:
            if k == "selector" and type(v) == dict:
                continue
            check(type(v) == str and bool(v.strip()), f"bad {k}")


def interval(x):
    check(day(x["start"]) < day(x["end"]), "empty interval")


def members(xs, kind, objs):
    check(
        type(xs) == list
        and xs
        and all(
            isinstance(i, str) and i in objs and objs[i]["kind"] == kind for i in xs
        )
        and len(set(xs)) == len(xs),
        "invalid " + kind + " references",
    )


def validate(t, objs):
    fields(t, "v id recorded agent why add cut")
    check(type(t["v"]) == int and t["v"] in (1, 2, 3), "unknown schema")
    day(t["recorded"])
    check(
        type(t["add"]) == list and type(t["cut"]) == list and (t["add"] or t["cut"]),
        "empty commit",
    )
    fresh = {}
    for x in t["add"]:
        check(
            type(x) == dict
            and type(x.get("id")) == str
            and x["id"] not in objs
            and x["id"] not in fresh,
            "bad or reused id",
        )
        fresh[x["id"]] = x
    allobj = objs | fresh
    for x in fresh.values():
        k = x.get("kind")
        if k == "entity":
            fields(x, "id kind type")
        elif k == "record":
            fields(x, "id kind source key release crs shape rights")
            shape = x["shape"]
            if (
                t["v"] >= 2
                and isinstance(shape, dict)
                and shape.get("type") == "LineString"
            ):
                pts = shape.get("coordinates")
                check(
                    type(pts) == list
                    and all(
                        type(pt) == list
                        and len(pt) == 2
                        and all(type(z) in (int, float) for z in pt)
                        for pt in pts
                    ),
                    "bad line",
                )
                geo.Path(pts)
                continue
            check(
                isinstance(shape, dict) and shape.get("type") == "Polygon",
                "expected polygon",
            )
            rings = shape.get("coordinates")
            check(type(rings) == list and rings, "missing rings")
            for r in rings:
                check(
                    type(r) == list
                    and len(r) >= 4
                    and r[0] == r[-1]
                    and all(
                        type(p) == list
                        and len(p) == 2
                        and all(type(n) in (int, float) for n in p)
                        for p in r
                    ),
                    "malformed ring",
                )
        elif k == "facet":
            check(t["v"] == 3, "requires v3")
            fields(
                x,
                "id kind record role carrier part corridor first last side level support evidence start end",
            )
            members([x["record"]], "record", allobj)
            interval(x)
            roles.validate_facet(x, allobj[x["record"]])
        elif k == "obs":
            fields(
                x, "id kind record selector scope property unit value root start end"
            )
            members([x["record"]], "record", allobj)
            if isinstance(x["selector"], dict):
                check(t["v"] >= 2, "typed selector requires v2")
                if x["selector"].get("type") == "rm:role:1":
                    check(t["v"] == 3, "requires v3")
                    ref = x["selector"].get("facet")
                    check(
                        type(ref) == str
                        and ref in allobj
                        and allobj[ref].get("kind") == "facet",
                        "bad facet",
                    )
                    roles.validate_obs(x, allobj)
                elif x["selector"].get("type") == "rm:between:1":
                    check(t["v"] == 3, "requires v3")
                    topology.validate_between(allobj[x["record"]], x["selector"])
                else:
                    geo.capture(allobj[x["record"]], x["selector"])
            check(type(x["value"]) == int, "use integer values in declared unit")
            interval(x)
        elif k == "link":
            fields(x, "id kind obs entity start end")
            members([x["obs"]], "obs", allobj)
            members([x["entity"]], "entity", allobj)
            interval(x)
            o = allobj[x["obs"]]
            check(
                o["start"] <= x["start"] and x["end"] <= o["end"],
                "link outside observation",
            )
        elif k in ("group", "event"):
            typ = "record" if k == "group" else "entity"
            members(x["left"], typ, allobj)
            members(x["right"], typ, allobj)
            check(set(x["left"]).isdisjoint(x["right"]), "overlapping sides")
            if k == "group":
                fields(x, "id kind left right relation start end")
                interval(x)
            else:
                fields(x, "id kind left right relation start end")
                interval(x)
                a, b = len(x["left"]), len(x["right"])
                check(
                    (x["relation"] == "split" and a == 1 and b > 1)
                    or (x["relation"] == "merge" and a > 1 and b == 1),
                    "invalid event",
                )
        else:
            raise ValueError("unknown kind")
    for c in t["cut"]:
        fields(c, "target start end")
        interval(c)
        x = objs.get(c["target"])
        check(
            x
            and x["kind"] in ("link", "group", "event", "obs", "facet")
            and x["start"] <= c["start"]
            and c["end"] <= x["end"],
            "invalid withdrawal",
        )
    return fresh


def active(x, d):
    return x["start"] <= d < x["end"]


class Model:
    def __init__(self):
        self.log = []
        self.tx = {}
        self.obj = {}
        self.born = {}
        self.cuts = {}
        self.by_obs = {}

    def append(self, commit):
        t = json.loads(encode(commit))
        key = t["id"]
        if key in self.tx:
            check(encode(self.tx[key]) == encode(t), "commit id collision")
            return set()
        fresh = validate(t, self.obj)
        check(not self.log or self.log[-1]["recorded"] <= t["recorded"], "out of order")
        self.tx[key] = t
        self.log.append(t)
        n = len(self.log)
        self.obj.update(fresh)
        touched = set()
        for i, x in fresh.items():
            self.born[i] = n
            if x["kind"] == "obs":
                touched.add(i)
            if x["kind"] == "link":
                touched.add(x["obs"])
                self.by_obs.setdefault(x["obs"], []).append(i)
        for c in t["cut"]:
            i = c["target"]
            if self.obj[i]["kind"] == "obs":
                touched.add(i)
            self.cuts.setdefault(i, []).append((n, c))
            if self.obj[i]["kind"] == "link":
                touched.add(self.obj[i]["obs"])
        return touched

    def visible(self, i, d, n):
        return (
            self.born[i] <= n
            and active(self.obj[i], d)
            and not any(j <= n and active(c, d) for j, c in self.cuts.get(i, []))
        )

    def edges(self, d, n, ids=None):
        day(d)
        check(0 <= n <= len(self.log), "unknown revision")
        return {
            i: sorted(
                (j, self.obj[j]["entity"])
                for j in self.by_obs.get(i, [])
                if self.visible(j, d, n)
            )
            for i in (self.obj if ids is None else ids)
            if self.obj[i]["kind"] == "obs" and self.visible(i, d, n)
        }

    def at(self, d, n):
        return {
            i: x
            for i, x in self.obj.items()
            if x["kind"] in ("group", "event", "facet") and self.visible(i, d, n)
        }


def compose(model, edges):
    """Conservative projection. Never choose among multiple distinct targets."""
    pending = {}
    bucket = {}
    for i, links in edges.items():
        targets = {e for _, e in links}
        if len(targets) != 1:
            pending[i] = {
                "state": "ambiguous" if targets else "unassigned",
                "links": links,
            }
            continue
        o = model.obj[i]
        key = (next(iter(targets)), o["property"], o["unit"], o["scope"])
        values = bucket.setdefault(key, {})
        values.setdefault(o["value"], {}).setdefault(o["root"], []).append(i)
    rows = []
    for (entity, prop, unit, scope), values in sorted(bucket.items()):
        rows.append(
            {
                "entity": entity,
                "property": prop,
                "scope": scope,
                "unit": unit,
                "state": "single_value" if len(values) == 1 else "conflict",
                "alternatives": [
                    {"value": v, "roots": {r: sorted(ids) for r, ids in roots.items()}}
                    for v, roots in sorted(values.items())
                ],
            }
        )
    return {"pending": pending, "rows": rows, "links": edges}


class Store:
    """Append validated transactions atomically. SQL lookup does not call Model.visible."""

    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS journal(n INTEGER PRIMARY KEY, cid TEXT UNIQUE, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS fact(id TEXT PRIMARY KEY, k TEXT, born INTEGER, lo TEXT, hi TEXT, obs TEXT, entity TEXT);
        CREATE INDEX IF NOT EXISTS incoming ON fact(obs,born);
        CREATE TABLE IF NOT EXISTS withdrawal(target TEXT, n INTEGER, lo TEXT, hi TEXT);
        CREATE INDEX IF NOT EXISTS withdrawals ON withdrawal(target,n);
        """)
        self.model = Model()
        for t in self.export():
            self.model.append(t)

    def export(self):
        return [
            json.loads(r[0])
            for r in self.db.execute("SELECT body FROM journal ORDER BY n")
        ]

    def append(self, t):
        m = self.model
        if t["id"] in m.tx:
            return m.append(t)
        validate(t, m.obj)
        check(not m.log or t["recorded"] >= m.log[-1]["recorded"], "out of order")
        n = len(m.log) + 1
        with self.db as db:
            db.execute("INSERT INTO journal VALUES(?,?,?)", (n, t["id"], encode(t)))
            db.executemany(
                "INSERT INTO fact VALUES(?,?,?,?,?,?,?)",
                [
                    (
                        x["id"],
                        x["kind"],
                        n,
                        x.get("start"),
                        x.get("end"),
                        x.get("obs"),
                        x.get("entity"),
                    )
                    for x in t["add"]
                ],
            )
            db.executemany(
                "INSERT INTO withdrawal VALUES(?,?,?,?)",
                [(c["target"], n, c["start"], c["end"]) for c in t["cut"]],
            )
        return m.append(t)

    def query(self, d, n):
        day(d)
        check(0 <= n <= len(self.model.log), "unknown revision")
        rows = self.db.execute(
            """
        WITH live AS (
          SELECT * FROM fact f WHERE born<=:n AND lo<=:d AND :d<hi
          AND NOT EXISTS (SELECT 1 FROM withdrawal w WHERE w.target=f.id
             AND w.n<=:n AND w.lo<=:d AND :d<w.hi))
        SELECT o.id,l.id,l.entity FROM live o LEFT JOIN live l ON l.obs=o.id AND l.k='link'
        WHERE o.k='obs' ORDER BY o.id,l.id""",
            {"n": n, "d": d},
        )
        edges = {}
        for i, j, e in rows:
            edges.setdefault(i, [])
            if j is not None:
                edges[i].append((j, e))
        return edges

    def view(self, d, n):
        out = compose(self.model, self.query(d, n))
        out["context"] = {
            i: self.model.obj[i]
            for (i,) in self.db.execute(
                """
          SELECT id FROM fact f WHERE k IN ('group','event','facet') AND born<=:n AND lo<=:d AND :d<hi
          AND NOT EXISTS (SELECT 1 FROM withdrawal w WHERE w.target=f.id AND w.n<=:n AND w.lo<=:d AND :d<w.hi)
          ORDER BY id""",
                {"n": n, "d": d},
            )
        }
        return out


class Live:
    """Latest revision for a fixed day. Refresh affected observations only."""

    def __init__(self, d):
        self.d = day(d)
        self.model = Model()
        self.edges = {}

    def append(self, t):
        touched = self.model.append(t)
        for i in touched:
            self.edges.pop(i, None)
        self.edges.update(self.model.edges(self.d, len(self.model.log), touched))
        return touched

    def view(self):
        return dict(
            compose(self.model, self.edges),
            context=self.model.at(self.d, len(self.model.log)),
        )


def main():
    a = argparse.ArgumentParser(description="RM identity 0.3")
    a.add_argument("database")
    cmds = a.add_subparsers(dest="cmd", required=True)
    cmds.add_parser("load").add_argument("jsonl")
    cmds.add_parser("export")
    cmds.add_parser("show").add_argument("id")
    rv = cmds.add_parser("revisit")
    rv.add_argument("observation")
    semantic = cmds.add_parser("resolve")
    semantic.add_argument("observation")
    semantic.add_argument("date")
    semantic.add_argument("release")
    semantic.add_argument("--revision", type=int)
    loc = cmds.add_parser("locate")
    loc.add_argument("observation")
    loc.add_argument(
        "targets", nargs="+", help="record ID, polygon exterior by default"
    )
    loc.add_argument("--method", choices=["curve", "endpoints"], default="curve")
    loc.add_argument("--radius", type=float, default=2.0)
    q = cmds.add_parser("view")
    q.add_argument("date")
    when = q.add_mutually_exclusive_group()
    when.add_argument("--revision", type=int)
    when.add_argument("--known")
    args = a.parse_args()
    s = Store(args.database)
    m = s.model
    if args.cmd == "load":
        for line in Path(args.jsonl).read_text().splitlines():
            if line.strip():
                s.append(json.loads(line))
        print(len(m.log), "commits,", len(m.obj), "objects")
    elif args.cmd == "revisit":
        o = m.obj[args.observation]
        r = m.obj[o["record"]]
        if (
            r["release"] != "2024-01-01"
            or not isinstance(o.get("selector"), dict)
            or o["selector"].get("type") != "rm:between:1"
        ):
            a.error("expected bundled 2024 network selector")
        print(
            json.dumps(
                topology.revisit(
                    r,
                    o["selector"],
                    topology.Graph.load("240101"),
                    topology.Graph.load("261225"),
                ),
                indent=2,
            )
        )
    elif args.cmd == "resolve":
        print(
            json.dumps(
                roles.resolve(
                    m,
                    args.observation,
                    args.date,
                    len(m.log) if args.revision is None else args.revision,
                    args.release,
                ),
                indent=2,
            )
        )
    elif args.cmd == "locate":
        obs = m.obj[args.observation]
        if not isinstance(obs.get("selector"), dict):
            a.error("expected a typed observation")
        if obs["selector"].get("type") != "rm:path:1":
            a.error("use resolve for role selectors")
        targets = {}
        for key in args.targets:
            r = m.obj[key]
            targets[key] = geo.path_of(
                r, 0 if r["shape"]["type"] == "Polygon" else None
            )
        print(
            json.dumps(
                geo.locate(
                    m.obj[obs["record"]],
                    obs["selector"],
                    targets,
                    method=args.method,
                    radius=args.radius,
                ),
                indent=2,
            )
        )
    elif args.cmd == "export":
        for t in s.export():
            print(encode(t))
    elif args.cmd == "show":
        i = args.id
        t = m.log[m.born[i] - 1]
        print(
            json.dumps(
                {
                    "object": m.obj[i],
                    "commit": {k: v for k, v in t.items() if k not in ("add", "cut")},
                    "withdrawals": m.cuts.get(i, []),
                },
                indent=2,
            )
        )
    else:
        n = args.revision
        if args.known:
            n = sum(t["recorded"] <= day(args.known) for t in m.log)
        if n is None:
            n = len(m.log)
        print(json.dumps(s.view(args.date, n), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
