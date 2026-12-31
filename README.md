# Frank Skills

一个用于开发个人工作流的 Git 仓库。每个技能独立记录其来源、使用习惯和验证方式。**克隆、提交和拉取都不会把开发中的技能安装给其他 agent。**

| 阶段 | 位置 | 怎样生效 |
| --- | --- | --- |
| 开发 | 本仓库的 [skills](skills/) | 修改源码、运行测试 |
| 试用 | 独立项目下的 `.agents/skills/` | 只给选定项目链接点名的技能 |
| 正式 | 用户目录下的固定版本快照 | 本人试用认可后，按技能和正式标签单独发布 |

## 技能目录

| 入口 | 基础与用途 |
| --- | --- |
| [frank-docs](skills/frank-docs/SKILL.md) | 由原文档技能的已知快照派生。中文报告、对照图、技术总结与本地交付 |
| [frank-code-review](skills/frank-code-review/SKILL.md) | [阿里 Open Code Review](https://github.com/alibaba/open-code-review) 的委托审查，核对改动、规则、调用方和覆盖范围 |
| [frank-cad](skills/frank-cad/SKILL.md) | [SolidWorks Automation](https://github.com/wzyn20051216/solidworks-automation-skill) 的自动化后端，补充几何基准、资产来源与回读核验 |
| [frank-pcb](skills/frank-pcb/SKILL.md) | [嘉立创 EasyEDA API](https://github.com/easyeda/easyeda-api-skill) 的离线资料和扩展签名核对，补充板级设计与交付检查 |
| [frank-git](skills/frank-git/SKILL.md) | 开发中。工作树、提交分组和远端核实 |
| [frank-pr](skills/frank-pr/SKILL.md) | 开发中。PR 撰写、审阅与合并 |
| [frank-img](skills/frank-img/SKILL.md) | 开发中。图片生成与局部修改 |
| [frank-visual-explainer](skills/frank-visual-explainer/SKILL.md) | 旧文档入口，保留已验证的定制版和原有调用方式 |

## 在独立项目中试用

以下命令从本仓库根目录执行。需要 Git、Bash、支持软链接的文件系统、Python 3.9+ 和 PyYAML。按实际任务准备外部工具。

```bash
mkdir -p ~/frank-skills-lab
bash scripts/validate.sh
bash scripts/install.sh --project ~/frank-skills-lab frank-docs
bash scripts/validate.sh --installed --project ~/frank-skills-lab
```

在试用目录里开启新会话，输入「`$frank-docs` 请把本次测试结果整理成图文报告」。普通的 Frank 总结继续沿用原文档入口。试用链接指向选定工作树，便于迭代。安装前可加 `--dry-run` 预览。卸载同一个入口时从同一份工作树执行下列命令。

```bash
bash scripts/uninstall.sh --project ~/frank-skills-lab frank-docs
```

- 文档技能的 npm 依赖由各自的锁文件恢复，需要 Node.js 18+ 和 npm。离线时可加 `--links-only`。浏览器检查需要本机的 Chrome 或匹配的 Chromium，后者可通过 `skills/frank-docs/node_modules/.bin/playwright-core install chromium-headless-shell` 准备。
- 选择试用目录时避免日常工程、用户主目录和源码根目录。只要某个 agent 在试用项目里工作，它就可能发现这里的技能。不要将本机绝对软链接提交给其他项目。
- 试用脚本不写全局配置，不会替换其他同名目录或链接。对本机已安装的旧文档技能，继续沿用其固定版本。

## 复用上游

[sources-lock.yaml](sources-lock.yaml) 指定完整 Git 提交。外部仓库保存在 `~/.local/share/frank-skills/sources/<技能名>/<提交号>/`，与用户常用的工程分离。恢复命令在本机缺失时才取回，输出对应路径。也可以加 `--from /path/to/local-repo` 使用已有的本机仓库。

```bash
python3 scripts/upstream.py frank-code-review --restore
python3 scripts/upstream.py frank-cad --restore
python3 scripts/upstream.py frank-pcb --restore
bash scripts/install.sh --project ~/frank-skills-lab frank-code-review frank-cad frank-pcb
```

| 场景 | 如何验证 |
| --- | --- |
| 审查代码 | 需要 Git 2.41+ 和 OCR CLI。可用 `npm install -g @alibaba-group/open-code-review@1.15.6`。在目标仓库执行本技能的 `scripts/scope.py` 读取审查范围及规则，实际分析由当前 agent 完成。原生模式另需模型配置 |
| CAD | 开放格式使用上游的 `requirements-occt.txt` 对应环境。测试例会写入两份临时 STEP，回读孔径和孔距。原生 SolidWorks 操作另需 Windows 和对应的 COM 环境 |
| PCB | 在本仓库执行 `python3 skills/frank-pcb/scripts/lookup.py PCB_Net.getAllNets` 查询 API 签名。操作客户端另需 Run API Gateway |

原始技能和个人规则独立维护。阿里上游在 `skills/open-code-review` 和 `skills/open-code-review-delegate` 提供两个入口。嘉立创上游入口为根目录的 `SKILL.md`，名称为 `easyeda-api`。Frank 版本可以按锁文件读取这些资料，不需要把它们发布到三个用户环境。

## 正式发布

只有本人明确认可某一技能的具体版本后才发布。测试通过、合并 main、推送 GitHub、创建候选标签均不会触发正式安装。以下预览示例要求相应正式标签已经存在。

```bash
bash scripts/release.sh frank-docs --tag frank-docs/v1.0.0
```

预览不写入任何入口。获得认可后再在同一条命令末尾加 `--approved`。脚本按标签解析提交，提取单项技能和辅助脚本，保存在 `~/.local/share/frank-skills/releases/`。三个入口分别位于 `~/.codex/skills`、`~/.codex-openai-1/skills`、`~/.codex-openai-2/skills`。共享目录中的同名入口会阻止切换。回退使用同一技能上一份已批准的正式标签。

详细流程见[开发与验收指南](docs/development.md)和[仓库维护约定](AGENTS.md)。

## 来源与许可

`frank-visual-explainer` 基于 Nico Bailon 的 [nicobailon/visual-explainer](https://github.com/nicobailon/visual-explainer) 定制。[FZAbiding/frank-visual-explainer](https://github.com/FZAbiding/frank-visual-explainer) 是个人 Fork。`frank-docs` 直接继承本仓库保存的定制版。

| 阶段 | 固定版本 | 用途 |
| --- | --- | --- |
| 原作者发布 | [v0.16.0 · 147ecdc](https://github.com/nicobailon/visual-explainer/tree/147ecdc8c5a096f1ddd6319db8be9ee7f6ee9821/plugins/visual-explainer) | 核对上游插件和许可 |
| 个人 Fork 参考点 | [916b212](https://github.com/FZAbiding/frank-visual-explainer/tree/916b21212eac7ed002d00ef5dd12695099775521/plugins/visual-explainer) | 与上游共享的提交，比发布标签多两次提交，插件版本仍为 `0.16.0` |
| 首次导入定制版 | [251d45b](https://github.com/FZAbiding/frank-skills/tree/251d45bd06532df95945b5d297bc4c92d9f4aa06/skills/frank-visual-explainer) | 保存实际使用的技能、报告模板及渲染依赖锁文件 |
| 派生 `frank-docs` | [来源 640b62a](https://github.com/FZAbiding/frank-skills/tree/640b62ab08bafbc7f14ae604a1eb7714dda9de36/skills/frank-visual-explainer) → [原样复制 4b8e63e](https://github.com/FZAbiding/frank-skills/tree/4b8e63e2392743ebf19a94f50eb5b53ac56e2f62/skills/frank-docs) → [独立命名 c74a892](https://github.com/FZAbiding/frank-skills/commit/c74a892895d69c0892c826f684c60ab3c30bc079) | 首次导入、派生来源和原样复制三处的 Git 目录对象相同，之后分别维护 |

同步时先对比原作者仓库与 Fork 参考点，再核对本仓库保留的定制内容。恢复旧版应使用本仓库快照，单凭插件版本号无法还原定制。完整提交号和目录对象见 [sources-lock.yaml](sources-lock.yaml)。两份技能均保留 [MIT 许可](skills/frank-docs/LICENSE) 与 [Pele 许可](skills/frank-docs/kit/vendor/PELE-LICENSE)。
