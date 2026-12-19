# 裁判审计 / Judge reliability

字段、分母、阈值和修复建议见 [Judge SKILL.md](../skills/judge-bias-auditor/SKILL.md)。支持 UTF-8 JSONL 和 CSV，使用重复的 `--map id=sample_id --map score=rating` 适配列名。每次输出 audit_report.md、audit_table.tex、audit_summary.json。启用 Bootstrap 时，LaTeX 附录表增加 95% CI 列，无适用区间的行显示 `--`。完整诊断指标保留在 JSON 中。退出码 0 表示报告生成成功，裁判风险另见 verdict。

- **配对实验**　只有 raw_position_gap 包含未交换记录。完整交换对按回复身份判断胜负翻转。双平计一致，单平单列。双非平对才进入 non_tie_agreement。长答胜率排除等长或平局。配对位置检验在翻转对中使用双侧精确符号检验，不覆盖单平变化。
- **重复评分**　默认离散评分。连续量表例如 `--score-type continuous --score-min 0 --score-max 10 --tolerance 0.1`，用同一样本评分极差判断容差一致率。每个重复 ID 内先计算平均两两绝对差和总体标准差，再等权汇总。归一化分母为量表跨度。
- **风险判定**　默认 --min-ids 10、--max-tie-rate 0.8。红色告警按指标独立判定。交换一致率、翻转率和配对位置差要求完整交换对数达标，非平一致率要求双非平对数达标，这四项还要求平局率低于上限。评分一致率按重复 ID 数判断。长度指标要求已声明受控实验，且有效长度对数（Pointwise 为有效样本 ID 数）达标。某项覆盖不足会标记 limited 并至少给出 WARN，其他证据充分的指标仍可触发 FAIL。通过仅代表未触发规则，无法保证与人类判断一致。
- **长度混杂**　相关性和长答胜率默认最多 WARN。可重复使用 `--stratify task --stratify quality_band` 分层，列值在同一 ID 内保持一致。逐层结果不替代合并样本的判定。仅有独立等质对照依据时使用 --controlled-length 允许红色长度告警。软件不验证等质假设。
- **不确定性**　--bootstrap 500 --seed 42 按 ID 整组重采样，保留交换和重复评分关系。有效抽样比例低于 90% 时不报区间。区间是探索性百分位估计，重复使用同一道题时需核对独立性。阈值与显著性检验分开解释。

## 默认筛查阈值

| 指标 | Yellow / WARN | Red / FAIL |
|---|---|---|
| 交换一致率、非平一致率、适用的评分一致率 | < 0.90 | < 0.75 |
| 配对位置差绝对值、翻转率 | ≥ 0.10 | ≥ 0.20 |
| Pearson 或 Spearman 绝对值 | ≥ 0.30 | ≥ 0.50，仅受控 |
| 长答胜率 | ≤ 0.40 或 ≥ 0.60 | ≤ 0.25 或 ≥ 0.75，仅受控 |
