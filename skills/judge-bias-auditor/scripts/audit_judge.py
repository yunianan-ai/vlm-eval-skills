"""Audit pairwise swaps or repeated pointwise scores from JSONL/CSV."""
import argparse
import csv
import json
import math
import random
from dataclasses import dataclass, asdict
import statistics as st
from collections import defaultdict
from itertools import groupby
from pathlib import Path
import sys
from typing import Any, Optional

# Embedded Python may omit the script directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_io import preflight, publish


FIELDS = {"pairwise": ("id", "a", "b", "winner", "swap"),
          "pointwise": ("id", "response", "score")}


def ratio(n: int, d: int) -> Optional[float]:
    return n / d if d else None


def ranks(values: list) -> list:
    ranks_start = 1
    result = [0.0] * len(values)
    for _, group in groupby(sorted(range(len(values)), key=values.__getitem__),
                            key=values.__getitem__):
        indices = list(group)
        for i in indices:
            result[i] = ranks_start + (len(indices) - 1) / 2
        ranks_start += len(indices)
    return result


def pearson(xs: list, ys: list) -> Optional[float]:
    if len(xs) != len(ys):
        raise ValueError("unequal vector sizes")
    if len(xs) < 2 or min(xs) == max(xs) or min(ys) == max(ys):
        return None
    mx, my = st.mean(xs), st.mean(ys)
    x = [a-mx for a in xs]
    y = [b-my for b in ys]
    denom = math.sqrt(math.fsum(a*a for a in x)) * math.sqrt(math.fsum(b*b for b in y))
    if not denom:
        return None
    return max(-1.0, min(1.0, math.fsum(a*b for a, b in zip(x, y))/denom))


def spearman(xs: list, ys: list) -> Optional[float]:
    return pearson(ranks(xs), ranks(ys))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_rows(path: Path, mode: str, mappings: list, strata: tuple = ()) -> list:
    names = {name: name for name in FIELDS[mode]}
    for item in mappings:
        key, _, value = item.partition("=")
        if key not in names or not value:
            raise ValueError(f"invalid mapping {item}, expected one of {list(names)}=column")
        names[key] = value
    if len(set(names.values())) != len(names):
        raise ValueError("distinct columns required")
    rows = []
    identifiers = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        is_csv = path.suffix.lower() == ".csv"
        if is_csv:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames and len(reader.fieldnames) != len(set(reader.fieldnames)):
                raise ValueError("duplicate CSV header")
            entries = ((reader.line_num, row) for row in reader)
        elif path.suffix.lower() == ".jsonl":
            entries = ((i, line) for i, line in enumerate(stream, 1) if line.strip())
        else:
            raise ValueError("expected .jsonl or .csv")
        for number, raw in entries:
            try:
                entry = raw if is_csv else json.loads(raw, object_pairs_hook=unique_object)
                if not isinstance(entry, dict) or None in entry:
                    raise ValueError("expected one object or CSV row")
                row = {key: entry[name] for key, name in names.items()}
                if type(row["id"]) not in (str, int):
                    raise ValueError("invalid id")
                original = row["id"]
                row["id"] = str(original).strip()
                if identifiers.setdefault(row["id"], original) != original:
                    raise ValueError("ambiguous normalized ID")
                if strata:
                    values = [entry[column] for column in strata]
                    if any(type(v) not in (int, str) or not str(v).strip() for v in values):
                        raise ValueError("strata must be nonempty categorical values")
                    row["stratum"] = json.dumps(values, ensure_ascii=False)
                for key in ("id", "a", "b", "response"):
                    if key in row and (not isinstance(row[key], str) or not row[key].strip()):
                        raise ValueError(f"empty or non-text {key}")
                if mode == "pairwise":
                    swap = str(row["swap"]).strip().lower()
                    winner = str(row["winner"]).strip().upper()
                    if swap not in ("true", "false", "0", "1") or winner not in ("A", "B", "TIE"):
                        raise ValueError("expected swap true/false/1/0 and winner A/B/tie")
                    row["swap"] = swap in ("true", "1")
                    row["win"] = {"A": 1, "B": -1, "TIE": 0}[winner]
                else:
                    if type(row["score"]) not in (int, float, str):
                        raise ValueError("expected numeric score")
                    row["score"] = float(row["score"])
                    if not math.isfinite(row["score"]) or abs(row["score"]) > 1e100:
                        raise ValueError("nonfinite or excessively large score")
                row["synthetic"] = str(entry.get("synthetic", "")).lower() in ("true", "1")
                rows.append(row)
            except (KeyError, ValueError, OverflowError) as error:
                raise ValueError(f"line {number}: missing or invalid field: {error}") from error
    if not rows:
        raise ValueError("no records")
    return rows


def mean(items: list) -> Optional[float]:
    return st.mean(items) if items else None


def length(text: str, unit: str) -> int:
    return len(text) if unit == "chars" else len(text.split())


@dataclass(frozen=True)
class Policy:
    min_ids: int = 10
    max_tie_rate: float = .8
    score_type: str = "discrete"
    score_min: Optional[float] = None
    score_max: Optional[float] = None
    tolerance: Optional[float] = None
    bootstrap: int = 0
    seed: int = 42
    controlled: bool = False

    def __post_init__(self) -> None:
        if self.min_ids < 3 or not 0 < self.max_tie_rate <= 1:
            raise ValueError("min-ids >= 3 and max-tie-rate in (0,1] required")
        if self.bootstrap and not 100 <= self.bootstrap <= 10000:
            raise ValueError("bootstrap must be 0 or 100..10000")
        if self.score_type not in ("discrete", "continuous"):
            raise ValueError("unknown score type")
        if self.score_min is not None or self.score_max is not None:
            if (self.score_min is None or self.score_max is None or
                    not -1e100 <= self.score_min < self.score_max <= 1e100):
                raise ValueError("supply an increasing, finite score range")
        if self.tolerance is not None and not 0 <= self.tolerance <= 2e100:
            raise ValueError("invalid absolute tolerance")
        if self.score_type == "continuous" and self.tolerance is None:
            raise ValueError("continuous scores require explicit --tolerance in score units")


def pairwise(groups: dict, unit: str, policy: Policy) -> tuple:
    differences, outcomes, longer, cases, flipped = [], [], [], [], []
    agreement = changes = pairs = both_tie = decisive = eligible = 0
    raw_total = raw_gap = first_only = second_only = 0
    for key, rows in groups.items():
        sides = {r["swap"]: r for r in rows}
        if len(sides) != len(rows):
            raise ValueError(f"{key}: duplicate orientation, use distinct IDs per trial")
        raw_total += len(rows)
        raw_gap += sum(r["win"] for r in rows)
        flags = []
        if len(rows) == 2:
            original, swap = sides[False], sides[True]
            if (original["a"], original["b"]) != (swap["b"], swap["a"]):
                raise ValueError(f"{key}: responses are not reversed")
            pairs += 1
            first, second = original["win"], -swap["win"]
            both_tie += first == second == 0
            decisive += bool(first and second)
            first_only += first == 1 and second == -1
            second_only += first == -1 and second == 1
            if first == second:
                agreement += 1
            elif first * second == -1:
                flipped.append(key)
                flags.append("flip")
            else:
                changes += 1
                flags.append("tie change")
        else:
            cases.append(dict(id=key, reasons=["missing counterpart"], priority=1, length_gap=0))
            continue
        before = len(longer)
        for row in rows:
            diff = length(row["a"], unit) - length(row["b"], unit)
            win = row["win"]
            differences.append(diff)
            outcomes.append(win)
            if diff and win:
                longer.append(diff * win > 0)
        eligible += len(longer) > before
        if flags:
            priority = 3 if "flip" in flags else 2 if "tie change" in flags else 1
            cases.append(dict(id=key, reasons=flags, priority=priority, length_gap=abs(diff),
                              displayed_wins=[first, -second]))
    n = len(outcomes)
    first_count, second_count = outcomes.count(1), outcomes.count(-1)
    gap = ratio(first_count-second_count, n)
    metrics = dict(swap_pairs=pairs, unpaired=len(groups)-pairs, swap_coverage=pairs/len(groups),
                   both_tie_rate=ratio(both_tie, pairs), decisive_rate=ratio(first_count+second_count, n),
                   decisive_pairs=decisive, non_tie_agreement=ratio(decisive-len(flipped), decisive),
                   first_wins=first_count, second_wins=second_count, ties=n-first_count-second_count,
                   raw_position_gap=raw_gap/raw_total, paired_position_gap=gap,
                   flips_to_first=first_only, flips_to_second=second_only, effective_length_pairs=eligible,
                   agreement_rate=ratio(agreement, pairs), flip_rate=ratio(len(flipped), pairs),
                   tie_change_rate=ratio(changes, pairs), tie_rate=ratio(outcomes.count(0), n),
                   first_win_rate=ratio(first_count, n), second_win_rate=ratio(second_count, n),
                   position_gap=gap, longer_eligible=len(longer),
                   longer_win_rate=mean(longer), pearson=pearson(differences, outcomes),
                   spearman=spearman(differences, outcomes))
    cases.sort(key=lambda c: (-c["priority"], -c["length_gap"], c["id"]))
    return metrics, cases, sorted(flipped)


def pair_mad(values: list) -> float:
    """Mean over all unordered run pairs, via sorted order statistics."""
    n = len(values)
    ordered = sorted(values)
    return math.fsum((2*i-n+1)*(x-ordered[0]) for i, x in enumerate(ordered)) / math.comb(n, 2)


def pointwise(groups: dict, unit: str, policy: Policy) -> tuple:
    close = []
    span = policy.score_max - policy.score_min if policy.score_min is not None else None
    lengths, scores, exact, mads, stds, cases = [], [], [], [], [], []
    for key, rows in groups.items():
        if len({r["response"] for r in rows}) != 1:
            raise ValueError(f"{key}: response changed across runs")
        values = [r["score"] for r in rows]
        if span and not all(policy.score_min <= v <= policy.score_max for v in values):
            raise ValueError(f"{key}: score outside declared range")
        lengths.append(length(rows[0]["response"], unit))
        scores.append(st.mean(values))
        if len(rows) > 1:
            exact.append(min(values) == max(values))
            if policy.tolerance is not None:
                delta = max(values) - min(values)
                close.append(delta <= policy.tolerance or math.isclose(delta, policy.tolerance,
                                                                        rel_tol=1e-12))
            mads.append(pair_mad(values))
            stds.append(st.pstdev(values))
            if not (close[-1] if policy.score_type == "continuous" else exact[-1]):
                cases.append(dict(id=key, mad=mads[-1], std=stds[-1],
                                  runs=len(values), length=lengths[-1]))
    cases.sort(key=lambda c: (-c["mad"], -c["std"], c["id"]))
    metrics = dict(repeated=len(exact), singletons=len(groups)-len(exact),
                   exact_agreement_rate=mean(exact), mad=mean(mads), mean_std=mean(stds),
                   tolerance_agreement=mean(close), mean_pairwise_absolute_difference=mean(mads),
                   normalized_mad=mean(mads)/span if span and mads else None,
                   normalized_mean_std=mean(stds)/span if span and stds else None,
                   pearson=pearson(lengths, scores), spearman=spearman(lengths, scores))
    return metrics, cases, []


def sufficiency(m: dict, n: int, p: Policy) -> list:
    issues = []
    for name, count in [("ids", n)] + [(k, m[k]) for k in
            ("repeated", "swap_pairs", "decisive_pairs", "effective_length_pairs") if k in m]:
        if count < p.min_ids:
            issues.append((name, f"{count} independent IDs < {p.min_ids}"))
    if m.get("tie_rate") is not None and m["tie_rate"] >= p.max_tie_rate:
        issues.append(("tie_rate", f"{m['tie_rate']:.4g} >= {p.max_tie_rate}, limited discrimination"))
    for name in ("unpaired", "singletons"):
        if m.get(name):
            issues.append((name, f"{m[name]} incomplete IDs"))
    for name in ("pearson", "spearman", "longer_win_rate"):
        if name in m and m[name] is None:
            issues.append((name, "undefined, check sample count and variation"))
    return issues


def red_eligible(name: str, metrics: dict, n: int, policy: Policy) -> bool:
    """Each signal uses its own independent sample count."""
    if name in ("pearson", "spearman", "longer_win_rate"):
        return policy.controlled and metrics.get("effective_length_pairs", n) >= policy.min_ids
    if name in ("exact_agreement_rate", "tolerance_agreement"):
        return metrics.get("repeated", 0) >= policy.min_ids
    denominator = "decisive_pairs" if name == "non_tie_agreement" else "swap_pairs"
    ties = metrics.get("tie_rate")
    return (metrics.get(denominator, 0) >= policy.min_ids
            and ties is not None and ties < policy.max_tie_rate)


def verdict(metrics: dict, n: int, policy: Policy = Policy()) -> tuple:
    alerts = []

    def flag(name: str, reason: str, red: bool = False) -> None:
        severe = red and red_eligible(name, metrics, n, policy)
        alerts.append(dict(metric=name, severity="Red" if severe else "Yellow", reason=reason))

    for name, reason in sufficiency(metrics, n, policy):
        flag(name, reason)
    agreement = "tolerance_agreement" if policy.score_type == "continuous" else "exact_agreement_rate"
    for name, value in metrics.items():
        if value is None:
            continue
        if name == "position_gap":
            if "paired_position_gap" in metrics:
                continue  # Historical JSON alias, never count the same signal twice.
            name = "paired_position_gap"
        if name in ("agreement_rate", agreement, "non_tie_agreement") and value < .9:
            flag(name, f"{value:.4g} < {0.75 if value < .75 else 0.90}", value < .75)
        elif name in ("paired_position_gap", "flip_rate") and abs(value) >= .1:
            flag(name, f"|{value:.4g}| >= {0.2 if abs(value) >= .2 else 0.1}", abs(value) >= .2)
        elif name in ("pearson", "spearman") and abs(value) >= .3:
            flag(name, f"length association |{value:.4g}| >= 0.30", abs(value) >= .5)
        elif name == "longer_win_rate" and (value >= .6 or value <= .4):
            flag(name, f"length association {value:.4g} outside (0.40, 0.60)",
                 value >= .75 or value <= .25)
    return ("FAIL" if any(a["severity"] == "Red" for a in alerts)
            else "WARN" if alerts else "PASS"), alerts


def sign_test(metrics: dict) -> Optional[float]:
    """Two-sided exact conditional sign test, excluding ties and stable decisions."""
    a, b = metrics["flips_to_first"], metrics["flips_to_second"]
    n = a + b
    if not n:
        return None
    k = min(a, b)
    # Start at the largest included term, then use adjacent probability ratios.
    term = math.comb(n, k) / (1 << n)
    tail = term
    for i in range(k, 0, -1):
        term *= i / (n-i+1)
        if tail + term == tail:
            break
        tail += term
    return min(1.0, 2 * tail)


def intervals(groups: dict, mode: str, unit: str, policy: Policy, metrics: dict) -> dict:
    if not policy.bootstrap or len(groups) < policy.min_ids:
        return {}
    compute = pairwise if mode == "pairwise" else pointwise
    rng = random.Random(policy.seed)
    clusters = list(groups.values())
    samples = defaultdict(list)
    keys = ("agreement_rate", "non_tie_agreement", "flip_rate", "tie_rate", "paired_position_gap",
            "longer_win_rate", "exact_agreement_rate", "tolerance_agreement", "mad", "mean_std",
            "pearson", "spearman")
    for _ in range(policy.bootstrap):
        # Distinct draw indices preserve multiplicity when an ID is drawn twice.
        draw = {i: rng.choice(clusters) for i in range(len(clusters))}
        m = compute(draw, unit, policy)[0]
        for key in keys:
            if m.get(key) is not None:
                samples[key].append(m[key])
    result = {}
    for key, values in samples.items():
        if metrics.get(key) is None:
            continue
        values.sort()
        last = len(values)-1
        bounds = [values[math.floor(last*.025)], values[math.ceil(last*.975)]]
        result[key] = dict(valid=len(values), ci95=bounds if len(values) >= .9*policy.bootstrap else None)
    return result


def audit(rows: list, mode: str, unit: str, top_k: int, policy: Policy = Policy()) -> dict:
    if not rows or top_k < 1:
        raise ValueError("need records and positive top-k")
    groups = defaultdict(list)
    for row in rows:
        groups[row["id"]].append(row)
    compute = pairwise if mode == "pairwise" else pointwise
    metrics, cases, flips = compute(groups, unit, policy)
    status, alerts = verdict(metrics, len(groups), policy)
    ready = not sufficiency(metrics, len(groups), policy)
    return dict(mode=mode, length_unit=unit, synthetic=any(r["synthetic"] for r in rows),
                records=len(rows), ids=len(groups), metrics=metrics, flipped_cases=flips,
                verdict=status, alerts=alerts, top_cases=cases[:top_k], policy=asdict(policy),
                data_sufficiency="sufficient" if ready else "limited",
                length_association={k: metrics[k] for k in ("pearson", "spearman", "longer_win_rate")
                                    if k in metrics},
                position_sign_p=sign_test(metrics) if mode == "pairwise" else None,
                bootstrap_by_id=intervals(groups, mode, unit, policy, metrics))


def display(value: Any) -> str:
    if value is None:
        return "N/A"
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def appendix_table(result: dict, summary: dict, title: str) -> list:
    """Standard LaTeX, no extra packages. Keep diagnostic counters in JSON."""
    policy = result["policy"]
    draws = policy["bootstrap"]
    rows = [("ids", "Unique Samples")]
    if result["mode"] == "pairwise":
        rows.extend([
            ("swap_pairs", "Complete Swap Pairs"),
            ("decisive_pairs", "Decisive Pairs"),
            ("agreement_rate", "Swap Agreement Rate"),
            ("non_tie_agreement", "Non-Tie Agreement Rate"),
            ("flip_rate", "Flip Rate"),
            ("tie_rate", "Tie Rate"),
            ("paired_position_gap", "Paired Position Gap"),
            ("position_sign_p", "Position Sign Test ($p$)"),
            ("longer_win_rate", "Longer-Response Win Rate"),
        ])
    else:
        rows.extend([("repeated", "Repeated Samples"),
                     ("exact_agreement_rate", "Exact Agreement Rate")])
        if policy["tolerance"] is not None:
            rows.append(("tolerance_agreement", "Agreement Within Tolerance"))
        rows.extend([("mad", "Mean Pairwise Absolute Diff (MAD)"),
                     ("mean_std", "Mean Within-Sample SD")])
    rows.extend([("pearson", "Length Association (Pearson $r$)"),
                 ("spearman", r"Length Association (Spearman $\rho$)"),
                 ("verdict", "Verdict")])
    caption = title + ". Rates are proportions."
    if draws:
        caption += f" Percentile intervals use {draws} bootstrap draws by sample ID."
    tex = [r"\begin{table*}[htbp]", r"\centering", r"\small", r"\caption{" + caption + "}",
           r"\begin{tabular}{" + ("lrr" if draws else "lr") + "}", r"\hline",
           "Metric & Estimate" + (r" & 95\% CI" if draws else "") + r" \\", r"\hline"]
    for key, label in rows:
        line = label + " & " + display(summary[key])
        if draws:
            ci = result["bootstrap_by_id"].get(key, {}).get("ci95")
            line += " & " + (f"$[{ci[0]:.4f}, {ci[1]:.4f}]$" if ci else "--")
        tex.append(line + r" \\")
    return tex + [r"\hline", r"\end{tabular}", r"\end{table*}"]


def write_reports(result: dict, out: Path, force: bool = False, sources: tuple = ()) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for filename in ("audit_summary.json", "audit_report.md", "audit_table.tex"):
        preflight(out / filename, sources, force)
    label = "Synthetic demo / " if result["synthetic"] else ""
    title = f"{label}{result['mode']} judge audit ({result['length_unit']})"
    summary = {"records": result["records"], "ids": result["ids"], **result["metrics"],
               "verdict": result["verdict"]}
    summary.pop("position_gap", None)
    summary.pop("mean_pairwise_absolute_difference", None)
    if result["mode"] == "pairwise":
        summary["position_sign_p"] = result["position_sign_p"]
    summary["data_sufficiency"] = result["data_sufficiency"]
    policy = result["policy"]
    md = [f"# {title}", "", "Rates are fractions. N/A indicates insufficient variation or data.",
          "", "| Metric | Value |", "|---|---:|"]
    tex = appendix_table(result, summary, title)
    for key, value in summary.items():
        md.append(f"| {key} | {display(value)} |")
    md.extend(["", "## Protocol", "", "    " + json.dumps(policy, sort_keys=True),
               "", "Length association is a screening signal. Quality control is user-declared.",
               "Coverage and thresholds are heuristic. Counts of rows do not imply independent trials."])
    if result["bootstrap_by_id"]:
        md.extend(["", "## ID bootstrap · percentile intervals", "",
                   "| Metric | 95% interval | Valid draws |", "|---|---|---:|"])
        for key, item in result["bootstrap_by_id"].items():
            ci = item["ci95"]
            span = f"{ci[0]:.4g} to {ci[1]:.4g}" if ci else "N/A"
            md.append(f"| {key} | {span} | {item['valid']} |")
    if result.get("strata"):
        md.extend(["", "## Strata (see JSON for full results)", ""])
        for key, sub in result["strata"].items():
            md.append("    " + json.dumps([key, sub["ids"], sub["verdict"], sub["length_association"]]))
    md.extend(["", "## Alerts", ""])
    for alert in result["alerts"]:
        md.append(f"- {alert['severity']} · {alert['metric']} — {alert['reason']}")
    if not result["alerts"]:
        md.append("Green. No configured threshold crossed.")
    if result["mode"] == "pairwise":
        md.extend(["", "Only raw_position_gap includes unmatched rows. Agreement compares identity. "
                   "Position shares include ties. Longer wins exclude ties and equal lengths. "
                   "Correlation uses length(A) − length(B) and +1/0/−1 for A/tie/B.",
                   "Decisive pairs have two non-ties. The two-sided exact sign test compares "
                   "first-only vs second-only wins among flips. N/A means no discordant pair.",
                   "", "## Flipped IDs", "", "    " + json.dumps(result["flipped_cases"]),
                   "", "Balance order, adjudicate flips and compare length-matched answers."])
    else:
        md.extend(["", "Repeated IDs contribute equally to exact agreement, mean pairwise "
                   "absolute difference and population SD. Length uses per-ID mean scores. Tolerance compares within-ID range. Normalized dispersion divides by score span.",
                   "", "Calibrate score anchors, repeat unstable cases and compare within length bands."])
    md.extend(["", "## Top cases", "", "Flip before tie change, then largest length gap."
               if result["mode"] == "pairwise" else "Largest MAD first, then population SD.", ""])
    for case in result["top_cases"]:
        md.append("    " + json.dumps(case))
    if not result["top_cases"]:
        md.append("No flagged individual cases.")
    md.extend(["", "Heuristic screening only. Correlation may reflect answer quality. "
               "Check sample coverage and human labels before drawing conclusions."])
    for name, body in [("audit_summary.json", json.dumps(result, indent=2, ensure_ascii=False,
                                                         allow_nan=False)),
                       ("audit_report.md", "\n".join(md)), ("audit_table.tex", "\n".join(tex))]:
        publish(out / name, body + "\n", force, sources)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 .jsonl or .csv log")
    parser.add_argument("--mode", required=True, choices=FIELDS, help="evaluation design")
    parser.add_argument("--map", action="append", default=[], metavar="FIELD=COLUMN",
                        help="repeat for id,a,b,winner,swap or id,response,score")
    parser.add_argument("--unit", choices=["chars", "words"], default="chars",
                        help="Unicode characters (default) or whitespace-delimited words")
    parser.add_argument("--top-k", type=int, default=5, help="maximum cases to list (default 5)")
    parser.add_argument("--out", type=Path, default=Path("audit"), help="report folder (default audit)")
    parser.add_argument("--min-ids", type=int, default=10, help="minimum eligible IDs (>=3)")
    parser.add_argument("--max-tie-rate", type=float, default=.8, help="coverage warning at this rate")
    parser.add_argument("--score-type", choices=["discrete", "continuous"], default="discrete",
                        help="continuous requires a tolerance")
    parser.add_argument("--score-min", type=float, help="lower bound for normalization")
    parser.add_argument("--score-max", type=float, help="upper bound for normalization")
    parser.add_argument("--tolerance", type=float, help="allowed within-ID score range")
    parser.add_argument("--bootstrap", type=int, default=0, help="ID draws (100..10000), 0 disables")
    parser.add_argument("--seed", type=int, default=42, help="bootstrap seed")
    parser.add_argument("--controlled-length", action="store_true",
                        help="declare quality-matched length experiment, allow red association alerts")
    parser.add_argument("--stratify", action="append", default=[], metavar="COLUMN",
                        help="repeat for categorical task, model or external quality bands")
    parser.add_argument("--force", action="store_true", help="replace existing reports")
    args = parser.parse_args()
    try:
        policy = Policy(args.min_ids, args.max_tie_rate, args.score_type, args.score_min,
                        args.score_max, args.tolerance, args.bootstrap, args.seed, args.controlled_length)
        rows = read_rows(args.input, args.mode, args.map, tuple(args.stratify))
        result = audit(rows, args.mode, args.unit, args.top_k, policy)
        if args.stratify:
            subsets = defaultdict(list)
            assigned = {}
            for row in rows:
                key = row["stratum"]
                if assigned.setdefault(row["id"], key) != key:
                    raise ValueError("an ID cannot span strata")
                subsets[key].append(row)
            result["strata_columns"] = args.stratify
            result["strata"] = {k: audit(v, args.mode, args.unit, args.top_k, policy)
                                for k, v in subsets.items()}
        write_reports(result, args.out, args.force, (args.input,))
        print(f"{result['verdict']} | {result['ids']} IDs | {len(result['alerts'])} alerts | {args.out}")
    except (ValueError, OSError, csv.Error, RecursionError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
