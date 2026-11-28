"""Fallback runner for machines without pytest: python tests/run_without_pytest.py"""
import importlib.util, os, sys, traceback
spec = importlib.util.spec_from_file_location("t", os.path.join(os.path.dirname(__file__), "test_engine.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
fails = 0
for name in sorted(dir(m)):
    if name.startswith("test_"):
        try:
            getattr(m, name)(); print("PASS", name)
        except Exception:
            fails += 1; print("FAIL", name); traceback.print_exc()
print("failures:", fails); sys.exit(1 if fails else 0)
