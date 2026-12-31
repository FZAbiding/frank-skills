"""Developer tools. Only the release command can touch a user-level link."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from catalog import readCatalog, repo, yaml


sources = repo / "skills"
home = Path.home().resolve()
releases = home / ".local/share/frank-skills/releases"
profiles = [home / name / "skills" for name in (".codex", ".codex-openai-1", ".codex-openai-2")]
shared = home / ".agents/skills"


def validate(skill):
    entry = skill / "SKILL.md"
    if skill.is_symlink() or entry.is_symlink() or not entry.is_file():
        sys.exit(f"需要真实目录和 SKILL.md 文件 {entry}")
    content = entry.read_text(encoding="utf-8")
    parts = re.fullmatch(r"---\n(.*?)\n---\n(.+)", content, re.DOTALL)
    if not parts or not parts[2].strip():
        sys.exit(f"缺少 YAML 文件头或正文 {entry}")
    try:
        info = yaml.safe_load(parts[1])
    except yaml.YAMLError as error:
        sys.exit(f"{entry} YAML 解析失败\n{error}")
    if not isinstance(info, dict) or info.get("name") != skill.name or len(skill.name) > 64:
        sys.exit(f"name 应与目录名一致且长度不超过 64 {entry}")
    desc = info.get("description")
    if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024 or re.search("[<>]", desc):
        sys.exit(f"description 无效 {entry}")
    if "[TODO:" in content:
        sys.exit(f"存在未完成的模板 {entry}")


def projectRoot(project):
    folder = project.expanduser().resolve(strict=True)
    root = folder / ".agents/skills"
    forbidden = [home, repo, home / ".agents", *(path.parent.resolve() for path in profiles)]
    if (not folder.is_dir() or folder in forbidden or root.resolve() != root
            or root in [path.resolve() for path in [shared, *profiles]]):
        sys.exit(f"请使用独立的试用目录，不能写入主目录、源码目录或用户级入口 {root}")
    return root


def managed(link):
    return link.is_symlink() and os.readlink(link) == str(sources / link.name)


def prepare(skill):
    if (skill / "package-lock.json").is_file() and not os.path.lexists(skill / "node_modules"):
        subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                       cwd=skill, check=True)


def pilot(args, catalog):
    root = projectRoot(args.project)
    names = list(dict.fromkeys(args.skills))
    for name in names:
        if name not in catalog or catalog[name]["install"] != "project":
            sys.exit(f"未登记为试用技能 {name}")
    links = [root / name for name in names]
    if args.action == "uninstall":
        for link in links:
            if managed(link):
                print("解除项目链接", link)
                if not args.dryRun:
                    link.unlink()
        return
    for link in links:
        if os.path.lexists(link) and not managed(link):
            sys.exit(f"已存在其他入口，未修改任何链接 {link}")
    for link in links:
        print("项目试用", link, "->", sources / link.name)
    if args.dryRun:
        return
    if not args.linksOnly:
        for name in names:
            prepare(sources / name)
    created = []
    try:
        root.mkdir(parents=True, exist_ok=True)
        for link in links:
            if not managed(link):
                link.symlink_to(sources / link.name, target_is_directory=True)
                created.append(link)
    except (OSError, KeyboardInterrupt):
        for link in reversed(created):
            if managed(link):
                link.unlink()
        raise


def snapshot(link):
    if not link.is_symlink():
        return False
    target = Path(os.readlink(link))
    base = releases / link.name
    if not target.is_relative_to(base) or target.resolve() != target:
        return False
    parts = target.relative_to(base).parts
    if not parts or not re.fullmatch("[a-f0-9]{40}", parts[0]):
        return False
    legacy = link.name == "frank-visual-explainer" and len(parts) == 1
    return (legacy or parts[1:] == ("skills", link.name)) and (target / "SKILL.md").is_file()


def verifyInstalled(project, catalog):
    count = 0
    for root in [shared, *profiles]:
        for name in catalog:
            link = root / name
            if os.path.lexists(link):
                if not snapshot(link):
                    sys.exit(f"全局存在非发布入口，请核对 {link}")
                count += 1
    print(f"用户级检查通过，发现 {count} 个固定版本入口")
    if project:
        root = projectRoot(project)
        matches = [root / name for name in catalog if os.path.lexists(root / name)]
        if not matches or not all(managed(link) for link in matches):
            sys.exit(f"没有找到本工作树的有效试用入口，或有其他同名链接 {root}")
        print("试用入口核对通过", ", ".join(link.name for link in matches))


def release(args, catalog):
    name, tag = args.skill, args.tag
    if name not in catalog or not re.fullmatch(re.escape(name) + r"/v\d+\.\d+\.\d+", tag):
        sys.exit("需要已登记的技能及其正式标签，例如 frank-docs/v1.0.0")
    ref = f"refs/tags/{tag}"
    commit = subprocess.check_output(["git", "rev-parse", "--verify", ref + "^{commit}"],
                                     cwd=repo, text=True).strip()
    destination = releases / name / commit
    target = destination / "skills" / name
    links = [profile / name for profile in profiles]
    if os.path.lexists(shared / name):
        sys.exit(f"存在共享入口，先单独核对兼容性 {shared / name}")
    for link in links:
        if link.parent.resolve() != link.parent or (os.path.lexists(link) and not snapshot(link)):
            sys.exit(f"保护已有目录或未知链接 {link}")
    print(tag, commit)
    for link in links:
        print(link, "->", target)
    if not args.approved:
        print("仅预览。用户明确认可该版本后才可使用 --approved。")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.resolve() != destination:
        sys.exit("发布目录不能经过软链接")
    if not destination.exists():
        data = subprocess.check_output(["git", "archive", commit, "--", f"skills/{name}",
                                        "scripts", "sources-lock.yaml"], cwd=repo)
        with TemporaryDirectory(dir=destination.parent) as temp:
            folder = Path(temp) / "release"
            folder.mkdir()
            subprocess.run(["tar", "-xf", "-", "-C", folder], input=data, check=True)
            validate(folder / "skills" / name)
            prepare(folder / "skills" / name)
            folder.rename(destination)
    validate(target)
    changed = []
    try:
        for link in links:
            link.parent.mkdir(parents=True, exist_ok=True)
            old = os.readlink(link) if link.is_symlink() else None
            if old == str(target):
                continue
            if old is None:
                link.symlink_to(target)
            else:
                with TemporaryDirectory(dir=link.parent) as temp:
                    pending = Path(temp) / name
                    pending.symlink_to(target)
                    pending.replace(link)
            changed.append((link, old))
    except (OSError, KeyboardInterrupt):
        for link, old in reversed(changed):
            if link.is_symlink() and os.readlink(link) == str(target):
                link.unlink()
                if old:
                    link.symlink_to(old)
        raise


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("install", "uninstall"):
        command = actions.add_parser(action)
        command.add_argument("--project", type=Path, required=True, help="独立试用项目")
        command.add_argument("skills", nargs="+", help="点名试用技能")
        command.add_argument("--dry-run", action="store_true", dest="dryRun")
        if action == "install":
            command.add_argument("--links-only", action="store_true", dest="linksOnly")
    check = actions.add_parser("validate")
    check.add_argument("--installed", action="store_true")
    check.add_argument("--project", type=Path)
    publish = actions.add_parser("release")
    publish.add_argument("skill")
    publish.add_argument("--tag", required=True)
    publish.add_argument("--approved", action="store_true", help="仅在用户明确认可该版本后执行")
    args = parser.parse_args()
    catalog = readCatalog()
    if args.action == "uninstall":
        return pilot(args, catalog)
    names = {p.name for p in sources.iterdir() if p.is_dir() and not p.name.startswith(".")}
    if names != set(catalog):
        sys.exit(f"技能目录与来源清单不一致 {sorted(names ^ set(catalog))}")
    for name in catalog:
        validate(sources / name)
    if args.action == "install":
        pilot(args, catalog)
    elif args.action == "release":
        release(args, catalog)
    else:
        print(f"通过 {len(catalog)} 个技能的入口及来源检查")
        if args.installed or args.project:
            verifyInstalled(args.project, catalog)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
