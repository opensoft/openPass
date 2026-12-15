"""Check approved openWallet release inputs and exercise the pinned openPass consumer."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from repo_shape import Refusal, YamlError, parse_yaml, tree_digest

ROOT = Path(__file__).resolve().parents[1]
LOOKUP = "spec/contracts/openwallet-passkey-lookup/passkey-lookup-v1.fixtures.json"
SCHEMA = "spec/contracts/openwallet-passkey-handoff/reference-preview-v1.schema.json"
HANDOFF = "spec/contracts/openwallet-passkey-handoff/handoff-preview-v1.fixtures.json"
CASES = {"lookup": (LOOKUP,), "handoff": (SCHEMA, HANDOFF)}
REQUIRED = (LOOKUP, SCHEMA, HANDOFF)
# The runners use built-in Node modules only. Never execute files from the wallet.
CONSUMER = (
    "package.json",
    "src/api/problems.ts",
    "src/human-vault/wallet-lookup.ts",
    "src/human-vault/wallet-passkeys.ts",
    "src/human-vault/web/wallet-reference.mjs",
    "tests/qualification/wallet-conformance-artifact.ts",
    "tests/qualification/wallet-lookup-conformance.ts",
    "tests/qualification/wallet-handoff-conformance.ts",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-optional-locks", "--no-replace-objects", *args], cwd=repo,
        stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=45,
    )


def entry(repo, revision, name):
    row = git(repo, "ls-tree", "-z", revision, "--", ":(literal)" + name)
    require(row.endswith(b"\0") and row.count(b"\0") == 1, "Missing Git entry: " + name)
    head, path = row[:-1].split(b"\t", 1)
    require(path == name.encode(), "Unexpected Git path")
    return head.decode("ascii").split()


def blob(repo, revision, name, expected_mode="100644"):
    mode, kind, oid = entry(repo, revision, name)
    require(kind == "blob" and mode == expected_mode and mode in ("100644", "100755"),
            "Wrong Git mode for " + name)
    return git(repo, "cat-file", "blob", oid)


def document(data, expected):
    record = parse_yaml(data.decode("utf-8"))
    require(isinstance(record, dict) and type(record.get("schema_version")) is int
            and record["schema_version"] == 1, "Unsupported manifest version")
    for key, value in expected.items():
        require(record.get(key) == value, "Unexpected manifest field: " + key)
    return record


def leg_pin(root, revision, product, role):
    mode, kind, commit = entry(root, revision, role)
    require((mode, kind) == ("160000", "commit"), "Missing gitlink for " + role)
    pin = document(blob(root, revision, f"contracts/{role}-pin.yaml"), {
        "kind": "pinned_contract_manifest", "leg_role": role, "submodule_path": role,
        "source_repository": f"opensoft/{product}-{role}", "commit": commit,
        "revision_kind": "commit", "digest_algorithm": "sha256",
        "digest_definition": "sorted-ls-tree-r-v1",
    })
    leg = root / role
    checkout = Path(git(leg, "rev-parse", "--show-toplevel").decode().strip())
    require(checkout.resolve() == leg.resolve(), "Initialize the " + role + " submodule")
    digests = pin.get("digests")
    require(isinstance(digests, dict) and tree_digest(leg, commit) == digests.get("tree_sha256"),
            "Pinned tree digest mismatch for " + role)
    return commit


def resolve_release(wallet, tag, approved):
    if not re.fullmatch(r"wallet-v\d+(?:\.\d+)+", tag, re.ASCII):
        raise ValueError("Expected a wallet release tag")
    require(re.fullmatch("[0-9a-f]{40}", approved), "Expected the approved full commit ID")
    # Only a locally listed release can supply the ref and inventory filename.
    names = git(wallet, "for-each-ref", "--format=%(refname:strip=2)", "refs/tags/wallet-v*")
    requested = tag.encode("ascii")
    match = next((name for name in names.split(b"\n") if name == requested), None)
    if match is None:
        raise ValueError("Wallet release tag is missing")
    release = match.decode("ascii")
    ref = f"refs/tags/{release}^{{commit}}"
    actual = git(wallet, "rev-parse", "--verify", "--end-of-options", ref).decode().strip()
    require(actual == approved, "Wallet tag does not resolve to the approved commit")
    return release, actual


def sha256(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def verify_inventory(wallet, pins, tag, raw):
    inventory = document(raw, {
        "kind": "openxwallet-contract-release-digest-inventory", "repository": "opensoft/openWallet",
        "bundle_tag": tag, "digest_algorithm": "sha256", "digest_source": "raw_git_blob",
        "path_order": "bytewise_utf8",
    })
    entries = inventory.get("entries")
    require(isinstance(entries, list) and entries, "Empty or malformed inventory")
    verified = {}
    previous = ""
    for item in entries:
        require(isinstance(item, dict), "Invalid inventory entry")
        path = item.get("path")
        require(isinstance(path, str) and re.fullmatch(r"(?:code|spec)/contracts/[A-Za-z0-9_./-]+", path)
                and not {"", ".", ".."}.intersection(path.split("/")), "Invalid contract path")
        require(path > previous, "Inventory paths must be unique and ordered")
        previous = path
        role, relative = path.split("/", 1)
        data = blob(wallet / role, pins[role], relative, item.get("git_mode"))
        require(item.get("digest") == sha256(data), "Raw Git digest mismatch for " + path)
        if path in REQUIRED:
            verified[path] = data
    return len(entries), verified


def replay(code, commit, inputs):
    with TemporaryDirectory(prefix="openpass-contract-") as folder:
        work = Path(folder)
        for name in CONSUMER:
            out = work / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(blob(code, commit, name))
        results = {}
        for case, paths in CASES.items():
            args = []
            for name in paths:
                artifact = work / Path(name).name
                artifact.write_bytes(inputs[name])
                args.extend([str(artifact), sha256(inputs[name])])
            runner = f"tests/qualification/wallet-{case}-conformance.ts"
            result = subprocess.run(["node", runner, *args], cwd=work, capture_output=True,
                                    stdin=subprocess.DEVNULL, text=True, timeout=60, check=True)
            results[case] = result.stdout.strip()
        return results


def verify(root, wallet, tag, approved):
    tag, commit = resolve_release(wallet, tag, approved)
    pins = {role: leg_pin(wallet, commit, "openWallet", role) for role in ("spec", "code")}
    raw = blob(wallet, commit, f"contracts/releases/{tag}.digests.yaml")
    count, artifacts = verify_inventory(wallet, pins, tag, raw)
    revision = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    consumer = leg_pin(root, revision, "openPass", "code")
    missing = [path for path in REQUIRED if path not in artifacts]
    result = {
        "openPass": revision, "consumer": consumer, "tag": tag, "openWallet": commit,
        "wallet_pins": pins, "inventory": sha256(raw), "verified_entries": count,
        "artifacts": {path: sha256(data) for path, data in artifacts.items()}, "missing": missing,
    }
    if not missing:
        result["consumer_checks"] = replay(root / "code", consumer, artifacts)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wallet", type=Path, help="Local openWallet assembly with both legs initialized")
    parser.add_argument("tag", help="Approved wallet release tag")
    parser.add_argument("commit", help="Independently approved full wallet assembly commit")
    args = parser.parse_args()
    os.environ["GIT_NO_REPLACE_OBJECTS"] = "1"
    os.environ["GIT_NO_LAZY_FETCH"] = "1"
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    try:
        result = verify(ROOT, args.wallet.resolve(), args.tag, args.commit)
    except (OSError, ValueError, Refusal, YamlError, subprocess.SubprocessError) as error:
        # Do not print fixture contents, provider responses or local paths in a receipt.
        reason = str(error) if type(error) is ValueError else type(error).__name__
        print(f"Wallet contract check failed: {reason}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 3 if result["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
