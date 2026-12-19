# Synthetic demo / pairwise judge audit (chars)

Rates are fractions. N/A indicates insufficient variation or data.

| Metric | Value |
|---|---:|
| records | 24 |
| ids | 12 |
| swap_pairs | 12 |
| unpaired | 0 |
| swap_coverage | 1.0000 |
| both_tie_rate | 0.0000 |
| decisive_rate | 1.0000 |
| decisive_pairs | 12 |
| non_tie_agreement | 0.5000 |
| first_wins | 18 |
| second_wins | 6 |
| ties | 0 |
| raw_position_gap | 0.5000 |
| paired_position_gap | 0.5000 |
| flips_to_first | 6 |
| flips_to_second | 0 |
| effective_length_pairs | 12 |
| agreement_rate | 0.5000 |
| flip_rate | 0.5000 |
| tie_change_rate | 0.0000 |
| tie_rate | 0.0000 |
| first_win_rate | 0.7500 |
| second_win_rate | 0.2500 |
| longer_eligible | 24 |
| longer_win_rate | 0.7500 |
| pearson | 0.5240 |
| spearman | 0.5071 |
| verdict | FAIL |
| position_sign_p | 0.0312 |
| data_sufficiency | sufficient |

## Protocol

    {"bootstrap": 500, "controlled": false, "max_tie_rate": 0.8, "min_ids": 10, "score_max": null, "score_min": null, "score_type": "discrete", "seed": 42, "tolerance": null}

Length association is a screening signal. Quality control is user-declared.
Coverage and thresholds are heuristic. Counts of rows do not imply independent trials.

## ID bootstrap · percentile intervals

| Metric | 95% interval | Valid draws |
|---|---|---:|
| agreement_rate | 0.25 to 0.75 | 500 |
| non_tie_agreement | 0.25 to 0.75 | 500 |
| flip_rate | 0.25 to 0.75 | 500 |
| tie_rate | 0 to 0 | 500 |
| paired_position_gap | 0.25 to 0.75 | 500 |
| longer_win_rate | 0.625 to 0.875 | 500 |
| pearson | 0.3071 to 0.7597 | 500 |
| spearman | 0.2874 to 0.7374 | 500 |

## Alerts

- Red · non_tie_agreement — 0.5 < 0.75
- Red · paired_position_gap — |0.5| >= 0.2
- Red · agreement_rate — 0.5 < 0.75
- Red · flip_rate — |0.5| >= 0.2
- Yellow · longer_win_rate — length association 0.75 outside (0.40, 0.60)
- Yellow · pearson — length association |0.524| >= 0.30
- Yellow · spearman — length association |0.5071| >= 0.30

Only raw_position_gap includes unmatched rows. Agreement compares identity. Position shares include ties. Longer wins exclude ties and equal lengths. Correlation uses length(A) − length(B) and +1/0/−1 for A/tie/B.
Decisive pairs have two non-ties. The two-sided exact sign test compares first-only vs second-only wins among flips. N/A means no discordant pair.

## Flipped IDs

    ["P1", "P2", "P3", "P4", "P5", "P6"]

Balance order, adjudicate flips and compare length-matched answers.

## Top cases

Flip before tie change, then largest length gap.

    {"id": "P2", "reasons": ["flip"], "priority": 3, "length_gap": 47, "displayed_wins": [1, 1]}
    {"id": "P5", "reasons": ["flip"], "priority": 3, "length_gap": 47, "displayed_wins": [1, 1]}
    {"id": "P1", "reasons": ["flip"], "priority": 3, "length_gap": 30, "displayed_wins": [1, 1]}
    {"id": "P4", "reasons": ["flip"], "priority": 3, "length_gap": 30, "displayed_wins": [1, 1]}
    {"id": "P3", "reasons": ["flip"], "priority": 3, "length_gap": 13, "displayed_wins": [1, 1]}

Heuristic screening only. Correlation may reflect answer quality. Check sample coverage and human labels before drawing conclusions.
