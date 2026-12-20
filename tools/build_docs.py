"""Assemble docs/STS.md (adds generated results) and convert SRS/SDS/STS to Word (.docx) with pandoc."""
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "docs"
results = (D / "test_results.md").read_text(encoding="utf-8").split("\n", 2)[2]   # drop the H1 line
(D / "STS.md").write_text((D / "parts" / "STS_head.md").read_text(encoding="utf-8") + (D / "parts" / "STS_tail.md").read_text(encoding="utf-8")
                          + results.replace("\n# ", "\n## ") + (D / "parts" / "STS_end.md").read_text(encoding="utf-8"), encoding="utf-8")
for name in ("SRS", "SDS", "STS"):
    subprocess.run(["pandoc", f"{name}.md", "-o", f"{name}.docx", "--resource-path=.", "--toc", "--toc-depth=2"], cwd=D, check=True)
print("built", [p.name for p in sorted(D.glob("*.docx"))])
