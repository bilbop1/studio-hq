import argparse

from local_http import serve
from . import ROOT, projects, resource

parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int, default=0)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
config = ROOT / "hq_projects.json"
try:
    rows, _ = projects(config)
    print(len(rows), "offices")
    if not args.check:
        serve(resource(config), args.port)
except (OSError, ValueError) as exc:
    parser.error(str(exc))
