"""Private camera replay. Select pairs by time order, location and reviewed groups."""

import numpy as np


def pairs(poses, groups=(), skip=()):
    omit = set(skip)
    groups = list(map(set, groups))
    for i, p in enumerate(poses, 1):
        if i in omit:
            continue
        for j in range(i + 1, len(poses) + 1):
            if j in omit:
                continue
            x, y, a = poses[j - 1] - p
            if (
                j - i <= 3
                or (np.hypot(x, y) < 42 and abs((a + 180) % 360 - 180) < 55)
                or any(i in g and j in g for g in groups)
            ):
                yield i, j


def reconstruct(db, imgs, root, files, poses, groups=(), skip=()):
    """Use an empty private directory per run. Files maps 1-based IDs to relative
    thumbnail names grouped by image size. The 26 mm lens is survey-specific.
    """
    import pycolmap as c
    from PIL import Image

    if db.exists():
        raise FileExistsError(db)
    root.mkdir(exist_ok=True, parents=True)
    pairs_path = root / "pairs"
    pairs_path.write_text(
        "".join(f"{files[i]} {files[j]}\n" for i, j in pairs(poses, groups, skip))
    )
    sizes = {}
    for i, name in files.items():
        if i not in skip:
            with Image.open(imgs / name) as im:
                sizes.setdefault(im.size, []).append(name)
    for (w, h), names in sorted(
        sizes.items(), key=lambda a: str(a[0][0]) + "x" + str(a[0][1])
    ):
        f = np.hypot(w, h) * 26 / np.hypot(36, 24)
        opts = c.FeatureExtractionOptions(num_threads=3, max_image_size=1500)
        opts.sift.max_num_features = 2800 if w > 550 else 1200
        c.extract_features(
            db,
            imgs,
            image_names=names,
            camera_mode=c.CameraMode.SINGLE,
            reader_options=c.ImageReaderOptions(
                camera_model="SIMPLE_PINHOLE", camera_params=f"{f},{w / 2},{h / 2}"
            ),
            extraction_options=opts,
            device=c.Device.cpu,
        )
    c.match_image_pairs(
        db,
        matching_options=c.FeatureMatchingOptions(num_threads=3, guided_matching=False),
        pairing_options=c.ImportedPairingOptions(
            match_list_path=pairs_path, block_size=32
        ),
        device=c.Device.cpu,
    )
    o = c.IncrementalPipelineOptions(
        min_model_size=2,
        num_threads=3,
        ba_refine_focal_length=False,
        ba_refine_extra_params=False,
    )
    o.mapper.init_min_num_inliers = 26
    o.mapper.init_min_tri_angle = 3
    o.mapper.abs_pose_min_num_inliers = 14
    o.mapper.random_seed = 27
    o.triangulation.ignore_two_view_tracks = False
    o.max_num_models = 25
    return c.incremental_mapping(db, imgs, root, options=o)
