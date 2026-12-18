# ADR-0002: Shared Production Runtime with Versioned Channel-Specific Creative Profiles

**Status:** Proposed  
**Date:** 2026-12-18  
**Decision Owners:** Project maintainers

## Context

Autoflow must support multiple publishing channels whose audiences,
editorial rules, visual identities, asset libraries, scene systems,
rendering methods and publishing schedules may be fundamentally
different. A single global style or pipeline would constrain channels.
Maintaining a separate codebase and scheduler for every channel would
duplicate infrastructure and make reliability, security and upgrades
harder.

## Decision

Use one shared production runtime with independently versioned
Channel Production Profiles.

Shared services include identity, workspace authorization, scheduling,
job lifecycle, worker registration, provider adapters, storage
abstractions, telemetry, artifact tracking and publishing.

Channel-scoped configuration includes editorial policy, research
strategy, script style, visual and audio identity, design packs,
asset collections, pipeline template selection, renderer adapter,
output specifications, quality gates, autonomy mode and publishing
defaults.

Resolve defaults in this order:
platform -> workspace -> brand -> channel profile -> project/run
overrides. Record an immutable snapshot of the resolved profile and
pipeline versions on every production run.

Channels may select different pipeline templates and renderer adapters.
The profile format is validated data, not an executable plugin surface.
Renderer adapters must declare capabilities, resource requirements
and input/output contracts. No arbitrary shell execution from profiles.

## Consequences

### Positive

- Channels retain distinct creative identities and production methods.
- Shared orchestration and reliability logic is implemented once.
- Profiles and pipeline versions make output reproducible.
- New channel types can be added without cloning the platform.
- Workspace and channel boundaries remain enforceable.

### Trade-offs

- Profile schemas and inheritance need careful validation and migration.
- Renderer compatibility must be checked before scheduling.
- More profile dimensions require a clear UI and sensible defaults.

## Local-First Constraints

The first deployment targets one Linux workstation, $0 incremental
infrastructure spend and one heavy render at a time. Cloud workers,
paid APIs and hosted storage remain optional and disabled unless
explicitly approved.

## Alternatives Considered

1. One global profile: rejected because channel identities conflict.
2. One codebase and scheduler per channel: rejected due to duplication.
3. Arbitrary scripts embedded in profiles: rejected due to security,
   reproducibility and tenant-isolation risks.

## Acceptance Criteria

- Profiles are scoped to a channel and workspace.
- Profile versions are immutable for historical production runs.
- Configuration inheritance is deterministic and tested.
- Cross-channel and cross-tenant isolation tests pass.
- Pipeline and renderer compatibility is validated before execution.
- Shared services remain independent of channel creative settings.
