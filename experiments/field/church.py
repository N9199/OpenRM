"""Versioned, private regression. Separate the frozen pair from future holdouts."""

from pathlib import Path
import json, sys
import numpy as np
from structure import replay
from preview_replay import prepare

BASE = json.loads(Path(__file__).with_name("church_v1.json").read_text())


def measure(result):
    if len(result["valid"]) != 1 or result["valid"][0]["pair"] != [0, 1]:
        raise ValueError("missing reference pair")
    e = result["valid"][0]
    return dict(
        pairs=1,
        matches=len(e["points"]),
        seed_holdout=e["passed"],
        axial=len(e["lines"]),
        supported_segments=len(e["segments"]),
        curve_fragments=len(e["curves"]),
        median_px=round(e["median"], 3),
        p90_px=round(e["p90"], 3),
    )


def check(metrics, strict=False):
    if (
        not all(np.isfinite(v) for v in metrics.values())
        or metrics.keys() != BASE["reference"].keys()
    ):
        raise ValueError("invalid metrics")
    if strict and metrics != BASE["reference"]:
        raise ValueError("different frozen run")
    for k, v in BASE["minimum"].items():
        if metrics[k] < v:
            raise ValueError(k)
    for k, v in BASE["maximum"].items():
        if metrics[k] > v:
            raise ValueError(k)


def benchmark(fixture, previews=None):
    data = json.loads(Path(fixture).read_text())
    if data["version"] != 1 or len(data["records"]) != 2:
        raise ValueError("version or pair")
    records = data["records"]
    if previews is None:
        args = (
            [np.asarray(p) for p in data["xy"]],
            [[np.array(q) for q in p] for p in data["arcs"]],
            data["links"],
        )
    else:
        args = prepare(records, previews)
    result = measure(replay(records, *args))
    check(result, strict=previews is None)
    return result


if __name__ == "__main__":
    print(json.dumps(benchmark(sys.argv[1], sys.argv[2:] or None)))
