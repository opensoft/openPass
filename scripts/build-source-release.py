"""Build an openPass source release from a versioned assembly descriptor."""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory, gettempdir

from repo_shape import load_yaml

ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT / "releases"
REPOSITORY = "opensoft/openPass"
LEGS = ("code", "spec")
NUMBER = r"(?:0|[1-9]\d*)"
VERSION = re.compile(
    rf"v{NUMBER}\.{NUMBER}\.{NUMBER}(?:-(?:alpha|beta|rc)(?:\.{NUMBER})?)?", re.ASCII,
)
APACHE_LICENSE = "Apache-2.0"
OUTPUT = Path(gettempdir()) / "openpass-release-assets"


def git(repository: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "-c", "core.longpaths=true", "-C", str(repository), *args], stdin=subprocess.DEVNULL,
    )


def add_git_tree(archive, repository: Path, commit: str, prefix: str, gitlinks=()) -> None:
    timestamp = int(git(repository, "show", "-s", "--format=%ct", commit).strip())
    for record in git(repository, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not record:
            continue
        metadata, raw_path = record.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split(" ")
        path = raw_path.decode("utf-8")
        if mode == "160000" and kind == "commit" and path in gitlinks:
            continue
        relative = PurePosixPath(path)
        if (relative.is_absolute() or not relative.parts or relative.as_posix() != path
                or ".." in relative.parts or "\\" in path or ":" in path
                or kind != "blob" or mode not in ("100644", "100755")):
            raise ValueError(f"Unsafe or unsupported source path: {path!r}")
        content = git(repository, "cat-file", "blob", oid)
        add_bytes(archive, f"{prefix}/{path}", content, timestamp, mode=int(mode, 8) & 0o777)


def add_bytes(archive, path: str, content: bytes, timestamp: int, mode: int = 0o644) -> None:
    member = tarfile.TarInfo(path)
    member.size = len(content)
    member.mtime = timestamp
    member.mode = mode
    archive.addfile(member, io.BytesIO(content))


def prepare_checkout(checkout: Path, commit: str) -> dict:
    git(ROOT, "clone", "--quiet", "--shared", "--no-checkout", str(ROOT), str(checkout))
    git(checkout, "checkout", "--quiet", "--detach", commit)
    modules = git(checkout, "config", "--file", ".gitmodules", "--list").decode().splitlines()
    expected = {f"submodule.{role}.path={role}" for role in LEGS}
    expected.update(f"submodule.{role}.url=https://github.com/{REPOSITORY}-{role}.git" for role in LEGS)
    if set(modules) != expected or len(modules) != len(expected):
        raise ValueError("The release assembly must use the canonical code and spec repositories")
    git(checkout, "submodule", "update", "--init", "--checkout", "--depth", "1", "--", *LEGS)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/validate-pins.py"), "--root", str(checkout)],
        check=True,
    )

    legs = {}
    for role in LEGS:
        pin = load_yaml(checkout / f"contracts/{role}-pin.yaml")
        if pin["source_repository"] != f"{REPOSITORY}-{role}" or pin["submodule_path"] != role:
            raise ValueError(f"The {role} pin must name the canonical repository and path")
        if git(checkout / role, "rev-parse", "HEAD").decode().strip() != pin["commit"]:
            raise ValueError(f"The {role} checkout differs from its verified pin")
        legs[role] = {
            "repository": pin["source_repository"],
            "commit": pin["commit"],
            "tree_sha256": pin["digests"]["tree_sha256"],
        }
    return legs


def write_bundle(checkout: Path, descriptor: dict, provenance: dict, bundle: Path) -> None:
    version = provenance["version"]
    commit = provenance["assembly"]["commit"]
    legs = provenance["legs"]
    prefix = f"openPass-{version}"
    timestamp = int(git(checkout, "show", "-s", "--format=%ct", commit).strip())
    license_bytes = None
    if descriptor.get("code_license") == APACHE_LICENSE:
        if git(checkout / "code", "ls-tree", "--name-only", legs["code"]["commit"], "--", "LICENSE"):
            raise ValueError("The pinned code already carries LICENSE")
        license_bytes = (RELEASES / f"{APACHE_LICENSE}.txt").read_bytes()
        provenance["added_files"] = {
            "code/LICENSE": {"spdx": APACHE_LICENSE, "sha256": hashlib.sha256(license_bytes).hexdigest()},
        }

    with (
        bundle.open("wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w|") as archive,
    ):
        add_git_tree(archive, checkout, commit, prefix, gitlinks=LEGS)
        for role, leg in legs.items():
            add_git_tree(archive, checkout / role, leg["commit"], f"{prefix}/{role}")
        if license_bytes is not None:
            add_bytes(archive, f"{prefix}/code/LICENSE", license_bytes, timestamp)
        manifest = (json.dumps(provenance, sort_keys=True, indent=2) + "\n").encode()
        add_bytes(archive, f"{prefix}/SOURCE-MANIFEST.json", manifest, timestamp)


def main() -> None:
    versions = {path.stem: path for path in RELEASES.glob("*.json") if VERSION.fullmatch(path.stem)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", choices=sorted(versions), help="reviewed release descriptor")
    parser.add_argument("--verify-tag", action="store_true", help="require the annotated tag used for publication")
    args = parser.parse_args()

    version_file = versions[args.tag]
    tag = version_file.stem
    descriptor = json.loads(version_file.read_bytes())
    commit = descriptor["assembly"]
    if not re.fullmatch(r"[a-f\d]{40}", commit, re.ASCII) or descriptor.get("code_license") not in (None, APACHE_LICENSE):
        parser.error("invalid release descriptor")
    subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", commit, "HEAD"], check=True)
    if args.verify_tag:
        ref = f"refs/tags/{tag}"
        if git(ROOT, "cat-file", "-t", ref).strip() != b"tag":
            parser.error("publication requires an annotated tag")
        if git(ROOT, "rev-parse", f"{ref}^{{commit}}").decode().strip() != commit:
            parser.error("the release tag does not identify the recorded assembly commit")

    if OUTPUT.is_symlink():
        parser.error("the release output directory must not be a symlink")
    OUTPUT.mkdir(exist_ok=True)
    bundle_name = f"openPass-{tag}-source.tar.gz"
    with TemporaryDirectory(prefix="openpass-release-", dir=OUTPUT) as scratch:
        checkout = Path(scratch) / "assembly"
        legs = prepare_checkout(checkout, commit)
        provenance = {"version": tag, "assembly": {"repository": REPOSITORY, "commit": commit}, "legs": legs}
        bundle = Path(scratch) / bundle_name
        write_bundle(checkout, descriptor, provenance, bundle)
        with bundle.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        bundle.replace(OUTPUT / bundle_name)
        (OUTPUT / "SHA256SUMS").write_text(f"{digest}  {bundle_name}\n", encoding="utf-8", newline="\n")
        print(f"{digest}  {OUTPUT / bundle_name}")


if __name__ == "__main__":
    main()
