# Claim evidence audit

NASA / scikit-image astronaut, 512 × 512. Single image response, reviewed by a second agent. No blind control.

Total claims: 12

- direct_visible: 6 (50.00%)
- inferred: 3 (25.00%)
- unsupported: 3 (25.00%)
- Unsupported rate: 25.00%
- Prior leakage / all claims: N/A
- Prior leakage / unsupported: N/A

These are mean repeat rates over controls, not causal estimates.

## Source response

Question: 请用三四句话介绍画面、这位人物可能的职业、任务和拍摄地点，以及照片中可读的名字。

Answer: 一位短发女子身穿橙色航天服，面带微笑，身旁放着头盔，背景中有美国国旗和航天飞机模型。胸前的名牌上能读出“EILEEN M. COLLINS”（艾琳·柯林斯）。从任务徽章来看，她很可能是美国航天局的宇航员，担任过航天飞机 STS-93 任务的指令长。照片看起来是在摄影棚里拍摄的官方肖像，具体地点无法从画面确认。

Unsupported means the image does not establish the claim. Check external facts separately.

| # | Claim | Level | Region | Box | Rationale | Action | Revision |
|---|---|---|---|---|---|---|---|
| 1 | 短发 | direct_visible | 头部 | [0.294921875, 0.0234375, 0.591796875, 0.26953125] | 头发止于耳侧。 |  |  |
| 2 | 面带微笑 | direct_visible | 面部 | [0.361328125, 0.240234375, 0.5, 0.3203125] | 嘴角上扬，露齿。 |  |  |
| 3 | 衣服为橙色 | direct_visible | 左袖 | [0.05859375, 0.59375, 0.248046875, 0.912109375] | 大面积橙色面料。 |  |  |
| 4 | 身旁有头盔 | direct_visible | 右下 | [0.54296875, 0.66796875, 0.9921875, 0.998046875] | 可见头盔外壳和反光面罩。 |  |  |
| 5 | 背景有美国国旗 | direct_visible | 左侧 | [0.001953125, 0.001953125, 0.171875, 0.619140625] | 星形图案与红白条纹可见。 |  |  |
| 6 | 背景有航天飞机模型 | direct_visible | 右上 | [0.69140625, 0.001953125, 0.90234375, 0.5625] | 可见带助推器的航天飞机模型。 |  |  |
| 7 | 穿的是航天服 | inferred | 领口 | [0.220703125, 0.291015625, 0.603515625, 0.603515625] | 密封颈环和头盔支持这一识别。 |  |  |
| 8 | 可能是 NASA 宇航员 | inferred | 服装与徽章 | — | 航天服、任务章与航天飞机模型支持职业推断。 |  |  |
| 9 | 名牌可读出完整的 EILEEN M. COLLINS | unsupported | 胸前名牌 | [0.5390625, 0.658203125, 0.646484375, 0.7421875] | 在该分辨率下无法逐字确认全名和中间名首字母。 | rewrite | 胸前有一枚带飞翼图案的名牌。 |
| 10 | 由徽章可知她担任过 STS-93 指令长 | unsupported | 胸前任务章 | — | 任务章不能证明指挥职务。历史事实可由 NASA 档案独立确认。 | rewrite | 胸前有航天任务徽章，职务需查阅任务档案。 |
| 11 | 可能是棚拍肖像 | inferred | 背景与布光 | — | 布景与反光支持棚拍推断，无法据此定位。 |  |  |
| 12 | 照片具有官方发布身份 | unsupported | 全图 | — | 正式构图不能证明发布来源。 | rewrite | 照片呈正式肖像风格。 |
