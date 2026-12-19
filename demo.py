"""Replay two offline examples. Optionally save the terminal output as asciicast v2."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent


def run(out, say):
    def cli(*args):
        subprocess.run([sys.executable, *args], cwd=ROOT, check=True,
                       stdout=subprocess.DEVNULL)

    say("01  NASA  /  核对已经标注的回答")
    report = out / "photo.md"
    cli("skills/vlm-claim-evidence-mapper/scripts/validate_mapping.py",
        "docs/field/mapping.json", "--markdown", report)
    for line in report.read_text(encoding="utf-8").splitlines():
        if line.startswith(("Total claims:", "- direct_visible:", "- inferred:", "- unsupported:")):
            say("    " + line)
        if line.startswith("| 10 |"):
            fields = line.split("|")
            say(f"    {fields[2].strip()} → {fields[3].strip()}")
            say("    " + fields[6].strip())
    say("02  合成裁判日志  /  交换两条回答的顺序")
    judge = "skills/judge-bias-auditor"
    cli(judge + "/scripts/audit_judge.py", judge + "/examples/pairwise_biased.jsonl",
        "--mode", "pairwise", "--out", out / "pairs")
    data = json.loads((out / "pairs/audit_summary.json").read_text(encoding="utf-8"))
    m = data["metrics"]
    flips = m["flips_to_first"] + m["flips_to_second"]
    say(f'    {m["swap_pairs"]} 对中有 {flips} 对胜负翻转')
    say(f'    裁判风险 {data["verdict"]}（此合成样例故意包含偏差）')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Save a paced terminal replay")
    args = parser.parse_args()
    (ROOT / "audit").mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="demo-", dir=str(ROOT / "audit")))
    events = []

    def say(line):
        print(line, flush=True)
        events.append([round(len(events) * 0.8, 2), "o", line + "\r\n"])
        if args.record:
            time.sleep(0.8)

    run(out, say)
    if args.record:
        header = {"version": 2, "width": 90, "height": 16}
        with (out / "demo.cast").open("x", encoding="utf-8", newline="\n") as stream:
            for row in [header, *events]:
                print(json.dumps(row, ensure_ascii=False), file=stream)
    print("查看输出", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
