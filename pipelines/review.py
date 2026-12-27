"""Record independent review decisions and compile a display overlay. No network I/O."""
import argparse
import hashlib
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from rm import Store, check, day, encode

DATA = ROOT / "data/costanera"
LOG = DATA / "reviews.jsonl"
FIELDS = {"kind", "way", "release", "observed", "height_mm", "uncertainty_mm",
          "method", "evidence", "rights"}


def label(s):
    check(type(s) is str and 0 < len(s.strip()) <= 600, "missing or oversized text")
    return s


def identifier(proposal):
    return "height-" + hashlib.sha256(encode(proposal).encode()).hexdigest()[:24]


def validate(p, scene, recorded):
    check(set(p) == FIELDS and p["kind"] == "openrm:height:1", "unknown proposal")
    check(type(p["way"]) is int and any(r[0] == p["way"] for r in scene["buildings"]), "unknown way")
    check(p["release"] == scene["release"], "wrong snapshot")
    check(day(p["observed"]) <= day(recorded), "observation after review")
    check(type(p["height_mm"]) is int and 0 < p["height_mm"] <= 600000, "invalid height")
    error = p["uncertainty_mm"]
    check(error is None or type(error) is int and 0 <= error <= 600000, "invalid uncertainty")
    for name in ("method", "evidence", "rights"):
        label(p[name])


def compile_reviews(entries):
    scene = json.loads((DATA / "scene.json").read_bytes())
    store = Store()
    base = json.loads((DATA / "costanera.jsonl").read_bytes())
    store.append(base)
    known, active, history = {}, {}, {}
    recorded = base["recorded"]
    for e in entries:
        check(set(e) == {"action","proposal","reviewer","recorded","reason"}, "bad review")
        p = e["proposal"]
        check(day(e["recorded"]) >= recorded, "out-of-order review")
        recorded = e["recorded"]
        validate(p, scene, recorded)
        agent, reason = label(e["reviewer"]), label(e["reason"])
        key, action = identifier(p), e["action"]
        way = p["way"]
        check(action in ("accept","reject","withdraw"), "bad decision")
        if action == "withdraw":
            check(key in active, "withdrawal must reference an active decision")
            del active[key]
        else:
            check(key not in known, "already reviewed")
            known[key] = p
        history.setdefault(str(way), []).append({**e, "id":key})
        if action == "reject":
            continue
        start = p["observed"]
        interval = dict(start=start, end=(date.fromisoformat(start)+timedelta(days=1)).isoformat())
        tx = dict(v=3, id=key+"-"+action, recorded=recorded, agent=agent, why=reason, add=[], cut=[])
        if action == "accept":
            entity = f"osm:way:{way}"
            tx["add"] = [
                dict(id=key, kind="obs", record=entity+"@"+p["release"], selector="whole footprint",
                     scope="reviewed height above local ground", property="reviewed_height",
                     unit="mm", value=p["height_mm"], root=p["evidence"], **interval),
                dict(id=key+"/link", kind="link", obs=key, entity=entity, **interval),
            ]
            active[key] = p
        else:
            tx["cut"] = [dict(target=key, **interval)]
        store.append(tx)
    # Approval applies to this scene only. Do not extend the temporal observation.
    values = {}
    for key,p in active.items():
        check(store.model.visible(key,p["observed"],len(store.model.log)), "inactive observation")
        values.setdefault(p["way"], set()).add(p["height_mm"])
    for row in scene["buildings"]:
        choices = values.get(row[0], set())
        if len(choices) == 1:
            row.append(next(iter(choices)))
    if history:
        scene["reviews"] = history
        scene["conflicts"] = sorted(i for i,h in values.items() if len(h)>1)
    commits = store.export()[1:]
    store.db.close()
    return scene, commits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, default=LOG)
    parser.add_argument("--prefix", type=int, help="number of review decisions to replay")
    sub = parser.add_subparsers(dest="cmd", required=True)
    build = sub.add_parser("build")
    build.add_argument("out", type=Path)
    decision = sub.add_parser("decide")
    decision.add_argument("action", choices=["accept","reject","withdraw"])
    decision.add_argument("proposal", type=Path)
    for name in ["reviewer","recorded","reason"]:
        decision.add_argument("--"+name,required=True)
    a = parser.parse_args()
    entries = [json.loads(line) for line in a.log.read_text().splitlines() if line.strip()]
    if a.prefix is not None:
        check(a.cmd=="build" and 0 <= a.prefix <= len(entries), "invalid review prefix")
        entries = entries[:a.prefix]
    if a.cmd == "decide":
        e = dict(action=a.action, proposal=json.loads(a.proposal.read_text()), reviewer=a.reviewer,
                 recorded=a.recorded, reason=a.reason)
        compile_reviews(entries+[e])
        with a.log.open("a") as handle:
            print(encode(e),file=handle)
        print(identifier(e["proposal"]),a.action)
    else:
        check(a.out.resolve() != DATA.resolve(), "build outside the source folder")
        scene, commits = compile_reviews(entries)
        a.out.mkdir(parents=True,exist_ok=True)
        (a.out/"scene.json").write_text(encode(scene))
        (a.out/"journal-delta.jsonl").write_text("".join(encode(t)+"\n" for t in commits))
        print(len(entries),"decisions,",len(commits),"journal transactions")


if __name__=="__main__":
    main()
