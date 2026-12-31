"""Read the source pins and installation scopes shared by all commands."""

from pathlib import Path
import re
import sys

try:
    import yaml
except ImportError:
    sys.exit("需要 PyYAML。请在当前 Python 环境运行 python3 -m pip install PyYAML")


repo = Path(__file__).resolve().parents[1]


def checkObjects(name, entry, *keys):
    for key in keys:
        value = entry.get(key)
        if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{40}", value):
            sys.exit(f"{name} 的 {key} 需要完整的 Git 对象 ID")


def readCatalog():
    try:
        entries = yaml.safe_load((repo / "sources-lock.yaml").read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        sys.exit(f"sources-lock.yaml 解析失败\n{error}")
    if not isinstance(entries, dict) or not entries:
        sys.exit("sources-lock.yaml 应按技能名登记来源和安装范围")
    for name, entry in entries.items():
        if not isinstance(name, str) or not re.fullmatch(r"frank-[a-z0-9]+(?:-[a-z0-9]+)*", name):
            sys.exit(f"无效的技能名 {name}")
        if not isinstance(entry, dict) or entry.get("install") not in ("frozen", "project"):
            sys.exit(f"{name} 须指定安装范围 frozen 或 project")
        mode = entry.get("mode")
        if mode not in ("local", "imported", "snapshot", "external"):
            sys.exit(f"{name} 的来源类型无效")
        if mode == "imported":
            if not str(entry.get("repository", "")).startswith("https://") or not entry.get("path"):
                sys.exit(f"{name} 缺少上游 HTTPS 仓库或导入路径")
            checkObjects(name, entry, "import-commit", "import-tree")
            if "upstream-tag" in entry or "upstream-tag-commit" in entry:
                if not entry.get("upstream-tag"):
                    sys.exit(f"{name} 缺少上游标签")
                checkObjects(name, entry, "upstream-tag-commit")
            if "fork-repository" in entry or "fork-reference-commit" in entry:
                fork = str(entry.get("fork-repository", "")).rstrip("/").removesuffix(".git")
                upstream = entry["repository"].rstrip("/").removesuffix(".git")
                if not fork.startswith("https://") or fork == upstream:
                    sys.exit(f"{name} 需要与原作者仓库分开登记 Fork 的 HTTPS 地址")
                checkObjects(name, entry, "fork-reference-commit")
        if mode == "snapshot":
            if entry.get("repository") != "self" or not entry.get("path"):
                sys.exit(f"{name} 缺少本仓库的原始快照路径")
            checkObjects(name, entry, "commit", "tree")
            if "copy-commit" in entry:
                checkObjects(name, entry, "copy-commit")
        if mode == "external":
            checkObjects(name, entry, "commit")
            if not str(entry.get("repository", "")).startswith("https://") or not entry.get("entry"):
                sys.exit(f"{name} 缺少 HTTPS 仓库或技能入口")
            path = Path(entry["entry"])
            if path.is_absolute() or ".." in path.parts or path.name != "SKILL.md":
                sys.exit(f"{name} 的技能入口必须在依赖目录中")
    return entries
