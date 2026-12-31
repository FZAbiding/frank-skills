"""Exercise project trials, approval, promotion and rollback with a disposable HOME."""

import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def exercise(folder):
    home = folder / "临时 用户"
    project = folder / "试用 项目"
    project.mkdir()
    work = folder / "frank skills"
    repo = Path(__file__).resolve().parents[1]
    env = dict(os.environ, HOME=str(home), CODEX_HOME=str(home / ".codex-openai-2"),
               GIT_CONFIG_NOSYSTEM="1")
    for name in ("scripts", "skills"):
        shutil.copytree(repo / name, work / name, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
    shutil.copy2(repo / "sources-lock.yaml", work)
    name = "frank-git"
    urls = [home / profile / "skills" / name for profile in (".codex", ".codex-openai-1", ".codex-openai-2")]
    shared = home / ".agents/skills"
    pilot = project / ".agents/skills"
    link = pilot / name
    source = work / "skills" / name
    args = ["--project", str(project), name]

    def run(action, *options, success=True):
        script = work / "scripts" / f"{action}.sh"
        result = subprocess.run(["bash", script, *options], cwd=folder, env=env,
                                capture_output=True, text=True)
        if (result.returncode == 0) != success:
            raise AssertionError(f"{action} {options}\n{result.stdout}\n{result.stderr}")

    def git(*options):
        subprocess.run(["git", *options], cwd=work, env=env, check=True, capture_output=True)

    run("validate")
    run("install", success=False)
    run("uninstall", success=False)
    run("install", "--project", str(project), success=False)
    run("install", *args, "--dry-run")
    assert not home.exists() and not pilot.exists()
    shared.mkdir(parents=True)
    run("install", "--project", str(home), name, success=False)
    run("install", "--project", str(work), name, success=False)
    (project / ".agents").symlink_to(shared.parent)
    run("install", *args, success=False)
    run("uninstall", *args, success=False)
    (project / ".agents").unlink()
    link.mkdir(parents=True)
    run("install", *args, success=False)
    link.rmdir()
    link.symlink_to(folder / "gone")
    run("install", "--project", str(project), "frank-pcb", name, success=False)
    run("uninstall", *args)
    assert link.is_symlink() and not (pilot / "frank-pcb").is_symlink()
    link.unlink()
    for repeat in range(2):
        run("install", *args)
    run("validate", "--installed", "--project", str(project))
    assert link.samefile(source) and list(pilot.iterdir()) == [link]
    assert not any(os.path.lexists(path) for path in urls) and not list(shared.iterdir())
    run("uninstall", *args, "--dry-run")
    assert link.is_symlink()
    run("uninstall", *args)
    assert not link.is_symlink() and source.is_dir()
    run("validate", "--project", str(project), success=False)

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Local Test")
    git("config", "user.email", "test@example.invalid")
    git("add", "--", "scripts", "skills", "sources-lock.yaml")
    git("commit", "-qm", "test fixture")
    tag = "frank-git/v1.0.0"
    git("tag", "-a", tag, "-m", "test release")
    release = [name, "--tag", tag]
    run("release", name, "--tag", "main", "--approved", success=False)
    run("release", name, "--tag", "frank-git/v1.0.0-rc.1", "--approved", success=False)
    run("release", *release)
    assert not any(os.path.lexists(path) for path in urls)
    urls[-1].mkdir(parents=True)
    run("release", *release, "--approved", success=False)
    assert not urls[0].exists() and urls[-1].is_dir()
    urls[-1].rmdir()
    original = (source / "SKILL.md").read_bytes()
    (source / "SKILL.md").write_bytes(original + b"\nsecond version\n")
    run("release", *release, "--approved")
    first = urls[0].resolve(strict=True)
    assert all(p.samefile(first) for p in urls) and not first.samefile(source)
    assert (first / "SKILL.md").read_bytes() == original
    assert not list(shared.iterdir())
    git("commit", "-qam", "second version")
    git("tag", "-a", "frank-git/v1.1.0", "-m", "test upgrade")
    run("release", name, "--tag", "frank-git/v1.1.0", "--approved")
    assert all((p / "SKILL.md").read_bytes() == original + b"\nsecond version\n" for p in urls)
    run("release", *release, "--approved")
    assert all(p.samefile(first) for p in urls)
    run("validate", "--installed")
    (shared / name).symlink_to(source)
    run("validate", "--installed", success=False)
    (source / "SKILL.md").write_text("---\nname: wrong\ndescription: bad\n---\ntext")
    run("validate", success=False)


with TemporaryDirectory(prefix="frank-install-") as temp:
    exercise(Path(temp))
print("通过项目隔离、冲突保护、预览、三环境固定版本发布、升级和回退测试")
