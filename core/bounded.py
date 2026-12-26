"""Exhaust all enabled traces to depth 5. Independent declarative oracle."""

from demo import commit, demo, link, span
from rm import Live, Store

days = ("2026-12-24", "2026-12-25", "2027-01-01", "2027-01-05")
ops = ("A", "B", "withdraw-early", "withdraw-late")


def paths(trace=()):
    if len(trace) == 5:
        yield trace
        return
    for op in ops:
        if op in ("A", "B") or any(i in ("A", "B") for i in trace):
            yield from paths(trace + (op,))


def run():
    base = list(demo())[:2]
    base[1]["add"] = base[1]["add"][:1]
    count = checks = 0
    for trace in paths():
        db = Store()
        lives = [Live(d) for d in days]
        assertions = []
        snapshots = []
        for t in base:
            db.append(t)
            for l in lives:
                l.append(t)
        for i, op in enumerate(trace, 3):
            if op in ("A", "B"):
                k = f"l{i}"
                assertions.append([k, op, True, True])
                t = commit(i, "add", [link(k, "field", op)])
            else:
                early = op == "withdraw-early"
                assertions[-1][2 if early else 3] = False
                cut = dict(target=assertions[-1][0], **span)
                cut["end" if early else "start"] = "2027-01-01"
                t = commit(i, "withdraw", [], [cut])
            db.append(t)
            for j, l in enumerate(lives):
                l.append(t)
                expected = (
                    {}
                    if j in (0, 3)
                    else {"field": [(a[0], a[1]) for a in assertions if a[j + 1]]}
                )
                snapshots.append((i, l.d, expected))
                if l.edges != expected:
                    raise AssertionError((trace, i, j, l.edges, expected))
        for n, d, expected in snapshots:
            if db.query(d, n) != expected or db.model.edges(d, n) != expected:
                raise AssertionError((trace, n, d, expected))
            checks += 1
        db.db.close()
        count += 1
    print(
        count,
        "traces,",
        checks,
        "prefix/day comparisons across oracle, incremental, replay and SQL",
    )


if __name__ == "__main__":
    run()
