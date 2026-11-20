# openPass Constitution

## Core Principles

### I. Explicit authority

Each credentialed operation must bind the authenticated caller, grant, tenant,
item, destination, operation, and applicable expiry. Changed identity or
unavailable eligibility evidence stops admission.

### II. Managed custody

Credential values must stay in the approved secret store and the trusted
enrollment and connector paths. Operator read views, model-facing outputs,
logs, and audit must exclude secret values. Separate service identities limit
secret-store permissions.

### III. Restricted operation

An agent may invoke only registered operations with fixed boundaries and
validated results. Each feature must state the permitted effect and identify
any extension to its trust model.

### IV. Durable evidence

Record an attributable admission before dispatch and a sanitized outcome
afterward. Revocation stops later admissions. Preserve uncertain outcomes for
review and prevent automatic replay of admitted operations.

### V. Reproducible validation

Use disposable fixtures for deterministic local acceptance. Validate
authorization, leak prevention, and lifecycle faults. Production and
operational controls require their own evidence.

## Security and Scope Boundaries

The first feature is the read-only broker. Future evidence adapters and
browser integrations require their own review. Product specifications and
planning belong in the spec leg. Implementation and its tests belong in the
code leg.

## Development Workflow

Use the assembly's Spec Kit tooling and the spec leg's approved artifacts.
Publish the proposed work for review. Keep assembly pins in lockstep with the
shape standard. Use exact commit identities in acceptance receipts.

## Governance

This draft establishes project guidance for the MVP plan. Changes to scope,
authority, or custody require a reviewed spec change and matching acceptance
criteria. Update dependent plans and tasks when a principle changes.

**Version** 0.1.0 draft · **Drafted** 2026-11-20
