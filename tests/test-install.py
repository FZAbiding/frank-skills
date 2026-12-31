"""Exercise the public scripts without touching the user's skill folders."""

import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def exercise(folder):
    home = folder / "临时 用户"
    workspace = folder / "frank skills"
    repo = Path(__file__).resolve().parents[1]
    shutil.copytree(repo / "scripts", workspace / "scripts")
    shutil.copytree(repo / "skills", workspace / "skills", ignore=shutil.ignore_patterns("node_modules"))
    shutil.copy2(repo / "sources-lock.yaml", workspace)
    codex = home / "custom-codex" / "skills"
    agents = home / ".agents" / "skills"
    env = dict(os.environ, HOME=str(home), CODEX_HOME=str(codex.parent))
    skills = sorted(p for p in (workspace / "skills").glob("frank-*") if p.name != "frank-docs")
    links = [root / item.name for root in [codex, agents] for item in skills]

    def run(action, *options, success=True):
        script = workspace / "scripts" / f"{action}.sh"
        result = subprocess.run(["bash", str(script), *options], cwd=folder, env=env,
                                capture_output=True, text=True)
        if (result.returncode == 0) != success:
            raise AssertionError(f"{action} {options}\n{result.stdout}\n{result.stderr}")

    run("validate")
    run("validate", "--installed", success=False)
    run("install", "--dry-run")
    assert not home.exists()
    agents.mkdir(parents=True)
    conflict = agents / skills[-1].name
    conflict.mkdir()
    run("install", "--links-only", success=False)
    assert conflict.is_dir() and not codex.exists()
    conflict.rmdir()
    conflict.symlink_to(folder / "absent")
    run("install", "--links-only", success=False)
    assert conflict.is_symlink() and not codex.exists()
    conflict.unlink()

    run("install", "--links-only")
    run("install", "--links-only")
    run("validate", "--installed")
    run("uninstall", "--dry-run")
    for link in links:
        assert link.is_symlink() and os.readlink(link) == str(workspace / "skills" / link.name)
    assert not (workspace / "skills" / "frank-visual-explainer" / "node_modules").exists()

    # Project trials must stay isolated during both install and rollback.
    project = folder / "project"
    project.mkdir()
    trial = project / ".agents" / "skills" / "frank-docs"
    run("install", "--project", str(project), "--dry-run")
    assert not trial.parent.exists()
    run("install", "--project", str(home), "--links-only", success=False)
    (project / ".agents").symlink_to(agents.parent)
    run("install", "--project", str(project), "--links-only", success=False)
    run("uninstall", "--project", str(project), success=False)
    (project / ".agents").unlink()
    for repeat in range(2):
        run("install", "--project", str(project), "--links-only")
    run("validate", "--installed", "--project", str(project))
    assert trial.samefile(workspace / "skills" / "frank-docs")
    assert list(trial.parent.iterdir()) == [trial]
    assert all(not os.path.lexists(root / "frank-docs") for root in [agents, codex])
    run("uninstall", "--project", str(project))
    assert not trial.is_symlink()
    run("validate", "--installed")
    run("validate", "--installed", "--project", str(project), success=False)

    # Replace a link with a foreign link that eventually resolves to the same source.
    conflict.unlink()
    conflict.symlink_to(codex / conflict.name)
    unrelated = agents / "frank-other"
    unrelated.write_text("keep")
    run("validate", "--installed", success=False)
    run("uninstall")
    run("uninstall")
    assert unrelated.read_text() == "keep" and conflict.is_symlink()
    assert not any(os.path.lexists(link) for link in links if link != conflict)
    assert all((item / "SKILL.md").is_file() for item in skills)

    conflict.unlink()
    env.pop("CODEX_HOME")
    run("install", "--links-only")
    assert (home / ".codex" / "skills" / skills[0].name).is_symlink()
    run("uninstall")
    special = home / ".codex-openai-2" / "skills"
    special.mkdir(parents=True)
    run("install", "--links-only")
    assert (special / skills[0].name).is_symlink()
    run("uninstall")

    entry = skills[0] / "SKILL.md"
    entry.write_text(entry.read_text().replace(f"name: {skills[0].name}", "name: wrong", 1))
    run("validate", success=False)
    run("install", "--links-only", success=False)
    assert not any(os.path.lexists(link) for link in links)


with TemporaryDirectory(prefix="frank-skills-") as temp:
    exercise(Path(temp))
print("临时目录中的安装、冲突保护、校验和卸载测试通过")
