"""Local offline photo exposure audit. Original previews used only by the scorer."""

import cv2 as cv
import numpy as np
from pathlib import Path
import sys, json, tempfile, subprocess
from chart_fit import project


def decode(records, out):
    receiver = Path(__file__).with_name("disclosure_receiver.py").resolve()
    with (
        tempfile.TemporaryDirectory() as tmp,
        subprocess.Popen(
            [sys.executable, "-I", str(receiver)], cwd=tmp, stdin=-1, stdout=-1
        ) as p,
    ):
        with open(out, "wb") as f:
            for v in records:
                p.stdin.write((json.dumps(v) + "\n").encode())
                p.stdin.flush()
                a = p.stdout.read(4 * 640 * 480)
                if len(a) != 4 * 640 * 480:
                    raise RuntimeError("receiver stopped")
                f.write(a)
        p.stdin.close()
        if p.wait():
            raise RuntimeError("receiver failed")


def drawings(records, links):
    images = [np.zeros((v["h"], v["w"]), np.uint8) for v in records]
    for e in links:
        i, j = e["pair"]
        paths = e["segments"] + e["curves"]
        for path in paths:
            for k, p in [(i, path), (j, project(np.array(e["H"]), path))]:
                cv.polylines(images[k], [np.rint(p).astype(np.int32)], False, 255, 2)
    return images


def unit(a):
    x = np.asarray(a, "f").reshape(len(a), -1)
    x = x - x.mean(1, keepdims=True)
    return x / np.maximum(1e-8, np.linalg.norm(x, axis=1, keepdims=True))


def res(im):
    return cv.resize(im, (160, 120), interpolation=cv.INTER_AREA)


def high(im):
    x = im.astype("f")
    return x - cv.GaussianBlur(x, (0, 0), 2)


def score(query, gallery, ids):
    sims = unit(query) @ unit(gallery).T
    own = sims[np.arange(len(ids)), ids]
    rank = 1 + (sims >= own[:, None]).sum(1) - 1
    return dict(
        count=len(ids),
        top1=int(sum(rank == 1)),
        top5=int(sum(rank <= 5)),
        median=float(np.median(own)),
        control=float(
            np.median(
                np.delete(sims.flatten(), np.arange(len(ids)) * len(gallery) + ids)
            )
        ),
        ranks=rank.tolist(),
        corr=own.tolist(),
    )


def unsigned(v):
    m = np.zeros((v["h"], v["w"]), "uint8")
    for a, b, c, d, *_ in v["lines"]:
        cv.line(m, (int(a), int(b)), (int(c), int(d)), 255, 2)
    return m


def object_outline(m):
    # Drop placement and scale, retain aspect and orientation. Simulated 64-cell outline.
    x, y, w, h = cv.boundingRect(m)
    if not w or not h:
        raise ValueError("empty outline")
    z = m[y : y + h, x : x + w]
    return (
        np.uint8(
            cv.resize(
                z,
                (max(1, round(64 * w / max(w, h))), max(1, round(64 * h / max(w, h)))),
                interpolation=cv.INTER_AREA,
            )
            > 24
        )
        * 255
    )


def locate(z, imgs):
    # Search translated and scaled placements. Query contains only the canonical crop.
    h, w = z.shape
    templates = [
        cv.GaussianBlur(
            cv.resize(
                z,
                (max(4, round(a * w / max(w, h))), max(4, round(a * h / max(w, h)))),
                interpolation=cv.INTER_LINEAR,
            ),
            (0, 0),
            0.8,
        )
        for a in range(32, 174, 8)
    ]
    ans = []
    for im in imgs:
        small = cv.resize(
            im,
            (240, 180) if im.shape[1] > im.shape[0] else (180, 240),
            interpolation=cv.INTER_AREA,
        )
        edges = cv.GaussianBlur(cv.Canny(small, 48, 116), (0, 0), 0.95)
        ans.append(
            float(
                max(
                    cv.matchTemplate(edges, t, cv.TM_CCOEFF_NORMED).max()
                    for t in templates
                )
            )
        )
    return ans


def evaluate(records, links, folder, blind):
    cv.setNumThreads(1)
    imgs = [
        cv.imread(str(Path(folder) / f"{i + 1}.jpg"), 0) for i in range(len(records))
    ]
    small = list(map(res, imgs))
    # Same aspect normalisation for every entry. No orientation, ordering or metadata term.
    ids = np.arange(len(records))
    raw = np.memmap(blind, dtype="uint8", mode="r", shape=(len(ids), 4, 640 * 480))
    out = {}
    for j, name in enumerate(["signed", "binary", "tags", "combined"]):
        a = [res(m[j].reshape(r["h"], r["w"])) for m, r in zip(raw, records)]
        out[name] = score(a, small, ids)
        out[name]["detail"] = score(list(map(high, a)), list(map(high, small)), ids)
        out[name]["mae"] = float(np.mean(np.abs(np.float32(a) - np.float32(small))))
    sketch = drawings(records, links)
    idx = np.array([i for i, s in enumerate(sketch) if s.any()])
    q = [cv.GaussianBlur(res(sketch[i]), (0, 0), 0.8) for i in idx]
    gallery = [cv.GaussianBlur(res(cv.Canny(im, 65, 150)), (0, 0), 0.8) for im in imgs]
    out["traces"] = score(q, gallery, idx)
    out["traces"]["ids"] = idx.tolist()

    def smooth(im):
        return cv.GaussianBlur(
            cv.resize(im, (320, 240), interpolation=cv.INTER_AREA), (0, 0), 0.7
        )

    gallery = [smooth(cv.Canny(im, 65, 150)) for im in imgs]
    out["traces320"] = score([smooth(sketch[i]) for i in idx], gallery, idx)
    out["unsigned"] = score([smooth(unsigned(v)) for v in records], gallery, ids)
    return out


if __name__ == "__main__":
    packet, result, folder, dest = sys.argv[1:]
    records = json.loads(Path(packet).read_text())["records"]
    links = json.loads(Path(result).read_text())["valid"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "decoded"
        decode(records, path)
        report = evaluate(records, links, folder, path)
    Path(dest).write_text(json.dumps(report, allow_nan=False))
