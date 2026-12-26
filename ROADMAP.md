# openPass roadmap

**Updated December 20, 2026.** The MVP is merged and pinned. Phase 2 qualified the real workload identity, authoritative openWallet grant, and fixed Metadata-read operation in private QA. The [standalone vault beta](https://github.com/opensoft/openPass/releases/tag/v0.2.0-beta) shipped on December 18. The next release target is the second beta.

## Standalone release schedule

| Target date | GitHub milestone | Focus |
| --- | --- | --- |
| December 23, 2026 | [v0.2.0-beta.2](https://github.com/opensoft/openPass/milestone/7) | Test Chromium sign-in and search, the organization vault picker, and trusted-device management. |
| December 30, 2026 | [v0.2.0-rc.1](https://github.com/opensoft/openPass/milestone/8) | Freeze features, pin the candidate, and verify installation, upgrades, rollback, and security regressions. |
| January 6, 2027 | [v0.2.0](https://github.com/opensoft/openPass/milestone/3) | Target the first stable standalone release for qualified non-Apple clients, subject to independent assessment, support readiness, and release approval. |

These dates are planning targets. The Chrome Web Store listing stays in draft. The Phase 3 live pilot remains closed pending separate security signoff and approval of a live window.

## MVP baseline before phase 1

| Repository | Landed commit | State |
| --- | --- | --- |
| Assembly | [`2735546`](https://github.com/opensoft/openPass/commit/2735546af213a0f28196cb27e5444f993eb7a6bc) | Spec and code pins agree with their gitlinks and tree digests. Hosted validation fetched both legs and ran the lockstep check. |
| Spec | [`1f64b8b`](https://github.com/opensoft/openPass-spec/commit/1f64b8bd1f6b2555e764f2cf947cd27f44a56014) | All 23 Speckit tasks are complete. |
| Code | [`089418a`](https://github.com/opensoft/openPass-code/commit/089418a794865ab5bd6bb55185e2c0e443e1d6cd) | Broker, operator vault, configured OIDC and Key Vault adapters, and synthetic acceptance suite are landed. |

- **Product.** One enrolled operator can enroll a write-only credential, assign a grant, inspect its use, rotate it, and revoke access. One enrolled workload can invoke the fixed HTTPS status read using proof bound to the exact request. The broker selects an exact Key Vault version and returns a typed result and request reference. SQLite records admissions, outcomes, revocations, and operations requiring reconciliation after interruption. [MVP specification](https://github.com/opensoft/openPass-spec/blob/1f64b8bd1f6b2555e764f2cf947cd27f44a56014/specs/001-agent-credential-broker/spec.md)
- **Verification.** A clean copy of the landed code passed typecheck, all 59 tests, and the configured synthetic pilot on Node.js 24.21.0 and npm 11.19.0. The approved private QA receipt records the live operator callback, authenticated viewer refusal, fixture-scoped Key Vault roles, exact-version custody, and restore with revocation. The KV-05 rerun on `7066284` matched 19 Azure audit events after ingestion resumed. The later vault refresh change has a synthetic regression test on the landed tree. [QA qualification receipt](https://github.com/opensoft/openPass-spec/blob/1f64b8bd1f6b2555e764f2cf947cd27f44a56014/specs/001-agent-credential-broker/receipts/key-vault-test.md) [Code PR](https://github.com/opensoft/openPass-code/pull/1) [Hosted assembly validation](https://github.com/opensoft/openPass/actions/runs/45085130903)
- **Operational boundary.** QA used a temporary runner, disposable credentials, a fixture grant and workload, and a synthetic upstream. The runtime reads signed grants from a protected snapshot and requires an external publisher to keep it fresh. The HTTP health endpoint reports process availability, so it cannot establish readiness of the issuer, grant source, or custody path. [Pilot operations](https://github.com/opensoft/openPass-code/blob/089418a794865ab5bd6bb55185e2c0e443e1d6cd/docs/pilot-operations.md) [Runtime entry point](https://github.com/opensoft/openPass-code/blob/089418a794865ab5bd6bb55185e2c0e443e1d6cd/src/server.ts)

## 1. Close out the MVP and make checks repeatable

**Complete.** The assembly README points to the landed product, spec, and acceptance evidence. The closeout pins spec `3329de7` and code `001ae80`.

- The completed OpenSpec change is archived. Its three requirements are published as the canonical capability spec, and the Speckit plan identifies the landed tree and the exact live QA candidate. [Spec closeout PR](https://github.com/opensoft/openPass-spec/pull/2)
- GitHub Actions runs typecheck, all 59 tests, and the configured synthetic pilot on the pinned Node and npm toolchain. The workflow passed on the PR and on code `main`. GitHub requires the check for code PRs targeting `main`. [Hosted run on main](https://github.com/opensoft/openPass-code/actions/runs/45098928452) [Branch ruleset](https://github.com/opensoft/openPass-code/rules/27869044)

## 2. Integrate one real issuer and one read-only operation

**Complete.** All three private QA acceptance cases passed independent review, temporary access was retired, and the OpenSpec change was archived. [Acceptance and teardown receipt](https://github.com/opensoft/openPass-code/blob/756d20356a5023b3631859e547abb861a3bc0651/docs/phase2-live-qa-receipt.md) [OpenSpec archive](https://github.com/opensoft/openPass-spec/tree/3dad4ce6d52e5539da840e2c1fe8fbce68044ed4/openspec/changes/archive/2026-11-28-integrate-real-delegation-staging)

**Suggested owners** openWallet and workload identity owners, openPass maintainer, and upstream service owner.

- Select the operator realm and role, enrolled workload and composition, authoritative openWallet issuer, and one upstream account with the narrowest read permission available. Carry the choices and acceptance through a follow-on OpenSpec change.
- Implement or connect the issuer-side publisher and workload integration. Exercise normal issuance, freshness during steady state, issuer-side revocation, key rollover, and an unavailable or stale snapshot. Measure issuer revocation to broker refusal separately from immediate local revocation on commit.
- Use the existing fixed operation if the upstream matches its contract. If it differs, specify one bounded connector with a fixed destination, method, request, and result schema.

**Acceptance result.** The real Metadata read used the exact enrolled credential version. Issuer revocation and feed loss both met their 30-second bounds. Broker-local revocation admitted zero requests after the commit, and denied requests caused zero custody reads or upstream calls.

## 3. Qualify and run a single-account internal pilot

**In progress.** The pilot trust profile and workflow are pinned. The dedicated West US QA foundation has a closed vault, four separate workload identities, and a private subnet that denies traffic by default. Target qualification and the live pilot are pending. [OpenSpec change](https://github.com/opensoft/openPass-spec/tree/18252e61969250be7a687ff33176f9759b5f06ba/openspec/changes/qualify-single-account-internal-pilot) [Pilot runbook](https://github.com/opensoft/openPass-code/blob/91ad8c0a85327c0d329e6e059fe0e446b32fef10/docs/phase3-pilot-operations.md)

**Suggested owners** Runtime operations, security reviewer, and upstream account owner. Start environment design while issuer integration is underway.

- Package the tested code from a pinned assembly revision. Establish a private, single-instance runtime with protected configuration, constrained egress, separate Key Vault reader and writer identities, and durable SQLite storage. Prove startup and restart on the target runtime.
- Define how to check operational readiness and trace an admission through its terminal outcome and cloud custody logs. Detect audit ingestion gaps and verify recovery of audit delivery. The QA quota incident makes this an explicit release check.
- Rehearse backup and restore, replay revocations before reopening admissions, and exercise credential rotation, provider-side retirement, and the stop procedure. Name an on-call owner, an approved pilot window, and rollback criteria before enabling the account.

**Done when** The account owner approves the scope, the target environment passes its own custody and operator checks, and the operator can stop new admissions and reconcile in-flight work from the audit trail. Record the pinned revision and pilot result.

## 4. Expand after the pilot result

Use the pilot evidence to choose the next constraint to lift. A second fixed read or a second enrolled workload can test how well the current model generalizes. Revisit per-tenant isolation, session handling, and the storage and restart model before adding tenants or replicas. Route fresh authentication through a separately approved openMFA integration when a concrete policy calls for it. Browser credential use and any signing integration need their own scope and acceptance. [Design overview](https://github.com/opensoft/openPass-spec/blob/1f64b8bd1f6b2555e764f2cf947cd27f44a56014/ideation/brainstorm/openpass-overview.md)

## 5. Reach 1Password feature parity with openWallet

**In progress.** Deliver an agent-first password manager that people can use on its own. The openPass and openWallet combination is the feature-parity target. Use the published 1Password Individual, Families, Teams, Business, and Developer workflows as the baseline. Record a testable equivalent, supported platforms, and evidence for every baseline workflow before calling the suite feature-complete. [Personal plans](https://1password.com/pricing/personal) · [Teams and Business plans](https://1password.com/pricing/business) · [Developer features](https://www.1password.dev/)

1. **Standalone vault and clients.** Add encrypted personal and shared vaults, password generation, credential management and autofill, desktop, mobile, and browser clients, sync and offline access, and import, export, and recovery. Support human sign-in through the configured provider, including passkeys held by existing providers.
2. **Sharing and administration.** Add scoped sharing, guest access, permissions, family and organization recovery, security monitoring, SSO and provisioning, policies, and audit and reporting. Cover developer workflows such as CLI and SDK access, SSH and Git signing, and workload secret use with explicit, audited authority.
3. **OpenWallet passkeys.** OpenWallet provides passkey creation, storage, use, and lifecycle management. OpenPass can display an authorized reference on the login item and hand off to openWallet. The passkey private key and its sync and recovery material stay under openWallet custody. Standalone openPass remains usable with no wallet connection, and users can continue using an external passkey provider.
4. **Agent use.** Keep the broker's exact-request checks as human vault and developer features expand. Workload identity, a current grant, and a wallet proof are required to use a brokered credential. The openWallet integration can provide the proof to an unattended workload.

**Done when** The standalone vault works without contacting openWallet, the integrated clients pass passkey enrollment and sign-in tests, and the published parity register links each claimed capability to acceptance evidence. The existing agent admission and audit checks also pass.

**OpenSpec changes** [openPass password manager](https://github.com/opensoft/openPass-spec/tree/786899b551f5306e5e15f081615a41d4e109c81d/openspec/changes/expand-openpass-password-manager) and [openWallet passkey provider](https://github.com/opensoft/openWallet-spec/tree/74f62aac1faa9d526597e7d226c0539eea4d005f/openspec/changes/add-openwallet-passkey-provider).
