#!/usr/bin/env python3
"""Read-only branch garden over original MOTIF RING-002/003 organs.
Offline navigation never imports or executes donor-branch code.
Live refresh is explicit; native source inspection requires local Git objects.
"""
import argparse
import json
import os
from pathlib import Path
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RING = ROOT / "experiments" / "cartridge-ring-001"
LENS = ROOT / "experiments" / "cartridge-ring-003"

def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))

def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))

def matches(value, query):
    return all(term in json.dumps(value, ensure_ascii=False).casefold()
               for term in query.casefold().split())

def native():
    sys.path.insert(0, str(RING))
    sys.path.insert(0, str(LENS))
    import discovery
    import source_reader
    import candidate_lens
    return discovery, source_reader, candidate_lens

def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="action", required=True)
    a = s.add_parser("refs")
    a.add_argument("query", nargs="?", default="")
    a.add_argument("--family")
    a = s.add_parser("routes")
    a.add_argument("query", nargs="?", default="")
    a = s.add_parser("route")
    a.add_argument("id")
    s.add_parser("relations")
    a = s.add_parser("refresh", help="Explicitly ask original discovery to read GitHub")
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--previous", type=Path)
    for action in ("inspect", "lens"):
        a = s.add_parser(action)
        a.add_argument("--catalog", type=Path, required=True)
        a.add_argument("--ref", required=True)
        a.add_argument("--repo-root", type=Path, default=ROOT)
        a.add_argument("--prefix")
        if action == "inspect":
            a.add_argument("--query", required=True)
            a.add_argument("--hits", type=int, default=12)
        else:
            a.add_argument("--terms", nargs="+")
    a = p.parse_args()
    if a.action == "refs":
        obs = read("ref-observation.json")
        rows = [r for r in obs["refs"] if matches(r,a.query)
                and (not a.family or r["family"] == a.family)]
        emit({"coverage":obs["coverage"],"observed_date":obs["observed_date"],
              "count":len(rows),"refs":rows,"exact_heads_unobserved":True})
    elif a.action in ("routes","route","relations"):
        doc = read("routes.json")
        if a.action == "relations":
            emit(doc["relations"])
        elif a.action == "route":
            row = next((r for r in doc["routes"] if r["id"] == a.id),None)
            if row is None:
                p.error("Unknown route ID")
            emit(row)
        else:
            emit([r for r in doc["routes"] if matches(r,a.query)])
    else:
        d, sr, lens = native()
        if a.action == "refresh":
            rows = d.get_branches(lambda page,size:d.github_page(
                page,size,token=os.getenv("GITHUB_TOKEN")))
            data = d.snapshot(rows,observed_at=datetime.now(timezone.utc).isoformat())
            if a.previous:
                data["delta"] = d.delta(json.loads(a.previous.read_text()),data)
            # Do not overwrite previous observation silently.
            with a.out.open("x", encoding="utf-8") as f:
                json.dump(data,f,indent=2,ensure_ascii=False)
                f.write("\n")
            emit({"output":str(a.out),"branches_total":data["branches_total"],
                  "coverage":data["coverage"]})
        else:
            catalog=json.loads(a.catalog.read_text(encoding="utf-8"))
            if a.action == "inspect":
                emit(sr.inspect(catalog,a.ref,a.query,repo_root=a.repo_root,
                                max_hits=a.hits,path_prefix=a.prefix))
            else:
                emit(lens.analyze(catalog,a.ref,repo_root=a.repo_root,
                                  prefix=a.prefix,terms=a.terms))
if __name__ == "__main__":
    main()
