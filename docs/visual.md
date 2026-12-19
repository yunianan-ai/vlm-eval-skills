# 视觉审计 / Blind controls

映射顶层可提供原图文件的 `image_sha256`，绘图时摘要不符将停止。未提供摘要时，文件名差异会触发提醒，同名文件仍需自行核对。

先由视觉宿主对照原图填写 [mapping.json](../skills/vlm-claim-evidence-mapper/examples/mapping.json)。分开对象、颜色等可独立判断的事实。没有可靠区域时 bbox 填 null。单独运行 validate_mapping.py 也能核查结构。它不会自动判断图片内容或匹配语义。

下面演示如何重新生成独立对照和空白对齐模板。**旧版顶层 matched_claims 已停用**，请删除旧匹配并重新对齐。

```sh
python skills/vlm-claim-evidence-mapper/scripts/blind_check.py --mock --mode noise --width 800 --height 400 --seed 42 --prompt "Describe the scene." --out audit/control.json
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py skills/vlm-claim-evidence-mapper/examples/mapping.json --blind audit/control.json --prepare-alignment audit/review.json
```

核对本次盲答后，按 [已复核示例](../skills/vlm-claim-evidence-mapper/examples/alignment.json) 填写 audit/review.json 的 method、逐项 relation 和 rationale。不得修改绑定字段。输入内容或顺序变化后重新生成模板。只将完整肯定重复标为 entailed，明确否定用 contradicted，未提及用 not_mentioned，部分支持用 ambiguous。完成复核后执行

```sh
python skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py skills/vlm-claim-evidence-mapper/examples/mapping.json --blind audit/control.json --alignment audit/review.json --markdown audit/review.md
```

真实请求前确认可信端点与发送授权。设置 OPENAI_API_KEY、VLM_MODEL 和可选 OPENAI_BASE_URL（默认 https://api.openai.com/v1），移除 --mock。原问题应与映射 question 逐字一致。原始模型、采样条件与未知项写入 original_conditions。黑图 black、固定种子高斯噪声 noise、无图 text 分开运行。按原条件设置 --temperature、--top-p、--max-tokens、--model-seed。--runs N 会发出 N 次独立请求，可能产生费用，任何失败都应核查后再决定是否重跑。命令行参数可能进入终端历史，避免使用敏感问题。

每次请求只携带原始问题和可选对照图。严禁在看过原图的上下文中模拟失忆。未传参数对应服务端默认值，响应未返回的信息保留空值，mock 无真实请求时间。指纹用于发现输入变化，无法鉴别伪造或自动纠正错误对齐。映射、日志和 API 密钥应保存在私有位置。

**指标定义**　无证据率为 unsupported 数除以总数。疑似先验泄漏是本项目的启发式代理指标。每轮取盲答完整重复的无证据项数，分别除以全部项数和无证据项数，再对多轮等权平均。未测或分母为零记为 null / N/A。重复不能证明因果，结果依赖拆分粒度、原问题暗示和语义标注。
