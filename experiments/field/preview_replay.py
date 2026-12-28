"""Private offline experiment. Input previews in capture order, matching the existing packet."""

import sys, json
from pathlib import Path
import cv2 as cv
import numpy as np
from local_features import features, arcs
from overlap import search, check
from structure import replay


def prepare(records, paths):
    feats = []
    coords = []
    curves = []
    if len(records) != len(paths):
        raise ValueError("packet and preview counts differ")
    for r, path in zip(records, paths):
        gray = cv.imread(str(path), 0)
        if gray is None:
            raise ValueError("preview unavailable")
        h, w = gray.shape
        if abs(w / h - r["w"] / r["h"]) > 0.01:
            raise ValueError("orientation mismatch")
        scale = np.array([r["w"] / w, r["h"] / h])
        x, d = features(gray)
        feats.append((x, d))
        coords.append(x * scale)
        curves.append([np.array(p) * scale for p in arcs(gray)])
    proposals = []
    for i, j, idx in search(feats):
        result = check(feats[i][0][idx[:, 0]], feats[j][0][idx[:, 1]])
        if result is None:
            continue
        _, m, _, passed, _ = result
        proposals.append(dict(pair=[i, j], features=idx[m].tolist(), passed=passed))
    return coords, curves, proposals


if __name__ == "__main__":
    cv.setNumThreads(1)
    packet, folder, result = sys.argv[1:4]
    records = json.loads(Path(packet).read_text())["records"]
    stairs = json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv) > 4 else []
    args = prepare(
        records, [Path(folder) / f"{n + 1}.jpg" for n in range(len(records))]
    )
    Path(result).write_text(json.dumps(replay(records, *args, stairs), allow_nan=False))
