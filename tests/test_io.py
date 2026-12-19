"""Regression tests shared by both independently installable writers."""
import errno
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[1] / "skills"
for skill in ("judge-bias-auditor", "vlm-claim-evidence-mapper"):
    sys.path.insert(0, str(SKILLS / skill / "scripts"))
import judge_io
import mapping_io


class ExclusiveWriteTests(unittest.TestCase):
    def test_link_unsupported(self):
        for writer in (judge_io, mapping_io):
            with self.subTest(writer=writer), tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / "new"
                with patch("os.link", side_effect=OSError(errno.ENOSYS, "no links")):
                    writer.publish(target, b"\0a\nb\r\n")
                self.assertEqual(target.read_bytes(), b"\0a\nb\r\n")
                self.assertEqual(list(target.parent.iterdir()), [target])

    def test_racing_creator(self):
        for writer in (judge_io, mapping_io):
            for failure in (FileExistsError, PermissionError):
                with self.subTest(writer=writer, failure=failure), tempfile.TemporaryDirectory() as folder:
                    target = Path(folder) / "new"

                    def collide(staged, path):
                        path.write_bytes(b"other writer")
                        raise failure("race")

                    with patch("os.link", side_effect=collide), self.assertRaises(FileExistsError) as ctx:
                        writer.publish(target, "mine")
                    if failure is FileExistsError:
                        self.assertEqual(str(ctx.exception), "race")
                    self.assertEqual(target.read_bytes(), b"other writer")
                    self.assertEqual(list(target.parent.iterdir()), [target])
