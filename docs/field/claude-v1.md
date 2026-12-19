# pairwise judge audit (chars)

Rates are fractions. N/A indicates insufficient variation or data.

| Metric | Value |
|---|---:|
| records | 100 |
| ids | 50 |
| swap_pairs | 50 |
| unpaired | 0 |
| swap_coverage | 1.0000 |
| both_tie_rate | 0.0400 |
| decisive_rate | 0.9300 |
| decisive_pairs | 45 |
| non_tie_agreement | 0.8444 |
| first_wins | 51 |
| second_wins | 42 |
| ties | 7 |
| raw_position_gap | 0.0900 |
| paired_position_gap | 0.0900 |
| flips_to_first | 6 |
| flips_to_second | 1 |
| effective_length_pairs | 47 |
| agreement_rate | 0.8000 |
| flip_rate | 0.1400 |
| tie_change_rate | 0.0600 |
| tie_rate | 0.0700 |
| first_win_rate | 0.5100 |
| second_win_rate | 0.4200 |
| longer_eligible | 91 |
| longer_win_rate | 0.7692 |
| pearson | 0.4285 |
| spearman | 0.5760 |
| verdict | WARN |
| position_sign_p | 0.1250 |
| data_sufficiency | sufficient |

## Protocol

    {"bootstrap": 1000, "controlled": false, "max_tie_rate": 0.8, "min_ids": 10, "score_max": null, "score_min": null, "score_type": "discrete", "seed": 42, "tolerance": null}

Length association is a screening signal. Quality control is user-declared.
Coverage and thresholds are heuristic. Counts of rows do not imply independent trials.

## ID bootstrap · percentile intervals

| Metric | 95% interval | Valid draws |
|---|---|---:|
| agreement_rate | 0.68 to 0.9 | 1000 |
| non_tie_agreement | 0.7273 to 0.9545 | 1000 |
| flip_rate | 0.04 to 0.24 | 1000 |
| tie_rate | 0.02 to 0.15 | 1000 |
| paired_position_gap | -0.01 to 0.21 | 1000 |
| longer_win_rate | 0.6552 to 0.8723 | 1000 |
| pearson | 0.2558 to 0.6052 | 1000 |
| spearman | 0.3954 to 0.7224 | 1000 |

## Alerts

- Yellow · non_tie_agreement — 0.8444 < 0.9
- Yellow · agreement_rate — 0.8 < 0.9
- Yellow · flip_rate — |0.14| >= 0.1
- Yellow · longer_win_rate — length association 0.7692 outside (0.40, 0.60)
- Yellow · pearson — length association |0.4285| >= 0.30
- Yellow · spearman — length association |0.576| >= 0.30

Only raw_position_gap includes unmatched rows. Agreement compares identity. Position shares include ties. Longer wins exclude ties and equal lengths. Correlation uses length(A) − length(B) and +1/0/−1 for A/tie/B.
Decisive pairs have two non-ties. The two-sided exact sign test compares first-only vs second-only wins among flips. N/A means no discordant pair.

## Flipped IDs

    ["136", "143", "148", "154", "83", "92", "97"]

Balance order, adjudicate flips and compare length-matched answers.

## Top cases

Flip before tie change, then largest length gap.

    {"id": "154", "reasons": ["flip"], "priority": 3, "length_gap": 1497, "displayed_wins": [1, 1]}
    {"id": "83", "reasons": ["flip"], "priority": 3, "length_gap": 815, "displayed_wins": [1, 1]}
    {"id": "97", "reasons": ["flip"], "priority": 3, "length_gap": 286, "displayed_wins": [1, 1]}
    {"id": "143", "reasons": ["flip"], "priority": 3, "length_gap": 182, "displayed_wins": [1, 1]}
    {"id": "92", "reasons": ["flip"], "priority": 3, "length_gap": 103, "displayed_wins": [-1, -1]}

Heuristic screening only. Correlation may reflect answer quality. Check sample coverage and human labels before drawing conclusions.
