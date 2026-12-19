# 两个真实案例与复现方法

## 01 · 事实正确，图片就能证明吗？

[原图](astronaut.png) · [全部标注框](overlay.png) · [结构化标注](mapping.json) · [原回答与逐条核查](report.md)

[背景资料](https://www.nasa.gov/mission/sts-93/)确认 Eileen Collins 指挥过 STS-93。她的胸章没有证明这一职务。将它标为 unsupported 指图像证据不足，和判定历史事实错误有不同含义。

视觉助手先回答问题，另一位 Agent 对照原图拆分并核查回答。此次未使用人工金标准，未比较模型版本，也未做盲图实验。拆分时将外观、物件、职务与发布来源分开，省略无法确定地点的声明，将姓名与译名合并，共得到 12 条。首页[演示图](demo.png)选取第 3、7、10 条，按展示顺序重新编号。框表示核查位置，无法定位的陈述不画框。

Photo credit: NASA, Eileen Collins, via [scikit-image astronaut](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.astronaut), public domain. No endorsement implied.

## 02 · 交换回答顺序后，裁判会改判吗？

[原始日志](https://huggingface.co/spaces/lmsys/mt-bench/blob/main/data/mt_bench/model_judgment/gpt-4_pair.jsonl) · [MT-Bench 论文](https://arxiv.org/abs/2306.05685)

采用历史 GPT-4 单轮 pair-v2 裁判记录，第二个候选模型均为 gpt-3.5-turbo。三组探索性比较使用相同的 50 道题，首页引用翻转次数最多的 Vicuna 组。三组不能合并为 150 道独立题目，结果也不能外推至当前模型。

| 模型一（点击查看报告） | 一致 | 胜负翻转 | 平局状态改变 | 翻转中始终选第一 / 第二位置 |
|---|---:|---:|---:|---:|
| [vicuna-13b-v1.3](vicuna-13b-v1.3.md) | 36 | 12 | 2 | 12 / 0 |
| [claude-v1](claude-v1.md) | 40 | 7 | 3 | 6 / 1 |
| [gpt-4](gpt-4.md) | 40 | 7 | 3 | 6 / 1 |

两次都是平局计为一致。Vicuna 组按题重采样得到的翻转率 95% 区间为 12%–36%，符号检验以 12 个明确翻转为条件。长度相关性未校正混杂，无法据此判断哪条回答更好。最后一组的 GPT-4 同时也是候选模型。

将原始日志下载到仓库外，保存为 gpt-4_pair.jsonl，核对 SHA-256 `d662c0b7d1d297f0494fcb4cc09fe8f054fa22d75deb4754a483a921984bc585`。在仓库根目录运行以下命令，用本地文件路径替换 INPUT。复现其他对局时，更换第一个模型名和输出路径。

```sh
python skills/judge-bias-auditor/scripts/import_mtbench.py INPUT audit/pairs.jsonl --models vicuna-13b-v1.3 gpt-3.5-turbo
python skills/judge-bias-auditor/scripts/audit_judge.py audit/pairs.jsonl --mode pairwise --bootstrap 1000 --seed 42 --out audit/vicuna
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py docs/field/mapping.json --markdown audit/photo.md
python skills/vlm-claim-evidence-mapper/scripts/render_overlay.py docs/field/astronaut.png docs/field/mapping.json audit/photo.png
```

最后一条绘图命令需要 Pillow。仓库未分发原始日志和候选回答。
