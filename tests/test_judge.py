import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "judge-bias-auditor"
sys.path.insert(0, str(ROOT / "scripts"))
import audit_judge as judge


class StatisticsTests(unittest.TestCase):
    def test_mtbench_identity_to_position(self):
        from import_mtbench import convert

        def prompt(a, b):
            return "\n".join(f"[The Start of Assistant {s}'s Answer]\n{t}\n[The End of Assistant {s}'s Answer]"
                             for s, t in zip("AB", (a, b)))
        row = dict(turn=1, judge=["gpt-4", "pair-v2"], question_id=81,
                   g1_user_prompt=prompt("X", "Y"), g2_user_prompt=prompt("Y", "X"),
                   g1_winner="model_1", g2_winner="model_1")
        self.assertEqual([v["winner"] for v in convert(row)], ["A", "B"])
        row["g2_winner"] = "model_2"
        self.assertEqual([v["winner"] for v in convert(row)], ["A", "A"])
        row["g2_user_prompt"] = prompt("Y", "Z")
        with self.assertRaises(ValueError):
            list(convert(row))

    def test_duplicate_score(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "run.jsonl"
            p.write_text('{"id":"a","response":"ok","score":1,"score":5}', encoding="utf8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key: score"):
                judge.read_rows(p, "pointwise", [])

    def test_correlations(self):
        self.assertEqual(judge.ranks([3, 2, 2, 1]), [4, 2.5, 2.5, 1])
        self.assertAlmostEqual(judge.pearson([1, 2, 3], [6, 4, 2]), -1)
        self.assertAlmostEqual(judge.spearman([1, 1, 2], [1, 2, 3]), math.sqrt(.75))
        self.assertEqual(judge.pair_mad([1, 4, 7]), 4)

    def test_undefined(self):
        for func in [judge.pearson, judge.spearman]:
            for x in [[], [1], [2, 2]]:
                self.assertIsNone(func(x, list(range(len(x)))))
            with self.assertRaises(ValueError):
                func([1], [])

    def test_thresholds(self):
        for key, values in [("agreement_rate", [.9, .75, .74]),
                            ("position_gap", [.09, -.1, .2]),
                            ("longer_win_rate", [.5, .4, .75]),
                            ("pearson", [.29, -.3, -.5])]:
            for value, status in zip(values, ["PASS", "WARN", "FAIL"]):
                metrics = {key: value, "swap_pairs": 10, "tie_rate": 0}
                self.assertEqual(judge.verdict(metrics, 10, judge.Policy(controlled=True))[0], status)
        self.assertIn("0.75", judge.verdict({"agreement_rate": .5}, 10)[1][0]["reason"])


class LogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def read(self, content, mode="pointwise", mappings=(), ext="csv"):
        path = self.root / ("input." + ext)
        path.write_text(content, encoding="utf-8-sig")
        return judge.read_rows(path, mode, list(mappings))

    def test_csv_swaps(self):
        rows = self.read("sample,a,b,choice,swap\n1,x,yy,A,0\n1,yy,x,B,1\n"
                         "2,x,yy,A,0\n2,yy,x,A,1\n3,x,yy,tie,0\n3,yy,x,B,1\n"
                         "4,x,yy,tie,0\n4,yy,x,tie,1\n",
                         "pairwise", ["id=sample", "winner=choice"])
        result = judge.audit(rows, "pairwise", "chars", 1)
        m = result["metrics"]
        self.assertEqual(result["flipped_cases"], ["2"])
        self.assertEqual(m["agreement_rate"], .5)
        self.assertEqual(m["flip_rate"], .25)
        self.assertEqual(m["tie_change_rate"], .25)
        self.assertEqual(m["tie_rate"], 3/8)
        self.assertEqual(m["position_gap"], 1/8)
        self.assertEqual(m["longer_win_rate"], .2)
        self.assertEqual(len(result["top_cases"]), 1)
        self.assertEqual(result["top_cases"][0]["id"], "2")

    def test_repeated(self):
        rows = self.read("id,response,rating\n1,hi,2\n1,hi,2\n2,hi there,1\n"
                         "2,hi there,3\n2,hi there,5\n3,hi there again,4", mappings=["score=rating"])
        m = judge.audit(rows, "pointwise", "words", 2)["metrics"]
        self.assertEqual(m["exact_agreement_rate"], .5)
        self.assertAlmostEqual(m["mad"], 4/3)
        self.assertAlmostEqual(m["mean_std"], math.sqrt(8/3)/2)
        self.assertAlmostEqual(m["pearson"], 1)
        self.assertEqual(m["singletons"], 1)

    def test_incomplete(self):
        rows = self.read("id,a,b,winner,swap\nx,a,b,tie,false", "pairwise")
        result = judge.audit(rows, "pairwise", "chars", 5)
        self.assertIsNone(result["metrics"]["agreement_rate"])
        self.assertIsNone(result["metrics"]["longer_win_rate"])
        self.assertEqual(result["verdict"], "WARN")
        rows = self.read("id,response,score\nx,text,1")
        self.assertIsNone(judge.audit(rows, "pointwise", "chars", 1)["metrics"]["mad"])

    def test_bad_rows(self):
        for body in ["", "id,response,score\n", "id,response\nx,x",
                     "id,response,score\nx,,2", "id,response,score\nx,t,NaN",
                     "id,response,score\nx,t,inf", "id,id,score\nx,x,1"]:
            with self.assertRaises(ValueError):
                self.read(body)
        for body in ["{", "[]", "{}", '{"id":1,"response":"x","score":true}']:
            with self.assertRaises(ValueError):
                self.read(body, ext="jsonl")
        for row in ["x,a,b,C,1", "x,a,b,A,maybe"]:
            with self.assertRaises(ValueError):
                self.read("id,a,b,winner,swap\n" + row, "pairwise")

    def test_bad_groups(self):
        for row in ["x,a,b,A,1", "x,b,a,A,0"]:
            rows = self.read("id,a,b,winner,swap\nx,a,b,B,0\n" + row, "pairwise")
            with self.assertRaises(ValueError):
                judge.audit(rows, "pairwise", "chars", 5)
        with self.assertRaises(ValueError):
            judge.audit(self.read("id,response,score\nx,a,1\nx,b,2"), "pointwise", "words", 1)

    def test_demo_reports(self):
        for mode, name in [("pairwise", "pairwise_biased"), ("pointwise", "pointwise_runs")]:
            rows = judge.read_rows(ROOT / "examples" / (name + ".jsonl"), mode, [])
            result = judge.audit(rows, mode, "chars", 5)
            self.assertEqual(result["verdict"], "FAIL")
            self.assertTrue(result["synthetic"])
            judge.write_reports(result, self.root, force=True)
            self.assertEqual(json.loads((self.root / "audit_summary.json").read_text(encoding="utf8")), result)
            for file in ["audit_report.md", "audit_table.tex"]:
                self.assertIn("Synthetic demo", (self.root / file).read_text(encoding="utf8"))

def pairs(wins):
    return [dict(id=str(i), swap=s, a="a" if s else "bb", b="bb" if s else "a",
                 win=-w if s else w, synthetic=True)
            for i, w in enumerate(wins) for s in [False, True]]


def points(count, noise=None, scale=1):
    return [dict(id=str(i), response="x"*(i+1), score=(i % 2 + d)*scale, synthetic=True)
            for i in range(count) for d in ([0] if noise is None else [0, noise])]


class ReviewTests(unittest.TestCase):
    def test_high_tie(self):
        result = judge.audit(pairs([1, -1]*3+[0]*94), "pairwise", "chars", 5)
        m = result["metrics"]
        self.assertEqual(m["tie_rate"], .94)
        self.assertEqual(m["decisive_pairs"], 6)
        self.assertEqual(m["both_tie_rate"], .94)
        self.assertEqual(result["verdict"], "WARN")
        self.assertEqual(result["data_sufficiency"], "limited")

    def test_balanced_and_degenerate(self):
        for choices, expected in [([1, -1]*10, "PASS"), ([0]*20, "WARN")]:
            rows = pairs(choices)
            result = judge.audit(rows, "pairwise", "chars", 5)
            self.assertEqual(result["verdict"], expected)
            self.assertEqual(result, judge.audit(rows[::-1], "pairwise", "chars", 5))

    def test_zero_swap_coverage(self):
        result = judge.audit(pairs([1]*10)[::2], "pairwise", "chars", 5)
        self.assertEqual(result["metrics"]["raw_position_gap"], 1)
        self.assertIsNone(result["metrics"]["paired_position_gap"])
        self.assertEqual(result["verdict"], "WARN")

    def test_two_samples(self):
        result = judge.audit(points(2), "pointwise", "chars", 5, judge.Policy(controlled=True))
        self.assertAlmostEqual(result["metrics"]["pearson"], 1)
        self.assertEqual(result["verdict"], "WARN")

    def test_continuous_scale(self):
        for scale in (1, 100):
            policy = judge.Policy(score_type="continuous", score_min=0, score_max=2*scale,
                                  tolerance=.001*scale)
            r = judge.audit(points(20, 1e-6, scale), "pointwise", "chars", 5, policy)
            self.assertEqual(r["verdict"], "PASS")
            self.assertEqual(r["metrics"]["exact_agreement_rate"], 0)
            self.assertEqual(r["metrics"]["tolerance_agreement"], 1)
            self.assertAlmostEqual(r["metrics"]["normalized_mad"], 5e-7)
            self.assertAlmostEqual(r["metrics"]["normalized_mean_std"], 2.5e-7)

    def test_score_validation(self):
        with self.assertRaises(ValueError):
            judge.Policy(score_type="continuous")
        with self.assertRaises(ValueError):
            judge.audit(points(10, 1), "pointwise", "chars", 5,
                        judge.Policy(score_min=0, score_max=1))

    def test_association_needs_controls(self):
        for controlled, status in [(False, "WARN"), (True, "FAIL")]:
            result = judge.audit(pairs([1]*20), "pairwise", "chars", 5,
                                 judge.Policy(controlled=controlled))
            self.assertEqual(result["verdict"], status)
            self.assertEqual(result["length_association"]["longer_win_rate"], 1)

    def test_cluster_bootstrap(self):
        rows = pairs([1, -1]*10)
        policy = judge.Policy(bootstrap=100, seed=33)
        a = judge.audit(rows, "pairwise", "chars", 5, policy)
        b = judge.audit(rows, "pairwise", "chars", 5, policy)
        self.assertEqual(a, b)
        ci = a["bootstrap_by_id"]
        self.assertEqual(ci["paired_position_gap"]["ci95"], [0, 0])
        self.assertLess(ci["longer_win_rate"]["ci95"][0], ci["longer_win_rate"]["ci95"][1])
        c = judge.audit(points(20, 1), "pointwise", "chars", 5, policy)
        self.assertEqual(c["bootstrap_by_id"]["mad"]["ci95"], [1, 1])

    def test_sign_test(self):
        rows = pairs([1]*12)
        for row in rows:
            row["win"] = 1
        result = judge.audit(rows, "pairwise", "chars", 5)
        self.assertEqual(result["position_sign_p"], 2/4096)
        self.assertEqual(result["verdict"], "FAIL")

    def test_equal_length(self):
        rows = pairs([1, -1]*6)
        for row in rows:
            row.update(a=row["a"][0], b=row["b"][0])
        result = judge.audit(rows, "pairwise", "chars", 5)
        self.assertEqual(result["verdict"], "WARN")
        self.assertIsNone(result["metrics"]["longer_win_rate"])

    def test_single_tie_does_not_suppress_swap_alerts(self):
        for count in (20, 100):
            rows = pairs([1]*count)
            for row in rows:
                if row["swap"]:
                    row["win"] = 0
            report = judge.audit(rows, "pairwise", "chars", 3)
            self.assertEqual(report["metrics"]["decisive_pairs"], 0)
            self.assertEqual(report["metrics"]["agreement_rate"], 0)
            self.assertEqual(report["metrics"]["paired_position_gap"], .5)
            self.assertEqual(report["metrics"]["tie_rate"], .5)
            self.assertEqual(report["data_sufficiency"], "limited")
            self.assertEqual(report["verdict"], "FAIL")
            red = [a["metric"] for a in report["alerts"] if a["severity"] == "Red"]
            self.assertCountEqual(red, ["paired_position_gap", "agreement_rate"])

    def test_independent_denominators(self):
        m = dict(swap_pairs=10, decisive_pairs=9, tie_rate=.5, agreement_rate=0,
                 flip_rate=.3, paired_position_gap=.2, non_tie_agreement=.2)
        def reds(metrics, policy=judge.Policy()):
            alerts = judge.verdict(metrics, 100, policy)[1]
            return {a["metric"] for a in alerts if a["severity"] == "Red"}

        self.assertEqual(reds(m), {"agreement_rate", "flip_rate", "paired_position_gap"})
        self.assertIn("non_tie_agreement", reds(dict(m, decisive_pairs=10)))
        self.assertFalse(reds(dict(m, tie_rate=.8)))
        self.assertFalse(reds(dict(m, swap_pairs=9)))
        for kind, field in [("continuous", "tolerance_agreement"), ("discrete", "exact_agreement_rate")]:
            policy = judge.Policy(score_type=kind, tolerance=.1)
            self.assertFalse(reds({field: 0, "repeated": 9}, policy))
            self.assertEqual(reds({field: 0, "repeated": 10}, policy), {field})
        length = dict(tie_rate=.9, decisive_pairs=0, effective_length_pairs=10, pearson=.8)
        self.assertEqual(reds(length, judge.Policy(controlled=True)), {"pearson"})
        self.assertFalse(reds(dict(length, effective_length_pairs=9), judge.Policy(controlled=True)))
        self.assertFalse(reds(length))

    def test_appendix_ci_switch(self):
        for draws in (0, 100):
            with tempfile.TemporaryDirectory() as d:
                r = judge.audit(pairs([1, -1]*6), "pairwise", "chars", 3,
                                judge.Policy(bootstrap=draws))
                judge.write_reports(r, Path(d))
                tex = (Path(d) / "audit_table.tex").read_text(encoding="utf8")
                self.assertEqual(r"95\% CI" in tex, bool(draws))
                self.assertIn("Swap Agreement Rate", tex)
                self.assertNotIn(r"raw\_position", tex)
                self.assertEqual("$[1.0000, 1.0000]$" in tex, bool(draws))
                self.assertIn("raw_position_gap", r["metrics"])
