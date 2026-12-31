"""Manage direct links from personal skill directories to this checkout."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


sources = Path(__file__).resolve().parents[1] / "skills"


def destinations():
    home = Path.home()
    configured = os.environ.get("CODEX_HOME")
    codex = Path(configured).expanduser() if configured else home / ".codex"
    if not configured and (home / ".codex-openai-2" / "skills").is_dir():
        codex = home / ".codex-openai-2"
    roots = [(codex / "skills").resolve(), (home / ".agents" / "skills").resolve()]
    return list(dict.fromkeys(roots))


def validatedSkills():
    try:
        import yaml
    except ImportError:
        sys.exit("需要 PyYAML。请在当前 Python 环境运行 python3 -m pip install PyYAML")

    skills = sorted(p for p in sources.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not skills:
        sys.exit(f"没有找到技能目录 {sources}")
    for skill in skills:
        entry = skill / "SKILL.md"
        if skill.is_symlink() or entry.is_symlink() or not entry.is_file():
            sys.exit(f"技能目录和 SKILL.md 应为仓库中的实际文件夹和文件，检查 {entry}")
        if not re.fullmatch(r"frank-[a-z0-9]+(?:-[a-z0-9]+)*", skill.name) or len(skill.name) > 64:
            sys.exit(f"技能目录名称无效 {skill.name}")
        content = entry.read_text(encoding="utf-8")
        parts = re.fullmatch(r"---\n(.*?)\n---\n(.+)", content, re.DOTALL)
        if not parts or not parts[2].strip():
            sys.exit(f"缺少 YAML 文件头或正文 {entry}")
        try:
            info = yaml.safe_load(parts[1])
        except yaml.YAMLError as error:
            sys.exit(f"{entry} YAML 解析失败\n{error}")
        if not isinstance(info, dict) or info.get("name") != skill.name:
            sys.exit(f"name 应与目录名一致 {entry}")
        desc = info.get("description")
        if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024 or re.search("[<>]", desc):
            sys.exit(f"description 无效 {entry}")
        if "[TODO:" in content:
            sys.exit(f"存在未完成的模板 {entry}")
    return skills


def managed(link):
    # A link via a different checkout or another symlink belongs to its creator.
    return link.is_symlink() and os.readlink(link) == str(sources / link.name)


def install(skills, roots, args):
    missing = []
    conflicts = []
    for root in roots:
        for skill in skills:
            link = root / skill.name
            if managed(link):
                continue
            if link.is_symlink() or link.exists():
                conflicts.append(str(link))
            else:
                missing.append(link)
    if conflicts:
        sys.exit("以下同名入口已存在，未修改任何链接\n" + "\n".join(conflicts))

    visual = sources / "frank-visual-explainer"
    modules = visual / "node_modules"
    if not args.linksOnly and visual in skills and not os.path.lexists(modules):
        print("按锁文件恢复文档技能的 Playwright 依赖", flush=True)
        if not args.dryRun:
            subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                           cwd=visual, check=True)
    if args.dryRun:
        for link in missing:
            print(f"计划创建 {link} -> {sources / link.name}")
        print(f"待创建 {len(missing)} 个链接")
        return

    created = []
    try:
        for link in missing:
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(sources / link.name, target_is_directory=True)
            created.append(link)
    except (OSError, KeyboardInterrupt):
        for link in reversed(created):
            if managed(link):
                link.unlink()
        raise
    print(f"已安装 {len(skills)} 个技能，新建 {len(created)} 个链接")
    for root in roots:
        print(root)


def uninstall(roots, dryRun):
    # Include orphaned links after a skill was removed from the checkout.
    count = 0
    for root in roots:
        for link in sorted(root.glob("frank-*")):
            if managed(link):
                print(f"{'计划解除' if dryRun else '解除'} {link}")
                if not dryRun:
                    link.unlink()
                count += 1
    print(f"共 {count} 个本仓库链接")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    add = commands.add_parser("install")
    remove = commands.add_parser("uninstall")
    check = commands.add_parser("validate")
    for command in [add, remove]:
        command.add_argument("--dry-run", action="store_true", dest="dryRun", help="仅预览")
    add.add_argument("--links-only", action="store_true", dest="linksOnly", help="跳过 npm 依赖恢复")
    check.add_argument("--installed", action="store_true", help="一并检查已安装的直接链接")
    args = parser.parse_args()
    roots = destinations()
    if args.action == "uninstall":
        uninstall(roots, args.dryRun)
        return
    skills = validatedSkills()
    if args.action == "install":
        install(skills, roots, args)
        return
    for skill in skills:
        print(f"通过 {skill.name}")
    if args.installed:
        links = [root / skill.name for root in roots for skill in skills]
        invalid = [str(link) for link in links if not managed(link)]
        if invalid:
            sys.exit("以下入口未直接链接到本仓库\n" + "\n".join(invalid))
        print(f"已核对 {len(links)} 个直接链接")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
