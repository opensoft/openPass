# openPass

The ASSEMBLY ROOT of the `openpass` project — the repository you clone.
It holds no product code of its own: it holds the manifest that says what this
project IS, the two legs as submodules, and the pins that say which commit of
each leg this project is.

Scaffolded from [opensoft/openRepoShape](https://github.com/opensoft/openRepoShape)
at `472b3914883bd11bbff3a3ff3efa3125e36191e8`. Elected by Brett Heap on 2026-11-20, against
`openxFactory docs/project-repo-schema.md`.

## Get started

```sh
git clone --recurse-submodules https://github.com/opensoft/openPass.git
cd openPass
make bootstrap
```

Where this root keeps a `GNUmakefile` or a `makefile`, which GNU make reads
before `Makefile`, run `python3 scripts/bootstrap.py` (`python` on Windows)
instead, here and below: it is what the shape's `make bootstrap` runs. There,
`make park` and `make resume` below work only where that file holds them, or
includes a Makefile that does.

`make bootstrap` puts each leg on the `main` branch **at its
pinned commit** (so you are not staring at a detached HEAD) where that loses
no commit, and says why where it does not, runs the three neutral validators,
and prints whatever review authority a wallet register names for this project
— or says plainly that authority is not wallet-carried here, and continues.

### Parking work for another workstation

Unfinished work moves between machines as a RECORD, not as a folder:

```sh
make park                  # before you leave this workstation
# on the next one:
git clone --recurse-submodules https://github.com/opensoft/openPass.git
cd openPass && make bootstrap && make resume
```

`make park` commits and pushes every open feature worktree and records what
it parked; `make resume` recreates those worktrees here and un-commits the
work, leaving it in your tree as you left it. `ARGS=--dry-run` rehearses
either one and writes nothing. The mechanics are the Speckit git extension's
— `setup-openspeckit` installs it, and both targets refuse by name when it is
missing — and `resume` REFUSES a feature whose branch has moved since the
park rather than resetting over somebody else's commit. Nothing under
`worktrees/` is ever committed, pushed or synced, on either side.

## The three legs

| role | repository | path | holds |
|---|---|---|---|
| assembly | `opensoft/openPass` | `.` | this manifest, the pins, the gate |
| spec | `opensoft/openPass-spec` | `spec/` | requirements, decisions, acceptance |
| code | `opensoft/openPass-code` | `code/` | the implementation and its tests |

All three carry the GitHub topic `xf-project-openpass`, so the organisation's own search
surfaces the group without a checkout.

## Reading private legs in CI: a GitHub App first, `SHAPE_LEGS_TOKEN` as fallback

If `opensoft/openPass-spec` or `opensoft/openPass-code` is **private or internal**,
the `validate` workflow's default `GITHUB_TOKEN` cannot clone it as a
submodule.

Preferred: a dedicated GitHub App — permissions **Contents: Read-only** and
**Metadata: Read**, installed on this organisation with access to the legs —
mints a short-lived token at run time:

```sh
gh secret set SHAPE_LEGS_APP_ID --org <your-org> --body '<app id>'
gh secret set SHAPE_LEGS_APP_PRIVATE_KEY --org <your-org> < app-private-key.pem
```

Fallback: a fine-grained **`SHAPE_LEGS_TOKEN`** PAT, `contents:read` on the
LEGS ONLY:

```sh
gh secret set SHAPE_LEGS_TOKEN --org <your-org> --body '<token>'
```

**On the GitHub Free plan, set these as REPOSITORY secrets.** GitHub delivers
an ORGANISATION secret only to PUBLIC repositories on Free, so on a private
repository `secrets.SHAPE_LEGS_APP_ID` is the empty string — silently — the
App steps skip, and `validate` goes GREEN with the lockstep pin check degraded
away rather than red. Use `--repo <org>/<Repo>` in place of `--org <your-org>`
above, or upgrade the organisation to Team. (Measured on InkRouter,
2026-09-04.)

The root repository itself is always readable by the workflow's own default
token, so `actions/checkout` never carries a `token:` override — putting a
legs-scoped credential there instead is what broke the ROOT checkout with a
403 the first time a PAT was tried for real. Whichever credential resolves is
read only inside the guarded "fetch the legs (submodules)" step, scoped to
that step's `env:`, and used through a `git -c url.<...>.insteadOf=<...>`
rewrite covering both HTTPS and SSH leg URLs — it never touches the root
checkout.

`validate` tries the App first — a `mint a leg-reader token from the GitHub
App` step, scoped by `repositories:` to the legs this organisation itself
owns (a leg under a different owner is excluded with a warning, since an
installation token is per-owner) — and falls back to `SHAPE_LEGS_TOKEN` when
the App is not configured. A configured App that fails to mint fails the job
outright, naming both secrets and the required installation, rather than
degrading.

Without either credential the workflow does not go red on that account: it
checks out the root without submodules, tries `git submodule update --init
--recursive` best-effort, and — if that fails — still runs the naming and
manifest checks, skips `validate-pins.py` with a warning explaining why, and
only fails outright if a credential (App or PAT) **is** configured and the
fetch still failed — naming which source it used. That presence check reads
job-level `env: SHAPE_LEGS_APP_SET` / `SHAPE_LEGS_TOKEN_SET` booleans rather
than the `secrets` context directly in the step's `if:` — the `secrets`
context is not allowed in a step-level `if:` expression, and using it there
makes GitHub reject the whole workflow file instead of just that step. A
`.gitmodules` that git refuses fails the run too, whatever the credential,
naming the key or line.

## The lockstep invariant

For each leg, THREE things name the same commit and they move in ONE commit:

1. the **gitlink** — the `160000` entry recorded at the leg's path
2. **`commit:`** in `contracts/<role>-pin.yaml`
3. every **`.github/workflows/*.yml` `@<sha>`** reference naming that leg

`python3 scripts/validate-pins.py` (also `make pins`, also the `validate` check
on every pull request) refuses if they disagree, and recomputes the leg's tree
digest on top. Advancing a pin is therefore one commit that touches the
submodule, the pin file, and any workflow ref — never a bare `git submodule
update` followed by a commit.

This is written down because the family learned it the expensive way: seven
consecutive pin-syncs in the xFactory aggregation moved the gitlink alone and
left `validate` red on every pull request for a day, unnoticed because the
check runs on pull requests only.

## What the election confers

Nothing. Electing this shape changes no gate, no floor, no grant and no
clearance eligibility; a one-repository project is reviewed identically,
because the authority travels in the grants rather than in the layout. The
`role:` fields in `project.yaml` are navigation. A tool that reads `role: spec`
as "spec authority lives here" has quietly turned a layout into a governance
boundary, and is defective.

## Layout

```
AGENTS-shape.md                  the RULES OF THE SHAPE, for an agent (copied)
AGENTS.md                        this project's own instructions (yours)
CLAUDE.md                        one line, pointing at AGENTS.md
project.yaml                     the manifest — the SOURCE of this group
contracts/repository-naming.yaml the six naming families (copied from the shape)
contracts/spec-pin.yaml          the spec leg's commit + tree digest
contracts/code-pin.yaml          the code leg's commit + tree digest
contracts/shape-pin.yaml         the openRepoShape revision + per-file digests
scripts/bootstrap.py             the one command after a recursive clone
scripts/validate-manifest.py     project.yaml, and the legs' names
scripts/validate-pins.py         THE LOCKSTEP VALIDATOR
scripts/validate-repository-naming.py
scripts/repo_shape.py            shared helpers, standard library only
.github/workflows/validate.yml   the neutral gate, on pull_request
.gitattributes                   LF in every worktree, whatever core.autocrlf says
```

Everything under `scripts/`, plus `contracts/repository-naming.yaml` and
`AGENTS-shape.md`, is a COPY from `opensoft/openRepoShape`, digest-pinned in
`contracts/shape-pin.yaml`. Edit them upstream, not here — a local edit is
reported as drift. `AGENTS.md` and `CLAUDE.md` have no row and are this
project's own.

## Source releases

The assembly repository publishes versioned source bundles. Each bundle includes
the assembly, its pinned code and specification, a source manifest, and any
release-specific distribution files listed in that manifest. Use the named
`openPass-vX.Y.Z-source.tar.gz` asset and verify it with `SHA256SUMS`. The
GitHub-generated archives contain the assembly tree by itself.
[GitHub Releases](https://github.com/opensoft/openPass/releases)

Use a stable tag like `v0.2.0` or suffix it with `-alpha`, `-beta` or `-rc`.
Each suffix accepts an optional numeric iteration such as `-rc.1`. The
publisher marks previews as GitHub prereleases and keeps the stable release
as Latest.

To review a candidate, add `releases/<tag>.json` with the tested assembly
commit and `releases/<tag>.md` with release notes. Rehearse without a tag
from the assembly checkout using Python 3.11 or later.

```sh
python3 scripts/build-source-release.py v0.2.0-alpha
(cd "$(python3 -c 'import tempfile; print(tempfile.gettempdir())')/openpass-release-assets" && sha256sum -c SHA256SUMS)
```

For publication, merge the reviewed descriptor and notes. Create and push an
annotated tag at the **recorded assembly commit**. Dispatch **Publish source
release** on `main` with that tag. The workflow checks public access to all
three repos, verifies the tag and both pins, and compares the uploaded assets
with the local build before publishing. A release with different notes or a
different prerelease designation stops the workflow.

## Check the openWallet release for passkey compatibility

The standalone vault runs without this check or an openWallet installation.
For integrated qualification, use the approved openPass checkout and a local
openWallet assembly with both submodules initialized. Fetch the approved
release tag and pinned objects first. Supply the full wallet assembly commit
from the independent release approval record. A local tag alone cannot
establish approval.

From the openPass assembly root, with Python 3.10+ and the Node version in
`code/.node-version`, run the following commands.

```sh
python3 -m unittest discover -s scripts -p test_check_wallet_release.py
python3 scripts/check_wallet_release.py "$WALLET_ASSEMBLY" "$APPROVED_TAG" "$APPROVED_COMMIT"
```

The checker reads the wallet inventory from the tag, verifies both wallet
pins and every listed raw Git blob, then runs both conformance checks from
the code pinned by openPass HEAD. It does not execute wallet code or change
the pins. Save the JSON receipt and the exit status with the candidate evidence.

| Exit | Result |
| --- | --- |
| 0 | The pinned openPass consumer passed lookup and handoff replay. |
| 3 | The inventory verifies but lacks required artifacts. Both replays were withheld. |
| 1 or 2 | Inputs, invocation or verification failed. |

Provider authorization, account binding, supported clients and release approval
still require their own evidence. Use [the development replay instructions](code/docs/openwallet-lookup-conformance.md)
to investigate proposed fixtures separately. Keep all passkey secrets in openWallet.

## openPass MVP

openPass is an agent-first credential broker with a small human vault. The
MVP supports one enrolled agent, one fixed read-only API operation, an
openWallet grant, and exact-version secret custody in Azure Key Vault. The
operator can enroll a credential, delegate use, inspect the audit history,
rotate the credential, and revoke access.

The MVP qualified the operator and custody paths in private QA with live
Keycloak and Azure Key Vault. Phase 2 qualified a real workload identity,
issuer grant, and fixed Metadata-read operation. Phase 3 has a pinned
pilot candidate and a closed QA foundation. Target qualification is pending.

- [Project roadmap](ROADMAP.md)
- [Phase 3 single-account pilot operations](https://github.com/opensoft/openPass-code/blob/91ad8c0a85327c0d329e6e059fe0e446b32fef10/docs/phase3-pilot-operations.md)
- [Phase 2 live QA acceptance and teardown](https://github.com/opensoft/openPass-code/blob/756d20356a5023b3631859e547abb861a3bc0651/docs/phase2-live-qa-receipt.md)
- [Brainstorm overview](https://github.com/opensoft/openPass-spec/blob/main/ideation/brainstorm/openpass-overview.md)
- [MVP specification and acceptance](https://github.com/opensoft/openPass-spec/tree/main/specs/001-agent-credential-broker)
- [Canonical OpenSpec capability](https://github.com/opensoft/openPass-spec/blob/main/openspec/specs/agent-credential-broker/spec.md)
- [Archived OpenSpec proposal](https://github.com/opensoft/openPass-spec/blob/main/openspec/changes/archive/2026-11-22-add-agent-credential-broker/proposal.md)
- [Disposable QA qualification receipt](https://github.com/opensoft/openPass-spec/blob/main/specs/001-agent-credential-broker/receipts/key-vault-test.md)
- [Code and local verification](https://github.com/opensoft/openPass-code#develop-and-verify-locally)
- [Hosted code tests](https://github.com/opensoft/openPass-code/actions/workflows/test.yml)
