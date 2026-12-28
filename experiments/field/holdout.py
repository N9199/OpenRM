"""Freeze predictions before opening a separate label file. Keep both private."""

import hashlib, json, sys
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def freeze(out, source, prior=None):
    from constrained import assess

    root = Path(__file__).resolve().parents[2]
    hashes = {}
    for manifest in ("baseline", "candidate"):
        for line in (
            (root / "experiments/field" / f"{manifest}.sha256").read_text().splitlines()
        ):
            expected, name = line.split()
            actual = digest((root / name).read_bytes())
            if actual != expected:
                raise ValueError("Version mismatch " + name)
            hashes[name] = actual
    packet = Path(source).read_bytes()
    poses = Path(prior).read_bytes() if prior else None
    result = assess(json.loads(packet), json.loads(poses) if poses else None)
    payload = json.dumps(
        dict(
            hashes=hashes,
            inputDigest=digest(packet),
            priorDigest=digest(poses) if poses else None,
            prediction=result,
        ),
        allow_nan=False,
    ).encode()
    with open(out, "xb") as file:
        file.write(payload)
    print(digest(payload))


def evaluate(path, expected, labelpath):
    from score import score

    raw = Path(path).read_bytes()
    if digest(raw) != expected:
        raise ValueError("Prediction digest changed")
    prediction = json.loads(raw)["prediction"]
    labels = json.loads(Path(labelpath).read_bytes())
    result = score(prediction, labels)
    result["scale"] = {}
    for index, rise in labels.get("riseM", {}).items():
        flight = prediction["views"][int(index)].get("flight")
        if not flight or flight["scale"]["status"] != "conditional":
            result["scale"][index] = dict(status="withheld")
        else:
            result["scale"][index] = dict(
                status="conditional",
                absoluteErrorM=abs(flight["metric"]["trial"]["rise"] - rise),
            )
    for index, boxes in labels.get("uprights", {}).items():
        view = prediction["views"][int(index)]
        for key, candidates in [
            ("baseline", view["uprights"]),
            (
                "filtered",
                [s["box"] for s in view["structure"] if s["status"] == "candidate"],
            ),
        ]:
            hits = result.setdefault(key, dict(hit=0, extra=0, miss=0))
            unused = set(range(len(boxes)))
            for x, y, u, z in candidates:

                def iou(j):
                    a, b, c, d = boxes[j]
                    area = max(0, min(u, c) - max(x, a)) * max(0, min(z, d) - max(y, b))
                    return area / max(1, (u - x) * (z - y) + (c - a) * (d - b) - area)

                best = max(unused, key=iou, default=None)
                if best is not None and iou(best) >= 0.3:
                    unused.remove(best)
                    hits["hit"] += 1
                else:
                    hits["extra"] += 1
            hits["miss"] += len(unused)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "freeze":
        freeze(*sys.argv[2:])
    elif sys.argv[1] == "score":
        evaluate(*sys.argv[2:])
    else:
        raise SystemExit("Expected freeze or score")
