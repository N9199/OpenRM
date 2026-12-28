"""Offline red-team diagnostic. Reads one record per line. No gallery or file paths."""

import sys, json, base64
import numpy as np
import cv2 as cv
from scipy.fft import dctn, idctn


def basis():
    # Public binary test offsets, in worker order. Smooth random-field prior.
    seed = 723
    idx = []
    for i in range(768):
        seed = (1664525 * seed + 1013904223) % 2**32
        idx.append((seed >> 16) % 25 - 12)
    y, x = np.mgrid[-14:15, -14:15]
    S = np.stack([x, y], -1).reshape(-1, 2)
    A = np.zeros((192, len(S)))
    for row, (a, b) in zip(A, np.array(idx).reshape(192, 2, 2)):
        for weight, p in [(1, b), (-1, a)]:
            row[(abs(S - p) <= 2).all(axis=1)] += weight / 25
    D = ((S[:, None] - S) ** 2).sum(2)
    cov = np.exp(-D / 60) + 0.45 * np.exp(-D / 6)
    C = A @ cov
    return np.float32(np.linalg.solve(C @ A.T + 0.16 * np.eye(len(A)), C))


def detail(r, B):
    data = np.frombuffer(base64.b64decode(r["points"]), np.uint8).reshape(-1, 28)
    bits = np.unpackbits(data[:, 4:], axis=1, bitorder="little").astype("f") * 2 - 1
    xy = data[:, :4].copy().view("<u2").astype(int)
    value = np.zeros((r["h"], r["w"]), "f")
    den = value.copy()
    # Use finest layer only. Later levels do not carry explicit scale.
    for (x, y), patch in zip(xy[:280], (bits[:280] @ B).reshape(-1, 29, 29)):
        value[y - 14 : y + 15, x - 14 : x + 15] += patch
        den[y - 14 : y + 15, x - 14 : x + 15] += 1
    return value / np.maximum(den, 1)


def recover(r, B):
    h, w = r["h"], r["w"]
    if sorted([h, w]) != [480, 640]:
        raise ValueError("expected survey-size packet")
    gx = np.zeros((h, w), "f")
    gy = gx.copy()
    for x, y, u, v, sign, power in r["lines"]:
        dx, dy = u - x, v - y
        normal = np.array([dy, -dx]) / max(1, np.hypot(dx, dy))
        normal *= 1 if abs(dy) > abs(dx) else -1
        for field, weight in zip([gx, gy], normal):
            cv.line(
                field,
                tuple(map(int, (x, y))),
                tuple(map(int, (u, v))),
                float(sign * power * weight),
                1,
            )
    rhs = np.roll(gx, 1, 1) - gx + np.roll(gy, 1, 0) - gy
    eig = (
        4
        - 2 * np.cos(np.pi * np.arange(h)[:, None] / h)
        - 2 * np.cos(np.pi * np.arange(w) / w)
    )
    grad = idctn(dctn(rhs, norm="ortho") / (eig + 0.001), norm="ortho")
    code = np.frombuffer(base64.b64decode(r["regions"]), np.uint8)
    tags = ((code[:, None] >> np.arange(0, 8, 2)) & 3).reshape(h // 32, w // 32)
    # These are guesses at brightness. No intensities are transmitted in region tags.
    tone = cv.resize(
        np.float32([121, 204, 92, 139])[tags], (w, h), interpolation=cv.INTER_LINEAR
    )
    patch = detail(r, B)
    lines = 128 + grad
    combined = tone + grad + 34 * patch
    for x, y, u, v in r["dark"]:
        cv.rectangle(
            combined, tuple(map(int, (x, y))), tuple(map(int, (u, v))), 55.0, -1
        )
    for x, y, u, v, _ in r["blue"]:
        combined[y:v, x:u] = 0.7 * combined[y:v, x:u] + 0.3 * 70
    return (
        np.stack([lines, 128 + 42 * patch, tone, combined]).clip(0, 255).astype("uint8")
    )


if __name__ == "__main__":
    cv.setNumThreads(1)
    B = basis()
    for line in sys.stdin:
        sys.stdout.buffer.write(recover(json.loads(line), B).tobytes())
        sys.stdout.buffer.flush()
