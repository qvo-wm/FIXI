#!/bin/bash
# lab.sh run HOST 'cmd' | push HOST | pull HOST REMOTE_SUBPATH LOCAL_DIR     (HOST like 2357-02, or gulf)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"; WM="${WM_LAB:-$HERE/../../../wm-lab}"   # lab connection helper, kept outside the repository
act=$1; case $2 in gulf) host=gulf.sciclone.wm.edu R=/sciclone/scr10/qvo/fixi;; *) host=isc$2.cs.wm.edu R=/scratch/qvo/fixi;; esac; shift 2
sock() { python3 - "$1" <<'P'
import sys,hashlib,os
h=sys.argv[1]; n="01" if h=="isc2357-01.cs.wm.edu" else hashlib.sha256(h.encode()).hexdigest()[:24]
print(os.path.expanduser(f"~/.ssh/codex-wm-lab-{n}.sock"))
P
}
case $act in
 run) exec python3 "$WM/wm_lab.py" --host "$host" run "$1";;
 push|pull|put)
  python3 "$WM/wm_lab.py" --host "$host" status >/dev/null 2>&1 || python3 "$WM/wm_lab.py" --host "$host" connect
  W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
  # wrapper avoids quoting problems with '&' and spaces in the project path
  printf '#!/bin/bash\nexec /usr/bin/ssh -F %q -o HostName=%s -o ControlPath=%q -o BatchMode=yes -o ControlMaster=no -o ProxyCommand=/usr/bin/false "$@"\n' "$WM/ssh_config" "$host" "$(sock $host)" > "$W/ssh"; chmod 700 "$W/ssh"
  if [ $act = push ]; then rsync -az -e "$W/ssh" --exclude .git --exclude data --exclude results --exclude __pycache__ "$HERE/" wm-lab:$R/code/
  elif [ $act = put ]; then rsync -az -e "$W/ssh" "$1" "wm-lab:$R/$2/"
  else mkdir -p "$2"; rsync -az -e "$W/ssh" "wm-lab:$R/$1/" "$2/"; fi;;
esac
