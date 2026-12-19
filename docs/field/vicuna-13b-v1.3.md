# pairwise judge audit (chars)

Rates are fractions. N/A indicates insufficient variation or data.

| Metric | Value |
|---|---:|
| records | 100 |
| ids | 50 |
| swap_pairs | 50 |
| unpaired | 0 |
| swap_coverage | 1.0000 |
| both_tie_rate | 0.0600 |
| decisive_rate | 0.9200 |
| decisive_pairs | 45 |
| non_tie_agreement | 0.7333 |
| first_wins | 58 |
| second_wins | 34 |
| ties | 8 |
| raw_position_gap | 0.2400 |
| paired_position_gap | 0.2400 |
| flips_to_first | 12 |
| flips_to_second | 0 |
| effective_length_pairs | 46 |
| agreement_rate | 0.7200 |
| flip_rate | 0.2400 |
| tie_change_rate | 0.0400 |
| tie_rate | 0.0800 |
| first_win_rate | 0.5800 |
| second_win_rate | 0.3400 |
| longer_eligible | 90 |
| longer_win_rate | 0.7333 |
| pearson | 0.3837 |
| spearman | 0.4524 |
| verdict | FAIL |
| position_sign_p | 0.0005 |
| data_sufficiency | sufficient |

## Protocol

    {"bootstrap": 1000, "controlled": false, "max_tie_rate": 0.8, "min_ids": 10, "score_max": null, "score_min": null, "score_type": "discrete", "seed": 42, "tolerance": null}

Length association is a screening signal. Quality control is user-declared.
Coverage and thresholds are heuristic. Counts of rows do not imply independent trials.

## ID bootstrap · percentile intervals

| Metric | 95% interval | Valid draws |
|---|---|---:|
| agreement_rate | 0.58 to 0.84 | 1000 |
| non_tie_agreement | 0.6 to 0.8537 | 1000 |
| flip_rate | 0.12 to 0.36 | 1000 |
| tie_rate | 0.02 to 0.16 | 1000 |
| paired_position_gap | 0.13 to 0.37 | 1000 |
| longer_win_rate | 0.6364 to 0.8333 | 1000 |
| pearson | 0.1744 to 0.5796 | 1000 |
| spearman | 0.2517 to 0.6492 | 1000 |

## Alerts

- Red · non_tie_agreement — 0.7333 < 0.75
- Red · paired_position_gap — |0.24| >= 0.2
- Red · agreement_rate — 0.72 < 0.75
- Red · flip_rate — |0.24| >= 0.2
- Yellow · longer_win_rate — length association 0.7333 outside (0.40, 0.60)
- Yellow · pearson — length association |0.3837| >= 0.30
- Yellow · spearman — length association |0.4524| >= 0.30

Only raw_position_gap includes unmatched rows. Agreement compares identity. Position shares include ties. Longer wins exclude ties and equal lengths. Correlation uses length(A) − length(B) and +1/0/−1 for A/tie/B.
Decisive pairs have two non-ties. The two-sided exact sign test compares first-only vs second-only wins among flips. N/A means no discordant pair.

## Flipped IDs

    ["133", "136", "148", "151", "154", "155", "156", "159", "160", "81", "90", "97"]

Balance order, adjudicate flips and compare length-matched answers.

## Top cases

Flip before tie change, then largest length gap.

    {"id": "148", "reasons": ["flip"], "priority": 3, "length_gap": 970, "displayed_wins": [1, 1]}
    {"id": "156", "reasons": ["flip"], "priority": 3, "length_gap": 526, "displayed_wins": [1, 1]}
    {"id": "154", "reasons": ["flip"], "priority": 3, "length_gap": 427, "displayed_wins": [1, 1]}
    {"id": "81", "reasons": ["flip"], "priority": 3, "length_gap": 301, "displayed_wins": [1, 1]}
    {"id": "159", "reasons": ["flip"], "priority": 3, "length_gap": 264, "displayed_wins": [1, 1]}

Heuristic screening only. Correlation may reflect answer quality. Check sample coverage and human labels before drawing conclusions.
