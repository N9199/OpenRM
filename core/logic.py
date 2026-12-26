"""Run the independent semantics on all temporal cells of the example."""

from datetime import date, timedelta
from pathlib import Path

import clingo

from demo import commit, demo, link, observation, span
from rm import Store


def atom(name, *args):
    return clingo.Function(name, [clingo.String(str(a)) for a in args])


def num(d):
    return date.fromisoformat(d).toordinal()


def program(log):
    for n, t in enumerate(log, 1):
        for x in t["add"]:
            i = x["id"]
            if "start" not in x:
                continue
            yield f"fact({clingo.String(i)},{n},{num(x['start'])},{num(x['end'])})."
            if x["kind"] == "obs":
                f = atom(
                    "obs",
                    i,
                    x["property"],
                    x["unit"],
                    x["scope"],
                    x["value"],
                    x["root"],
                )
            elif x["kind"] == "link":
                f = atom("link", i, x["obs"], x["entity"])
            else:
                f = atom("annotation", i)
            yield str(f) + "."
        for x in t["cut"]:
            yield f"cut({clingo.String(x['target'])},{n},{num(x['start'])},{num(x['end'])})."


def flatten(v):
    for o, links in v["links"].items():
        for i, e in links:
            yield atom("edge", o, i, e)
    for o, x in v["pending"].items():
        yield atom(x["state"], o)
    for i in v["context"]:
        yield atom("context", i)
    for r in v["rows"]:
        key = [r[k] for k in ("entity", "property", "unit", "scope")]
        yield atom(r["state"], *key)
        for alt in r["alternatives"]:
            for root, ids in alt["roots"].items():
                for o in ids:
                    yield atom("support", *key, alt["value"], root, o)


def run():
    log = list(demo()) + [
        commit(
            7,
            "bad reading",
            [observation("orphan", 1, "new")],
            [dict(target="field", **span)],
        ),
        commit(
            8,
            "resolve",
            [link("again", "orphan", "B")],
            [dict(target="candidate", **span)],
        ),
    ]
    db = Store()
    for t in log:
        db.append(t)
    dates = {
        date.fromisoformat(x[k])
        for t in log
        for x in t["add"] + t["cut"]
        if "start" in x
        for k in ("start", "end")
    }
    dates.add(min(dates) - timedelta(days=1))
    base = (
        Path(__file__).with_name("semantics.lp").read_text()
        + "\n"
        + Path(__file__).with_name("display.lp").read_text()
        + "\n".join(program(log))
    )
    count = 0
    for d in sorted(dates):
        for n in range(len(log) + 1):
            ctl = clingo.Control(["0"])
            ctl.add("base", [], base + f"\nq({d.toordinal()},{n}).")
            ctl.ground([("base", [])])
            models = []
            ctl.solve(
                on_model=lambda m, models=models: models.append(
                    set(m.symbols(shown=True))
                )
            )
            expected = set(flatten(db.view(d.isoformat(), n)))
            if models != [expected]:
                raise AssertionError((d, n, models, expected))
            count += 1
    print(count, "temporal cells agree with the unique logic model")


if __name__ == "__main__":
    run()
