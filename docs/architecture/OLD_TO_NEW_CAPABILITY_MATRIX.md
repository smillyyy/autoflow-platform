# Old-to-New Capability Preservation Matrix

**Purpose:** Map the owner-described legacy YouTube Automation Studio to Autoflow's target architecture.  
**Evidence boundary:** The legacy architecture and API inventory here were supplied by the project owner. This is a preservation plan, not a fresh source-code audit. No item is considered integrated merely because it appears here.

## Status definitions

- Documented target: requirement exists in Autoflow documentation.
- Planned: requires implementation.
- Verification required: legacy behavior or provider integration must be inspected/tested.
- Not carried forward as-is: capability is redesigned for security or portability.

## Capability matrix

| Legacy capability | Autoflow destination | Preservation / improvement | Current evidence status |
|---|---|---|---|
| ISU THINKS pipeline | Channel profile + pipeline/renderer adapters | Preserve history/maps/trade identity, prompts, scenes and output behavior after audit | Documented target; adapter not verified |
| In This Town pipeline | Channel profile + 3D workflow adapters | Preserve Roblox-inspired skit identity, character/scene system and render method | Documented target; adapter not verified |
| Per-channel cadence/cooldown | Persistent scheduler + channel policy | Durable schedules, timezone, overlap/missed-run rules and profile association | Planned |
| Script bank | Versioned channel script library | Searchable scripts, status, provenance and profile linkage | Planned |
| Gemini primary | AI Gateway provider adapter | Configurable provider; quota/cost checks and schema validation | Provider verification required |
| OpenRouter fallback | AI Gateway routing policy | Fallback only if enabled and within budget; no surprise paid usage | Provider verification required |
| Agent context memory | Workspace/project/channel context service | Scoped retrieval, provenance, retention and deletion policy; no secrets | Planned |
| Hallucination guard | Evidence-grounded Agent + policy layer | Operational claims grounded in tool results; uncertainty surfaced | Documented target; tests planned |
| Direct Project Ops | Typed tool registry | Read-only facts and separately authorized mutations | Planned |
| Raw PowerShell endpoint | Restricted local diagnostics | No unrestricted tenant RCE; allowlists, approval, audit and limits | Not carried forward as-is |
| Windows Task Scheduler | Linux service/timer adapter | Linux Mint first; platform-specific scheduler adapter later | Planned |
| auto_scheduler.py | Durable scheduler module | Persistent cadence, cooldown, locking, catch-up and idempotency | Planned |
| ai_supervisor.py | Independent Supervisor | Heartbeats, stale leases, bounded recovery, alerts and restart reconciliation | Planned |
| run_pipeline.py / town_pipeline.py | Legacy renderer/pipeline adapters | Preserve output semantics after compatibility, license and security review | Verification required |
| Remotion | Renderer adapter | Capability contract, resource requirements, deterministic output metadata | Candidate; unverified |
| Blender | Renderer adapter | Separate process, one heavy render initially, Linux compatibility test | Candidate; unverified |
| FFmpeg | Media processing adapter | Validated arguments, bounded resources and reproducible presets | Candidate; unverified |
| ElevenLabs | Cloud TTS adapter | Optional; credentials and costs disclosed; never mandatory | Candidate; paid usage possible |
| Kokoro | Local TTS adapter | Optional local fallback after hardware/performance validation | Candidate; unverified |
| Pixabay | Stock asset connector | Licensing/attribution capture, rate-limit handling and alternatives | Candidate; unverified |
| YouTube Data API v3 | Publishing connector | Per-channel OAuth, upload idempotency, private upload and scheduling policy | Candidate; unverified |
| YouTube Analytics API | Analytics connector | Actual retention/CTR/watch-time after publication; version-attributed feedback | Not verified as wired |
| OAuth token files | Encrypted integration credential store | Never copy legacy tokens blindly; reauthorize and scope credentials | Not carried forward as-is |
| SMTP hourly email | Notification adapter | Configurable email/webhook providers, retry and delivery status | Planned; provider not configured |
| Laptop telemetry/WMI | Local worker telemetry | Linux metrics, minimal collection, permission and retention controls | Planned; WMI not carried forward |
| Tailscale Serve | Optional private remote access | Device authorization, HTTPS and no public RCE exposure | Optional future integration |
| PWA | Dashboard frontend delivery | Installable responsive control surface; same secured API | Future UI capability |
| Local outputs | Artifact store + persistent publishing buffer | Checksums, retention, safe cleanup and offline resume | Documented target; implementation pending |
| Locks/heartbeat/logs | Durable leases, structured logs and observability | Correlation IDs, bounded retries, audit trail and restart safety | Architecture documented; implementation pending |

## Required capabilities beyond the legacy system

1. Workspace-level multi-tenancy and backend-enforced RBAC.
2. Versioned channel profiles and immutable run snapshots.
3. Shared runtime with isolated creative workflows.
4. Durable job state and idempotent publishing.
5. Manual, assisted and autonomous modes per channel.
6. Approval policies, quotas, emergency pause and audit history.
7. Persistent local publishing buffer with duplicate-upload reconciliation.
8. Pre-publication quality/retention estimates separated from actual post-publication analytics.
9. Provider cost controls and a strict no-surprise-spend policy.
10. Linux-first worker/Supervisor operations and portable OS adapters.
11. Secure remote worker registration/revocation if remote execution is later approved.
12. Commercial tenant isolation, usage metering and optional cloud expansion.

## Verification plan before legacy integration

- Inventory source files, entry points, dependencies, licenses and configuration without modifying source projects.
- Confirm authoritative channel pipelines and compare duplicate/nested copies.
- Identify environment-variable names only; never print or copy secret values.
- Test renderer dependencies on Linux in an isolated environment.
- Capture baseline output specifications and representative non-sensitive test artifacts.
- Define adapter input/output contracts and timeout/cancellation behavior.
- Add deterministic tests for profile isolation, job lifecycle and failure recovery.
- Require explicit maintainer approval before copying or migrating legacy implementation.

## Non-negotiable preservation rules

- Legacy source projects remain read-only references until explicit approval.
- Do not modify/delete legacy files or environment files during documentation work.
- Do not reuse legacy OAuth/API tokens without fresh security review and explicit authorization.
- Do not claim parity until a representative end-to-end workflow has been tested.
