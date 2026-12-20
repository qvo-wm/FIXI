#!/bin/bash
# survey.sh HOST... : read-only GPU/disk/user check, in parallel
D="$(cd "$(dirname "$0")" && pwd)"; W=$(mktemp -d)
Q='g=$(nvidia-smi --query-gpu=name,memory.total,memory.free,utilization.gpu --format=csv,noheader); a=$(for p in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader); do ps -o user=,etime= -p $p; done | tr -s " " | tr "\n" ";"); echo "@@ $g | jobs: ${a:-none} | scratch $(df -BG --output=avail /scratch | tail -1 | tr -d " ") | load $(cut -d" " -f1 /proc/loadavg)/$(nproc) | console users: $(who | cut -d" " -f1 | sort -u | tr "\n" " ")"'
for h in "$@"; do ( python3 - "$D/lab.sh" "$h" "$Q" > $W/$h 2>&1 <<'P'
import subprocess,sys
try: r=subprocess.run([sys.argv[1],"run",sys.argv[2],sys.argv[3]],capture_output=True,text=True,timeout=45); print(([l for l in r.stdout.splitlines() if l.startswith("@@")] or ["FAILED "+r.stderr.strip()[-160:]])[0])
except subprocess.TimeoutExpired: print("TIMEOUT")
P
) & done; wait; for h in "$@"; do echo "$h $(cat $W/$h)"; done; rm -rf $W
