"""Manage direct links from personal skill directories to this checkout."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

from catalog import readCatalog, repo, yaml


sources = repo / "skills"


def destinations(project):
    home = Path.home()
    configured = os.environ.get("CODEX_HOME")
    codex = Path(configured).expanduser() if configured else home / ".codex"
    if not configured and (home / ".codex-openai-2" / "skills").is_dir():
        codex = home / ".codex-openai-2"
    roots = [(codex / "skills").resolve(), (home / ".agents" / "skills").resolve()]
    if project is None:
        return list(dict.fromkeys(roots))

    project = project.expanduser().resolve(strict=True)
    target = project / ".agents" / "skills"
    if (not project.is_dir() or project == home.resolve() or target.resolve() != target
            or target in roots):
        sys.exit(f"试用目录必须是独立的项目目录，不能复用用户级入口 {target}")
    return [target]


def validatedSkills():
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
    catalog = readCatalog()
    missing = set(catalog) ^ {skill.name for skill in skills}
    if missing:
        sys.exit("技能目录和 sources-lock.yaml 不一致 " + ", ".join(sorted(missing)))
    return skills, catalog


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

    for skill in skills:
        if args.linksOnly or not (skill / "package-lock.json").is_file():
            continue
        if not os.path.lexists(skill / "node_modules"):
            print(f"按锁文件恢复 {skill.name} 的 npm 依赖", flush=True)
            if not args.dryRun:
                subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                               cwd=skill, check=True)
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
    for command in [add, remove, check]:
        command.add_argument("--project", type=Path, metavar="DIR",
                             help="只处理指定项目的 .agents/skills 试用入口")
    for command in [add, remove]:
        command.add_argument("--dry-run", action="store_true", dest="dryRun", help="仅预览")
    add.add_argument("--links-only", action="store_true", dest="linksOnly", help="跳过 npm 依赖恢复")
    check.add_argument("--installed", action="store_true", help="一并检查已安装的直接链接")
    args = parser.parse_args()
    roots = destinations(args.project)
    if args.action == "uninstall":
        uninstall(roots, args.dryRun)
        return
    allSkills, catalog = validatedSkills()
    scope = "project" if args.project is not None else "global"
    skills = [skill for skill in allSkills if catalog[skill.name]["install"] == scope]
    if args.action == "install":
        install(skills, roots, args)
        return
    for skill in allSkills:
        print(f"通过 {skill.name} ({catalog[skill.name]['install']})")
    if args.installed:
        links = [root / skill.name for root in roots for skill in skills]
        invalid = [str(link) for link in links if not managed(link)]
        if invalid:
            sys.exit("以下入口未直接链接到本仓库\n" + "\n".join(invalid))
        if scope == "global":
            leaked = [str(root / skill.name) for root in roots for skill in allSkills
                      if skill not in skills and os.path.lexists(root / skill.name)]
            if leaked:
                sys.exit("试用技能出现在全局目录，请核查来源\n" + "\n".join(leaked))
        print(f"已核对 {len(links)} 个直接链接")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
