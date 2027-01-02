"""Compare installed files with the reviewed checkout in either runtime."""

import hashlib
import json
import sys
from importlib.resources import files

web = files("spoolarchy").joinpath("web")
manifest = web.joinpath("brand/manifest.json").read_bytes()
assert hashlib.sha256(manifest).hexdigest() == sys.argv[1]
for path, digest in json.loads(manifest)["sha256"].items():
    assert hashlib.sha256(web.joinpath(path).read_bytes()).hexdigest() == digest, path
print("Installed brand manifest, notice, stylesheet and fonts verified")
