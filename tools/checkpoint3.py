"""Run the bounded Checkpoint 3 comparison in the existing Docker toolchain."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(path.read_bytes())

def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

def compare(left, right, ids):
    digests = {}
    for rep in ids:
        def records(root):
            folder = root / f"replicate-{rep}"
            records = [read(p) for p in folder.glob("generation-*.json")]
            assert records, f"missing replicate {rep} in {root}"
            return sorted(records, key=lambda r: r["generation"])
        a, b = records(left), records(right)
        assert len(a) == len(b), f"generation count differs for {rep}"
        digest = hashlib.sha256()
        for x, y in zip(a, b):
            assert len(x["slots"]) == len(y["slots"])
            by_id = {tuple(row["id"]): row for row in y["slots"]}
            for row in x["slots"]:
                other = by_id[tuple(row["id"])]
                for field in row.keys() | other.keys():
                    if row.get(field) != other.get(field):
                        raise ValueError(f"{row['id']} {field}: {row.get(field)} != {other.get(field)}")
            assert x == y, f"summary differs at {rep}, {x['generation']}"
            digest.update((json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode())
        digests[rep] = digest.hexdigest()
    return digests

def experiment(args):
    exe = args.exe.resolve()
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    desktop = args.machine == "desktop"
    cfg = ROOT / "configs" / f"empty-{args.machine}.json"
    def cli(*arguments):
        return json.loads(subprocess.check_output([exe,*arguments], text=True))
    def run(path, backend, name):
        return cli("run","--config",path,"--backend",backend,"--out",root/name)

    # Portability of the small supplied manifest precedes the generated runs.
    golden = ROOT / "configs/recall-laptop.json"
    save(root/"golden-plan.json",cli("plan","--config",golden,"--backend","cuda"))
    run(golden,"reference","golden-reference")
    run(golden,"cuda","golden-cuda")
    compare(root/"golden-reference", root/"golden-cuda", [0])
    subprocess.run([exe,"conform","--vectors",ROOT/"docs/fixtures/platform-v1.json",
                    "--backend","cuda","--out",root/"extraction"],check=True)
    child = root / "extraction/child.json"
    fresh = cli("replay","--candidate",child)
    assert fresh == read(root/"extraction/replay.json")
    save(root/"independent-replay.json", fresh)

    base = read(cfg)
    ids = base["logical"]["replicate_ids"]
    reference = run(cfg,"reference","reference")
    runs = {}
    for width in ([1,3] if desktop else [1]):
        base["physical"]["batch_cap"] = width
        path = root / f"config-width{width}.json"
        save(path,base)
        name = f"cuda-width{width}"
        result = run(path,"cuda",name)
        assert result["logical_sha256"] == reference["logical_sha256"]
        for field in ("episodes","births","misses","correct","work"):
            assert result[field] == reference[field]
        runs[name] = result
        hashes = compare(root/"reference",root/name,ids)
    card = {}
    for rep in ids:
        rows = []
        for gen in range(base["logical"]["evaluated_generations"]):
            g = read(root/name/f"replicate-{rep}"/f"generation-{gen}.json")
            rows.append({"generation":gen,"best":g["best_score"],"operators":g["operators"],
                         "outcomes":g["outcomes"],"correct":sum(x["score"]["correct"] for x in g["slots"])})
        card[rep] = rows
    report = {"binary_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),"runs":runs,
              "replicate_digests":hashes,"generations":card,"logical_sha256":reference["logical_sha256"]}
    save(root/"comparison.json",report)
    print(json.dumps({"logical_sha256":report["logical_sha256"],"replicate_digests":hashes}))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--machine",choices=("laptop","desktop"),required=True)
    run.add_argument("--exe",type=Path,required=True)
    run.add_argument("--out",type=Path,required=True)
    cmp = sub.add_parser("compare")
    cmp.add_argument("left",type=Path)
    cmp.add_argument("right",type=Path)
    cmp.add_argument("--ids",type=int,nargs="+",required=True)
    args = parser.parse_args()
    if args.command == "run":
        experiment(args)
    else:
        print(json.dumps(compare(args.left,args.right,args.ids)))
