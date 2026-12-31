"""Compare local pinned sources and restore one into an isolated, offline HOME."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml


repo = Path(__file__).resolve().parents[1]
catalog = yaml.safe_load((repo / "sources-lock.yaml").read_text())
command = [sys.executable, repo / "scripts/upstream.py"]
pcb = repo / "skills/frank-pcb/scripts/lookup.py"


def run(args, env=None, fail=False):
    result = subprocess.run(args, env=env, capture_output=True, text=True)
    if (result.returncode != 0) != fail:
        raise AssertionError((result.returncode, result.stderr))
    return result.stdout.strip()


def checkTree(commit, path, expected):
    ref = f"{commit}:{path}"
    actual = run(["git", "-C", repo, "rev-parse", "--verify", ref])
    assert actual == expected, f"{ref} 的目录对象为 {actual}，登记值为 {expected}"


for name, spec in catalog.items():
    if spec["mode"] == "external":
        base = Path(run([*command, name]))
        assert run(["git", "-C", base, "rev-parse", "HEAD"]) == spec["commit"]
        assert (base / spec["entry"]).is_file()
        if "native-entry" in spec:
            assert (base / spec["native-entry"]).is_file()
    elif spec["mode"] == "imported":
        checkTree(spec["import-commit"], f"skills/{name}", spec["import-tree"])
    elif spec["mode"] == "snapshot":
        checkTree(spec["commit"], spec["path"], spec["tree"])
        if "copy-commit" in spec:
            checkTree(spec["copy-commit"], f"skills/{name}", spec["tree"])

legacy = catalog["frank-visual-explainer"]
docs = catalog["frank-docs"]
manifest = json.loads(run(["git", "-C", repo, "show", legacy["import-tree"] + ":.claude-plugin/plugin.json"]))
assert manifest["repository"] == legacy["repository"].removesuffix(".git")
assert manifest["license"] == legacy["license"] == docs["license"]
assert "v" + manifest["version"] == legacy["upstream-tag"]
assert legacy["fork-repository"] == "https://github.com/FZAbiding/frank-visual-explainer.git"
assert docs["path"] == "skills/frank-visual-explainer"
assert "copy-commit" in docs
assert docs["tree"] == legacy["import-tree"]

origin = Path(run([*command, "frank-pcb"]))
with TemporaryDirectory(prefix="frank-offline-") as folder:
    env = dict(os.environ, HOME=folder, GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1")
    check = [*command, "frank-pcb"]
    restore = [*check, "--restore", "--from", origin]
    run(check, env, fail=True)
    base = Path(run(restore, env))
    assert base.is_relative_to(Path(folder)) and base != origin
    assert run(restore, env) == str(base)
    for method in ("PCB_Net.getAllNets", "DMT_SelectControl.getCurrentDocumentInfo",
                   "PCB_Drc.checkDetailed", "PCB_Drc.getDrcResult"):
        answer = run([sys.executable, pcb, method], env)
        assert "function " + method.split(".")[1] + "(" in answer and "Promise" in answer
    run([sys.executable, pcb, "PCB_Drc.missingMethod"], env, fail=True)
    entry = base / "SKILL.md"
    entry.write_text("preserve my local edit")
    run(restore, env, fail=True)
    assert entry.read_text() == "preserve my local edit"
    run(["git", "-C", base, "add", "SKILL.md"], env)
    run(["git", "-C", base, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
         "commit", "-qm", "local change"], env)
    run(check, env, fail=True)
print("导入来源、派生快照、外部提交、离线检出、API 签名、本地修改和版本漂移保护通过")
