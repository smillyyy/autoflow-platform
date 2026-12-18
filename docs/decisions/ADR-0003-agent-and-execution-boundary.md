# ADR-0003: Separate AI Reasoning, Deterministic Operations and Guarded Execution

**Status:** Proposed  
**Date:** 2026-12-18  
**Decision Owners:** Project maintainers

## Context

The legacy YouTube Automation Studio combined an LLM chat layer with deterministic project tools and direct operating-system controls. The separation between model reasoning and actual system facts is valuable, but unrestricted remote shell execution and implicit model authority are not appropriate defaults for a multi-tenant SaaS.

## Decision

Adopt three distinct boundaries:

1. AI Gateway and Agent: interprets intent, reasons over authorized context, generates content and explains evidence.
2. Project Ops: exposes typed, deterministic read and mutation tools with explicit schemas and permissions.
3. Policy and Execution: validates authorization, scope, approval, idempotency, resource limits and audit requirements before dispatching an operation.

The Agent may request a registered tool call but cannot bypass the policy layer. Project Ops is authoritative for application and system facts. High-impact mutations require approval unless an explicitly configured and narrowly scoped autonomous policy authorizes them.

A separate Supervisor monitors platform/worker health and performs bounded recovery. It is not the content scheduler and does not make creative decisions.

Raw shell execution is disabled by default and is not exposed to ordinary SaaS tenants. Owner-controlled local diagnostics, if implemented, use allowlists, explicit elevation, timeouts, resource/output limits and audit logs.

## Consequences

### Positive
- Operational answers are grounded in actual system state.
- LLM hallucination cannot directly mutate the system.
- Tool permissions can be tested independently.
- Workspace/channel boundaries apply to agent context and tool execution.
- Actions are auditable and can be made idempotent.
- Multiple AI providers and local models can be supported.

### Trade-offs
- Tool schemas and policy definitions require maintenance.
- Some operations need explicit approval UX.
- Context retrieval requires strict tenant filtering and provenance.
- Supervisor recovery needs durable leases and reconciliation logic.

## Acceptance Criteria

- Agent operational claims are grounded in Project Ops results.
- Unauthorized tool calls are rejected server-side.
- No unregistered tool or arbitrary shell command can be executed by model output.
- Mutating tools enforce scope, approval and audit requirements.
- Supervisor and Scheduler have separate responsibilities.
- Secret values never enter prompts, agent memory or logs.
- Provider fallback obeys configured cost and model policy.
