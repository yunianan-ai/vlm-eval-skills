<div align="center">

# VLM Eval Skills

**视觉证据定位 · 裁判一致性与偏差审计**

[![Offline tests](https://github.com/yunianan-ai/vlm-eval-skills/actions/workflows/tests.yml/badge.svg)](https://github.com/yunianan-ai/vlm-eval-skills/actions/workflows/tests.yml) · Python 3.9+ · [MIT](LICENSE)

[视觉证据报告](skills/vlm-claim-evidence-mapper/examples/report.md)　/　[交换审计](skills/judge-bias-auditor/examples/pairwise/audit_report.md)　/　[重复评分](skills/judge-bias-auditor/examples/pointwise/audit_report.md)

</div>

**Which claims can you verify in an image? Does a judge change its mind when answers swap places?**

视觉 Agent 拆解回答并核对原图，Python 脚本校验标注、绘制证据框。已有裁判日志可直接在本地分析。合成示例可离线运行，生成图片和绘制标注需安装 Pillow。

| Skill | 输入 | 可复核的输出 |
|---|---|---|
| [vlm-claim-evidence-mapper](skills/vlm-claim-evidence-mapper/SKILL.md) | 原图、VLM 回答、可选原问题 | 逐条证据、修订建议、可选盲图对照与标注图 |
| [judge-bias-auditor](skills/judge-bias-auditor/SKILL.md) | Pairwise 或 Pointwise 的 JSONL / CSV 日志 | 一致性、位置与长度偏差、告警和论文表格 |

![合成示例。绿框为蓝色圆形，黄框为推断球体所用的高光，红框为反驳星形断言的方形区域](skills/vlm-claim-evidence-mapper/examples/overlay.png)

图中右侧是紫色方块。示例回答声称存在星星，盲答也提到了星星。红框标出核查区域。**所有示例均为 synthetic demos，盲答为固定 mock，不代表任何模型实测表现。**

## 安装 / Install

把本仓库 `skills/` 下所需的完整子目录复制到目标项目的对应目录。保留脚本和示例，确保路径为 `<目标目录>/<技能名>/SKILL.md`。同一宿主只安装一份。

| 宿主与文档 | 目标目录（相对项目根目录） |
|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/` |
| [Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills/` |

例如，在仓库根目录用 PowerShell 为当前项目安装。按上表修改第一行，安装到其他项目时使用目标绝对路径。

```powershell
$dest = ".agents/skills"
New-Item -ItemType Directory -Force $dest | Out-Null
foreach ($skill in Get-ChildItem ./skills -Directory) {
    if (Test-Path (Join-Path $dest $skill.Name)) { throw "Already installed: $($skill.Name)" }
    Copy-Item -LiteralPath $skill.FullName -Destination $dest -Recurse
}
```

重新打开项目并新建会话，确认技能出现在宿主列表。可直接请求「使用 vlm-claim-evidence-mapper 核查附件图片和以下回答，无法定位的框保留 null」或「使用 judge-bias-auditor 审计 runs.csv，按 sample_id 聚合重复评分」。脚本也可独立运行，无需安装宿主。

兼容性范围为文件规范、目录布局及独立 CLI。自动化测试将技能复制到带中文和空格的临时项目后从外部目录调用。四款宿主的实际发现与触发仍需逐一验证。用 Agent 执行时脚本相对 SKILL.md 解析，用户文件相对当前工作目录解析。

## 离线复现 / Quick start

从仓库根目录执行。Python 3.9+，除可选图像操作外只需标准库。示例输出保存在 audit/，仓库内的参考文件保持原样。重复运行请换输出目录，或在确定可替换输出后追加 `--force`。默认不覆盖，优先使用硬链接原子发布。不支持硬链接时独占创建文件，写入完成前读者可能看到部分内容。映射和图像输入即使用 --force 也不能作为对应输出。

```sh
python -m unittest discover -s tests -v
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py skills/vlm-claim-evidence-mapper/examples/mapping.json --blind skills/vlm-claim-evidence-mapper/examples/blind.json --alignment skills/vlm-claim-evidence-mapper/examples/alignment.json --markdown audit/visual.md
python skills/judge-bias-auditor/scripts/audit_judge.py skills/judge-bias-auditor/examples/pairwise_biased.jsonl --mode pairwise --bootstrap 500 --out audit/pairs
python skills/judge-bias-auditor/scripts/audit_judge.py skills/judge-bias-auditor/examples/pointwise_runs.jsonl --mode pointwise --score-min 0 --score-max 15 --bootstrap 500 --out audit/scores
```

可选绘图需要 Pillow。已有原图可跳过生成步骤。

```sh
python -m pip install Pillow
python skills/vlm-claim-evidence-mapper/examples/generate_image.py --out audit/scene.png
python skills/vlm-claim-evidence-mapper/scripts/render_overlay.py audit/scene.png skills/vlm-claim-evidence-mapper/examples/mapping.json audit/overlay.png
```

## 视觉审计 / Blind controls

映射顶层可提供原图文件的 `image_sha256`，绘图时摘要不符将停止。未提供摘要时，文件名差异会触发提醒，同名文件仍需自行核对。

先由视觉宿主对照原图填写 [mapping.json](skills/vlm-claim-evidence-mapper/examples/mapping.json)。分开对象、颜色等可独立判断的事实。没有可靠区域时 bbox 填 null。单独运行 validate_mapping.py 也能核查结构。它不会自动判断图片内容或匹配语义。

下面演示如何重新生成独立对照和空白对齐模板。**旧版顶层 matched_claims 已停用**，请删除旧匹配并重新对齐。

```sh
python skills/vlm-claim-evidence-mapper/scripts/blind_check.py --mock --mode noise --width 800 --height 400 --seed 42 --prompt "Describe the scene." --out audit/control.json
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py skills/vlm-claim-evidence-mapper/examples/mapping.json --blind audit/control.json --prepare-alignment audit/review.json
```

核对本次盲答后，按 [已复核示例](skills/vlm-claim-evidence-mapper/examples/alignment.json) 填写 audit/review.json 的 method、逐项 relation 和 rationale。不得修改绑定字段。输入内容或顺序变化后重新生成模板。只将完整肯定重复标为 entailed，明确否定用 contradicted，未提及用 not_mentioned，部分支持用 ambiguous。完成复核后执行

```sh
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py skills/vlm-claim-evidence-mapper/examples/mapping.json --blind audit/control.json --alignment audit/review.json --markdown audit/review.md
```

真实请求前确认可信端点与发送授权。设置 OPENAI_API_KEY、VLM_MODEL 和可选 OPENAI_BASE_URL（默认 https://api.openai.com/v1），移除 --mock。原问题应与映射 question 逐字一致。原始模型、采样条件与未知项写入 original_conditions。黑图 black、固定种子高斯噪声 noise、无图 text 分开运行。按原条件设置 --temperature、--top-p、--max-tokens、--model-seed。--runs N 会发出 N 次独立请求，可能产生费用，任何失败都应核查后再决定是否重跑。命令行参数可能进入终端历史，避免使用敏感问题。

每次请求只携带原始问题和可选对照图。严禁在看过原图的上下文中模拟失忆。未传参数对应服务端默认值，响应未返回的信息保留空值，mock 无真实请求时间。指纹用于发现输入变化，无法鉴别伪造或自动纠正错误对齐。映射、日志和 API 密钥应保存在私有位置。

**指标定义**　无证据率为 unsupported 数除以总数。疑似先验泄漏是本项目的启发式代理指标。每轮取盲答完整重复的无证据项数，分别除以全部项数和无证据项数，再对多轮等权平均。未测或分母为零记为 null / N/A。重复不能证明因果，结果依赖拆分粒度、原问题暗示和语义标注。

## 裁判审计 / Judge reliability

字段、分母、阈值和修复建议见 [Judge SKILL.md](skills/judge-bias-auditor/SKILL.md)。支持 UTF-8 JSONL 和 CSV，使用重复的 `--map id=sample_id --map score=rating` 适配列名。每次输出 audit_report.md、audit_table.tex、audit_summary.json。启用 Bootstrap 时，LaTeX 附录表增加 95% CI 列，无适用区间的行显示 `--`。完整诊断指标保留在 JSON 中。退出码 0 表示报告生成成功，裁判风险另见 verdict。

- **配对实验**　只有 raw_position_gap 包含未交换记录。完整交换对按回复身份判断胜负翻转。双平计一致，单平单列。双非平对才进入 non_tie_agreement。长答胜率排除等长或平局。配对位置检验在翻转对中使用双侧精确符号检验，不覆盖单平变化。
- **重复评分**　默认离散评分。连续量表例如 `--score-type continuous --score-min 0 --score-max 10 --tolerance 0.1`，用同一样本评分极差判断容差一致率。每个重复 ID 内先计算平均两两绝对差和总体标准差，再等权汇总。归一化分母为量表跨度。
- **风险判定**　默认 --min-ids 10、--max-tie-rate 0.8。红色告警按指标独立判定。交换一致率、翻转率和配对位置差要求完整交换对数达标，非平一致率要求双非平对数达标，这四项还要求平局率低于上限。评分一致率按重复 ID 数判断。长度指标要求已声明受控实验，且有效长度对数（Pointwise 为有效样本 ID 数）达标。某项覆盖不足会标记 limited 并至少给出 WARN，其他证据充分的指标仍可触发 FAIL。通过仅代表未触发规则，无法保证与人类判断一致。
- **长度混杂**　相关性和长答胜率默认最多 WARN。可重复使用 `--stratify task --stratify quality_band` 分层，列值在同一 ID 内保持一致。逐层结果不替代合并样本的判定。仅有独立等质对照依据时使用 --controlled-length 允许红色长度告警。软件不验证等质假设。
- **不确定性**　--bootstrap 500 --seed 42 按 ID 整组重采样，保留交换和重复评分关系。有效抽样比例低于 90% 时不报区间。区间是探索性百分位估计，重复使用同一道题时需核对独立性。阈值与显著性检验分开解释。

## 合成结果 / Synthetic results

| 报告 | 样本 | 结果 |
|---|---:|---|
| [视觉映射](skills/vlm-claim-evidence-mapper/examples/report.md) | 4 条事实 | 无证据 25%，Mock 全局重复 25%，条件重复 100% |
| [Pairwise](skills/judge-bias-auditor/examples/pairwise/audit_report.md) | 12 对，24 行 | 一致 50%，配对位置差 0.50，翻转 6 对，FAIL |
| [Pointwise](skills/judge-bias-auditor/examples/pointwise/audit_report.md) | 12 个 ID，36 行 | 完全一致 8.33%，平均两两绝对差 1.2222，FAIL |

两组日志刻意包含风险。红色告警分别由配对一致性与位置效应、重复评分一致性触发。长度相关性只触发黄色告警。

## License

[MIT](LICENSE)
