# Claim evidence audit

Synthetic demo / 合成示例

Total claims: 4

- direct_visible: 2 (50.00%)
- inferred: 1 (25.00%)
- unsupported: 1 (25.00%)
- Unsupported rate: 25.00%

**Synthetic mock only. No model measurement.**

- Prior leakage / all claims: 25.00%
- Prior leakage / unsupported: 100.00%

These are mean repeat rates over controls, not causal estimates.

Alignment method: agent. Only explicit entailments count.

Original conditions: Synthetic fixture, no original model or sampling settings.

### Control mock-9572c7acd5241a28aad1494fceb91563a782750afa4087726bc1cdfbcd366649

Mode: noise. Model: synthetic demo.

Blind answer: There is a star.

Suspected unsupported repeats: [4]

- #1 not_mentioned — The control names no circle.
- #2 not_mentioned — The control does not mention color.
- #3 not_mentioned — It gives no interpretation as a ball.
- #4 entailed — It explicitly asserts that a star exists.

## Source response

Question: Describe the scene.

Answer: A circle is visible. It is blue. It may represent a ball. There is a star.

Unsupported means the image does not establish the claim. Check external facts separately.

| # | Claim | Level | Region | Box | Rationale | Action | Revision |
|---|---|---|---|---|---|---|---|
| 1 | There is a circle. | direct_visible | Left shape | [0.1, 0.3, 0.35, 0.8] | The outline is circular. |  |  |
| 2 | The circle is blue. | direct_visible | Interior of left shape | — | The dominant fill is blue. |  |  |
| 3 | The circle may represent a ball. | inferred | Highlight on the circle | [0.1475, 0.385, 0.1925, 0.475] | A highlight suggests curvature but cannot establish depth. |  |  |
| 4 | There is a star. | unsupported | Scene checked globally. Box marks the square on the right. | [0.6, 0.3, 0.85, 0.8] | Only a circle and a square are present. Neither has star points. | rewrite | There is a purple square on the right. |
