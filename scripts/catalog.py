"""Read the source pins and installation scopes shared by all commands."""

from pathlib import Path
import re
import sys

try:
    import yaml
except ImportError:
    sys.exit("需要 PyYAML。请在当前 Python 环境运行 python3 -m pip install PyYAML")


repo = Path(__file__).resolve().parents[1]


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
        if not isinstance(entry, dict) or entry.get("install") not in ("global", "project"):
            sys.exit(f"{name} 须指定安装范围 global 或 project")
        mode = entry.get("mode")
        if mode not in ("local", "imported", "snapshot", "external"):
            sys.exit(f"{name} 的来源类型无效")
        if mode in ("snapshot", "external") and not re.fullmatch("[0-9a-f]{40}", str(entry.get("commit", ""))):
            sys.exit(f"{name} 需要锁定完整 Git 提交号")
        if mode == "snapshot" and (entry.get("repository") != "self" or not entry.get("path")
                                   or not re.fullmatch("[0-9a-f]{40}", str(entry.get("tree", "")))):
            sys.exit(f"{name} 缺少原始快照路径或目录对象")
        if mode == "external":
            if not str(entry.get("repository", "")).startswith("https://") or not entry.get("entry"):
                sys.exit(f"{name} 缺少 HTTPS 仓库或技能入口")
            path = Path(entry["entry"])
            if path.is_absolute() or ".." in path.parts or path.name != "SKILL.md":
                sys.exit(f"{name} 的技能入口必须在依赖目录中")
    return entries
