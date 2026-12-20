#!/bin/bash
# check_results.sh RESULTS.zip IDS.json SET HOST [judge-only] : check, then score, what the chat model returned. Nothing is unpacked or run on this computer.
set -euo pipefail; cd "$(dirname "$0")/.."; zip=$1; ids=$2; tag=$3; host=$4; out=${OUT:-${tag}_gpt}; tmp=$(mktemp -d)
python3 - "$zip" "$ids" "$tmp/results_$out.json" <<'P'
import json, sys, zipfile, re
z, ids, o = sys.argv[1:]; M = json.load(open(ids)); R = {}
with zipfile.ZipFile(z) as f:
    for i in f.infolist():
        m = re.search(r"(?:^|/)output/([^/]+)/(.+\.py)$", i.filename)
        if m and m[1] in M and i.file_size < 2_000_000: R.setdefault(m[1], [M[m[1]], {}])[1][m[2]] = f.read(i).decode("utf-8")
json.dump(R, open(o, "w")); print(len(R), "of", len(M), "codebases in the zip")
P
scripts/lab.sh push $host >/dev/null; scripts/lab.sh put $host $tmp/results_$out.json data/prop >/dev/null; rm -r "$tmp"
run="cd /scratch/qvo/fixi; source code/scripts/env.sh; export PYTHONPATH=code; venv/bin/python code/prop/judge_results.py $tag data/prop/results_$out.json $out"
[ "${5:-}" = judge-only ] && { scripts/lab.sh run $host "$run"; exit; }
scripts/lab.sh run $host "$run; venv/bin/python code/prop/score_code.py $out.0 2>&1 | tail -1"
scripts/lab.sh run $host "base64 -w0 < /scratch/qvo/fixi/data/prop/scores_code_$out.0.json" | base64 -d > data/raw/prop/scores_code_$out.0.json; python3 prop/trial2_report.py data/raw/prop/scores_code_${tag}_aim.0.json data/raw/prop/scores_code_$out.0.json
