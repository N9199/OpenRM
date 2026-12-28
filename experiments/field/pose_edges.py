import cv2 as cv, numpy as np
from scipy.spatial.transform import Rotation


def features(path):
    im = cv.imread(path, 0)
    h, w = im.shape
    kp, d = cv.SIFT_create(nfeatures=1400).detectAndCompute(im, None)
    if d is None or len(d) < 2:
        return None
    xy = np.array([k.pt for k in kp])
    return xy, d, np.array([w, h])


def relative(x, y):
    if x is None or y is None:
        return
    p, f, s = x
    q, g, t = y
    matcher = cv.BFMatcher()

    def good(a, b):
        return {
            m.queryIdx: m.trainIdx
            for m, n in matcher.knnMatch(a, b, k=2)
            if m.distance < 0.78 * n.distance
        }

    reverse = good(g, f)
    ids = [(i, j) for i, j in good(f, g).items() if reverse.get(j) == i]
    if len(ids) < 12:
        return
    u, v = np.array(ids).T
    a, b = p[u], q[v]
    _, inliers = cv.findHomography(a, b, cv.RANSAC, 3)
    if inliers is None:
        return
    keep = inliers.ravel() > 0
    area = min(
        cv.contourArea(cv.convexHull(x[keep].astype(np.float32))) for x in (a, b)
    ) / np.prod(s)
    if area < 0.02 or keep.sum() < 12 or keep.mean() < 0.4:
        return

    def rays(x, size):
        vec = np.c_[
            x - size / 2, np.full(len(x), np.linalg.norm(size) * 26 / np.hypot(36, 24))
        ]
        return vec / np.linalg.norm(vec, axis=1)[:, None]

    A, B = rays(a, s), rays(b, t)
    # Angular fit only for broad distant or nearly stationary views.
    rot, _ = Rotation.align_vectors(A[keep], B[keep])
    err = np.linalg.norm(A[keep] - rot.apply(B[keep]), axis=1)
    yaw, pitch, roll = rot.as_euler("YXZ", degrees=True)
    if np.median(err) > 0.035 or max(abs(pitch), abs(roll)) > 35:
        return
    return [float(yaw), int(keep.sum()), float(area), float(np.median(err))]


def edges(paths, poses, times):
    cv.setNumThreads(2)
    feat = list(map(features, paths))
    for i in range(len(paths)):
        for j in range(i + 1, len(paths)):
            dt = times[j] - times[i]
            d = np.linalg.norm(poses[i, :2] - poses[j, :2])
            da = abs((poses[j, 2] - poses[i, 2] + 180) % 360 - 180)
            if j - i > 2 and not (dt <= 12 or (d < 28 and da < 38)):
                continue
            result = relative(feat[i], feat[j])
            if result:
                yield [i + 1, j + 1, *result]
