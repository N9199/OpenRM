"""Verify independent status logic using inputs encoding each dimension's truth value."""

from itertools import product
from pathlib import Path

import clingo
import tree_sitter_aspcore2
from tree_sitter import Language, Parser

from roles import decision

keys = "property_role corridor bracket side level scope".split()
prog = Path("roles.lp").read_text()
parser = Parser(Language(tree_sitter_aspcore2.language()))


def check(rows, example=False):
    facts = []
    for i, vals in enumerate(rows):
        facts.append(f"candidate({i}).")
        for k, v in zip(keys, vals):
            if v is not None:
                facts.append(("agree" if v else "disagree") + f"({i},{k}).")
    code = prog + "\n".join(facts) + "\n"
    if example:
        Path("examples/roles.asp").write_text(code)
        if parser.parse(code.encode()).root_node.has_error:
            raise ValueError("syntax")
    ctl = clingo.Control(["0", "--warn=none"])
    ctl.add("base", [], code)
    ctl.ground([("base", [])])
    with ctl.solve(yield_=True) as sol:
        results = [
            {str(x) for x in m.symbols(atoms=True) if x.name in ("outcome", "eligible")}
            for m in sol
        ]
    state, keep = decision({i: dict(zip(keys, vs)) for i, vs in enumerate(rows)})
    if results != [{f"outcome({state})"} | {f"eligible({i})" for i in keep}]:
        raise AssertionError(rows)


def run():
    if parser.parse(prog.encode()).root_node.has_error:
        raise ValueError("syntax")
    p = [True] * 6
    q = p.copy()
    q[4] = None
    r = p.copy()
    r[0] = False
    count = 0
    for vs in product([True, False, None], repeat=6):
        check([vs])
        count += 1
    for size in range(5):
        for vs in product([p, q, r], repeat=size):
            check(vs, vs == (p, q))
            count += 1
    print(count, "ASP decisions agree")


if __name__ == "__main__":
    run()
