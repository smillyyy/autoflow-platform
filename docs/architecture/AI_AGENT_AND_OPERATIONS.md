# AI Agent and Autonomous Operations Architecture

**Status:** Proposed architecture; implementation must be verified separately.  
**Scope:** Preserve the old YouTube Automation Studio's useful operating concepts while replacing unsafe, platform-specific coupling with secure, modular services.

## 1. Purpose

Autoflow is both a content production system and an operations environment. It must support natural-language assistance without allowing an LLM to invent system state or bypass authorization.

The core separation is:
- Reasoning: interpret requests, explain evidence, plan work and draft content.
- Deterministic operations: query actual application/system state and execute narrowly defined actions.
- Policy and execution: authorize, validate, audit and dispatch approved operations.
- Automation: schedule, execute, supervise and recover durable workflows.

The LLM is not the source of truth for jobs, channels, files, machine telemetry or upload state.

## 2. Logical architecture

User / Browser / PWA
  -> Dashboard + Chat + Job Controls
  -> API / Identity / Workspace Authorization
      -> AI Gateway + Agent (reasoning and content)
      -> Project Ops Tool Registry (deterministic queries/actions)
  -> Policy / Approval / Audit
  -> Scheduler + Supervisor + Worker Control
  -> Channel Pipelines / Local Workers / Integrations

This is a logical architecture, not a requirement to deploy every component as a separate service. Start as a modular monolith with isolated worker processes; split services only when justified.

## 3. AI Gateway

The AI Gateway provides a provider-independent interface for text generation, structured outputs, classification and other supported model capabilities.

### Provider policy

- Gemini, OpenRouter and optional local models are candidate adapters based on the legacy inventory.
- Provider choice is configuration and policy, not hardcoded business logic.
- Fallback is allowed only when the provider is enabled, the task is compatible and its cost/usage policy permits it.
- Never silently fall back to a paid provider or create billable usage.
- Local inference is optional and must be evaluated against available RAM/CPU.
- Store provider/model identifiers and usage metadata, not secrets, in job records.
- API credentials belong in the encrypted integration/secret boundary, never in channel creative profiles.

### Reliability

- Timeouts, bounded retries, rate-limit handling and circuit breaking.
- Validate structured model output against schemas.
- Treat model output and retrieved web content as untrusted input.
- Record prompt/template version and provider/model used where appropriate.
- Redact credentials and sensitive content from logs.
- Distinguish provider failure from invalid model output.

## 4. Agent responsibilities

The Agent may interpret natural-language intent, explain current status using Project Ops evidence, plan content workflows, draft/refine research briefs and scripts, recommend approved actions, and request registered tool calls when authorized.

The Agent must not claim a job/upload/service is healthy without evidence, bypass permissions, execute arbitrary shell commands, read or expose raw secrets, modify content without applicable permission/approval, or silently publish when policy requires review.

## 5. Deterministic Project Ops

Project Ops is a registry of typed tools with explicit input/output schemas and permission requirements.

Read-only tool categories:
- Platform and workspace status.
- Channel list and profile versions.
- Job queue, progress and production history.
- Scheduler state and next scheduled runs.
- Worker registration, health and capabilities.
- Recent errors, structured logs and audit events.
- Asset/video buffer inventory and disk usage.
- Publishing queue and upload reconciliation state.
- Authorized local-worker telemetry.

Mutating tool categories:
- Pause/resume a channel or schedule.
- Enqueue, cancel or retry a job.
- Request profile/script changes.
- Refresh approved asset sources.
- Approve/reject a review item.
- Request a worker restart or bounded recovery action.
- Queue an upload or alter a publication schedule.

Every mutating tool declares required permission, scope, validation, idempotency behavior, approval requirement, audit fields and failure semantics. The backend is authoritative; client-provided workspace/channel IDs are not proof of access.

## 6. Execution boundary and command console

The old project exposed a raw PowerShell execution endpoint. Autoflow must not reproduce unrestricted remote code execution as a normal SaaS feature.

Preferred order:
1. Use a typed application action.
2. Use a narrowly scoped worker operation.
3. Use an allowlisted diagnostic command only when necessary.
4. Require explicit elevated approval for exceptional administration.

Command execution, if provided to an owner-controlled local installation, must be disabled by default for ordinary users; use allowlists, argument validation, working-directory boundaries, timeouts, output limits, process/resource limits, secret redaction and immutable audit records. Never accept an LLM-generated command as executable authority. Do not expose arbitrary shell/RCE to public SaaS tenants.

## 7. Context and memory

Context is scoped by workspace and, where appropriate, project/channel. Keep durable business facts separate from transient conversation context.

- Apply access checks before retrieving context.
- Track source and timestamp for operational facts.
- Expire transient session context according to policy.
- Do not leak one workspace's content, credentials or analytics into another.
- Do not store secrets in agent memory.
- Provide explicit user controls for context retention and deletion.

## 8. Supervisor / Watchdog

The Supervisor is an independent operational component, not the same thing as the content scheduler.

Responsibilities:
- Monitor API, database, queue and worker heartbeats.
- Detect stale leases, stuck jobs and unresponsive workers.
- Reconcile queued/running job state after process or machine restart.
- Detect local disk pressure and resource saturation.
- Observe network availability for remote integrations and uploads.
- Trigger bounded, policy-approved recovery.
- Apply exponential backoff and retry ceilings.
- Alert on repeated failure rather than entering restart loops.
- Preserve diagnostics and recovery audit events.

The Supervisor must never delete completed media merely because an upload failed. Recovery must be idempotent and must not create duplicate publication side effects.

### Linux-first operation

The first target is Linux Mint. Use documented Linux process/service management (for example systemd where available), process groups and worker-owned PIDs. Do not port Windows Task Scheduler, PowerShell, WMI or broad task-kill behavior literally. Platform-specific implementations belong behind OS adapter interfaces.

## 9. Scheduler versus Supervisor

| Component | Responsibility | Must not own |
|---|---|---|
| Scheduler | Workflow eligibility; cadence, cooldown, overlap and missed-run policy | Content reasoning or machine recovery |
| Worker | Execute one authorized task and report progress/result | Global scheduling policy |
| Supervisor | Health monitoring, lease reconciliation and bounded recovery | Creative decisions or normal content cadence |
| Agent | Interpret intent, reason and explain evidence | Source-of-truth system state |
| Project Ops | Deterministic state queries and authorized actions | Open-ended reasoning |

## 10. Control plane and remote access

The dashboard is the control plane for workspace/channel navigation, AI Copilot/chat, production calendar and scheduler, active jobs and render progress, worker/system health, script/research review, asset and finished-video libraries, local publishing buffer and upload queue, quality reports, analytics, notifications, approvals and audit history.

A PWA is a future presentation option, not a separate backend. Optional Tailscale or another private access layer may expose an owner-controlled local dashboard remotely. Remote access must use authenticated HTTPS, least privilege and explicit device/user authorization. Never expose the local worker or command console directly to the public internet.

## 11. Notifications

Use a provider adapter for email and future webhook/chat notifications. SMTP, Resend, Postmark, SES, SendGrid, Slack, Discord and Telegram are possible integrations, not assumed configured services. Notifications must avoid secrets and include correlation IDs and actionable status links where available.

## 12. Security invariants

- Identity and workspace authorization are checked before every tool call.
- Tools have typed schemas and explicit permissions.
- Read-only and mutating actions are distinct.
- High-impact actions require approval unless a narrow autonomous policy explicitly permits them.
- Every action records actor, workspace, channel, tool, target, timestamp, result and correlation ID.
- LLM output is untrusted; policy enforcement is deterministic.
- Secrets are never returned to the Agent.
- Worker credentials are scoped and revocable.
- Tenant and channel isolation are tested at service and data-access boundaries.

## 13. Acceptance criteria

1. The Agent answers operational questions from Project Ops results, not fabricated state.
2. Unauthorized users cannot query or mutate another workspace/channel.
3. The LLM cannot invoke unregistered tools or bypass policy.
4. Mutating operations are audited and idempotent where required.
5. Raw shell execution is disabled by default and cannot be reached by tenant users.
6. Supervisor recovers stale jobs without duplicate side effects or deleting completed artifacts.
7. Scheduler and Supervisor responsibilities remain separate.
8. Provider fallback respects the $0 budget and configured spending policy.
9. Restart recovery preserves queue, job and publishing state.
10. Integrations remain unverified until tested against real authorized services.
