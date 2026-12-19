"""Convert one LMSYS MT-Bench pair-v2 matchup. No network or model calls."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_judge import unique_object
from judge_io import publish


def answers(prompt):
    a, b = [], []
    for side in "AB":
        start, end = [f"[The {tag} of Assistant {side}'s Answer]" for tag in ("Start", "End")]
        if prompt.count(start) != 1 or prompt.count(end) != 1:
            raise ValueError("missing or ambiguous answer delimiters")
        a.append(prompt.index(start))
        tail = prompt.split(start)[1]
        if end not in tail or not tail.split(end)[0].strip():
            raise ValueError("empty or malformed answer")
        b.append(tail.split(end)[0].strip())
    if a[1] <= prompt.index("[The End of Assistant A's Answer]"):
        raise ValueError("overlapping answer boundaries")
    return b


def convert(row):
    if row["turn"] != 1 or row["judge"] != ["gpt-4", "pair-v2"]:
        raise ValueError("expected single-turn GPT-4 pair-v2")
    ab, ba = [answers(row[g+"_user_prompt"]) for g in ("g1", "g2")]
    if ab != ba[::-1]:
        raise ValueError("answers were not swapped exactly")
    for game, pair, labels in [("g1", ab, "AB"), ("g2", ba, "BA")]:
        winner = {"model_1": labels[0], "model_2": labels[1], "tie": "tie"}[row[game+"_winner"]]
        yield dict(id=row["question_id"], a=pair[0], b=pair[1], winner=winner, swap=game=="g2")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--models", nargs=2, required=True, metavar=("MODEL_1","MODEL_2"))
    args = p.parse_args()
    seen, lines = set(), []
    try:
        with args.source.open(encoding="utf-8-sig") as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                row = json.loads(line, object_pairs_hook=unique_object)
                if [row["model_1"], row["model_2"]] != args.models or row["judge"] != ["gpt-4","pair-v2"]:
                    continue
                if row["question_id"] in seen:
                    raise ValueError("duplicate question ID")
                seen.add(row["question_id"])
                lines.extend(json.dumps(x, ensure_ascii=False) for x in convert(row))
        if not seen:
            raise ValueError("no matching ordered model pair")
        publish(args.output, "\n".join(lines)+"\n", inputs=(args.source,))
        print(f"{len(seen)} questions, {len(lines)} judgments")
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as err:
        p.error(f"at or after line {locals().get('i', 0)}: {err}")


if __name__ == "__main__":
    main()
