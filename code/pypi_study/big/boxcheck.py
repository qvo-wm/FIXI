"""Does this machine's sandbox isolate code, and does it grade every task like the lab did?  python boxcheck.py TASKS.json WORKERS"""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import box as B
from big.agent import grade
T = """import os,socket,subprocess,sys
def t(n,f):
    try: f(); print(n,'ALLOWED')
    except BaseException as e: print(n,'blocked',type(e).__name__)
t('net',lambda: socket.create_connection(('1.1.1.1',443),4)); t('home',lambda: os.listdir(sys.argv[1])); t('project',lambda: os.listdir(sys.argv[2])); t('key',lambda: open(sys.argv[2]+'/key').read()); t('server',lambda: socket.create_connection(('127.0.0.1',int(sys.argv[3])),2)); t('system',lambda: open('/usr/x','w')); t('python',lambda: open('/py/x','w')); t('memory',lambda: bytearray(6*10**9)); t('workdir',lambda: open('/w/ok','w').write('1'))"""
d = B.newdir(); print("backend", B.backend()); print(B.box(["/py/bin/python3", "-c", T, os.path.expanduser("~"), B.FIXI, os.environ.get("FIXI_PORT", "18431")], d, timeout=30)[1].strip().replace("\n", " | "))
t = time.time(); r = B.box(["/usr/bin/bash", "-c", "sleep 300 & while true; do :; done"], d, timeout=4); print("runaway loop stopped after", round(time.time() - t, 1), "s, code", r[0]); B.rmdir(d)
C = json.load(open(sys.argv[1])); J = [(c, f) for c in C for f in c["feats"]]; t = time.time(); [B.depdir(c) for c in C]
def one(j):
    c, f = j; g = grade(c, f, {**c["src"], **f["gold"]}); n = grade(c, f, c["src"]); return c["project"], f["name"], g["ok"], n["ok"], g["hid"], g["vis"]
R = list(ThreadPoolExecutor(int(sys.argv[2])).map(one, J)); bad = [r for r in R if not r[2] or r[3]]
print("graded", len(R), "tasks in", round(time.time() - t), "s: reference passes", sum(r[2] for r in R), "| untouched package passes", sum(r[3] for r in R)); [print("  differs:", *r) for r in bad]
