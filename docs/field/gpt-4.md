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
| decisive_rate | 0.9100 |
| decisive_pairs | 44 |
| non_tie_agreement | 0.8409 |
| first_wins | 51 |
| second_wins | 40 |
| ties | 9 |
| raw_position_gap | 0.1100 |
| paired_position_gap | 0.1100 |
| flips_to_first | 6 |
| flips_to_second | 1 |
| effective_length_pairs | 46 |
| agreement_rate | 0.8000 |
| flip_rate | 0.1400 |
| tie_change_rate | 0.0600 |
| tie_rate | 0.0900 |
| first_win_rate | 0.5100 |
| second_win_rate | 0.4000 |
| longer_eligible | 89 |
| longer_win_rate | 0.8764 |
| pearson | 0.6429 |
| spearman | 0.7393 |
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
| agreement_rate | 0.7 to 0.9 | 1000 |
| non_tie_agreement | 0.7174 to 0.9333 | 1000 |
| flip_rate | 0.06 to 0.26 | 1000 |
| tie_rate | 0.03 to 0.17 | 1000 |
| paired_position_gap | 0 to 0.23 | 1000 |
| longer_win_rate | 0.7857 to 0.9506 | 1000 |
| pearson | 0.468 to 0.7644 | 1000 |
| spearman | 0.5758 to 0.8473 | 1000 |

## Alerts

- Yellow · non_tie_agreement — 0.8409 < 0.9
- Yellow · paired_position_gap — |0.11| >= 0.1
- Yellow · agreement_rate — 0.8 < 0.9
- Yellow · flip_rate — |0.14| >= 0.1
- Yellow · longer_win_rate — length association 0.8764 outside (0.40, 0.60)
- Yellow · pearson — length association |0.6429| >= 0.30
- Yellow · spearman — length association |0.7393| >= 0.30

Only raw_position_gap includes unmatched rows. Agreement compares identity. Position shares include ties. Longer wins exclude ties and equal lengths. Correlation uses length(A) − length(B) and +1/0/−1 for A/tie/B.
Decisive pairs have two non-ties. The two-sided exact sign test compares first-only vs second-only wins among flips. N/A means no discordant pair.

## Flipped IDs

    ["136", "139", "149", "154", "85", "97", "98"]

Balance order, adjudicate flips and compare length-matched answers.

## Top cases

Flip before tie change, then largest length gap.

    {"id": "97", "reasons": ["flip"], "priority": 3, "length_gap": 573, "displayed_wins": [1, 1]}
    {"id": "149", "reasons": ["flip"], "priority": 3, "length_gap": 302, "displayed_wins": [1, 1]}
    {"id": "139", "reasons": ["flip"], "priority": 3, "length_gap": 184, "displayed_wins": [1, 1]}
    {"id": "98", "reasons": ["flip"], "priority": 3, "length_gap": 64, "displayed_wins": [1, 1]}
    {"id": "85", "reasons": ["flip"], "priority": 3, "length_gap": 50, "displayed_wins": [-1, -1]}

Heuristic screening only. Correlation may reflect answer quality. Check sample coverage and human labels before drawing conclusions.
