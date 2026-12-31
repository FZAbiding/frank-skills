"""Resolve a pinned, clean checkout outside every skills search directory."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from catalog import readCatalog


def git(folder, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", folder, *args],
                                   text=True, timeout=150).strip()


def verify(folder, spec):
    if folder.is_symlink() or Path(git(folder, "rev-parse", "--show-toplevel")) != folder.resolve():
        sys.exit(f"上游目录不是独立工作树 {folder}")
    if git(folder, "rev-parse", "HEAD") != spec["commit"]:
        sys.exit(f"上游版本不匹配，保留原目录 {folder}")
    if git(folder, "status", "--porcelain", "--untracked-files=normal"):
        sys.exit(f"上游工作树有修改，保留原目录 {folder}")
    entry = folder / spec["entry"]
    if not entry.is_file() or not entry.resolve().is_relative_to(folder.resolve()):
        sys.exit(f"缺少已锁定的技能入口 {entry}")


def resolve(name, restore=False, local=None):
    spec = readCatalog().get(name, {})
    if spec.get("mode") != "external":
        sys.exit(f"{name} 没有外部依赖登记")
    commit = spec["commit"]
    folder = Path.home() / ".local" / "share" / "frank-skills" / "sources" / name / commit
    if not os.path.lexists(folder):
        if not restore:
            sys.exit(f"缺少锁定依赖，请运行 python3 scripts/upstream.py {name} --restore")
        source = local.expanduser().resolve(strict=True) if local else spec["repository"]
        folder.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=folder.parent) as scratch:
            staging = Path(scratch) / "source"
            staging.mkdir()
            git(staging, "init", "-q")
            git(staging, "remote", "add", "origin", spec["repository"])
            git(staging, "fetch", "-q", "--depth=1", "--no-tags", str(source), commit)
            git(staging, "checkout", "-q", "--detach", commit)
            verify(staging, spec)
            staging.rename(folder)
    verify(folder, spec)
    return folder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill")
    parser.add_argument("--restore", action="store_true", help="缺失时恢复，不修改已有检出")
    parser.add_argument("--from", dest="local", type=Path, help="使用已有的本机 Git 仓库作为来源")
    args = parser.parse_args()
    if args.local and not args.restore:
        parser.error("--from 需要 --restore")
    try:
        print(resolve(args.skill, args.restore, args.local))
    except (OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
