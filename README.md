# VLM Eval Skills｜核查模型看图回答和 AI 裁判

**组会上被问「这句话图里看得出来吗？换个顺序还会赢吗？」** 两个 Skill 帮你逐条标证据、找出裁判改判的题目。<br>
**[NASA 肖像](docs/field/report.md)** · 橙色衣袖看得见，但胸章能证明她当过 STS-93 指令长吗？<br>
**[MT-Bench 历史记录](docs/field/README.md)** · GPT-4 评 Vicuna 与 GPT-3.5 Turbo 时，交换回答顺序后，50 题里有 12 题胜负翻转。

[![NASA 肖像与模型回答核查示例。橙色衣袖直接可见，航天服可由颈环和头盔推断，指令长职务缺少图像证据。](docs/field/demo.png)](docs/field/report.md)

## 安装

需要 Python 3.9+。[下载 ZIP](https://github.com/yunianan-ai/vlm-eval-skills/archive/refs/heads/main.zip) 解压，在含 `install.py` 的文件夹打开终端，按系统运行一条命令。

| 系统 | 安装到当前项目的 Codex | 重新验证 |
|---|---|---|
| Windows PowerShell | `.\install.cmd` | `.\install.cmd --check` |
| macOS / Linux | `sh install.sh` | `sh install.sh --check` |

看到两个技能都显示「已被 Codex 发现并启用」后，在同一目录新建会话。没有 Codex CLI 也能直接跑下方示例。[安装到自己的论文项目或其他宿主](docs/install.md)

## 快速上手

**先跑一次离线示例**，无需 API Key 或额外依赖。Windows 运行 `python demo.py`，macOS / Linux 运行 `python3 demo.py`。

| 打开终端提示目录下的文件 | 预期结果 |
|---|---|
| `photo.md` · NASA 已标注回答 | 12 条陈述，6 条直接可见、3 条推断、3 条证据不足 |
| `pairs/audit_report.md` · 刻意加入偏差的合成日志 | 12 对中 6 对翻转，`FAIL` 是预期的风险提示 |

**再试自己的数据**，在支持看图的宿主里附上图片和原回答，或给出评测日志路径。任选一句发给 Agent。

> 用 vlm-claim-evidence-mapper 核查附件图片和这段回答，逐条标出证据位置，给证据不足的句子写一个更稳妥的版本。回答为「把这里替换成模型原话」。

> 用 judge-bias-auditor 审计 runs.jsonl，找出交换顺序后赢家变了的题目，列出我应该优先复核的 ID。

[视觉证据与盲图对照](docs/visual.md) · [裁判指标与告警](docs/judge.md) · [独立命令与终端演示](docs/cli.md) · [真实案例、来源与图片署名](docs/field/README.md) · [MIT](LICENSE)

## 常见问题

**装不上怎么办？**<br>
先用 `python --version`（macOS / Linux 用 `python3 --version`）检查版本，再运行上表的验证命令。若提示目录冲突，先备份本地改动，按[安装排查](docs/install.md)处理。

**脚本怎么单独跑？**<br>
解压后直接运行 `demo.py`，无需安装任何宿主。要换成自己的数据，复制[独立命令](docs/cli.md)并替换输入路径，视觉脚本需要事先填写的标注。

**怎么解读结果？**<br>
`unsupported` 表示图片不足以支持这句话，历史事实可以另查资料。看到 `WARN` 或 `FAIL`，先打开裁判报告核对翻转样本，再决定是否重评。
