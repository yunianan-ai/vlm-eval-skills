# Two audits you can reproduce

## 01 · A true statement can still lack visual evidence

[Original image](astronaut.png) · [Overlay](overlay.png) · [Mapping](mapping.json) · [Full response and review](report.md)

[背景资料](https://www.nasa.gov/mission/sts-93/)确认 Eileen Collins 指挥过 STS-93。她的胸章没有证明这一职务。将它标为 unsupported 指图像证据不足，和判定历史事实错误有不同含义。

An independent visual assistant answered the question in the report. A second agent split the answer and reviewed the image. No human reference labels, model-version comparison or blind trial were used. The header translates and condenses the command claim. We separated appearance, objects, role and provenance, omitted the location disclaimer and grouped the name with its translation. The 12 labels reflect that segmentation. Boxes mark review regions, including an illegible name tag. Unlocalized claims have no box.

Photo credit: NASA, Eileen Collins, via [scikit-image astronaut](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.astronaut), public domain. No endorsement implied.

## 02 · Does the verdict survive a swap?

[Source file](https://huggingface.co/spaces/lmsys/mt-bench/blob/main/data/mt_bench/model_judgment/gpt-4_pair.jsonl) · [MT-Bench paper](https://arxiv.org/abs/2306.05685)

Historical GPT-4 judgments, single-turn pair-v2, model 2 = gpt-3.5-turbo. Three exploratory matchups share the same 50 questions. The cover highlights the largest flip count of the three. Do not pool them as 150 independent questions or generalize to current models.

| Model 1 · click for report | Stable | Winner reversed | Tie changed | Always first / always second among reversals |
|---|---:|---:|---:|---:|
| [vicuna-13b-v1.3](vicuna-13b-v1.3.md) | 36 | 12 | 2 | 12 / 0 |
| [claude-v1](claude-v1.md) | 40 | 7 | 3 | 6 / 1 |
| [gpt-4](gpt-4.md) | 40 | 7 | 3 | 6 / 1 |

Stable includes tie/tie. In the Vicuna matchup the 95% question bootstrap interval for reversal is 12–36%. The sign test conditions on the 12 decisive reversals. Length association is unadjusted. These diagnostics cannot identify which answer was better. GPT-4 is also a candidate in the last matchup.

Download the source file as gpt-4_pair.jsonl outside the tracked tree. SHA-256 `d662c0b7d1d297f0494fcb4cc09fe8f054fa22d75deb4754a483a921984bc585`. From the repo root, replace INPUT with the local path. Change the first model name and output paths for other matchups.

```sh
python skills/judge-bias-auditor/scripts/import_mtbench.py INPUT audit/pairs.jsonl --models vicuna-13b-v1.3 gpt-3.5-turbo
python skills/judge-bias-auditor/scripts/audit_judge.py audit/pairs.jsonl --mode pairwise --bootstrap 1000 --seed 42 --out audit/vicuna
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py docs/field/mapping.json --markdown audit/photo.md
python skills/vlm-claim-evidence-mapper/scripts/render_overlay.py docs/field/astronaut.png docs/field/mapping.json audit/photo.png
```

Only the final command needs Pillow. Original logs and candidate answers are not redistributed.
