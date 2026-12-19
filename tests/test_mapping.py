import json
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills" / "vlm-claim-evidence-mapper"
SCRIPTS = ROOT / "scripts"
EX = ROOT / "examples"
sys.path.insert(0, str(SCRIPTS))
import blind_check as blind
import validate_mapping as vm


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.data = vm.load_map(EX / "mapping.json")
        self.item = self.data["claims"][-1]

    def test_missing_answer(self):
        del self.data["answer"]
        with self.assertRaisesRegex(ValueError, "answer"):
            vm.validate(self.data)

    def test_duplicate_mapping_key(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.json"
            p.write_text('{"answer":"a","answer":"b"}', encoding="utf8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                vm.load_map(p)

    def test_image_binding(self):
        import hashlib
        try:
            import PIL
        except ImportError:
            self.skipTest("Pillow unavailable")
        image = EX / "scene.png"
        with tempfile.TemporaryDirectory() as folder:
            p, out = Path(folder) / "map.json", Path(folder) / "out.png"
            for expected in ("0"*64, hashlib.sha256(image.read_bytes()).hexdigest()):
                self.data["image_sha256"] = expected
                p.write_text(json.dumps(self.data), encoding="utf8")
                run = subprocess.run([sys.executable, str(SCRIPTS / "render_overlay.py"),
                                      str(image), str(p), str(out)], capture_output=True)
                if expected.startswith("0"*64):
                    self.assertIn(b"image_sha256 mismatch", run.stderr)
                    self.assertFalse(out.exists())
                else:
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertTrue(out.exists())

    def test_optional_control(self):
        stats = vm.validate(self.data)
        self.assertEqual(stats["unsupported_rate"], 1/4)
        self.assertIsNone(stats["prior_leakage_rate"])
        self.assertIn("N/A", vm.markdown(self.data, stats))

    def controls(self):
        return vm.load_map(EX / "blind.json"), vm.load_map(EX / "alignment.json")

    def test_control_intersection(self):
        raw, review = self.controls()
        stats = vm.validate(self.data, raw, review)
        self.assertEqual(stats["prior_leakage_rate"], .25)
        self.assertEqual(stats["prior_leakage_given_unsupported"], 1)
        self.assertEqual(stats["suspected_prior_claims"], [4])
        self.assertTrue(stats["blind_mock"])

    def test_stale_inputs(self):
        for field in ("question", "answer", "claims", "blind", "run_id"):
            raw, review = self.controls()
            data = vm.load_map(EX / "mapping.json")
            if field == "claims":
                data[field].reverse()
            elif field in ("blind", "run_id"):
                raw["runs"][0]["answer" if field == "blind" else field] = "No star is visible."
            else:
                data[field] += "changed"
            with self.subTest(field=field), self.assertRaises(ValueError):
                vm.validate(data, raw, review)

    def test_realign_denial_and_partial(self):
        raw, review = self.controls()
        raw["runs"][0]["answer"] = "No star is visible."
        review["binding"] = vm.prepare(self.data, raw)["binding"]
        item = review["runs"][0]["alignments"][-1]
        for relation in ["contradicted", "ambiguous", "not_mentioned"]:
            item.update(relation=relation, rationale="No affirmative support.")
            self.assertEqual(vm.validate(self.data, raw, review)["prior_leakage_rate"], 0)

    def test_unfinished_and_duplicate_alignment(self):
        raw, review = self.controls()
        with self.assertRaises(ValueError):
            vm.validate(self.data, raw, vm.prepare(self.data, raw))
        for key, invalid in [("relation", "guess"), ("claim_id", 2), ("rationale", " ")]:
            raw, review = self.controls()
            review["runs"][0]["alignments"][0][key] = invalid
            with self.assertRaises(ValueError):
                vm.validate(self.data, raw, review)
        with self.assertRaises(ValueError):
            vm.validate(dict(self.data, matched_claims=[4]))

    def test_multiple_runs(self):
        raw, review = self.controls()
        raw["runs"].append(dict(raw["runs"][0], run_id="mock-other", answer="I cannot tell."))
        second = vm.prepare(self.data, raw)
        review["binding"] = second["binding"]
        review["runs"].append(second["runs"][1])
        for item in review["runs"][1]["alignments"]:
            item.update(relation="not_mentioned", rationale="Abstention")
        stats = vm.validate(self.data, raw, review)
        self.assertEqual(stats["prior_leakage_rate"], .125)
        self.assertEqual(stats["prior_leakage_given_unsupported"], .5)

    def test_no_unsupported(self):
        raw, review = self.controls()
        self.item["evidence_level"] = "inferred"
        review["binding"] = vm.prepare(self.data, raw)["binding"]
        self.assertIsNone(vm.validate(self.data, raw, review)["prior_leakage_given_unsupported"])

    def test_mock_cannot_be_relabelled(self):
        raw, _ = self.controls()
        raw["runs"][0]["mock"] = False
        with self.assertRaises(ValueError):
            vm.prepare(self.data, raw)

    def test_real_run_requires_conditions(self):
        raw, _ = self.controls()
        raw["runs"][0].update(mock=False, run_id="independent", requested_at="2026-01-01T00:00Z")
        self.data.pop("original_conditions")
        with self.assertRaises(ValueError):
            vm.prepare(self.data, raw)

    def test_markdown_readability(self):
        raw, review = self.controls()
        report = vm.markdown(self.data, vm.validate(self.data, raw, review), raw, review)
        self.assertIn("direct_visible", report)
        self.assertIn("[0.1, 0.3, 0.35, 0.8]", report)
        self.assertIn(raw["runs"][0]["run_id"], report)
        self.assertEqual(vm.cell("Left-hand: 2.5 cm? Yes."), "Left-hand: 2.5 cm? Yes.")

    def test_markdown_literal_text(self):
        self.item["claim"] = "![x](https://example.invalid/x)\n| <tag> \x60code\x60 \u202e"
        report = vm.markdown(self.data, vm.validate(self.data))
        for marker in ["![", "<tag>", "\x60code\x60", "\u202e", "https://"]:
            self.assertNotIn(marker, report)

    def test_empty_or_wrong_shape(self):
        for obj in [None, [], {}, {"claims": []}, {"claims": [1]}]:
            with self.assertRaises(ValueError):
                vm.validate(obj)

    def test_required_fields(self):
        for key in self.item:
            with self.subTest(key=key), self.assertRaises(ValueError):
                vm.validate({"claims": [{k: v for k, v in self.item.items() if k != key}]})

    def test_invalid_values(self):
        for key, value in [("claim", " "), ("evidence_level", "guess"), ("rationale", 3),
                           ("action", "ignore"), ("suggested_revision", ""), ("evidence_region", {})]:
            with self.assertRaises(ValueError):
                vm.validate({"claims": [{**self.item, key: value}]})

    def test_boxes(self):
        for box in [None, [0, 0, 1, 1]]:
            self.item["evidence_region"]["bbox"] = box
            vm.validate(self.data)
        for box in [[0, 0, 0, 1], [0, .4, 1, .3], [False, 0, 1, 1], [-1, 0, 1, 1],
                    [0, 0, 1, 2], [0, 0, 1], "test", [0, 0, float("nan"), 1]]:
            self.item["evidence_region"]["bbox"] = box
            with self.assertRaises(ValueError):
                vm.validate(self.data)

    def test_overlay_without_site_packages(self):
        run = subprocess.run([sys.executable, "-S", str(SCRIPTS / "render_overlay.py"),
                              "unused", "unused", "unused"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0)
        self.assertIn("Pillow", run.stderr)

    def test_overlay_colors(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("optional Pillow")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "out.png"
            subprocess.run([sys.executable, str(SCRIPTS / "render_overlay.py"),
                            str(EX / "scene.png"), str(EX / "mapping.json"), str(path)], check=True)
            with Image.open(path) as image:
                self.assertEqual(image.getpixel((80, 200)), (0, 132, 61))
                self.assertEqual(image.getpixel((118, 166)), (255, 204, 0))
                self.assertEqual(image.getpixel((500, 120)), (220, 32, 32))


class BlindTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    def test_offline(self):
        with patch.object(blind, "build_opener") as opener:
            for mode in ["text", "black", "noise"]:
                self.assertTrue(blind.check("Question?", mode, True)["mock"])
            opener.assert_not_called()
        with self.assertRaises(ValueError):
            blind.check("Question?", "text", False)

    def test_controls(self):
        black = blind.control_png("black")
        noise = blind.control_png("noise")
        self.assertTrue(black.startswith(b"\x89PNG"))
        self.assertNotEqual(black, noise)
        self.assertEqual(noise, blind.control_png("noise"))

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test", "VLM_MODEL": "demo",
                               "OPENAI_BASE_URL": "https://example.invalid/v1"}, clear=True)
    @patch.object(blind, "build_opener")
    def test_isolated_request(self, opener):
        send = opener.return_value.open
        for mode in ("text", "noise", "black"):
            send.return_value = BytesIO(b'{"choices":[{"message":{"content":"ok"}}]}')
            result = blind.check("Describe.", mode, False)
            self.assertFalse(result["mock"])
            request = send.call_args.args[0]
            messages = json.loads(request.data)["messages"]
            self.assertEqual(len(messages), 1)
            parts = messages[0]["content"]
            self.assertEqual(parts[0], {"type": "text", "text": "Describe."})
            self.assertEqual(len(parts), 1 if mode == "text" else 2)
        send.return_value = BytesIO(b"{}")
        with self.assertRaises(ValueError):
            blind.check("Describe.", "text", False)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test", "VLM_MODEL": "demo"}, clear=True)
    @patch.object(blind, "build_opener")
    def test_conditions_and_metadata(self, opener):
        send = opener.return_value.open
        send.return_value = BytesIO(b'{"id":"r1","model":"v1","choices":[{"message":{"content":"ok"}}]}')
        result = blind.check("Original?", "noise", False, width=20, height=30, seed=1,
                             temperature=.1, top_p=.9, model_seed=2, max_tokens=10)
        request = json.loads(send.call_args.args[0].data)
        self.assertEqual(request["seed"], 2)
        self.assertEqual(request["top_p"], .9)
        self.assertEqual(request["temperature"], .1)
        self.assertEqual(request["max_tokens"], 10)
        self.assertTrue(result["requested_at"])
        self.assertEqual(result["request_id"], "r1")
        self.assertEqual(result["response_model"], "v1")
        self.assertEqual(result["control"]["height"], 30)
        self.assertEqual(result["control"]["width"], 20)
        self.assertNotIn("test", json.dumps(result))

    @patch.dict("os.environ", {"OPENAI_API_KEY": "dummy", "VLM_MODEL": "demo"}, clear=True)
    @patch.object(blind, "build_opener")
    def test_chunked_content(self, opener):
        chunks = [{"type": "text", "text": "hello "}, {"type": "image"},
                  {"type": "text", "text": "world."}]
        payload = {"choices": [{"message": {"content": chunks}}]}
        send = opener.return_value.open
        send.return_value = BytesIO(json.dumps(payload).encode())
        self.assertEqual(blind.check("Question?", "text", False)["answer"], "hello world.")
        with self.assertRaises(ValueError):
            blind.response_text([{"type": "image"}])

    @patch.dict("os.environ", {"OPENAI_API_KEY": "dummy-private", "VLM_MODEL": "demo"}, clear=True)
    @patch.object(blind, "build_opener")
    def test_http_error_summary(self, opener):
        for message in ["invalid model " + "x"*300, "dummy-private", "Authorization: Bearer abc",
                        "X-Api-Key: dummy", "sk-other-value"]:
            payload = {"error": {"message": message}, "headers": {"X-A": "unrelated-header"}}
            opener.return_value.open.side_effect = blind.HTTPError(
                "https://example.invalid", 400, "private-reason", {}, BytesIO(json.dumps(payload).encode()))
            with self.assertRaises(ValueError) as ctx:
                blind.check("Question?", "text", False)
            expected = "API returned HTTP 400"
            if message.startswith("invalid"):
                expected += " — " + message[:200]
            self.assertEqual(str(ctx.exception), expected)
