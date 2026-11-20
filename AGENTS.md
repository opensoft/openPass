Read AGENTS-shape.md first — the rules of this repository's shape.

This is the assembly root of **openPass** (`openpass`): the repository an
engineer clones. It holds `project.yaml`, the pins and the gate, and it mounts
the two legs.

| role | repository | path |
|---|---|---|
| assembly | `opensoft/openPass` | `.` |
| spec | `opensoft/openPass-spec` | `spec/` |
| code | `opensoft/openPass-code` | `code/` |

Everything below this line is openPass's own. The shape wrote the block above
once and does not pin this file, so how this project is built, tested, reviewed
and released belongs here and nothing upstream will overwrite it.

<!-- OPENSPEC-SPECKIT-GLOBAL:START -->
## Shared OpenSpec/Speckit Protocol

This repo uses the user-global OpenSpec/Speckit workflow instead of duplicating
process rules in every repository.

- Global agent entrypoint: `${AGENT_PROTOCOL_ROOT:-$HOME/.agents}/AGENTS.md`
- Workflow protocol: `${AGENT_PROTOCOL_ROOT:-$HOME/.agents}/protocols/openspec-speckit-workflow.md`
- Bootstrap contract: `${AGENT_PROTOCOL_ROOT:-$HOME/.agents}/protocols/project-agent-bootstrap.md`

Repo-local sections below remain authoritative for project-specific commands,
runtime prerequisites, source-of-truth docs, tests, and deployment constraints.

### Repository shape: openRepoShape three-leg

- Spec leg: `spec/` — `openspec/` and Speckit `specs/NNN-*` live here.
- Code leg: `code/` — implementation and tests live here.
- Feature worktrees: `worktrees/<NNN-feature>/spec/` and `worktrees/<NNN-feature>/code/` (ignored by this root).
- `.specify/` and these agent files belong to this root; run Speckit commands from here with the feature selected.
- Committing in a leg does not advance the project; one root commit moving the leg's gitlink, `contracts/<role>-pin.yaml`, and workflow `@<sha>` does.
<!-- OPENSPEC-SPECKIT-GLOBAL:END -->

## openPass workflow

The spec leg owns policy, design, and acceptance. The code leg owns the
broker, operator vault, connector, and tests. Keep secret values and
environment-specific configuration outside all three repositories.

<!-- SPECKIT START -->
MVP plan and validation instructions: `spec/specs/001-agent-credential-broker/plan.md`.
<!-- SPECKIT END -->
