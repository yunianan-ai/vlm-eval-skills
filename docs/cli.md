# 离线复现 / Quick start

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

## 合成结果 / Synthetic results

| 报告 | 样本 | 结果 |
|---|---:|---|
| [视觉映射](../skills/vlm-claim-evidence-mapper/examples/report.md) | 4 条事实 | 无证据 25%，Mock 全局重复 25%，条件重复 100% |
| [Pairwise](../skills/judge-bias-auditor/examples/pairwise/audit_report.md) | 12 对，24 行 | 一致 50%，配对位置差 0.50，翻转 6 对，FAIL |
| [Pointwise](../skills/judge-bias-auditor/examples/pointwise/audit_report.md) | 12 个 ID，36 行 | 完全一致 8.33%，平均两两绝对差 1.2222，FAIL |

两组日志刻意包含风险。红色告警分别由配对一致性与位置效应、重复评分一致性触发。长度相关性只触发黄色告警。

## 录制离线演示

在仓库根目录运行 `python demo.py --record`。程序实际执行 NASA 标注校验和合成日志审计，按固定节奏将演示摘要写到本次输出目录的 `demo.cast`，可用 `asciinema play 文件路径` 回放。录制内容来自报告，不采集其他终端输入，时间间隔用于阅读，不代表模型或脚本耗时。

演示会为每次运行创建独立的 `audit/demo-*` 目录。NASA 示例复用已完成的视觉标注，合成偏差日志则用于检查裁判审计流程。要复现首页 12/50 的真实对局，请按[原始记录说明](field/README.md)准备数据。
