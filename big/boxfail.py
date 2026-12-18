"""Print the failing visible tests of one package on this machine.  python boxfail.py TASKS.json PROJECT"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib import box as B
c = next(c for c in json.load(open(sys.argv[1])) if c["project"] == sys.argv[2]); d = B.newdir(); B.write({**c["other"], **c["vis"], **c["src"]}, d)
vt = [p for p in c["vis"] if not p.endswith(("conftest.py", "__init__.py"))]
o = B.box(["/py/bin/python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "/dev/null", "--rootdir", "/w", "--tb=short", "-W", "ignore", *vt], d, os.path.dirname(c["top"]), 100, dep=B.depdir(c))[1]; B.rmdir(d)
i = o.find("= FAILURES"); print(sys.argv[2], o[i if i >= 0 else -300:][:2500])
