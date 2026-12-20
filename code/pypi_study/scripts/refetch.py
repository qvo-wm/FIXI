"""Rebuild the December 2026 dataset exactly from PyPI: download each pinned wheel, take the listed files, verify every file hash.
    python scripts/refetch.py [configs/dec2026_codebases.json] [OUT_DIR]
Writes OUT_DIR/codebases.jsonl (all 244) and OUT_DIR/split.json (144 train / 40 val / 60 test). Standard library only.
Only reads wheels as zip files; never installs or imports package code."""
import hashlib, io, json, os, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dataset-refetch/1.0"}), timeout=30) as f: return f.read()
        except Exception:
            if k == 3: raise
            time.sleep(2 * (k + 1))

def one(e):
    z = zipfile.ZipFile(io.BytesIO(get(e["url"]))); by_hash = {}
    for zi in z.infolist():
        if zi.filename.endswith(".py"):
            try: s = z.read(zi).decode("utf-8")
            except UnicodeDecodeError: continue
            by_hash.setdefault(hashlib.sha256(s.encode()).hexdigest(), s)
    miss = [k for k, h in e["files"].items() if h not in by_hash]
    if miss: raise ValueError(f"{e['project']} {e['version']}: no file in the wheel matches {miss}")
    return dict(id=e["id"], project=e["project"], version=e["version"], license=e["license"], url=e["url"], files={k: by_hash[h] for k, h in e["files"].items()})

def main(man="configs/dec2026_codebases.json", out="data/dec2026"):
    M = json.load(open(man)); os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(8) as ex: rows = list(ex.map(one, M))
    with open(f"{out}/codebases.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    json.dump({s: [e["id"] for e in M if e["split"] == s] for s in ("train", "val", "test")}, open(f"{out}/split.json", "w"), indent=1)
    print(len(rows), "codebases, every file hash verified ->", out)

if __name__ == "__main__": main(*sys.argv[1:])
