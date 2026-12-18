import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib import box as B
d = B.newdir(); print(B.backend(), B.box(["/py/bin/python3", "-c", "import os,time,datetime as D,zoneinfo as Z;print(D.datetime(2000,1,1,tzinfo=Z.ZoneInfo('UTC')).utcoffset());print(os.environ.get('TZ'),time.tzname,time.timezone,D.datetime.fromtimestamp(946684800),os.path.exists('/usr/share/zoneinfo/UTC'),os.path.realpath('/etc/localtime'));print({k:v for k,v in os.environ.items() if k in('TZ','HOME','LANG','PATH','PYTHONHASHSEED')})"], d, timeout=20)); B.rmdir(d)
