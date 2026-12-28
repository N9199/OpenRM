"""Export only rounded trial dimensions to stdout. No images, poses or tracks."""
import json
import math
import sys
from pathlib import Path


def profile(record):
    if record["schema"] != "openrm.plaza.trial.1" or record["status"] != "experimental":
        raise ValueError("Expected an experimental plaza record")
    fit = record["derived"]
    rows = record["observations"]["visible_rows"]
    rise, drop, run = (float(fit[k]) for k in ("rise_m", "drop_m", "run_between_nosings_m"))
    if type(rows) is not int or not 2 <= rows <= 100:
        raise ValueError("Invalid count")
    if not all(math.isfinite(x) and x > 0 for x in (rise, drop, run)):
        raise ValueError("Invalid dimensions")
    if not math.isclose(rows * rise, drop, abs_tol=0.005):
        raise ValueError("Inconsistent rise and drop")
    return dict(drop=round(drop, 3), run=round(run, 3), count=rows)


if __name__ == "__main__":
    print("export const profile = " + json.dumps(profile(json.loads(Path(sys.argv[1]).read_text()))) + ";")
