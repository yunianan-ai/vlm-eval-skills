# Synthetic demo / pointwise judge audit (chars)

Rates are fractions. N/A indicates insufficient variation or data.

| Metric | Value |
|---|---:|
| records | 36 |
| ids | 12 |
| repeated | 12 |
| singletons | 0 |
| exact_agreement_rate | 0.0833 |
| mad | 1.2222 |
| mean_std | 0.8154 |
| tolerance_agreement | N/A |
| normalized_mad | 0.0815 |
| normalized_mean_std | 0.0544 |
| pearson | 0.9910 |
| spearman | 0.9930 |
| verdict | FAIL |
| data_sufficiency | sufficient |

## Protocol

    {"bootstrap": 500, "controlled": false, "max_tie_rate": 0.8, "min_ids": 10, "score_max": 15.0, "score_min": 0.0, "score_type": "discrete", "seed": 42, "tolerance": null}

Length association is a screening signal. Quality control is user-declared.
Coverage and thresholds are heuristic. Counts of rows do not imply independent trials.

## ID bootstrap · percentile intervals

| Metric | 95% interval | Valid draws |
|---|---|---:|
| exact_agreement_rate | 0 to 0.25 | 500 |
| mad | 0.8889 to 1.556 | 500 |
| mean_std | 0.5893 to 1.027 | 500 |
| pearson | 0.9828 to 0.9972 | 500 |
| spearman | 0.8925 to 1 | 500 |

## Alerts

- Red · exact_agreement_rate — 0.08333 < 0.75
- Yellow · pearson — length association |0.991| >= 0.30
- Yellow · spearman — length association |0.993| >= 0.30

Repeated IDs contribute equally to exact agreement, mean pairwise absolute difference and population SD. Length uses per-ID mean scores. Tolerance compares within-ID range. Normalized dispersion divides by score span.

Calibrate score anchors, repeat unstable cases and compare within length bands.

## Top cases

Largest MAD first, then population SD.

    {"id": "S3", "mad": 2.0, "std": 1.4142135623730951, "runs": 3, "length": 14}
    {"id": "S11", "mad": 2.0, "std": 1.247219128924647, "runs": 3, "length": 54}
    {"id": "S7", "mad": 2.0, "std": 1.247219128924647, "runs": 3, "length": 34}
    {"id": "S2", "mad": 1.3333333333333333, "std": 0.9428090415820634, "runs": 3, "length": 9}
    {"id": "S6", "mad": 1.3333333333333333, "std": 0.9428090415820634, "runs": 3, "length": 29}

Heuristic screening only. Correlation may reflect answer quality. Check sample coverage and human labels before drawing conclusions.
