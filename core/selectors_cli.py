"""Inspect OSM network evidence directly, with no journal writes."""

import argparse
import json

from topology import Graph, between, context_match


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("match")
    q.add_argument("node", type=int)
    q.add_argument(
        "--mode",
        default="cautious",
        choices="nearest structure role hybrid guard anchors two cautious".split(),
    )
    q.add_argument("--radius", type=float, default=8)
    s = sub.add_parser("between")
    s.add_argument("first", type=int)
    s.add_argument("last", type=int)
    s.add_argument(
        "--role",
        choices=["kerb", "crossing_contact", "crossing_point", "steps_contact"],
    )
    s.add_argument("--edges", type=int, default=8)
    args = ap.parse_args()
    new = Graph.load("261225")
    if args.cmd == "match":
        old = Graph.load("240101")
        r = context_match(
            old,
            new,
            args.node,
            args.mode,
            args.radius,
            0 if args.mode == "nearest" else 0.5,
        )
        r["source"] = old.ctx[args.node]
        for c in r["alternatives"]:
            c["context"] = new.ctx[c["node"]]
    else:
        r = between(new, args.first, args.last, args.role, args.edges)
    print(json.dumps(r, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
