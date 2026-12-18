"""pytest plugin (runs inside the sandbox): for each test, its outcome and which package functions it executed."""
import sys, os, json, pytest
ROOT, OUT = os.environ["FX_PKG"], os.environ.get("FX_OUT"); W = "/w/"; mon = sys.monitoring; cur = set(); rec = {}; imp = []
errs = []
def cb(code, off):
    f = code.co_filename
    if f.startswith(ROOT): cur.add((f[len(W):], code.co_qualname, code.co_firstlineno))
    return mon.DISABLE
TRACE = os.environ.get("FX_TRACE") == "1"
if TRACE: mon.use_tool_id(3, "fixi"); mon.register_callback(3, mon.events.PY_START, cb); mon.set_events(3, mon.events.PY_START)
def pytest_collection_finish(session): imp.extend(sorted(cur))
@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    cur.clear()
    if TRACE: mon.restart_events()
    yield
    rec.setdefault(item.nodeid, {})["fn"] = sorted(cur)
def pytest_runtest_logreport(report):
    r = rec.setdefault(report.nodeid, {})
    if report.outcome == "failed": r["o"] = "failed"
    elif report.when == "call" and r.get("o") != "failed": r["o"] = "passed" if report.passed and not hasattr(report, "wasxfail") else "skipped"
def pytest_collectreport(report):
    if report.failed: errs.append(str(report.longrepr).strip().splitlines()[-1][:160])
def pytest_sessionfinish(session, exitstatus):
    if TRACE: mon.set_events(3, 0); mon.register_callback(3, mon.events.PY_START, None); mon.free_tool_id(3)
    if OUT: json.dump({"rec": rec, "imp": imp, "exit": int(exitstatus), "errs": errs[:20]}, open(OUT, "w"))
