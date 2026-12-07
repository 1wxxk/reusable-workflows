"""Keep independent Java fixtures distinct during repository-wide CodeQL scans."""
import re
from pathlib import Path

root = Path(__file__).resolve().parent
for stack in ("gradle", "maven"):
    files = sorted((root / stack).glob("src/*/java/**/*.java"))
    assert files, f"No Java fixture sources for {stack}"
    for path in files:
        match = re.search(r"^\s*package\s+([\w.]+)\s*;", path.read_text(encoding="utf-8"), re.M)
        assert match and (match[1] == f"example.{stack}" or match[1].startswith(f"example.{stack}.")), f"Invalid fixture namespace: {path}"
print("Java fixture namespaces OK")
