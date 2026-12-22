# Autoflow — Product Requirements Document (PRD)

**Document Status:** Initial Draft
**Product:** Autoflow
**Document Type:** Product Requirements
**Last Updated:** 2026-12-18

---

## 1. Purpose

This document defines the product requirements, expected capabilities,
user workflows and quality expectations for Autoflow.

It provides a shared reference for product planning, architecture,
implementation, testing and review.

Requirements in this document are not proof of implementation.
Each requirement must be validated during development.

## 2. Product Scope

Autoflow is intended to be a modular AI-powered content production
and automation platform.

The product direction includes:

- Multi-tenant SaaS platform.
- Multiple workspaces, brands, projects and publishing channels.
- Configurable AI-powered production workflows.
- Reusable production skills, templates and design packs.
- Local, cloud and remote-worker execution options.
- Hardware-aware task scheduling and performance profiles.
- Commercial subscriptions, usage metering and cost controls.
- Optional desktop application and local execution capabilities.

The initial development approach should prioritize a reliable,
secure and testable foundation before advanced automation features.

## 3. Users and Roles

### 3.1 Platform Owner

Responsible for the overall platform.

Expected capabilities:

- Manage platform configuration.
- Manage subscription plans and platform policies.
- Monitor system health and operational usage.
- Manage platform-level integrations.
- Review platform-level security and audit events.

Platform-owner access must remain separate from ordinary workspace access.

### 3.2 Workspace Owner

Owns or administers a customer workspace.

Expected capabilities:

- Manage workspace settings.
- Invite and manage workspace members.
- Assign workspace roles and permissions.
- Configure workspace-level integrations.
- View workspace usage and subscription information.
- Manage workspace projects and production resources.

### 3.3 Workspace Administrator

Manages permitted workspace operations.

Expected capabilities:

- Manage members according to assigned permissions.
- Configure projects and production workflows.
- Manage approved integrations.
- Review workspace activity and usage.

### 3.4 Creator or Operator

Uses the platform to create and manage content.

Expected capabilities:

- Create and organize content projects.
- Configure production workflows.
- Submit and monitor production jobs.
- Review generated assets.
- Approve, reject or request revisions.
- Export or publish approved content.

### 3.5 Viewer or Reviewer

Has limited access to assigned resources.

Expected capabilities:

- View permitted projects and outputs.
- Review production results.
- Provide feedback or approvals when authorized.

### 3.6 Role and Permission Principles

- Apply least-privilege access.
- Enforce permissions on the backend.
- Do not trust frontend-only access restrictions.
- Scope workspace resources to their owning workspace.
- Prevent cross-workspace data access.
- Record important administrative and security actions.

Exact role permissions remain subject to a dedicated authorization design.

## 4. Workspace and Project Management

### 4.1 Workspaces

The platform should support multiple independent customer workspaces.

Requirements:

- A user may belong to multiple authorized workspaces.
- Each workspace must have isolated resources and settings.
- Workspace membership must be explicit.
- Workspace-specific integrations and credentials must be isolated.
- Workspace usage must be independently measurable.

### 4.2 Brands and Channels

A workspace should be able to organize multiple brands and publishing channels.

Examples include:

- YouTube channels.
- Short-form video channels.
- Social media accounts.
- Business or marketing brands.

Each channel should have configurable metadata, content preferences,
publishing settings and authorized integrations.

### 4.3 Projects

Users should be able to create projects under a workspace.

A project may contain:

- Content ideas and briefs.
- Research and source material.
- Scripts and storyboards.
- Generated media.
- Production jobs and their status.
- Review history.
- Exported or published outputs.

## 5. AI Content Production

### 5.1 Production Workflow

The platform should support configurable production stages.

A typical workflow may include:

1. Idea intake and content brief.
2. Research and source collection.
3. Outline and script generation.
4. Script validation and review.
5. Voice and audio generation.
6. Captions and subtitles.
7. Image, video and B-roll acquisition or generation.
8. Video assembly and rendering.
9. Quality assurance.
10. Human review and approval.
11. Export or publishing.

Not every project must use every stage.

Workflows should support configurable stages, dependencies,
retries, failure handling and human approval checkpoints.

### 5.2 Production Jobs

Requirements:

- Jobs must have explicit lifecycle states.
- Users must be able to inspect job progress.
- Long-running work must execute outside ordinary API requests.
- Jobs must support safe retry behavior.
- Failures must provide useful diagnostic information.
- Duplicate submissions must be handled safely.
- Job execution must respect permissions and usage limits.

Suggested states include queued, running, awaiting review,
completed, failed and cancelled.

### 5.3 Human Review

The platform should allow authorized users to:

- Review scripts and generated assets.
- Approve or reject outputs.
- Request revisions.
- Pause workflows for manual input.
- Approve publishing actions where required.

Automated production must not silently bypass configured approval rules.

### 5.4 Autonomous Scheduling and Triggers (Zero-Touch Pipelines)

The platform should support automated, hands-free pipeline execution when
explicitly configured by authorized workspace users:

- Cron and recurring interval schedules (with timezone support).
- Event and webhook triggers (e.g., new brief, external feed, or API trigger).
- Configurable automation modes:
  - Supervised (pauses at human review checkpoints).
  - Autonomous / Zero-Touch (runs end-to-end including export/publish when
    explicitly enabled and within quota/policy guardrails).
- Missed-run policies, overlap prevention, and automatic pause on repeated
  failures or exhausted quotas.

### 5.5 Notifications and Progress Reporting

The platform should keep users informed without requiring them to watch
the dashboard continuously:

- Email notifications (SMTP or transactional email providers) for job
  started, stage milestones, awaiting human review, completed, failed,
  and quota warnings.
- Real-time in-app status updates and optional webhook/chat alerts
  (Slack, Discord, Telegram, custom webhooks).
- Per-workspace and per-user notification preferences and digest options.
- Actionable failure summaries and direct links to review or retry jobs.

## 6. Modular Production System

The platform should support reusable and replaceable production modules.

### 6.1 Skills

A skill represents a reusable production capability.

Examples:

- Research.
- Script writing.
- Script validation.
- Voice generation.
- Caption generation.
- Media discovery.
- Video rendering.
- Quality assurance.

Skills should have documented inputs, outputs, configuration,
dependencies and execution requirements.

### 6.2 Pipelines

Pipelines combine skills into configurable production workflows.

Requirements:

- Support reusable pipeline definitions.
- Support stage dependencies.
- Allow configuration per workspace or project.
- Validate pipeline configuration before execution.
- Record pipeline and skill versions for reproducibility.

### 6.3 Templates and Design Packs

Users should be able to apply reusable creative configurations.

Examples:

- Video layouts.
- Branding presets.
- Caption styles.
- Intro and outro designs.
- Thumbnail templates.
- Visual design systems.

Ownership, licensing and permissions must be respected.

### 6.4 Provider Integrations

AI and media providers should be accessed through replaceable adapters.

Provider integrations should support:

- Configuration and credential management.
- Capability and availability checks.
- Error normalization.
- Timeouts and retry policies.
- Usage and cost reporting where available.
- Provider-specific limits.

Provider credentials must never be exposed to unauthorized users.

### 6.5 In-GUI AI Copilot and Assistant

The web and desktop interfaces should include an embedded AI assistant to
help operators configure and troubleshoot workflows directly in context:

- Explain pipeline stages, failure logs, and provider errors in plain language.
- Draft or suggest pipeline configurations, prompts, and schedule rules.
- Assist with troubleshooting worker/environment issues.
- Execute permitted actions (e.g., retry job, draft brief) strictly through
  backend-authorized endpoints with user confirmation for paid or
  destructive operations.

## 7. Execution Environments and Hardware Awareness

### 7.1 Execution Options

The product direction includes:

- Managed cloud execution.
- Customer-controlled local execution.
- Optional desktop-assisted execution.
- Remote workers where configured and authorized.

The exact availability of each mode may depend on product plan,
deployment model, permissions and infrastructure.

### 7.2 Hardware Detection

Local execution components should be able to assess relevant
system capabilities, subject to user permission.

Potential measurements include:

- CPU capabilities and available resources.
- Available RAM.
- GPU availability and supported capabilities.
- Available storage.
- Network conditions.
- Worker availability.

Detection must be transparent and must not collect unnecessary
personal or device information.

### 7.3 Performance Profiles

The platform should support configurable performance profiles:

- Low: prioritize compatibility and resource conservation.
- Balanced: balance performance and resource usage.
- High: use available resources for faster or more capable processing.

Profiles should guide execution choices rather than promise
identical performance on different hardware.

### 7.4 Scheduling and Graceful Degradation

Requirements:

- Select execution strategies based on available capabilities.
- Avoid assigning incompatible tasks to workers.
- Support fallback when a preferred resource is unavailable.
- Allow resource limits and concurrency controls.
- Handle insufficient memory, storage or compute capacity safely.
- Make cloud execution costs and permissions explicit.
- Avoid silently switching to paid execution.

### 7.5 Secure Remote Access and Private Networking

For users running local workers, self-hosted instances, or desktop nodes:

- Support private mesh networking (e.g., Tailscale or WireGuard) so
  users can securely monitor and trigger local/remote nodes from anywhere
  without exposing unauthenticated ports to the public internet.
- Enforce backend authentication and workspace authorization regardless
  of whether a request arrives over a local network, private mesh, or public HTTPS.
- Keep remote-access setup optional and explicitly user-controlled.

## 8. Commercial Platform

### 8.1 Subscription Plans

The platform is intended to support commercial subscription plans.

Plan capabilities may include:

- Feature entitlements.
- Usage allowances.
- Workspace or member limits.
- Execution capabilities.
- Storage limits.
- Integration availability.

Final pricing and plan structure remain undecided.

### 8.2 Usage Metering

The platform should measure relevant consumption.

Potential usage categories:

- AI provider requests.
- Tokens or equivalent provider units.
- Audio generation.
- Media processing.
- Rendering time.
- Cloud compute.
- Storage.
- Other billable operations.

Usage records should be attributable to the correct workspace
and, where appropriate, project and production job.

### 8.3 Quotas and Cost Controls

Requirements:

- Enforce configured quotas.
- Prevent concurrent operations from bypassing limits.
- Provide usage visibility.
- Support configurable spending limits.
- Handle provider failures and uncertain billing outcomes.
- Record usage consistently and avoid duplicate charges.

### 8.4 Billing

Billing should support a suitable payment-provider integration.

Payment processing, invoices, subscription lifecycle and tax
requirements need separate design and compliance review.

## 9. Security, Privacy and Tenant Isolation

Security is a core product requirement.

Requirements:

- Secure authentication and session handling.
- Server-side authorization.
- Workspace-level resource isolation.
- Secure password storage.
- Protected integration credentials.
- Encrypted sensitive data at rest where appropriate.
- Secure transport for network communication.
- Input validation and safe file handling.
- Audit logging for important actions.
- Rate limiting and abuse protection.
- Safe error messages that do not expose secrets.
- Explicit permissions for local and cloud execution.

Customer media, private content, credentials and workspace data
must not be exposed across tenants.

Secrets and customer data must not be committed to source control.

## 10. Non-Functional Requirements

### 10.1 Reliability

- Recover safely from worker and provider failures.
- Preserve job state and important production records.
- Use retries without creating duplicate side effects.
- Provide operational health checks.

### 10.2 Performance

- Keep API requests responsive.
- Execute long-running tasks asynchronously.
- Support controlled worker concurrency.
- Scale independent components when required.
- Adapt local execution to available hardware.

### 10.3 Maintainability

- Use modular and documented components.
- Keep provider-specific logic behind adapters.
- Maintain clear interfaces between modules.
- Use automated tests and code quality checks.
- Track important architectural decisions.

### 10.4 Observability

- Record structured application and worker logs.
- Monitor job outcomes and execution duration.
- Track relevant errors and resource consumption.
- Avoid logging credentials or sensitive customer content.

### 10.5 Portability

- Avoid unnecessary operating-system assumptions.
- Document platform-specific requirements.
- Support compatible deployment and execution environments.
- Provide graceful behavior when optional capabilities are absent.

## 11. Testing and Acceptance

Each implemented feature must have relevant verification.

Expected testing categories:

- Unit tests.
- API and integration tests.
- Authorization and tenant-isolation tests.
- Job lifecycle and retry tests.
- Usage metering and quota tests.
- Provider adapter tests.
- Frontend tests.
- Security checks.
- Hardware and execution compatibility tests where applicable.

A feature should not be considered complete merely because
its interface exists.

Acceptance criteria must verify actual behavior, including
failure paths and permission boundaries.

## 12. Initial Delivery Priorities

### Phase 1 — Foundation

- Project structure and development standards.
- Authentication and workspace foundations.
- Database models and migrations.
- Authorization and tenant isolation.
- API testing and CI.

### Phase 2 — Production Core

- Projects, brands and channels.
- Production job model and lifecycle.
- Worker execution foundation.
- Initial skill and pipeline interfaces.

### Phase 3 — AI Integrations

- Provider adapter framework.
- Initial AI production skills.
- Usage tracking and cost controls.
- Human review workflow.

### Phase 4 — Execution Intelligence

- Local worker foundation.
- Hardware capability detection.
- Low, Balanced and High profiles.
- Scheduling and graceful fallback.

### Phase 5 — Commercialization

- Subscription and entitlement foundations.
- Billing integration.
- Usage dashboards and limits.
- Operational monitoring and security hardening.

### Phase 6 — Desktop and Ecosystem

- Desktop application.
- Expanded integrations.
- Additional production skills and design packs.
- Advanced workflow and publishing capabilities.

These phases are a proposed delivery sequence and may change
after technical validation.

## 13. Open Product Decisions

The following decisions require further research and approval:

- Final subscription tiers and pricing.
- Initial supported publishing platforms.
- Initial AI and media providers.
- Exact workspace role and permission matrix.
- Local execution packaging and supported operating systems.
- Cloud execution and infrastructure cost model.
- Storage and media retention policies.
- Billing provider and supported countries.
- Skill and design-pack distribution model.
- Customer data retention and deletion workflows.

No proposed choice should be treated as final until recorded
in the project decision log.

## 14. Requirement Governance

- Requirements should be traceable to implementation and tests.
- Changes should be reviewed and documented.
- Security and privacy requirements must not be bypassed for convenience.
- Unimplemented requirements must remain clearly identified.
- Product scope changes should be reflected in this document.
- Important decisions should be recorded separately.

## 15. Definition of Acceptance

A requirement is accepted only when:

- Its expected behavior is clearly defined.
- Its implementation has been reviewed.
- Relevant tests pass.
- Permission and failure cases have been considered.
- Security implications have been reviewed where applicable.
- Documentation reflects the actual behavior.

This document describes product intent, not a claim that
these capabilities are already implemented.


## 16. Channel-Specific Creative Identity and Production Profiles

Each publishing channel is an independent creative configuration boundary. A channel must not be forced into one generic visual style or rendering workflow.

Each channel owns a versioned Channel Production Profile covering niche, audience, language, tone, pacing, editorial rules, research/source policy, script structure and hooks, narration, visual identity, typography, palette, motion, thumbnails, audio/voice, asset sources and licensing, scene grammar, pipeline template, renderer adapter, output dimensions/FPS/captions, QA gates, publishing cadence/timezone, and autonomy/approval rules.

Profiles are versioned. Editing a profile affects future runs; existing runs retain the exact profile and pipeline versions they started with. Resolve configuration deterministically: platform defaults -> workspace defaults -> brand defaults -> channel profile -> project/run overrides. Validate every override.

### Shared Engine, Isolated Creative Profiles

Identity, workspace authorization, scheduling, job orchestration, storage, provider adapters, telemetry, artifact tracking and publishing are shared services. Creative configuration, templates, prompt packs, asset collections, pipeline graphs and renderer settings are channel-scoped. One channel must never mutate another channel's profile or assets.

Different channels may use entirely different scene systems and production stages while sharing job lifecycle and artifact tracking. Renderer adapters expose validated capabilities, resource requirements, input/output contracts and safe failure behavior. Profiles must not execute arbitrary shell commands.

### Autonomy, Quality and Analytics

Each channel independently configures manual, assisted or autonomous operation, approval gates, resource limits and publishing permissions. Pre-publication retention/performance scoring is an estimate, not actual audience retention. Actual feedback comes from post-publication analytics and is attributed to the channel, video and profile/pipeline versions.

### Local-First Offline Buffer

The initial deployment works locally without paid cloud infrastructure. Completed outputs remain in a persistent local publishing buffer with channel, metadata, scheduled time, upload state, retry history and remote video ID. Network outages must not lose media or cause duplicate uploads. Local jobs/uploads run only while the computer is powered on and the local worker is active. Cloud execution requires explicit permission and cost approval.


## 17. AI Agent, Project Operations and Autonomous Control Plane

Autoflow includes an AI-assisted control plane, but model reasoning and deterministic system operations are separate capabilities.

### 17.1 AI Gateway and Agent
- Provide replaceable provider adapters for configured hosted or local models.
- Support intent interpretation, content assistance, explanations and evidence-grounded planning.
- Validate structured outputs and treat model/retrieved content as untrusted input.
- Apply workspace/channel-scoped context retrieval and retention rules.
- Never expose secrets to prompts or agent memory.
- Provider fallback must respect explicit model allowlists, quotas and cost ceilings; no surprise paid usage.

### 17.2 Deterministic Project Ops
- Expose typed read-only tools for channels, profiles, jobs, schedules, workers, logs, telemetry, assets and publishing state.
- Expose mutating tools only through server-side authorization, validation, approval policy and audit logging.
- Use actual tool results as the source of truth for operational answers.
- A client-supplied workspace or channel identifier is never proof of authorization.

### 17.3 Guarded Execution
- Separate intent interpretation, policy evaluation and execution.
- The Agent cannot execute arbitrary shell commands or bypass registered tools.
- Raw command execution is disabled by default for SaaS tenants.
- Owner-controlled local diagnostics, if provided, require allowlists, elevation, timeouts, output/resource limits and audit records.
- High-impact operations require human approval unless an explicit narrow autonomous policy permits them.

### 17.4 Supervisor and Operational Recovery
- An independent Supervisor monitors API/database/queue/worker health, stale leases, disk pressure and local worker availability.
- Recovery is bounded, idempotent and auditable.
- Scheduler owns cadence and missed-run policy; Supervisor owns health and recovery; workers execute authorized tasks.
- Linux Mint is the initial host target. Windows PowerShell, WMI and Task Scheduler behavior must not be copied directly; use OS-specific adapters.

### 17.5 Dashboard, Remote Access and Notifications
- Provide a responsive control plane for chat, jobs, channels, schedules, worker health, media buffer, approvals and audit history.
- PWA and private remote access are future capabilities; optional private-network access must remain authenticated.
- Notifications use replaceable adapters and must not expose credentials.

See [AI Agent and Operations Architecture](../architecture/AI_AGENT_AND_OPERATIONS.md), [Old-to-New Capability Matrix](../architecture/OLD_TO_NEW_CAPABILITY_MATRIX.md) and [Integration Catalog](../integrations/INTEGRATION_CATALOG.md).
