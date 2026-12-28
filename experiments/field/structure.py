"""Separate confirmed correspondences, architectural candidates and their relationships."""

import numpy as np
import cv2 as cv
from guided import axial, closed, triples
from chart_fit import project
from patches import shared_edges
from plane_bundle import distinct
from patches import camera
from architecture_fit import up, candidates, holdout
from multi_surface import shape


def register(records, coords, proposals):
    links = []
    for p in proposals:
        i, j = p["pair"]
        # Normalise the preview coordinates into the original sparse packet frame.
        a, b = np.asarray(p["features"]).T
        x, y = coords[i][a], coords[j][b]
        H, _ = cv.findHomography(x, y, 0)
        if H is None or np.linalg.cond(H) > 1e8:
            continue
        lines = axial(H, records[i]["lines"], records[j]["lines"])
        hull = cv.convexHull(np.float32(x)).reshape(-1, 2)
        edges = shared_edges(dict(pair=[i, j], hulls=[hull], H=H), records)
        # Leave each fourth consensus point out to measure sensitivity to refitting.
        errors = []
        for k in range(4):
            train = np.arange(len(x)) % 4 != k
            M, _ = cv.findHomography(x[train], y[train], 0)
            if M is None or np.linalg.cond(M) > 1e8:
                break
            errors.extend(
                np.maximum(
                    np.linalg.norm(project(M, x[~train]) - y[~train], axis=1),
                    np.linalg.norm(
                        project(np.linalg.inv(M), y[~train]) - x[~train], axis=1
                    ),
                ).tolist()
            )
        if len(errors) != len(x):
            continue
        links.append(
            dict(
                pair=[i, j],
                H=H.tolist(),
                points=p["features"],
                lines=lines,
                segments=edges,
                passed=p["passed"],
                p90=float(np.percentile(errors, 90)),
                median=float(np.median(errors)),
            )
        )
    return links


def core(records, coords, links):
    for ls in triples(links):
        pts = closed(ls, "points")
        lines = closed(ls, "lines")
        ids = ls[0]["pair"] + [ls[1]["pair"][1]]
        if min(len(pts), len(lines)) < 20:
            continue
        x = np.array([coords[i][list(idx)] for i, idx in zip(ids, zip(*pts))], float)
        l = np.array(
            [
                np.array(records[i]["lines"])[list(idx), :4]
                for i, idx in zip(ids, zip(*lines))
            ],
            float,
        ).reshape(3, -1, 2, 2)
        x, l, _ = distinct(x, l, [])
        if min(x.shape[1], l.shape[1]) < 20:
            continue
        yield ids, x, l


def surfaces(records, coords, links):
    results = []
    for ids, x, l in core(records, coords, links):
        K = np.array([camera(records[i]) for i in ids])
        gravity = [up(records[i], k) for i, k in zip(ids, K)]
        folds = holdout(K, x, l, gravity)
        models = []
        for j, (c, ok, cut, marks) in enumerate(candidates(K, x, l, gravity)):
            if not ok or not all(len(f) > j and f[j]["ok"] for f in folds):
                continue
            parts = shape(K, x, l, c, -1, 0, marks, divider=cut)
            models.append(
                dict(
                    kind="bundle",
                    views=ids,
                    parts=parts,
                    variant=j,
                    poses=c.tolist(),
                    errors={
                        k: np.percentile(
                            [v for f in folds for v in f[j][k]], [50, 90]
                        ).tolist()
                        for k in ["points", "lines"]
                    },
                )
            )
        results.append(
            dict(ids=ids, points=x.shape[1], lines=l.shape[1], models=models)
        )
    return results


def accepted(e):
    return e["p90"] < 6 and bool(e["segments"])


def shared_curves(H, A, B):
    from scipy.spatial.distance import cdist

    found = []
    for a in A:
        q = project(H, np.asarray(a))
        for b in B:
            D = cdist(q, b)
            m = D.min(1) < 3.5
            if m.sum() >= 15 and m.mean() >= 0.55 and (D.min(0) < 3.5).mean() >= 0.55:
                found.append(np.asarray(a)[m].tolist())
                break
    return found


def rows(segments, axis):
    # Locate runs of spaced, overlapping parallel members in a single pair.
    lines = np.asarray(segments, float).reshape(-1, 2, 2)
    delta = lines[:, 1] - lines[:, 0]
    mask = abs(delta[:, axis]) < 0.27 * abs(delta[:, 1 - axis])
    lines = lines[mask]
    best = []
    for line in lines:
        v = line[1] - line[0]
        v /= np.linalg.norm(v)
        normal = v[::-1] * [1, -1]
        intervals = np.sort(lines @ v, axis=1)
        span = np.sort(line @ v)
        overlap = np.minimum(span[1], intervals[:, 1]) - np.maximum(
            span[0], intervals[:, 0]
        )
        ok = (overlap > 14) & (np.ptp(lines @ normal, axis=1) < 6)
        idx = np.where(ok)[0]
        pos = lines.mean(1) @ normal
        ids = idx[np.argsort(pos[idx])]
        for n, i in enumerate(ids):
            for j in ids[n + 1 :]:
                step = pos[j] - pos[i]
                if step < 8:
                    continue
                run = [i, j]
                while len(run) < len(ids):
                    diff = abs(pos[ids] - pos[i] - step * len(run))
                    if min(diff) > 0.15 * step:
                        break
                    run.append(ids[diff.argmin()])
                if len(run) >= 4 and len(run) > len(best):
                    best = lines[run].tolist()
    return best


def relations(e, records, arcs):
    i, j = e["pair"]
    H = np.array(e["H"])
    curves = shared_curves(H, arcs[i], arcs[j])
    vertical = rows(e["segments"], 0)
    horizontal = rows(e["segments"], 1)
    # Interpretable relations and explicit unresolved alternatives.
    proposals = []
    if curves:
        proposals.append("curved trim or opening")
    if vertical:
        proposals.append("uprights or railing")
    if horizontal:
        proposals.append("parallel bands or steps")
    return dict(
        curves=curves, uprights=vertical, bands=horizontal, hypotheses=proposals
    )


def classify(model, records):
    # Plane orientation constrains roles. Never infer height ordering from image y.
    i = model["views"][0]
    g = up(records[i], camera(records[i]))
    if g is None:
        return ["unknown"] * len(model["parts"])
    scores = [
        abs(g @ np.array(p["normal"])) / np.linalg.norm(p["normal"])
        for p in model["parts"]
    ]
    return [
        "wall candidate"
        if q < 0.25
        else "horizontal surface (roof or paving)"
        if q > 0.9
        else "oblique or uncertain"
        for q in scores
    ]


def constraints(e, model, stairs):
    """Bind observed patterns to a supported plane only inside its projected hull."""
    i, j = e["pair"]
    relations = []
    if e["curves"]:
        relations.append(
            dict(
                subject="curve fragments",
                relation="agrees across views",
                alternatives=["trim", "opening", "unclassified"],
            )
        )
    if e["uprights"]:
        relations.append(
            dict(
                subject="vertical sequence",
                relation="repeats",
                alternatives=["columns", "bars", "window edges"],
            )
        )
    if e["bands"]:
        role = "unresolved"
        if model:
            k = model["views"].index(i)
            part = model["parts"][0]
            hull = cv.convexHull(np.float32(part["projections"][k]))
            pts = np.mean(e["bands"], axis=1)
            if model["roles"][0] == "wall candidate" and all(
                cv.pointPolygonTest(hull, tuple(p), False) >= 0 for p in pts
            ):
                role = "wall bands"
        relations.append(
            dict(
                subject="horizontal sequence",
                relation=role,
                alternatives=["facade", "steps", "railings"],
            )
        )
    if i in stairs or j in stairs:
        relations.append(
            dict(
                subject="earlier stair hypothesis",
                relation="height withheld",
                alternatives=["stair", "striped surface", "fence"],
            )
        )
    return relations


def replay(records, coords, arcs, proposals, stairs=()):
    links = register(records, coords, proposals)
    valid = [e for e in links if accepted(e)]
    results = surfaces(records, coords, valid)
    for trial in results:
        for model in trial["models"]:
            model["roles"] = classify(model, records)
    for e in valid:
        e.update(relations(e, records, arcs))
        m = next(
            (
                m
                for t in results
                for m in t["models"]
                if m["variant"] == 0 and set(e["pair"]) <= set(m["views"])
            ),
            None,
        )
        e["relations"] = constraints(e, m, stairs)
        e["xy"] = coords[e["pair"][0]][np.array(e["points"])[:, 0]].tolist()
    return dict(
        valid=valid,
        surfaces=results,
        rejected=[l["pair"] for l in links if not accepted(l)],
    )
