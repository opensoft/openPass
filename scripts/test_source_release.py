"""Regression checks for version selection and the publication tag gate."""

import contextlib
import importlib
import io
import unittest
from unittest.mock import patch

builder = importlib.import_module("build-source-release")


class ReleaseTests(unittest.TestCase):
    def test_supported_tags(self):
        for tag in ("v0.1.0", "v0.2.0-alpha", "v0.2.0-beta", "v1.0.0-rc",
                    "v0.2.0-alpha.1", "v0.2.0-beta.2", "v1.0.0-rc.10"):
            with self.subTest(tag=tag):
                self.assertIsNotNone(builder.VERSION.fullmatch(tag))

    def test_reject_ambiguous_and_unsafe_tags(self):
        for tag in ("0.2.0", "v01.2.0", "v1.2", "v1.2.3-alpha.01", "v1.2.3-alpha.",
                    "v1.2.3-ALPHA", "v1.2.3-nightly", "v1.2.3-rc1", "v1.2.3+build",
                    "v1.2.3-beta/other", "v1.2.3-rc\n", "v1.2.3-alpha;exit"):
            with self.subTest(tag=tag):
                self.assertIsNone(builder.VERSION.fullmatch(tag))

    def test_no_release_without_reviewed_descriptor(self):
        with patch("sys.argv", ["build", "v999999.0.0-rc"]), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                builder.main()
            self.assertEqual(error.exception.code, 2)

    def test_unverified_preview_tag_fails_before_packaging(self):
        for answers, reason in (([b"commit"], "annotated tag"),
                                ([b"tag", b"0" * 40], "recorded assembly commit")):
            with (
                self.subTest(reason=reason),
                patch("sys.argv", ["build", "v0.2.0-alpha", "--verify-tag"]),
                patch.object(builder.subprocess, "run"),
                patch.object(builder, "git", side_effect=answers),
                patch.object(builder, "prepare_checkout") as package,
                contextlib.redirect_stderr(io.StringIO()) as message,
            ):
                with self.assertRaises(SystemExit):
                    builder.main()
                self.assertIn(reason, message.getvalue())
                package.assert_not_called()


if __name__ == "__main__":
    unittest.main()
