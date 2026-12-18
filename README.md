# Autoflow Platform

Autoflow is a local-first, multi-channel autonomous content operating platform evolving toward a secure, modular, multi-tenant SaaS.

Its goal is broader than video generation: it combines a channel-aware content factory with an AI-assisted operations control plane. Shared infrastructure coordinates jobs and workers; each channel retains its own creative identity and production workflow.

> Project status: Early development. Documentation describes intended product behavior and architecture; it is not proof that every capability is implemented. Consult the roadmap and capability matrix before relying on a feature.

## Product pillars

1. Multi-channel Content Factory: research, scripts, assets, narration, rendering, QA, publishing and analytics.
2. Independent Channel Profiles: versioned editorial, visual, audio, asset, pipeline, renderer, quality and publishing configuration for every channel.
3. AI Agent + Project Ops: conversational reasoning is separated from deterministic, permission-checked tools that report actual system state.
4. Autonomous Operations: persistent scheduling, workers, watchdog/supervisor, recovery, notifications and audit history.
5. Local-first Control Plane: responsive dashboard and future PWA for monitoring and controlling local production, with optional secure remote access.

## Channel model

Autoflow uses a shared production runtime with isolated, versioned channel profiles. It does not create a separate codebase for every channel and does not force every channel through one generic creative template.

Initial legacy channel identities to preserve during future integration:

- ISU THINKS: history, maps and trade; documentary/research-led production.
- In This Town: Roblox-inspired 3D skit/story production.

These are reference identities, not proof that their legacy pipelines are already integrated. Each channel may select different prompts, script structures, visual systems, asset collections, voice settings, scene templates, renderers, output presets, QA gates and publishing rules. Every production run records an immutable snapshot of the profile and pipeline versions it used.

## Local-first operating constraints

- Initial target: owner-controlled Linux Mint workstation.
- Current incremental budget: $0.
- Initial heavy-render concurrency: one on the constrained 8 GB RAM workstation.
- No paid API, subscription, VPS, hosted storage or cloud worker is enabled without explicit approval.
- Local jobs and uploads pause while the computer is powered off; persistent state resumes when the application and worker restart.
- Cloud and remote workers are future optional extensions, not prerequisites.

## Documentation

| Document | Purpose |
|---|---|
| [Project Overview](docs/project/PROJECT_OVERVIEW.md) | Product vision and principles |\n| [Implementation Status](docs/project/IMPLEMENTATION_STATUS.md) | Evidence-based implemented/pending feature register |
| [Product Requirements](docs/project/PRODUCT_REQUIREMENTS.md) | Functional and non-functional requirements |
| [Development Roadmap](docs/project/ROADMAP.md) | Phases, dependencies and acceptance gates |
| [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md) | Platform components and technical boundaries |
| [AI Agent & Operations Architecture](docs/architecture/AI_AGENT_AND_OPERATIONS.md) | Agent, Project Ops, execution policy and Supervisor |
| [Old-to-New Capability Matrix](docs/architecture/OLD_TO_NEW_CAPABILITY_MATRIX.md) | Legacy capability preservation and verification status |
| [Integration Catalog](docs/integrations/INTEGRATION_CATALOG.md) | Providers, tools, cost and verification requirements |
| [Architecture Overview](docs/architecture/overview.md) | Concise architecture summary |
| [Architecture Decision Register](docs/decisions/ARCHITECTURE_DECISIONS.md) | Decision status and links |
| [ADR-0001: Modular Monolith](docs/decisions/ADR-0001-modular-monolith.md) | Initial backend architecture proposal |
| [ADR-0002: Channel Production Profiles](docs/decisions/ADR-0002-channel-production-profiles.md) | Shared runtime and channel isolation |
| [ADR-0003: Agent and Execution Boundary](docs/decisions/ADR-0003-agent-and-execution-boundary.md) | Reasoning, deterministic tools and guarded execution |
| [Team Collaboration Log](docs/collaboration/TEAM_LOG.md) | Collaboration workflow |

## Intended technology direction

- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Alembic
- Frontend: React, TypeScript, Vite, Tailwind CSS
- Database: PostgreSQL as primary target
- Background jobs: Redis and RQ
- Media: Blender, Remotion and FFmpeg through renderer adapters
- AI/media integrations: replaceable provider adapters
- Local execution: isolated worker processes, resource-aware scheduling

Technology choices and planned integrations must be validated before being treated as operational.

## Development status

The GitHub repository now contains the first backend foundation modules: environment configuration, SQLAlchemy engine/session setup, password/token security primitives, and liveness/readiness probes. Authentication endpoints, identity persistence, Alembic migrations, workspace isolation, Redis-backed jobs, and email delivery are not yet implemented in the shared GitHub tree. A local test report from another development environment is not treated as GitHub verification.

Current implementation branch: `feat/phase-1-backend-foundation`. Next: verify this branch in CI, complete identity/authentication and migration foundations, then build workspace/brand/channel domain. AI Agent, Project Ops and Supervisor contracts must be designed into those foundations rather than bolted on later.

## Development and security

- Read the roadmap and relevant ADR before implementing a capability.
- Run backend checks from the backend project directory.
- Never commit real environment files, API keys, OAuth tokens, refresh tokens or private credentials.
- Use the example environment file only for placeholders.
- Enforce authorization in backend services, not only in the UI.
- Do not expose unrestricted shell/RCE access to an LLM or ordinary workspace user.
- Preserve legacy source projects; audit before reuse and never migrate them blindly.
- Mark features as implemented only after code and tests verify them.

## License and project maturity

This repository is under active development. Product requirements and proposed architecture are subject to maintainer review; proposed ADRs are not automatically accepted decisions.
