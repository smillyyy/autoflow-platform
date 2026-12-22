# Autoflow — Development Roadmap

**Document Status:** Initial Planning Proposal
**Last Updated:** 2026-12-18
**Product:** Autoflow

---

## 1. Purpose

This roadmap defines the proposed development sequence for Autoflow.

It divides development into phases with clear objectives, deliverables,
dependencies and completion criteria.

All phases are planning targets. A phase must not be considered
complete until its deliverables have been implemented, tested,
reviewed and verified.

No delivery dates are committed in this initial roadmap.

## 2. Roadmap Principles

- Build a secure and testable foundation before adding complex features.
- Keep existing legacy projects preserved and independently auditable.
- Prioritize tenant isolation and data ownership from the beginning.
- Implement modular capabilities with clear interfaces.
- Keep long-running workloads outside ordinary API request handling.
- Make local and cloud execution permissions explicit.
- Adapt execution to customer hardware capabilities.
- Track usage and costs before enabling commercial production workloads.
- Require automated tests and documented acceptance criteria.
- Avoid premature microservices and unnecessary infrastructure.

## 3. Development Phases

### Phase 0 — Project Foundation and Engineering Standards

**Status:** In Progress

Objectives:
- Establish the new Autoflow repository.
- Define product requirements and system architecture.
- Establish architecture decision governance.
- Create development, testing and security standards.

Deliverables:
- Repository structure and initial backend foundation.
- Project overview and product requirements.
- System architecture proposal.
- Architecture decision register and ADR process.
- Development roadmap and collaboration records.
- CI checks and baseline automated tests.

Completion criteria:
- Documentation is reviewed and internally consistent.
- Backend checks run successfully.
- CI validates the initial backend.
- Secrets and local data are excluded from version control.
- Initial architecture decisions have explicit statuses.

### Phase 1 — Backend Core and Identity

**Status:** In Progress

Objectives:
- Build the core backend application.
- Implement account identity and authentication.
- Establish authorization boundaries.

Deliverables:
- Configuration and environment management.
- Database connection and migration framework.
- User and account models.
- Registration, login and logout.
- Secure session or token lifecycle.
- Password recovery and account verification.
- Role and permission foundations.
- Authentication and authorization tests.

Completion criteria:
- Authentication flows pass automated tests.
- Passwords are securely hashed.
- Unauthorized requests are rejected.
- Secrets are never hardcoded.
- Database migrations are reproducible.

### Phase 2 — Workspace and Multi-Tenant Core

**Status:** In Progress (Core workspaces, memberships, invitations, audit logs, brands, channels, versioned channel profiles, and pinned project snapshots implemented & SQLite-tested; live PostgreSQL verification pending)

Objectives:
- Support independent customer workspaces.
- Establish tenant-aware data ownership and authorization.

Deliverables:
- Workspace lifecycle.
- Workspace membership and invitations.
- Workspace roles and permissions.
- Workspace-scoped projects and resources.
- Tenant-aware database access patterns.
- Audit events for important actions.
- Tenant isolation test suite.

Completion criteria:
- Users cannot access unauthorized workspaces.
- Cross-tenant data access tests pass.
- Workspace ownership is enforced by backend logic.
- Membership and permission changes are audited.

### Phase 3 — AI Content Production Engine

**Status:** Planned

Objectives:
- Build reusable content production capabilities.
- Support multiple production workflows and content types.

Deliverables:
- Brand and channel management.
- Content project management.
- Production pipeline definitions.
- Modular skills and reusable steps.
- Design packs and templates.
- Provider adapter interfaces.
- Content generation and revision workflows.
- Human review and approval stages.
- Production history and artifact tracking.

Completion criteria:
- Pipelines can execute supported workflows.
- Skills have documented input and output contracts.
- Provider failures are handled safely.
- Generated artifacts are traceable to their production jobs.
- Workflow tests cover successful and failed executions.

### Phase 4 — Background Workers, Scheduling, and Notifications

**Status:** Planned

Objectives:
- Move heavy production work outside ordinary API requests.
- Provide reliable job execution, autonomous scheduled triggers, and progress notifications.

Deliverables:
- Job queue integration.
- Worker registration and lifecycle.
- Cron, interval, and webhook trigger engine (including zero-touch mode).
- Email (SMTP/API) and webhook progress/failure/completion notifications.
- Job states and progress reporting.
- Retry and timeout policies.
- Idempotency and duplicate prevention.
- Cancellation and recovery handling.
- Worker capability registration.
- Job execution monitoring.

Completion criteria:
- Jobs execute independently of API request lifetimes.
- Retries do not create duplicate side effects.
- Failed jobs have understandable failure states.
- Worker interruptions can be recovered safely.
- Job ownership and workspace authorization are enforced.

### Phase 5 — Hardware-Aware and Hybrid Execution

**Status:** Planned

Objectives:
- Adapt production workloads to customer hardware.
- Support permitted local and cloud execution environments.

Deliverables:
- Hardware capability detection.
- CPU, RAM, GPU and storage assessment.
- Low, Balanced and High performance profiles.
- Workload resource requirements.
- Capability-aware job scheduling.
- Automatic fallback and graceful degradation.
- Local execution agent foundations.
- Cloud execution adapters.
- Secure remote-worker access options (e.g., Tailscale / private mesh support).
- Explicit user permissions and cost controls.

Completion criteria:
- Resource requirements are evaluated before execution.
- Unsupported workloads are rejected or safely degraded.
- Performance profiles influence scheduling.
- Local and cloud execution respect user permissions.
- Cloud costs are visible and attributable.
- Constrained hardware does not cause uncontrolled resource usage.

### Phase 6 — Commercial Platform and Usage Management

**Status:** Planned

Objectives:
- Establish commercial account and usage capabilities.

Deliverables:
- Subscription plan definitions.
- Workspace subscription management.
- Usage metering.
- Quotas and entitlement enforcement.
- Cost attribution.
- Billing integration.
- Payment lifecycle handling.
- Invoice and subscription history.
- Usage reporting and administrative controls.

Completion criteria:
- Usage events are recorded consistently.
- Quotas are enforced safely under concurrent workloads.
- Billing records can be reconciled.
- Unauthorized usage is prevented.
- Subscription state changes are handled correctly.

### Phase 7 — Frontend and Desktop Experience

**Status:** Planned

Objectives:
- Deliver customer-facing web and optional desktop experiences.

Deliverables:
- React dashboard foundation.
- Authentication and workspace interfaces.
- Project and pipeline management screens.
- Production job monitoring.
- Hardware profile and execution settings.
- Usage and subscription interfaces.
- Embedded In-GUI AI Copilot / Assistant for workflow help and job diagnostics.
- Desktop application foundation.
- Secure communication between desktop and backend.
- Desktop update and recovery strategy.

Completion criteria:
- Frontend communicates through documented APIs.
- Workspace permissions are reflected in the interface.
- Job states and errors are understandable.
- Desktop permissions are explicit.
- Desktop and web experiences respect the same authorization rules.

### Phase 8 — Production Readiness and Release

**Status:** Planned

Objectives:
- Prepare the platform for reliable commercial operation.

Deliverables:
- Production deployment automation.
- Monitoring, logging and alerting.
- Backup and recovery procedures.
- Security review and vulnerability testing.
- Performance and load testing.
- Data retention and deletion workflows.
- Operational documentation.
- Release and rollback procedures.
- Customer onboarding and support foundations.

Completion criteria:
- Critical security and tenant isolation tests pass.
- Backup restoration is verified.
- Monitoring detects important operational failures.
- Deployment and rollback procedures are tested.
- Performance limits are documented.
- Release approval is recorded by project maintainers.

## 4. Cross-Phase Requirements

The following requirements apply throughout development:

### Security
- Secure secret management.
- Least-privilege access.
- Tenant isolation.
- Input validation.
- Auditability of sensitive actions.
- Safe handling of external provider credentials.

### Quality
- Automated unit and integration tests.
- Code review for meaningful changes.
- Static analysis and formatting checks.
- Reproducible development environments.
- Documented API and module contracts.

### Hardware Compatibility
- Avoid assumptions that every customer has a powerful GPU.
- Detect available resources before scheduling demanding workloads.
- Provide graceful fallback for limited hardware.
- Keep customer hardware and execution permissions explicit.

### Commercial Reliability
- Attribute usage and costs to the correct workspace.
- Avoid untracked external provider calls.
- Make quotas and entitlements enforceable.
- Keep billing and usage records auditable.

## 5. Dependencies and Sequencing

The intended dependency order is:

1. Project foundation before implementation expansion.
2. Identity before protected workspace operations.
3. Tenant isolation before customer production data.
4. Production engine before large-scale pipeline orchestration.
5. Job orchestration before heavy asynchronous production workloads.
6. Execution capability management before hybrid scheduling.
7. Usage metering before commercial quota enforcement.
8. Security and operational readiness before production release.

Some frontend and desktop work may proceed in parallel when their
API contracts and security boundaries are sufficiently defined.

## 6. Milestone Governance

A phase may be marked complete only when:

- Its deliverables exist.
- Acceptance criteria are verified.
- Relevant automated tests pass.
- Security implications are reviewed.
- Documentation is updated.
- Known limitations are recorded.
- Project maintainers approve completion.

A partially implemented phase must remain In Progress.

## 7. Current Progress

At the time of this roadmap (verified in repository):

- The initial Git repository, CI workflow, and documentation foundations are established.
- The API exposes process liveness at `/healthz` and database readiness at `/readyz`.
- **Stage A (Backend Foundation & Auth Hardening):** Core config, SQLAlchemy 2 + Alembic migrations, Argon2id + short-lived JWT + atomic refresh-token rotation/reuse revocation, atomic email verification/password reset tokens (email dispatch pending), and `RateLimiter` (`memory` + `redis` Lua backend + trusted proxy parsing) are implemented and tested on SQLite. Live PostgreSQL and live Redis server runs remain pending.
- **Stage B (Workspaces, Brands, Channels & Channel Profiles):** Workspaces, memberships, invitations, audit logs, brands, isolated channels, versioned Channel Production Profiles (`ADR-0002` deterministic inheritance), and project profile pinning are implemented and tested on SQLite. Channel-scoped assets, design packs, prompt packs, and pipeline templates remain pending.
- Remaining production stages (Stages C–I) remain planned/unimplemented.

This section must be updated using verified repository evidence.

## 8. Future Review

The roadmap should be reviewed when:

- Product requirements materially change.
- Architecture decisions affect phase dependencies.
- Technical risks change the implementation sequence.
- Customer validation changes product priorities.
- Delivery evidence requires phase adjustment.

---

This roadmap is a planning document, not a declaration that
the listed capabilities have already been implemented.


## 9. Product-Specific Delivery Track — Autonomous Multi-Channel Content Factory

This track refines the generic phases; no capability is complete until verified in code and tests.

### Stage A — Close and Verify Backend Foundation
- Keep Phase 1 In Progress until the remaining verification steps pass.
- Reconcile local Phase 1 work with GitHub main.
- Review authentication, token rotation/reuse detection, rate limits and security.
- Verify SQLite tests, then perform an actual PostgreSQL migration test.
- Verify real local Redis/RQ integration, not only mocks.
- Keep email delivery pending until a provider is configured.
- Run CI and record exact results before closing the foundation stage.

### Stage B — Workspace, Brand and Channel Domain
- Implement workspace ownership/membership and tenant isolation.
- Implement brands and channels.
- Add versioned Channel Production Profiles and deterministic inheritance.
- Add channel-scoped assets, design packs, prompt packs and pipeline templates.
- Add cross-workspace and cross-channel isolation tests.

### Stage C — Persistent Production Orchestration
- Implement durable jobs, state transitions, retries, cancellation, idempotency and recovery.
- Support scheduled/recurring triggers, overlap prevention and missed-run policies.
- Separate API, scheduler and render-worker responsibilities.
- Start with one local heavy worker and concurrency limit one.

### Stage D — Local Worker and Legacy Engine Adapters
- Detect CPU, RAM, GPU/software compatibility and available disk.
- Implement a restricted local worker with explicit filesystem scope.
- Integrate existing engines only through adapters after Linux testing.
- Preserve original source projects; never migrate by blind copying.
- Maintain distinct 3D/Roblox and documentary pipelines while sharing orchestration/artifact contracts.

### Stage E — Research, Scripting and Asset Intelligence
- Add scheduled topic discovery and research with source provenance.
- Add channel-specific script generation/validation.
- Refresh asset catalogs and detect duplicates.
- Track licensing, attribution, source URL and permitted use.
- Enforce $0 mode by default; no paid API/cloud call without explicit approval.

### Stage F — Rendering, QA and Creative Evaluation
- Render through channel-selected pipeline and renderer adapters.
- Validate audio, video, captions, dimensions, frame rate and file integrity.
- Produce technical/editorial QA and estimated performance score.
- Never claim actual audience retention is known before publication.

### Stage G — Local Buffer, YouTube Publishing and Analytics
- Persist completed videos, thumbnails and metadata locally.
- Schedule uploads per channel and timezone.
- Resume safely after network interruption or restart; prevent duplicate uploads.
- Preserve completed artifacts until explicit cleanup criteria are met.
- Import post-publication analytics and feed channel-specific signals into future decisions.

### Stage H — Dashboard and Controlled Autonomy
- Provide per-channel calendars and profile editors.
- Show active jobs, render progress, buffer and publishing queue.
- Provide manual, assisted and autonomous modes per channel.
- Enforce approvals, quotas, resource limits and emergency pause.
- Add notifications and audit history.

### Stage I — Optional Remote and Cloud Expansion
- Add secure remote worker registration/revocation and optional cloud/storage adapters.
- Require explicit permissions, cost visibility and spending caps.
- Keep cloud features disabled in initial $0 local-first deployment.

### Sequencing Rule
Do not skip foundation verification. Stabilize backend domain contracts before a full UI. Integrate legacy renderers only after worker contracts, Linux compatibility and resource limits are tested.


## 10. Integrated Product Roadmap — Controlling Sequence

This section consolidates the generic platform roadmap with the autonomous multi-channel studio requirements. It is the controlling product sequence; generic phase groupings above are planning categories. Status labels describe shared GitHub evidence, not uncommitted local work.

| Phase | Scope | Exit evidence | Status at this documentation revision |
|---|---|---|---|
| 1 | Backend foundation, identity and security | Auth/security tests; live PostgreSQL migration; real Redis/RQ test; CI evidence | Partially implemented/reported; live integration gates open |
| 2 | Workspaces, memberships, projects, brands, channels and account connections | Tenant isolation, RBAC and ownership tests | Next after Phase 1 gates |
| 3 | Durable job lifecycle, scheduler, cadence, cooldown, retries, idempotency and missed-run policy | Restart/retry/overlap and duplicate-side-effect tests | Planned |
| 4 | Linux local workers and independent Supervisor | Worker capability, heartbeat, stale lease and recovery tests | Planned |
| 5 | Legacy pipeline/renderer adapters | Compatibility, license, security and representative output tests | Planned; legacy sources remain read-only |
| 6 | AI Gateway, Agent, deterministic Project Ops and guarded execution | Tool authorization, evidence-grounding, policy-bypass and secret-redaction tests | Architecture documented; implementation planned |
| 7 | Versioned channel production profiles and isolated workflows | Profile inheritance, immutable run snapshots and cross-channel isolation tests | Architecture documented; implementation planned |
| 8 | Research, source collection, script generation and Prompt Refiner | Source provenance, schema validation and channel-specific output tests | Planned |
| 9 | Asset intelligence, stock discovery, licensing and local asset library | Attribution, deduplication, refresh and storage tests | Planned |
| 10 | Blender/Remotion/FFmpeg production and resource-aware rendering | Linux smoke tests, renderer contracts and one-render concurrency | Planned |
| 11 | Technical/editorial QA and retention-potential estimation | QA fixtures; uncertainty-aware estimate; no claim of actual retention | Planned |
| 12 | Persistent local media buffer and offline recovery | Restart/offline/retry tests; no data loss or duplicate upload | Planned |
| 13 | YouTube OAuth, upload and scheduled publishing | Authorized account isolation, upload reconciliation and publish scheduling tests | Planned |
| 14 | Post-publication analytics, notifications and controlled autonomy | Actual analytics attribution, approval modes, quotas and emergency pause tests | Planned |
| 15 | PWA, optional private remote access, remote workers and cloud expansion | Security review, explicit permissions and cost controls | Future; disabled in $0 local-first stage |

### 10.1 Phase 1 closure gates
The last reported local work included authentication hardening and automated tests, but the shared GitHub tree must be checked before treating that work as synchronized. Phase 1 is not closed until:
- Current local and remote code are reconciled without discarding work.
- Authentication/security checks and CI pass on committed code.
- A real PostgreSQL migration is exercised.
- A real Redis/RQ integration test is completed; mocks alone are insufficient.
- Email delivery is implemented with an approved provider or explicitly left pending and disabled.
- No secrets or legacy environment files are committed.

### 10.2 Architecture dependencies
- Workspace/brand/channel ownership precedes channel profile persistence.
- Durable job records and version snapshots precede autonomous scheduling.
- Worker contracts precede legacy renderer integration.
- AI Agent tools depend on Project Ops schemas and backend authorization.
- Supervisor recovery depends on durable job leases and idempotent side effects.
- Publishing buffer and upload reconciliation precede zero-touch publishing.
- Actual analytics feedback follows publication and is distinct from pre-publication estimates.

### 10.3 Local-first constraints
The initial deployment remains Linux Mint, $0 incremental infrastructure spend and one heavy render at a time on the target 8 GB RAM workstation. The system must not silently activate paid providers, VPS/cloud resources or hosted storage. Local processing pauses while the machine is off and resumes from durable state.
