"""Show why visible tests differ on this machine.  python boxdiff.py TASKS.json PROJECT..."""
import sys, os, json, re, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib import box as B
for c in json.load(open(sys.argv[1])):
    if c["project"] not in sys.argv[2:]: continue
    d = B.newdir(); B.write({**c["other"], **c["vis"], **c["src"]}, d); vt = [p for p in c["vis"] if not p.endswith(("conftest.py", "__init__.py"))]
    rc, o = B.box(["/py/bin/python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "/dev/null", "--rootdir", "/w", "--tb=line", "-W", "ignore", *vt], d, os.path.dirname(c["top"]), 100, dep=B.depdir(c)); B.rmdir(d)
    print("==", c["project"], o.strip().splitlines()[-1][:150]); [print("  ", n, l) for l, n in collections.Counter(re.sub(r"0x\w+|/w/\S+:\d+: ", "", l)[:190] for l in o.splitlines() if re.search(r"Error|Exception", l) and not l.startswith(("FAILED", "ERROR"))).most_common(4)]
