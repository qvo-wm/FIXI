"""Sandbox for whole repositories: bubblewrap, no network, read-only system, resource limits."""
import base64, json, os, shutil, subprocess, tempfile, pathlib
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi"); SITE = FIXI + "/testsite"; PLUG = str(pathlib.Path(__file__).parent.parent / "big")
def _pyroot(): return os.path.realpath(FIXI + "/testpy")
def backend():
    """bubblewrap where user namespaces are allowed, otherwise the cluster's Singularity"""
    b = os.environ.get("FIXI_BOX")
    if not b:
        try: n = int(open("/proc/sys/user/max_user_namespaces").read())
        except Exception: n = 1
        b = os.environ["FIXI_BOX"] = "singularity" if n == 0 and shutil.which("singularity") else "bwrap"
    return b
def write(files, d):
    for p, s in files.items():
        q = os.path.normpath(os.path.join(d, p))
        if not q.startswith(d + "/"): raise ValueError("path " + p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, "wb").write(base64.b64decode(s[4:]) if s.startswith("b64:") else s.encode())
def newdir(): return tempfile.mkdtemp(dir="/dev/shm", prefix="fixi_")
def rmdir(d): shutil.rmtree(d, ignore_errors=True)
def box(args, work, srcroot="", timeout=60, env=None, seed=0, out=None, mem=4_000_000_000, dep=None):
    """Run args with work mounted read-write at /w. Returns (returncode or None on timeout, combined output)."""
    ro = [x for d in ("/usr", "/lib", "/lib64", "/bin") if os.path.exists(d) for x in ("--ro-bind", d, d)]
    if os.path.exists("/etc/alternatives"): ro += ["--ro-bind", "/etc/alternatives", "/etc/alternatives"]
    e = {"PATH": "/py/bin:/usr/bin:/bin", "PYTHONHASHSEED": str(seed), "HOME": "/tmp", "LANG": "C.UTF-8", "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1",
         "PYTHONPATH": ":".join(["/w/" + srcroot if srcroot else "/w", *(["/dep"] if dep else []), "/site", "/t"]), **(env or {})}
    cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", *ro, "--ro-bind", _pyroot(), "/py", "--ro-bind", SITE, "/site", "--ro-bind", PLUG + "/fxplug.py", "/t/fxplug.py",
           *(["--ro-bind", dep, "/dep"] if dep else []), "--bind", work, "/w", *(["--bind", out, "/o"] if out else []), "--tmpfs", "/tmp", "--proc", "/proc", "--dev", "/dev", "--chdir", "/w", *[x for k, v in e.items() for x in ("--setenv", k, v)],
           "/usr/bin/prlimit", f"--as={mem}", f"--cpu={int(timeout)}", "--nproc=256", "--fsize=50000000", "--core=0", "--", *args]
    if backend() == "singularity":                # no user namespace here, so process counts include our own server: higher nproc, Slurm limits the rest
        binds = [f"{_pyroot()}:/py:ro", f"{SITE}:/site:ro", f"{PLUG}/fxplug.py:/t/fxplug.py:ro", f"{work}:/w"] + ([f"{out}:/o"] if out else []) + ([f"{dep}:/dep:ro"] if dep else [])
        cmd = ["singularity", "--silent", "exec", "--containall", "--no-home", "--no-mount", "/etc/localtime", "--cleanenv", "--net", "--network", "none", "--pwd", "/w", *[x for b in binds for x in ("--bind", b)], *[x for k, v in e.items() for x in ("--env", f"{k}={v}")],
               FIXI + "/sing/py.sif", "/usr/bin/prlimit", f"--as={mem}", f"--cpu={int(timeout)}", "--nproc=6000", "--fsize=50000000", "--core=0", "--", "/usr/bin/env", *[f"{k}={v}" for k, v in e.items()], "/usr/bin/timeout", "-k", "2", str(int(timeout) + 1), *args]
    try: p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout + 5); return p.returncode, p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired as x: return None, (x.stdout or b"").decode(errors="replace")
def pytest(work, top, targets, timeout=120, seed=0, trace=False, extra=(), dep=None):
    """Run pytest with our plugin; returns {"rec": {nodeid: {"o":..., "fn":[...]}}, ...} or None."""
    o = newdir(); root = os.path.dirname(top)
    try:
        open(o + "/empty.ini", "w").write("[pytest]\nasyncio_mode = auto\n")
        rc, t = box(["/py/bin/python3", "-m", "pytest", "-q", "-p", "fxplug", "-p", "no:cacheprovider", "-c", "/o/empty.ini", "--rootdir", "/w", "--continue-on-collection-errors", "--tb=no", "-W", "ignore", *extra, *targets],
                    work, root, timeout, {"FX_PKG": "/w/" + top + "/", "FX_OUT": "/o/out.json", "FX_TRACE": "1" if trace else "0"}, seed, o, dep=dep)
        try: r = json.load(open(o + "/out.json"))
        except Exception: r = {"rec": {}, "imp": [], "exit": -1}
        r["tail"] = t[-400:]; r["rc"] = rc; return r
    finally: rmdir(o)
def depdir(c):
    """Install a package's dependencies from prebuilt wheels only (nothing is executed); None if it needs none."""
    if not c.get("requires"): return None
    d = f"{FIXI}/data/big/sites/{c['id']}"
    if not os.path.exists(d + "/.ok"):
        os.makedirs(d, exist_ok=True)
        p = subprocess.run(["uv", "pip", "install", "-q", "--only-binary", ":all:", "--python", FIXI + "/testpy/bin/python3", "--target", d, *c["requires"]], capture_output=True, timeout=240, env={**os.environ, "UV_LINK_MODE": "copy"})
        if p.returncode: raise RuntimeError("deps " + p.stderr.decode()[-200:])
        sz = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(d) for f in fs)
        if sz > 200_000_000: shutil.rmtree(d); raise RuntimeError("deps too big")
        # the package itself may be pulled in by a dependency: the sandbox must only ever see our copy
        shutil.rmtree(os.path.join(d, c["name"]), ignore_errors=True); open(d + "/.ok", "w").close()
    return d
