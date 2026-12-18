import subprocess
import sys

SCRIPT = """
import importlib, pkgutil, sys
import last_seen.core as core
for info in pkgutil.walk_packages(core.__path__, "last_seen.core."):
    importlib.import_module(info.name)
assert "pygame" not in sys.modules, "a core module imported pygame"
print("ok")
"""


def test_core_is_pygame_free():
    out = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "ok"
