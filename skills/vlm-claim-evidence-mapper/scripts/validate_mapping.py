"""Validate a claim map and summarize manually aligned blind matches."""
import argparse
import json
import math
import hashlib
import re
import unicodedata
from collections import Counter
from pathlib import Path
import sys
from typing import Any, Optional

# Embedded Python may omit the script directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapping_io import publish


LEVELS = ("direct_visible", "inferred", "unsupported")


def required(obj: dict, key: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"expected nonempty string for {key}")
    return value


def check_claim(claim: dict) -> None:
    if not isinstance(claim, dict):
        raise ValueError("expected object")
    required(claim, "claim")
    required(claim, "rationale")
    level = required(claim, "evidence_level")
    if level not in LEVELS:
        raise ValueError("invalid evidence_level")
    region = claim.get("evidence_region")
    if not isinstance(region, dict):
        raise ValueError("expected evidence_region object")
    required(region, "description")
    box = region.get("bbox")
    if box is not None:
        if (not isinstance(box, list) or len(box) != 4 or
                not all(type(x) in (float, int) and 0 <= x <= 1 and math.isfinite(x)
                        for x in box) or box[0] >= box[2] or box[1] >= box[3]):
            raise ValueError("invalid normalized bbox")
    if level == "unsupported" or "action" in claim or "suggested_revision" in claim:
        if required(claim, "action") not in ("rewrite", "delete"):
            raise ValueError("invalid action")
        required(claim, "suggested_revision")


def validate(data: dict, blind: Optional[dict] = None, alignment: Optional[dict] = None) -> dict:
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list) or not data["claims"]:
        raise ValueError("claims must be a nonempty array")
    required(data, "answer")
    claims = data["claims"]
    for i, claim in enumerate(claims, 1):
        try:
            check_claim(claim)
        except ValueError as error:
            raise ValueError(f"claim #{i}: {error}") from error
    if "matched_claims" in data or "blind" in data:
        raise ValueError("legacy matches cannot be reused, prepare a fresh alignment")
    counts = Counter(c["evidence_level"] for c in claims)
    rates = {key: counts[key] / len(claims) for key in LEVELS}
    stats = dict(total=len(claims), counts={k: counts[k] for k in LEVELS}, rates=rates,
                 unsupported_rate=rates["unsupported"], suspected_prior_claims=[],
                 prior_leakage_rate=None, prior_leakage_given_unsupported=None,
                 blind_mock=None, run_results=[])
    if blind is None and alignment is None:
        return stats
    if not isinstance(alignment, dict) or not isinstance(blind, dict):
        raise ValueError("both blind and alignment files are required")
    template = prepare(data, blind)
    if alignment.get("binding") != template["binding"]:
        raise ValueError("stale alignment: regenerate after input changes")
    method = required(alignment, "method")
    if method not in ("human", "agent", "joint"):
        raise ValueError("method must be human, agent or joint")
    entries = alignment.get("runs")
    if not isinstance(entries, list) or len(entries) != len(template["runs"]):
        raise ValueError("expected one alignment per run")
    seen = set()
    hits = 0
    for expected, result in zip(template["runs"], entries):
        if not isinstance(result, dict) or result.get("run_id") != expected["run_id"]:
            raise ValueError("wrong run ID or ordering")
        items = result.get("alignments")
        if not isinstance(items, list) or len(items) != len(claims):
            raise ValueError("align every claim exactly once")
        leaks = []
        for i, item in enumerate(items, 1):
            if (not isinstance(item, dict) or type(item.get("claim_id")) is not int
                    or item["claim_id"] != i or item.get("relation") not in RELATIONS):
                raise ValueError(f"invalid or missing alignment at #{i}")
            required(item, "rationale")
            if item["relation"] == "entailed" and claims[i-1]["evidence_level"] == "unsupported":
                leaks.append(i)
        stats["run_results"].append(dict(run_id=result["run_id"], suspected_prior_claims=leaks))
        hits += len(leaks)
        seen.update(leaks)
    n = len(entries)
    u = counts["unsupported"]
    stats.update(prior_leakage_rate=hits/(len(claims)*n),
                 prior_leakage_given_unsupported=hits/(u*n) if u else None,
                 suspected_prior_claims=sorted(seen), blind_mock=blind["runs"][0]["mock"],
                 method=method, binding=template["binding"])
    return stats


RELATIONS = ("entailed", "contradicted", "not_mentioned", "ambiguous")


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def prepare(data: dict, blind: dict) -> dict:
    validate(data)
    question = required(data, "question")
    prompt_hash = hashlib.sha256(question.encode()).hexdigest()
    binding = dict(prompt_sha256=prompt_hash, answer_hash=digest(required(data, "answer")),
                   claims_hash=digest(data["claims"]), blind_hash=digest(blind),
                   mapping_hash=digest(data))
    if not isinstance(blind, dict) or not isinstance(blind.get("runs"), list) or not blind["runs"]:
        raise ValueError("expected output from blind_check.py")
    ids = set()
    runs = []
    identity = None
    for run in blind["runs"]:
        if not isinstance(run, dict) or run.get("prompt_sha256") != prompt_hash:
            raise ValueError("blind prompt mismatch")
        required(run, "answer")
        run_id = required(run, "run_id")
        group = (required(run, "model"), run.get("mock"), run.get("mode"))
        if (type(group[1]) is not bool or group[2] not in ("black", "noise", "text")
                or run_id in ids or (identity is not None and group != identity)):
            raise ValueError("invalid, duplicate or mixed runs")
        if group[1] != run_id.startswith("mock-"):
            raise ValueError("inconsistent mock label")
        if not group[1]:
            required(data, "original_conditions")
            required(run, "requested_at")
            if not isinstance(run.get("sampling"), dict):
                raise ValueError("missing generation conditions")
        identity = group
        ids.add(run_id)
        runs.append(dict(run_id=run_id, alignments=[
            dict(claim_id=i, relation="", rationale="") for i in range(1, len(data["claims"])+1)]))
    return dict(binding=binding, method="", runs=runs)


DANGEROUS = frozenset("|<>[]()!`*_~#")


def cell(value: Any) -> str:
    flat = " ".join(str(value).split())
    safe = "".join(c for c in flat if unicodedata.category(c) not in ("Cc", "Cf"))
    literal = "".join(f"&#{ord(c)};" if c in DANGEROUS else c for c in safe)
    # Break auto-links without obscuring ordinary punctuation.
    return re.sub(r"(?i)\b(https?|ftp):(?=//)", r"\1&#58;", literal)


def display_run_id(value: str) -> str:
    return value if re.fullmatch(r"[A-Za-z0-9_-]+", value) else cell(value)


def percent(value: Optional[float]) -> str:
    return "N/A" if value is None else f"{value:.2%}"


def markdown(data: dict, stats: dict, blind: Optional[dict] = None,
             alignment: Optional[dict] = None) -> str:
    lines = ["# Claim evidence audit", "", cell(data.get("source", "")), "",
             f"Total claims: {stats['total']}", ""]
    for level, rate in stats["rates"].items():
        lines.append(f"- {level}: {stats['counts'][level]} ({rate:.2%})")
    lines.append(f"- Unsupported rate: {stats['unsupported_rate']:.2%}")
    if stats["blind_mock"]:
        lines.extend(["", "**Synthetic mock only. No model measurement.**", ""])
    lines.extend([f"- Prior leakage / all claims: {percent(stats['prior_leakage_rate'])}",
                  f"- Prior leakage / unsupported: {percent(stats['prior_leakage_given_unsupported'])}",
                  "", "These are mean repeat rates over controls, not causal estimates."])
    if blind and alignment:
        lines.extend(["", f"Alignment method: {stats['method']}. Only explicit entailments count.",
                      "", "Original conditions: " + cell(data.get("original_conditions", "unknown"))])
        for run, review, result in zip(blind["runs"], alignment["runs"], stats["run_results"]):
            lines.extend(["", f"### Control {display_run_id(run['run_id'])}", "",
                          f"Mode: {run['mode']}. Model: {cell(run['model'])}.",
                          "", "Blind answer: " + cell(run["answer"]), "",
                          f"Suspected unsupported repeats: {result['suspected_prior_claims']}", ""])
            for item in review["alignments"]:
                lines.append(f"- #{item['claim_id']} {item['relation']} — {cell(item['rationale'])}")
    lines.extend(["", "## Source response", ""])
    if data.get("question"):
        lines.extend(["Question: " + cell(data["question"]), ""])
    lines.extend(["Answer: " + cell(data["answer"]), "",
                  "Unsupported means the image does not establish the claim. Check external facts separately.",
                  "", "| # | Claim | Level | Region | Box | Rationale | Action | Revision |",
                  "|---|---|---|---|---|---|---|---|"])
    for i, c in enumerate(data["claims"], 1):
        r = c["evidence_region"]
        row = [str(i), cell(c["claim"]), c["evidence_level"], cell(r["description"]),
               json.dumps(r["bbox"]) if r.get("bbox") is not None else "—",
               cell(c["rationale"]), c.get("action", ""), cell(c.get("suggested_revision", ""))]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_map(path: Path) -> dict:
    result = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(result, dict):
        raise ValueError(f"{path} must contain an object")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mapping", type=Path, help="UTF-8 claim map JSON")
    parser.add_argument("--blind", type=Path, help="raw control bundle")
    parser.add_argument("--prepare-alignment", type=Path, help="write a blank bound review template")
    parser.add_argument("--alignment", type=Path, help="completed review template")
    parser.add_argument("--markdown", type=Path, help="report output")
    parser.add_argument("--force", action="store_true", help="replace existing output only")
    args = parser.parse_args()
    try:
        data = load_map(args.mapping)
        blind = load_map(args.blind) if args.blind else None
        sources = (args.mapping, args.blind, args.alignment)
        if args.prepare_alignment:
            if args.alignment or args.markdown or not blind:
                parser.error("--prepare-alignment needs --blind and is a separate step")
            body = json.dumps(prepare(data, blind), indent=2) + "\n"
            publish(args.prepare_alignment, body, args.force, sources)
            return
        review = load_map(args.alignment) if args.alignment else None
        stats = validate(data, blind, review)
        if args.markdown:
            publish(args.markdown, markdown(data, stats, blind, review), args.force, sources)
        print(json.dumps(stats, indent=2))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
