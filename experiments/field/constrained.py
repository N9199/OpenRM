"""Private second stage. Only consumes sparse scanner records and optional local pose priors."""

import json
import sys
import numpy as np
from scipy.optimize import least_squares
from automatic import reconstruct, matches
from itertools import combinations


def focal(v):
    return v.get("eq", 26) * np.hypot(v["w"], v["h"]) / np.hypot(36, 24)


def intersect(poses, offsets):
    # Local horizontal plane x east, z south, yaw clockwise from north.
    p = np.asarray(poses, dtype=float)
    if (
        p.ndim != 2
        or p.shape != (len(offsets), 3)
        or len(p) < 2
        or not np.isfinite(p).all()
    ):
        raise ValueError("local pose track")
    a = np.deg2rad(p[:, 2]) + np.asarray(offsets)
    normals = np.column_stack((np.cos(a), np.sin(a)))
    rays = np.column_stack((np.sin(a), -np.cos(a)))

    def solve(ids):
        A = normals[ids]
        return np.linalg.lstsq(A, (A * p[ids, :2]).sum(axis=1), rcond=None)[0]

    ids = np.arange(len(a))
    cross = np.clip(np.min(np.abs(normals @ normals.T)), 0, 1)
    angle = float(np.rad2deg(np.arccos(cross)))
    state = dict(parallaxDeg=angle, status="withheld", point=None)
    if angle < 5:
        return dict(state, reason="low-parallax")
    q = solve(ids)
    depth = ((q - p[:, :2]) * rays).sum(axis=1)
    if min(depth) <= 0:
        return dict(state, reason="behind-camera")
    # Check the individual predictions rather than averaging incompatible observations.
    error = np.rad2deg(np.arctan2(((q - p[:, :2]) * normals).sum(axis=1), depth))
    state.update(worstBearingDeg=float(max(abs(error))))
    if max(abs(error)) > 3:
        return dict(state, reason="bearing-conflict")
    if len(ids) > 2:
        shift = max(np.linalg.norm(q - solve(np.delete(ids, k))) for k in ids)
        state.update(omitShift=float(shift))
        if shift > max(0.5, 0.15 * np.median(depth)):
            return dict(state, reason="unstable-track")
    return dict(
        state, point=q.tolist(), status="conditional" if len(ids) > 2 else "two-view"
    )


def tracks(views):
    # Require reciprocal association per view pair and complete cycles for longer tracks.
    active = [i for i, v in enumerate(views) if v["panels"]]
    graph = {}
    for i, k in combinations(active, 2):
        for link in matches([views[i], views[k]]):
            a, b = link["pair"]
            u, v = (i, a[1]), (k, b[1])
            graph.setdefault(u, set()).add(v)
            graph.setdefault(v, set()).add(u)
    seen = set()
    for u in sorted(graph):
        if u in seen:
            continue
        pending = [u]
        component = set()
        while pending:
            p = pending.pop()
            if p not in component:
                component.add(p)
                pending.extend(graph[p])
        seen.update(component)
        if len({i for i, j in component}) != len(component) or any(
            len(graph[p]) != len(component) - 1 for p in component
        ):
            yield dict(members=sorted(component), status="ambiguous")
        else:
            yield dict(members=sorted(component), status="candidate")


def refine_panel(local, angles, trials):
    # Three landmarks, fixed camera centres. A horizontal camera model only.
    p = np.array(local)
    n = len(p)
    points = np.array([t["point"] for t in trials])
    obs = np.deg2rad(p[:, 2, None]) + angles

    def residual(x):
        q = x[n:].reshape(3, 2)
        dx, dz = (q[None, :, :] - p[:, None, :2]).transpose(2, 0, 1)
        e = np.arctan2(dx, -dz) - obs - x[:n, None]
        return np.r_[
            x[:n] / np.deg2rad(2),
            np.arctan2(np.sin(e), np.cos(e)).ravel() / np.deg2rad(0.35),
        ]

    initial = np.r_[np.zeros(n), points.ravel()]
    fit = least_squares(residual, initial, loss="soft_l1")
    delta = np.rad2deg(fit.x[:n])
    out = dict(
        yawCorrectionDeg=delta.tolist(),
        beforeDeg=float(np.sqrt(np.mean(residual(initial)[n:] ** 2)) * 0.35),
        afterDeg=float(np.sqrt(np.mean(fit.fun[n:] ** 2)) * 0.35),
    )
    if (
        not fit.success
        or max(abs(delta)) > 3
        or out["afterDeg"] > out["beforeDeg"] + 1e-8
    ):
        return dict(out, status="withheld")
    p = p.astype(float)
    p[:, 2] += delta
    checks = [intersect(p, a) for a in np.array(angles).T]
    if any(t["point"] is None for t in checks):
        return dict(out, status="withheld")
    return dict(out, status="conditional", points=[t["point"] for t in checks])


def panel_geometry(records, views, pair, poses):
    if poses is None or any(poses[i] is None for i, _ in pair):
        return dict(status="withheld", reason="no-poses")
    local = [poses[i] for i, _ in pair]
    angles = []
    for i, j in pair:
        v = records[i]
        panel = views[i]["panels"][j]
        x, y, u, z = panel["box"]

        def at(k):
            a, b, c, d, *_ = v["lines"][k]
            return a + (c - a) * ((y + z) / 2 - b) / (d - b)

        l, r = map(at, panel["sides"])
        angles.append(
            np.arctan((np.array([l, (x + u) / 2, r]) - v["w"] / 2) / focal(v))
        )
    trials = [intersect(local, offset) for offset in np.array(angles).T]
    result = dict(status="withheld", rays=trials)
    if any(t["point"] is None for t in trials):
        return dict(result, reason="inconsistent-or-weak-rays")
    l, c, r = [np.array(t["point"]) for t in trials]
    width = np.linalg.norm(r - l)
    if width < 0.1 or np.linalg.norm(c - (l + r) / 2) > 0.2 * width:
        return dict(result, reason="off-centre")
    if len(pair) > 2:
        refinement = refine_panel(local, angles, trials)
        return dict(
            result,
            status=refinement["status"],
            initialWidth=width,
            refinement=refinement,
        )
    return dict(result, status="two-view", width=width)


def structure(v, view):
    out = []
    for box in view["uprights"]:
        x, y, u, z = box
        height = z - y
        mid = (y + z) / 2
        boundaries = []
        for a, b, c, d, s, _ in v["lines"]:
            if d - b < height * 0.18 or abs(c - a) > 0.17 * (d - b):
                continue
            if min(z, d) - max(y, b) < 0.15 * height:
                continue
            slope = (c - a) / (d - b)
            pos = a + slope * (mid - b)
            if abs(pos - (x + u) / 2) < max(7, u - x + height * 0.06):
                boundaries.append((pos, slope, s, b, d))
        candidates = []
        for l, m, s, b, d in boundaries:
            for r, n, t, e, f in boundaries:
                if s != -1 or t != 1 or not 2 < r - l < height * 0.28:
                    continue
                if abs(m - n) > 0.06 or min(d, f) - max(b, e) < height * 0.12:
                    continue
                if not l - 3 <= (x + u) / 2 <= r + 3:
                    continue
                candidates.append((min(d, f) - max(b, e), l, r))
        if candidates:
            length, l, r = max(candidates)
            out.append(
                dict(
                    box=box,
                    kind="paired-upright",
                    width=r - l,
                    overlap=length / height,
                    status="candidate",
                )
            )
        else:
            out.append(dict(box=box, kind="unresolved-dark-span", status="withheld"))
    return out


def rail_evidence(v, flight):
    rows = flight["rows"]
    top, bottom = rows[0][0], rows[-1][0]
    result = []
    for x, y, u, z, s, _ in v["lines"]:
        if not top <= z <= bottom + 3 or not 0.2 * (bottom - top) < z - y < 1.2 * (
            bottom - top
        ):
            continue
        if abs(x - u) > 0.14 * (z - y) or s != -1:
            continue
        if min(abs(z - r[0]) for r in rows) > 3:
            continue
        for a, b, c, d, t, _ in v["lines"]:
            if (
                t == 1
                and 1 < a - x < 0.02 * v["w"]
                and abs(d - z) < 0.25 * (z - y)
                and abs(b - y) < 0.35 * (z - y)
                and abs((c - a) - (u - x)) < 3
            ):
                result.append(
                    dict(
                        edges=[[x, y, u, z], [a, b, c, d]],
                        kind="possible-post",
                        status="candidate",
                    )
                )
                break
    return result


def vertical(v):
    # Estimate roll and pitch jointly from projected world-vertical edges.
    x0, y0 = v["w"] / 2, v["h"] / 2
    f = focal(v)
    seg = [
        r[:4]
        for r in v["lines"]
        if r[3] - r[1] > 0.025 * v["h"] and abs(r[2] - r[0]) < 0.12 * (r[3] - r[1])
    ]
    if len(seg) < 8:
        return None
    a, b, c, d = np.array(seg).T
    x = (a + c) / 2 - x0
    y = (b + d) / 2 - y0
    if np.ptp(x) < x0:
        return None

    def residual(q):
        k, r = q
        return (c - a) - (d - b) * (k * x + r) / (1 + y * k)

    fit = least_squares(
        residual,
        [0.0, 0.0],
        bounds=([-0.6 / y0, -0.2], [0.6 / y0, 0.2]),
        loss="soft_l1",
    )
    k, r = fit.x
    return dict(
        horizon=y0 + k * f * f,
        rollSlope=r,
        lines=len(seg),
        medianResidual=float(np.median(abs(fit.fun))),
    )


def audit(flight, v):
    m = flight["metric"]
    vp = vertical(v)
    result = dict(status="withheld", vertical=vp, reason="missing-scale-cues")
    if not m or not m["trial"] or not vp:
        return result
    trial = m["trial"]
    others = [t for t in m["omitOne"] if t]
    spread = max([abs(t["rise"] - trial["rise"]) for t in others], default=0.0)
    delta = abs(vp["horizon"] - trial["horizon"])
    reasons = []
    if len(others) != len(m["omitOne"]) or spread > 0.15 * abs(trial["rise"]):
        reasons.append("sensitive-floor-lines")
    if delta > 0.03 * v["h"] or vp["medianResidual"] > 1.5:
        reasons.append("orientation-conflict")
    if trial["rise"] <= 0 or trial["run"] <= 0:
        reasons.append("invalid-profile")
    return dict(
        status="withheld" if reasons else "conditional",
        reasons=reasons,
        vertical=vp,
        horizonGap=delta,
        omitShift=spread,
        assumedEye=m["eye"],
        fallbackLens=m["fallback"],
    )


def assess(packet, poses=None):
    result = reconstruct(packet)
    records = packet["records"]
    if poses is not None and len(poses) != len(records):
        raise ValueError("pose count")
    for v, view in zip(records, result["views"]):
        view["structure"] = structure(v, view)
        if "flight" in view:
            flight = view["flight"]
            flight["posts"] = rail_evidence(v, flight)
            flight["scale"] = audit(flight, v)
            view["relations"] = [
                dict(edge=edge, status="candidate", scale=flight["scale"]["status"])
                for edge in view["relations"]
            ]
    result["tracks"] = list(tracks(result["views"]))
    for track in result["tracks"]:
        if track["status"] == "candidate":
            track["geometry"] = panel_geometry(
                records, result["views"], track["members"], poses
            )
    for link in result["links"]:
        link["geometry"] = panel_geometry(records, result["views"], link["pair"], poses)
        link["identity"] = "candidate"
    result.update(schema="openrm.constrained.1", mapEligible=False)
    return result


if __name__ == "__main__":
    with open(sys.argv[1]) as stream:
        packet = json.load(stream)
    poses = None
    if len(sys.argv) > 2:
        with open(sys.argv[2]) as stream:
            poses = json.load(stream)
    print(json.dumps(assess(packet, poses), allow_nan=False))
