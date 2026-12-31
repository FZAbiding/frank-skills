"""Run real OCR delegate commands against a throwaway, offline Git project."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

scope = Path(__file__).resolve().parents[1] / "skills/frank-code-review/scripts/scope.py"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def preview(*args):
    data = json.loads(subprocess.check_output([sys.executable, scope, "--repo", root, *args]))
    report = data["preview"]
    files = {entry["path"] for entry in report["reviewable_files"]}
    rules = {name for batch in data["rule-batches"] for group in batch["groups"] for name in group["files"]}
    assert rules == files
    return report["mode"], files


with TemporaryDirectory(prefix="frank-review-") as folder:
    root = Path(folder)
    git("init", "-q", "-b", "main")
    git("config", "user.name", "Local Test")
    git("config", "user.email", "test@example.invalid")
    source = root / "convert.py"
    source.write_text("def toMeters(mm):\n    return mm / 1000\n")
    git("add", "convert.py")
    git("commit", "-qm", "baseline")
    base = git("rev-parse", "HEAD")
    source.write_text("def toMeters(mm):\n    return mm / 100\n")
    git("commit", "-qam", "sample change")
    (root / "with space.py").write_text("scale = 1000\n")
    git("add", "with space.py")
    (root / "local.py").write_text("unit = 'mm'\n")
    before = git("status", "--porcelain")
    assert preview() == ("workspace", {"with space.py", "local.py"})
    assert preview("--from", base) == ("range", {"convert.py"})
    assert preview("--commit", "HEAD") == ("commit", {"convert.py"})
    assert preview("--from", "HEAD") == ("range", set())
    for bad in (["--to", "HEAD"], ["--commit", "missing-ref"], ["--commit", "HEAD", "--from", base]):
        assert subprocess.run([sys.executable, scope, "--repo", root, *bad], capture_output=True).returncode
    assert git("status", "--porcelain") == before
print("通过 OCR 工作区、提交、区间、空差异、参数冲突和暂存区保护测试")
