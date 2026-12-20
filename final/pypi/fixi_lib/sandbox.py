"""Run untrusted code under bubblewrap: no network, no home, read-only system, CPU/memory/process limits."""
import json, os, subprocess, tempfile, shutil, pathlib, sys
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi")
PYROOT = str(pathlib.Path(os.path.realpath(sys.executable)).parent.parent)
RUNNER = str(pathlib.Path(__file__).with_name("runner.py"))

def run(files, script, mode, seed=0, cov=False, timeout=10):
    w = tempfile.mkdtemp(dir="/dev/shm", prefix="fixi_")
    try:
        for p, s in files.items():
            q = os.path.normpath(os.path.join(w, "pkg", p))
            if not q.startswith(w + "/pkg/"): raise ValueError("path")
            os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(s)
        json.dump({"script": script, "cov": cov}, open(w + "/in.json", "w")); shutil.copy(RUNNER, w + "/runner.py")
        ro = [x for d in ("/usr", "/lib", "/lib64", "/bin") if os.path.exists(d) for x in ("--ro-bind", d, d)]
        cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", *ro, "--ro-bind", PYROOT, "/py",
               "--ro-bind", w, "/w", "--tmpfs", "/tmp", "--proc", "/proc", "--dev", "/dev", "--chdir", "/tmp",
               "--setenv", "PYTHONHASHSEED", str(seed), "--setenv", "HOME", "/tmp", "--setenv", "LANG", "C.UTF-8",
               "/py/bin/python3", "-s", "/w/runner.py", mode, str(timeout)]
        try: p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout + 5)
        except subprocess.TimeoutExpired: return {"ok": False, "err": "TIMEOUT", "res": {}}
        i = p.stdout.rfind(b"\n@@")
        if i < 0: return {"ok": False, "err": "CRASH " + p.stderr[-300:].decode(errors="replace"), "res": {}}
        return json.loads(p.stdout[i + 3:])
    finally: shutil.rmtree(w, ignore_errors=True)
