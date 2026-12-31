# Frank Skills

这里维护 Frank 的个人工作流。每个技能有独立的 `SKILL.md`，本机的两个技能目录通过软链接共用这一份源码。日常只需编辑 [skills](skills/) 下的文件。

## 直接使用

| 技能 | 可以这样说 |
| --- | --- |
| [frank-visual-explainer](skills/frank-visual-explainer/SKILL.md) | Frank，总结这次装配修改，做成带前后对照图的 HTML 报告。 |
| [frank-img](skills/frank-img/SKILL.md) | `$frank-img` 把产品图改成透明背景，保持接插件和线缆原样。 |
| [frank-cad](skills/frank-cad/SKILL.md) | `$frank-cad` 比对这两版 STEP 的安装孔距，列出测量基准和差值。 |
| [frank-pcb](skills/frank-pcb/SKILL.md) | `$frank-pcb` 对照线束表核对 J3 的针脚，标出观察方向。 |
| [frank-git](skills/frank-git/SKILL.md) | `$frank-git` 按目的给当前改动分组，先给提交建议，保留暂存区。 |
| [frank-pr](skills/frank-pr/SKILL.md) | `$frank-pr` 按仓库模板起草 PR，列出验证结果和还没测的部分。 |

文档技能沿用原名，兼容既有的 `$frank-visual-explainer` 约定。本机 Codex 的技能列表将它显示为 `visual-explainer:frank-visual-explainer`。其余五项是首版工作流，实际执行仍需要相应的输入文件、工具和权限。

## 在新机器上安装

从仓库根目录运行。系统需要 Bash、支持软链接的文件系统、Python 3.9+ 和 PyYAML。恢复文档技能的浏览器检查依赖还需要 Node.js 18+ 和 npm。

```bash
bash scripts/install.sh
bash scripts/validate.sh --installed
```

- 缺少 PyYAML 时，在可用的 Python 环境运行 `python3 -m pip install PyYAML`。
- 安装器使用 `$CODEX_HOME/skills` 和 `~/.agents/skills`。未设置 `CODEX_HOME` 时优先沿用已有的 `~/.codex-openai-2/skills`，否则使用 `~/.codex/skills`。两个入口均直接指向本仓库。
- 安装前检查所有同名入口。发现其他目录、文件、间接链接或失效的外部链接会停止，保留原内容。先核实归属和备份，再处理冲突。安装器不会修改全局 `AGENTS.md` 或 Codex 配置。
- 首次安装时，文档技能目录没有 `node_modules` 才会执行 `npm ci`。离线时可用 `bash scripts/install.sh --links-only`，稍后重跑正常安装即可。安装器不会下载浏览器。
- 如果没有可用的 Chrome 或匹配的 Chromium，可在仓库根目录运行 `skills/frank-visual-explainer/node_modules/.bin/playwright-core install chromium-headless-shell`。锁文件复现原有的 HTML 检查依赖。视频、PPTX 与 MCP 等可选工具另有依赖，见各自的说明。

## 日常维护

| 操作 | 命令 |
| --- | --- |
| 检查技能目录、文件头和正文 | `bash scripts/validate.sh` |
| 预览新增链接 | `bash scripts/install.sh --dry-run` |
| 安装新技能或补齐链接 | `bash scripts/install.sh` |
| 核对所有已安装入口 | `bash scripts/validate.sh --installed` |
| 测试安装与卸载，不触碰真实入口 | `python3 tests/test-install.py` |
| 预览卸载 | `bash scripts/uninstall.sh --dry-run` |
| 解除本仓库的直接链接 | `bash scripts/uninstall.sh` |

编辑已有技能后，文件变化会直接反映到两个入口。新增技能后重新运行安装脚本。若当前会话仍显示旧的技能列表，打开新会话核对。移动仓库前先从旧路径卸载，移动后再安装。卸载保留源码、依赖和其他技能。

需要把一次纠正变成长期习惯时，参见[开发与验收指南](docs/development.md)。本库的维护约定在 [AGENTS.md](AGENTS.md)。

## 来源与备份

文档技能来自本机启用的定制版，基于 Nico Bailon 的 Visual Explainer 0.16.0。保留 [MIT 许可](skills/frank-visual-explainer/LICENSE) 和 [Pele 许可](skills/frank-visual-explainer/kit/vendor/PELE-LICENSE)。更新上游时，核对本地报告路径、Orca 链接、中文模板和版本标注等定制项。

首次迁移在原机的 `~/.local/share/frank-skills/backups/` 下保留了带时间戳的目录。其中 `frank-visual-explainer/` 为迁移前的完整目录，`agents-link` 保存了原入口的链接。普通安装与卸载不读取或改写这份备份。
