"""Stamp the staged viewer imports as a single compatible set on GitHub Pages."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def stamp(root):
    viewer = root / "viewer"
    terrain = root / "experiments/terrain/surface.js"
    pages = [root / "index.html", root / "experiments/bevy/index.html"]
    modules = [*sorted(viewer.glob("*.js")), terrain]
    digest = sha256()
    for path in modules + pages + [viewer / "style.css"]:
        digest.update(path.read_bytes())
    data = json.loads((root / "data/manifest.json").read_bytes())["digest"][:20]
    digest.update(data.encode())
    code = digest.hexdigest()[:20]
    # Resolve relative imports against the actual importing file. Vendor and
    # release-pinned Bevy modules have independent lifetimes.
    assets = set(modules + [viewer / "style.css"])
    for path in modules + pages:
        def version(match):
            url = match[2]
            target = (path.parent / url).resolve()
            if target not in assets:
                return match[0]
            suffix = "?v=" + code
            if target == terrain:
                suffix += "&data=" + data
            return match[1] + url + suffix + match[1]
        source = re.sub(r"""(["'])([./\w-]+\.(?:js|css))\1""", version, path.read_text())
        path.write_text(source)
    print("Viewer", code, "terrain", data)


if __name__ == "__main__":
    stamp(Path(sys.argv[1]).resolve())
