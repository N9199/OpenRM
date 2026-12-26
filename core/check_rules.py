"""Independent syntax check plus exhaustive decision checks over a small alphabet."""

from datetime import date
from itertools import product
from pathlib import Path

import clingo
import tree_sitter_aspcore2
from tree_sitter import Language, Parser

from demo import demo
from geographic import decide
from logic import program

parser = Parser(Language(tree_sitter_aspcore2.language()))


def grammar(text):
    if parser.parse(text.encode()).root_node.has_error:
        raise ValueError("ASP-Core-2 parse failed")


rules = Path("selection.lp").read_text()
grammar(Path("semantics.lp").read_text())
grammar(rules)
print("Both rule files parsed by tree-sitter-aspcore2")
n = 0
for size in range(4):
    for scores in product((0, 1, 499, 500, 501, 1001), repeat=size):
        gap = 500
        facts = "gap(500).\n" + "".join(
            f"cost({i},{x}).\n" for i, x in enumerate(scores)
        )
        ctl = clingo.Control(["0", "--warn=none"])
        ctl.add("base", [], rules + facts)
        ctl.ground([("base", [])])
        with ctl.solve(yield_=True) as handle:
            ms = [
                {
                    str(a)
                    for a in m.symbols(atoms=True)
                    if a.name in ("proposal", "unresolved", "contested")
                }
                for m in handle
            ]
        d = decide(
            [
                {"target": i, "start_m": 0, "end_m": 1, "wrap": False, "error_mm": x}
                for i, x in enumerate(scores)
            ],
            gap,
        )
        expected = d["state"]
        if expected == "ambiguous":
            expected = "contested"
        if expected == "proposal":
            expected = f"proposal({d['alternatives'][0]['target']})"
        if ms != [{expected}]:
            raise AssertionError((scores, expected, ms))
        n += 1
print(n, "candidate decisions agree")

# Complete, directive-free inputs that another runner can consume.
files = {
    "attribution.asp": Path("semantics.lp").read_text()
    + "\n".join(program(list(demo())))
    + f"\nq({date(2026, 12, 26).toordinal()},4).\n",
    "selection.asp": rules + "gap(500).\ncost(0,125).\ncost(1,625).\n",
}
for key, content in files.items():
    grammar(content)
    path = Path("examples") / key
    if path.exists() and path.read_text() != content:
        raise ValueError("stale fixture " + key)
    if not path.exists():
        path.write_text(content)
    ctl = clingo.Control(["0"])
    ctl.add("base", [], content)
    ctl.ground([("base", [])])
    with ctl.solve(yield_=True) as handle:
        results = [set(map(str, m.symbols(atoms=True))) for m in handle]
    required = (
        {"contested"}
        if key == "selection.asp"
        else {'ambiguous("copy")', 'ambiguous("field")'}
    )
    if len(results) != 1 or not required <= results[0]:
        raise AssertionError(key)
print("Two complete portable examples parsed and solved")
