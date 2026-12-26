"""Check the archived graph fixtures before materializing them."""
from pathlib import Path
import gzip
import hashlib

for line in Path("snapshots.sha256").read_text().splitlines():
    digest, name = line.split()
    data = gzip.decompress(Path(name + ".gz").read_bytes())
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(name)
    Path(name).write_bytes(data)
