"""Offline controls for the openWallet assembly release check."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import check_wallet_release as gate


TAG = "wallet-v1.6"
COMMIT = "1" * 40
ROOT = Path("pass")
WALLET = Path("wallet")
PINS = {"spec": "2" * 40, "code": "3" * 40}
DATA = b'{"fixtureVersion":1}\n'
HEADER = f"""schema_version: 1
kind: openxwallet-contract-release-digest-inventory
repository: opensoft/openWallet
bundle_tag: {TAG}
digest_algorithm: sha256
digest_source: raw_git_blob
path_order: bytewise_utf8
entries:
"""


def inventory(paths):
    return (HEADER + "".join(
        f"- path: {path}\n  git_mode: '100644'\n  digest: {gate.sha256(DATA)}\n"
        for path in paths
    )).encode()


class ReleaseTests(unittest.TestCase):
    def test_wallet_directory_is_separate_from_git_arguments(self):
        wallet = Path("wallet checkout") / "release files"
        with patch.object(subprocess, "check_output", return_value=COMMIT.encode()) as run:
            self.assertEqual(gate.release_commit(wallet, TAG, COMMIT), COMMIT)
            run.assert_called_once()
            self.assertEqual(run.call_args.kwargs["cwd"], wallet)
            self.assertEqual(run.call_args.args[0], [
                "git", "--no-optional-locks", "--no-replace-objects", "rev-parse", "--verify",
                "--end-of-options", "refs/tags/" + TAG + "^{commit}",
            ])

    def test_invalid_release_inputs_stop_before_git(self):
        with patch.object(gate, "git") as read:
            for label in ("main", "--help", "wallet-v1", "wallet-v1.6/other", "wallet-v\uff11.\uff16", TAG + "\n"):
                with self.subTest(tag=label), self.assertRaisesRegex(ValueError, "release tag"):
                    gate.release_commit(WALLET, label, COMMIT)
            with self.assertRaisesRegex(ValueError, "full commit"):
                gate.release_commit(WALLET, TAG, COMMIT[:8])
            read.assert_not_called()

    def test_tag_is_bound_to_approved_commit(self):
        with patch.object(gate, "git", return_value=COMMIT.encode()) as read:
            self.assertEqual(gate.release_commit(WALLET, TAG, COMMIT), COMMIT)
            read.assert_called_once_with(WALLET, "rev-parse", "--verify", "--end-of-options",
                                         "refs/tags/" + TAG + "^{commit}")
            with self.assertRaisesRegex(ValueError, "approved commit"):
                gate.release_commit(WALLET, TAG, "9" * 40)

    def test_pin_matches_gitlink_and_full_tree(self):
        pin = f"""schema_version: 1
kind: pinned_contract_manifest
submodule_path: spec
source_repository: opensoft/openWallet-spec
leg_role: spec
revision_kind: commit
commit: "{PINS['spec']}"
digest_algorithm: sha256
digest_definition: sorted-ls-tree-r-v1
digests:
  tree_sha256: "{'f' * 64}"
"""
        with (
            patch.object(gate, "entry", return_value=("160000", "commit", PINS["spec"])),
            patch.object(gate, "blob", return_value=pin.encode()) as read,
            patch.object(gate, "git", return_value=b"wallet/spec"),
            patch.object(gate, "tree_digest", return_value="f" * 64) as digest,
        ):
            self.assertEqual(gate.leg_pin(WALLET, COMMIT, "openWallet", "spec"), PINS["spec"])
            for source, wrong in [(PINS["spec"], COMMIT), ("openWallet-spec", "openWallet-code"),
                                  ("sorted-ls-tree-r-v1", "checkout")]:
                read.return_value = pin.replace(source, wrong).encode()
                with self.subTest(source=source), self.assertRaises(ValueError):
                    gate.leg_pin(WALLET, COMMIT, "openWallet", "spec")
            read.return_value = pin.encode()
            digest.return_value = "a" * 64
            with self.assertRaisesRegex(ValueError, "tree digest"):
                gate.leg_pin(WALLET, COMMIT, "openWallet", "spec")

    def test_inventory_checks_other_entries_too(self):
        paths = sorted([*gate.REQUIRED, "code/contracts/other.yaml"])
        raw = inventory(paths)
        with patch.object(gate, "blob", return_value=DATA) as read:
            count, found = gate.verify_inventory(WALLET, PINS, TAG, raw)
            self.assertEqual(count, 4)
            self.assertEqual(set(found), set(gate.REQUIRED))
            read.assert_any_call(WALLET / "code", PINS["code"], "contracts/other.yaml", "100644")
            for changed in (
                raw.replace(b"raw_git_blob", b"checkout"),
                raw.replace(TAG.encode(), b"wallet-v1.7"),
                raw.replace(b"opensoft/openWallet", b"other/wallet"),
                raw.replace(gate.sha256(DATA).encode(), b"sha256:changed", 1),
                inventory(paths + [paths[-1]]), inventory(paths[::-1]),
                inventory(["spec/contracts/../other.json"]), inventory(["code/contracts/sub//file"]),
                inventory(["other/contracts/file"]), inventory(["spec/contracts/*.json"]),
            ):
                with self.subTest(raw=changed[:70]), self.assertRaises(ValueError):
                    gate.verify_inventory(WALLET, PINS, TAG, changed)
            read.return_value = DATA.replace(b"\n", b"\r\n")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                gate.verify_inventory(WALLET, PINS, TAG, raw)

    def test_symlink_and_changed_mode_rejected_before_read(self):
        with patch.object(gate, "git") as read:
            for git_mode, declared in (("120000", "120000"), ("100755", "100644"), ("100644", None)):
                read.return_value = f"{git_mode} blob {COMMIT}\tname\0".encode()
                with self.subTest(mode=git_mode), self.assertRaisesRegex(ValueError, "mode"):
                    gate.blob(WALLET, COMMIT, "name", declared)
            self.assertTrue(all(call.args[1] == "ls-tree" for call in read.call_args_list))

    def test_each_missing_member_prevents_both_replays(self):
        with (
            patch.object(gate, "release_commit", return_value=COMMIT),
            patch.object(gate, "leg_pin", return_value=COMMIT),
            patch.object(gate, "git", return_value=COMMIT.encode()),
            patch.object(gate, "blob") as read,
            patch.object(gate, "replay", return_value={"lookup": "ok", "handoff": "ok"}) as replay,
        ):
            for missing in [*gate.REQUIRED, None]:
                raw = inventory(sorted(path for path in gate.REQUIRED if path != missing))
                read.side_effect = lambda repo, rev, path, *args: raw if repo == WALLET else DATA
                receipt = gate.verify(ROOT, WALLET, TAG, COMMIT)
                self.assertEqual(receipt["inventory"], gate.sha256(raw))
                if missing:
                    self.assertEqual(receipt["missing"], [missing])
                    self.assertNotIn("consumer_checks", receipt)
                    replay.assert_not_called()
                else:
                    self.assertEqual(receipt["missing"], [])
                    replay.assert_called_once_with(ROOT / "code", COMMIT, dict.fromkeys(gate.REQUIRED, DATA))

    def test_cli_cannot_report_approval_for_pending_or_failed_checks(self):
        with (
            patch.object(sys, "argv", ["check", "wallet", TAG, COMMIT]),
            patch.dict(gate.os.environ),
            patch.object(gate, "verify") as verify,
        ):
            for missing, status in (([], 0), ([gate.SCHEMA], 3)):
                verify.return_value = {"missing": missing}
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(gate.main(), status)
                self.assertEqual(json.loads(output.getvalue())["missing"], missing)
            verify.side_effect = subprocess.CalledProcessError(1, ["node", "redacted-input"])
            with contextlib.redirect_stderr(io.StringIO()) as errors, contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(gate.main(), 1)
            self.assertNotIn("redacted-input", errors.getvalue())
            self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
