# Autoflow — Architecture Decision Register

**Document Status:** Initial Register
**Last Updated:** 2026-12-18

---

## 1. Purpose

This document is the central index of architectural decisions for
Autoflow.

It records decision status so that proposed ideas are not mistaken
for approved architecture or implemented functionality.

## 2. Decision Status Definitions

| Status | Meaning |
|---|---|
| Proposed | A recommendation awaiting review and approval. |
| Accepted | Approved by the project maintainers. |
| Rejected | Reviewed and explicitly declined. |
| Superseded | Replaced by a newer decision. |
| Deprecated | No longer recommended for future development. |
| Open | No decision has been made yet. |

## 3. Recorded Decisions

| ID | Decision | Status | Record |
|---|---|---|---|
| ADR-0001 | Modular Monolith as Initial Backend Architecture | Proposed | [ADR-0001](ADR-0001-modular-monolith.md) |

## 4. Open Architecture Topics

The following topics require further investigation and documented
decisions before their implementation becomes binding.

| Topic | Status | Considerations |
|---|---|---|
| Authentication and identity provider | Open | Session model, token lifecycle, account recovery. |
| Authorization and role model | Open | Workspace roles, permissions, resource ownership. |
| Database tenancy strategy | Open | Shared schema, isolation boundaries, migration strategy. |
| Background job infrastructure | Open | Queue technology, retries, scheduling, idempotency. |
| Local and cloud execution security | Open | Permissions, isolation, secrets, execution limits. |
| Hardware capability detection | Open | CPU, RAM, GPU, storage and benchmark methodology. |
| AI provider routing | Open | Provider adapters, fallback policy, cost controls. |
| Media storage and retention | Open | Local/cloud storage, lifecycle, deletion and recovery. |
| Subscription and billing | Open | Plans, metering, quotas, payment integration. |
| Observability and audit logging | Open | Metrics, traces, logs and security events. |
| Scheduling and autonomous triggers | Open | Cron/interval engine, overlap prevention, zero-touch guardrails. |
| Email and notification delivery | Open | SMTP vs API providers, templates, digests, webhook alerts. |
| Remote access and private networking | Open | Tailscale/mesh integration for remote workers and self-hosted GUIs. |
| In-GUI AI assistant boundaries | Open | Context scoping, RBAC enforcement, action confirmation rules. |
| Deployment and scaling | Open | Environments, hosting, worker scaling and operations. |

## 5. Decision Governance

1. Every significant architectural decision should have its own ADR.
2. Each ADR must have a unique identifier.
3. Proposed decisions must not be presented as accepted decisions.
4. Accepted decisions should identify their approval authority.
5. Changes to accepted decisions should be documented.
6. Superseded decisions should link to their replacement.
7. The register must be updated whenever an ADR status changes.
8. Implementation status must be verified separately from decision status.

## 6. Collaboration

Project maintainers are responsible for approving binding decisions.

ChatGPT and Claude may contribute independent analysis,
recommendations, reviews and draft ADRs.

Their suggestions do not become approved decisions automatically.
The project maintainers retain final decision authority.

## 7. Related Documentation

- [Project Overview](../project/PROJECT_OVERVIEW.md)
- [Product Requirements](../project/PRODUCT_REQUIREMENTS.md)
- [System Architecture](../architecture/SYSTEM_ARCHITECTURE.md)
- [Modular Monolith ADR](ADR-0001-modular-monolith.md)

---

This register is an evolving project record. Update it as decisions
are reviewed, approved, rejected or superseded.


## 8. Additional Decision Records

| ID | Decision | Status | Record |
|---|---|---|---|
| ADR-0002 | Shared Runtime with Versioned Channel-Specific Creative Profiles | Proposed | [ADR-0002](ADR-0002-channel-production-profiles.md) |


| ADR-0003 | Separate AI Reasoning, Deterministic Operations and Guarded Execution | Proposed | [ADR-0003](ADR-0003-agent-and-execution-boundary.md) |
