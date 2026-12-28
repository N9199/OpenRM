"""Compare frozen output to separately supplied private labels."""

import json
import statistics
import sys


def score(result, labels):
    flights = {}
    for i, ys in labels["rowY"].items():
        detected = result["views"][int(i)].get("flight", {}).get("rows", [])
        remaining = sorted(row[0] for row in detected)
        errors = []
        for y in sorted(ys):
            while remaining and remaining[0] < y - labels["tolerance"]:
                remaining.pop(0)
            if remaining and remaining[0] <= y + labels["tolerance"]:
                errors.append(abs(remaining.pop(0) - y))
        flights[i] = dict(
            reference=len(ys),
            detected=len(detected),
            matched=len(errors),
            medianPx=statistics.median(errors) if errors else None,
        )
    pairs = {tuple(sorted(p)) for p in labels["panelPairs"]}
    found = {tuple(sorted(i for i, j in link["pair"])) for link in result["links"]}
    return dict(
        flights=flights,
        confirmedPairs=len(found & pairs),
        otherPairs=len(found - pairs),
        missedPairs=len(pairs - found),
    )


if __name__ == "__main__":
    with open(sys.argv[1]) as result, open(sys.argv[2]) as labels:
        print(json.dumps(score(json.load(result), json.load(labels)), indent=2))
