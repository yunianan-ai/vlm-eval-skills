# 安装与排查

安装器把两个完整的技能目录复制到**运行命令时所在的项目**。不改全局配置，不安装 Python 依赖。相同内容可重复安装，发现不同版本会在复制前停止。已在用户目录安装过同名技能时，建议保留一份，避免选错版本。

## 在论文项目中安装

在你的论文目录运行以下命令，仓库将下载到该目录下的 `vlm-eval-skills` 子目录。已经下载过就跳过第一行。离线演示请回到下载的仓库根目录运行。

```sh
git clone https://github.com/yunianan-ai/vlm-eval-skills.git
```

| 宿主 | 项目目录 | Windows PowerShell | macOS / Linux |
|---|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills` | `.\vlm-eval-skills\install.cmd` | `sh vlm-eval-skills/install.sh` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills` | `.\vlm-eval-skills\install.cmd --host claude` | `sh vlm-eval-skills/install.sh --host claude` |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills` | `.\vlm-eval-skills\install.cmd --host cursor` | `sh vlm-eval-skills/install.sh --host cursor` |
| [Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills` | `.\vlm-eval-skills\install.cmd --host antigravity` | `sh vlm-eval-skills/install.sh --host antigravity` |

## 确认识别状态

在安装命令末尾加 `--check`，只复查文件和发现状态。Codex 安装器通过本地 [App Server](https://developers.openai.com/codex/app-server/) 的 `skills/list` 刷新当前目录，逐项匹配名称、SKILL.md 路径和启用状态。此检查不调用模型，也不能保证每次对话都会自动触发技能。

- **未验证**。检查 `codex --version`。没有 CLI、协议不兼容或查询超时，可在同一项目新建会话，在技能列表中搜索 `vlm-claim-evidence-mapper` 和 `judge-bias-auditor`。其他三种宿主仅核验文件，需手动检查列表。
- **未发现或未启用**。确认打开的是安装时的项目，检查是否禁用了技能或存在同名副本。重新打开项目后再复查。
- **文件冲突**。把提示的同名目录完整备份到技能搜索路径之外，核对修改后再安装。脚本不会自动合并或覆盖旧版本。
- **找不到 Python**。安装 Python 3.9+ 后重开终端。Windows 也可在仓库根目录运行 `py -3 install.py` 和 `py -3 demo.py`。
- **退出码**。文件错误返回 1，Codex 明确未发现或 `--check` 无法确认发现时返回 2。普通安装在文件就绪且宿主无法查询时返回 0，并打印未验证提示。

用 Agent 时，技能脚本相对 SKILL.md 定位，输入文件相对当前工作目录定位。想先看结果可直接运行[离线示例](../README.md#快速上手)。
