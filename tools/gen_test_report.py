"""Run pytest and write docs/test_results.md (execution results + requirement traceability evidence)."""
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
xml_path = ROOT / "junit.xml"
proc = subprocess.run([sys.executable, "-m", "pytest", "--cov=app", "--cov-report=term", f"--junitxml={xml_path}"],
                      cwd=ROOT, capture_output=True, text=True)
cov = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", proc.stdout)
root = ET.parse(xml_path).getroot()
rows, counts = [], {"passed": 0, "failed": 0, "skipped": 0}
for case in root.iter("testcase"):
    name = case.get("name").split("[")[0]
    m = re.match(r"test_((?:ut|it)_[a-z]+_\d+)_", name)
    tid = m.group(1).upper().replace("_", "-") if m else name
    status = "FAIL" if case.find("failure") is not None or case.find("error") is not None else \
        "SKIP" if case.find("skipped") is not None else "PASS"
    counts["passed" if status == "PASS" else "failed" if status == "FAIL" else "skipped"] += 1
    rows.append((tid, case.get("classname").replace("tests.", ""), case.get("name"), status))
seen, out = set(), []
for tid, cls, name, status in rows:
    out.append(f"| {tid} | `{cls.split('.')[-1]}` | `{name}` | {status} |")
text = [f"# Test execution results", "",
        f"Executed: {datetime.now():%Y-%m-%d %H:%M} &nbsp; Command: `pytest --cov=app`", "",
        f"**Total:** {sum(counts.values())} &nbsp; **Passed:** {counts['passed']} &nbsp; **Failed:** {counts['failed']} "
        f"&nbsp; **Skipped:** {counts['skipped']} &nbsp; **Line coverage (app/):** {cov.group(1) + '%' if cov else 'n/a'}", "",
        "| Test ID | Module | Test function (parametrised cases are listed individually) | Result |", "|---|---|---|---|", *out]
(ROOT / "docs" / "test_results.md").write_text("\n".join(text) + "\n", encoding="utf-8")
print("\n".join(text[:5]))
sys.exit(proc.returncode)
