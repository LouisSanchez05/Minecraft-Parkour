"""Read-only runtime diagnostics; works without third-party imports."""

import importlib.metadata
import json
import platform
import shutil
import subprocess
import sys


def inspect_runtime():
    checks = {}
    for name in ("java", "javac"):
        path = shutil.which(name)
        result = {"path": path, "version": "", "ok": False}
        if path:
            try:
                process = subprocess.run([path, "-version"], capture_output=True,
                                         text=True, timeout=15)
                result["version"] = (process.stdout + process.stderr).strip()
                result["ok"] = process.returncode == 0 and "1.8." in result["version"]
            except (OSError, subprocess.TimeoutExpired) as error:
                result["version"] = str(error)
        checks[name] = result
    expected = {"minerl": "0.4.4", "gym": "0.19.0", "numpy": "1.23.5"}
    for name, version in expected.items():
        try:
            actual = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            actual = None
        checks[name] = {"version": actual, "expected": version, "ok": actual == version}
    checks["python"] = {"version": platform.python_version(),
                        "ok": sys.version_info[:2] == (3, 8)}
    checks["platform"] = {"name": platform.system(), "ok": platform.system() == "Linux"}
    checks["xvfb-run"] = {"path": shutil.which("xvfb-run"),
                          "ok": shutil.which("xvfb-run") is not None}
    return {"ready": all(item["ok"] for item in checks.values()), "checks": checks,
            "note": "Version checks only; run smoke to verify Minecraft actually works."}


def main():
    report = inspect_runtime()
    print(json.dumps(report, indent=2))
    return 0 if report["ready"] else 1

