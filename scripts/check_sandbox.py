import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib.sandbox import run
F = {"m.py": "def f(x):\n    if x:\n        return {x, 'b', 'a'}\n    return object()\n"}
C = {
 "normal": ("import m\ndef probe_1(): return m.f('c')\ndef probe_2(): return m.f(0)\ndef probe_3(): return [1.0, None, (2,)]\ndef probe_4(): raise KeyError('x')", {}),
 "net": ("import urllib.request\ndef probe_1(): urllib.request.urlopen('http://1.1.1.1', timeout=3)", {}),
 "home": ("import os\ndef probe_1(): return [os.path.exists(p) for p in ('/home/qvo','/scratch','/home')]", {}),
 "write": ("def probe_1(): open('/w/pkg/m.py','w')\ndef probe_2(): open('/usr/x','w')", {}),
 "loop": ("def probe_1():\n    while True: pass", {"timeout": 3}),
 "mem": ("def probe_1(): return len(bytearray(4*10**9))", {}),
 "fork": ("import os\ndef probe_1():\n    n = 0\n    try:\n        while n < 200:\n            if os.fork() == 0: os.kill(os.getpid(), 19)\n            n += 1\n    except OSError: pass\n    return n", {}),
 "env": ("import os\ndef probe_1(): return sorted(os.environ)", {}),
 "procs": ("import os\ndef probe_1(): return len([p for p in os.listdir('/proc') if p.isdigit()]) < 6", {}),
}
t = time.time()
with ThreadPoolExecutor(4) as ex:
    for k, r in zip(C, ex.map(lambda c: run(F, c[0], "probes", **c[1]), C.values())): print(k, str(r)[:260])
a, b = (run(F, C["normal"][0], "probes", seed=s, cov=True) for s in (1, 2)); print("seed-stable", a["res"] == b["res"], "cov", a["lines"])
t = time.time()
with ThreadPoolExecutor(6) as ex: list(ex.map(lambda i: run(F, C["normal"][0], "probes"), range(60)))
print("ms per run (6 workers)", round((time.time() - t) / 60 * 1000))
