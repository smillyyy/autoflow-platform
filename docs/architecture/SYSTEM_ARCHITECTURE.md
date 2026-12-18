# Autoflow — System Architecture

**Document Status:** Initial Architecture Proposal
**Architecture Style:** Modular Monolith with Separable Components
**Product:** Autoflow
**Last Updated:** 2026-12-18

---

## 1. Purpose

This document describes the proposed technical architecture of
Autoflow.

It defines system boundaries, major components, communication
patterns, data ownership, execution environments and important
engineering principles.

This document distinguishes the existing foundation from proposed
components. An architectural proposal does not mean that a feature
has already been implemented.

## 2. Architecture Goals

The architecture should:

- Support a commercial multi-tenant SaaS platform.
- Keep customer workspaces securely isolated.
- Support modular AI content production workflows.
- Allow production skills and providers to be replaced independently.
- Execute long-running tasks asynchronously.
- Support cloud and customer-controlled local execution.
- Adapt execution to different hardware capabilities.
- Provide configurable performance and resource controls.
- Support usage metering, quotas and subscription entitlements.
- Remain testable, observable, maintainable and secure.
- Allow future separation of components when justified by scale.

## 3. Architectural Principles

### 3.1 Modular Monolith First

The initial backend should use a modular monolith architecture.

This means:

- One primary backend application and deployment initially.
- Internally separated business modules.
- Explicit interfaces between modules.
- Clear ownership of data and business rules.
- Limited cross-module dependencies.
- Shared infrastructure where appropriate.

Modules should not depend on each other's internal implementation
details.

Independent services may be introduced later when scaling,
reliability, security or deployment requirements justify them.

### 3.2 Asynchronous Workloads

Long-running production tasks must not block ordinary API requests.

The API should validate and authorize requests, create job records,
and coordinate asynchronous execution.

Workers should perform resource-intensive tasks and report their
progress and results.

### 3.3 Replaceable Integrations

External AI, media, storage and publishing providers should be
accessed through defined adapters.

Provider-specific implementation details should not spread
throughout business logic.

### 3.4 Tenant-Aware by Design

Workspace ownership and authorization must be enforced at the
backend and data-access boundaries.

A workspace identifier supplied by a client must never be treated
as proof of authorization.

### 3.5 Hardware-Aware Execution

Production tasks should be assigned according to actual available
worker capabilities and task requirements.

The system must not assume that every customer has a powerful GPU,
large amounts of RAM or high-performance storage.

### 3.6 Explicit Cost and Permission Boundaries

Paid cloud execution, external provider usage and sensitive local
operations must respect configured permissions and cost limits.

Fallback must not silently create unexpected charges.

## 4. High-Level System Structure

The proposed system contains these logical components:

1. Frontend application.
2. Backend API and application modules.
3. Primary relational database.
4. Queue and background-job coordination.
5. Cloud workers.
6. Optional local worker or desktop application.
7. External AI and media providers.
8. File and object storage.
9. Billing and subscription integrations.
10. Monitoring and operational tooling.

These are logical boundaries. They do not require ten separate
deployments.

## 5. Component Responsibilities

### 5.1 Frontend

The frontend provides the user-facing application.

Expected responsibilities:

- Authentication and workspace navigation.
- Project, brand and channel management.
- Production workflow configuration.
- Job submission and progress display.
- Script and media review.
- User approvals and feedback.
- Usage and subscription visibility.
- Integration and execution settings.

The frontend must not independently enforce security permissions.
All sensitive authorization decisions belong on the backend.

### 5.2 Backend API

The backend is responsible for:

- Authentication and session management.
- Authorization and workspace isolation.
- Request validation.
- Business rules and application workflows.
- Project and production-job management.
- Pipeline and skill coordination.
- Worker registration and task assignment.
- Usage accounting and entitlement enforcement.
- Audit events and application-level observability.

The backend should remain responsive and should not directly
perform lengthy rendering or AI generation inside API requests.

### 5.3 Application Modules

The following are proposed logical modules:

- Identity and Authentication.
- Users and Memberships.
- Workspaces and Authorization.
- Projects, Brands and Channels.
- Production Pipelines.
- Skills and Templates.
- Production Jobs.
- Worker Management.
- Provider Integrations.
- Media and Asset Management.
- Usage and Metering.
- Subscriptions and Entitlements.
- Billing Integration.
- Notifications.
- Audit and Observability.

Module boundaries should be refined as implementation grows.

### 5.4 Database

A relational database is proposed as the primary source of truth.

Expected data categories include:

- Users and authentication records.
- Workspaces and memberships.
- Roles and permissions.
- Projects, brands and channels.
- Pipeline and skill definitions.
- Production jobs and execution history.
- Worker registrations and capabilities.
- Usage records and subscription entitlements.
- Integration metadata and encrypted credentials.
- Audit events.

Large media files should generally be stored outside the relational
database using an appropriate file or object-storage system.

### 5.5 Queue and Job Coordination

A queue system is proposed for asynchronous task dispatch.

Responsibilities include:

- Scheduling eligible jobs.
- Dispatching work to compatible workers.
- Managing retries and timeouts.
- Tracking execution attempts.
- Handling concurrency and resource limits.
- Recovering from worker interruption.
- Preventing duplicate side effects where possible.

The database remains the authoritative record of job state.
Queue messages should not be the only record of production work.

### 5.6 Workers

Workers execute production tasks.

Potential worker categories:

- Cloud CPU workers.
- Cloud GPU workers.
- Customer-controlled local workers.
- Desktop-assisted workers.
- Specialized media-processing workers.

A worker should advertise supported capabilities and current
resource availability.

The scheduler must verify task compatibility before assignment.

### 5.7 Desktop Application

A desktop application is a proposed future component.

Potential responsibilities:

- Secure user authentication.
- Local worker lifecycle management.
- Hardware capability detection.
- Local media access under user permission.
- Local task execution.
- Resource usage visibility.
- Worker registration and status reporting.

The desktop application should not receive unrestricted access
to customer accounts or backend administrative functions.

## 6. Multi-Tenant Architecture

### 6.1 Workspace Ownership

Workspace-owned resources should have an explicit workspace owner
relationship, generally represented by `workspace_id`.

Examples include:

- Projects.
- Brands and channels.
- Production jobs.
- Workspace integrations.
- Assets and pipeline configurations.
- Usage records.

Some platform-level entities may not belong to a workspace.

### 6.2 Authorization Flow

For a workspace-scoped request:

1. Authenticate the user or service identity.
2. Resolve the requested workspace context.
3. Verify active workspace membership or authorized service access.
4. Check the required role and permission.
5. Apply workspace scope to the data operation.
6. Record important security-sensitive actions.

Never rely only on a workspace ID received from the frontend.

### 6.3 Tenant Isolation

Requirements:

- Prevent cross-workspace reads and writes.
- Scope background jobs to their owning workspace.
- Scope provider credentials to authorized owners.
- Protect file and media access.
- Apply tenant-aware authorization to exports and downloads.
- Include tenant-isolation tests in the automated test suite.

Database-level row security may be evaluated as an additional
defense, not a replacement for application authorization.

### 6.4 Platform Administration

Platform-level administrative access must be separate from
workspace-level permissions.

Administrative operations should be narrowly scoped and audited.

## 7. Production Pipeline Architecture

### 7.1 Pipeline Model

A pipeline is a configurable sequence or graph of production stages.

Each stage should define:

- Stage identifier.
- Skill or operation type.
- Input requirements.
- Output contract.
- Configuration.
- Dependencies.
- Resource requirements.
- Timeout and retry policy.
- Approval requirements.

### 7.2 Skill Interface

Production skills should use documented interfaces.

A skill should define:

- Unique identifier and version.
- Input schema.
- Output schema.
- Configuration schema.
- Required capabilities.
- Execution constraints.
- Error behavior.
- Dependencies and licensing information.

A skill should not assume that it always runs on the same machine
or with the same provider.

### 7.3 Pipeline Execution

The orchestration layer should:

1. Validate the pipeline definition.
2. Resolve dependencies.
3. Verify permissions and entitlements.
4. Estimate resource and provider requirements where possible.
5. Create execution records.
6. Schedule eligible stages.
7. Collect and validate outputs.
8. Handle retries, failures and approval checkpoints.
9. Record usage and execution history.
10. Finalize the pipeline state.

### 7.4 Versioning and Reproducibility

Pipeline and skill versions should be recorded for each execution.

Changes to templates, configurations or provider behavior should
not silently rewrite historical execution records.

## 8. Production Job Lifecycle

A production job should have an explicit state machine.

Suggested states:

- Queued.
- Scheduled.
- Running.
- Awaiting Review.
- Retry Pending.
- Completed.
- Failed.
- Cancelled.

Allowed state transitions must be validated by the backend.

### 8.1 Reliability Requirements

- Persist job state.
- Record execution attempts.
- Use bounded retries.
- Apply timeouts.
- Support cancellation where safe.
- Recover or reconcile jobs after worker interruption.
- Make repeated requests safe through idempotency controls.
- Avoid duplicate publishing or billing side effects.

### 8.2 Progress Reporting

Workers should report meaningful progress without overwhelming
the API or database.

Users should be able to distinguish queued, active, waiting,
completed and failed work.

Error messages shown to customers must not expose secrets,
internal credentials or sensitive infrastructure details.

## 9. Execution Architecture

### 9.1 Execution Control Plane

The backend acts as the control plane.

It manages:

- Job creation and authorization.
- Worker registration.
- Capability requirements.
- Scheduling decisions.
- Execution permissions.
- Job status and result records.
- Usage and cost controls.

### 9.2 Execution Workers

Workers act as execution environments.

They should:

- Register their identity and capabilities.
- Receive only authorized tasks.
- Validate task requirements.
- Respect resource limits.
- Report progress and results.
- Handle cancellation and interruption safely.
- Avoid storing unnecessary credentials or customer data.

### 9.3 Cloud Execution

Cloud workers may provide managed compute resources.

Cloud execution should be controlled by:

- Workspace permissions.
- Subscription entitlements.
- Available budget or spending limits.
- Task resource requirements.
- Infrastructure availability.

Cloud fallback must be explicit and authorized.

### 9.4 Local Execution

Local execution may use customer-controlled hardware.

Requirements:

- Obtain explicit user permission.
- Detect relevant capabilities.
- Respect CPU, memory, GPU and storage limits.
- Keep local file access scoped.
- Provide clear execution status.
- Avoid exposing local services unnecessarily.
- Support secure worker registration and revocation.

### 9.5 Desktop and Cloud Coordination

The control plane should coordinate execution without assuming
that a local worker is permanently online.

If a worker disconnects:

- Detect loss of availability.
- Update or expire its worker status.
- Preserve job history.
- Retry or reassign only when safe.
- Require permission before using another execution environment.

## 10. Hardware Capability and Performance Profiles

### 10.1 Capability Detection

A local worker may report relevant capabilities such as:

- CPU architecture and available processing capacity.
- Available system memory.
- GPU availability and supported compute features.
- Available storage.
- Network connectivity and limitations.
- Software runtime and model compatibility.
- Current worker load.

Detection should collect only information needed for scheduling
and should respect user consent.

### 10.2 Task Requirements

Each skill or task should declare its execution requirements.

Examples:

- Minimum available memory.
- CPU capability requirements.
- GPU requirement or preference.
- Storage requirements.
- Supported operating systems.
- Required software or model runtime.
- Network or provider access requirements.

Requirements should distinguish mandatory capabilities from
optional performance enhancements.

### 10.3 Performance Profiles

The system should provide configurable profiles.

**Low**

- Prioritize compatibility.
- Limit concurrent workloads.
- Prefer lighter models and processing options.
- Conserve memory, CPU and GPU resources.

**Balanced**

- Balance speed and resource consumption.
- Use compatible acceleration when available.
- Apply moderate concurrency limits.

**High**

- Use available resources more aggressively.
- Permit higher concurrency when safe.
- Prefer faster compatible processing strategies.

Actual limits should be configurable and hardware-dependent.

### 10.4 Scheduling

The scheduler should consider:

- Task requirements.
- Worker capabilities.
- Current resource availability.
- Worker health and connectivity.
- Workspace permissions.
- Execution cost.
- Queue priority and fairness.
- Expected task duration where available.

A worker should not receive a task that exceeds its mandatory
resource or compatibility requirements.

### 10.5 Graceful Degradation

When preferred capabilities are unavailable, the system may:

- Use a lighter compatible model.
- Reduce processing resolution or quality.
- Reduce concurrency.
- Split work into smaller stages.
- Select another compatible worker.
- Pause and request user intervention.

It must not silently compromise required output quality,
security or spending permissions.

## 11. AI and External Provider Architecture

### 11.1 Provider Adapter Layer

External providers should be accessed through adapters.

The adapter layer should normalize:

- Authentication.
- Request and response formats.
- Timeouts.
- Errors.
- Retry behavior.
- Rate limits.
- Usage information.
- Capability declarations.

### 11.2 Provider Selection

Provider selection may consider:

- Required capability.
- Output quality requirements.
- Availability.
- Latency.
- Cost.
- Workspace configuration.
- Data handling restrictions.

Fallback to another provider must respect workspace settings,
privacy requirements and spending limits.

### 11.3 Credentials

Provider credentials should:

- Be stored securely.
- Be encrypted where appropriate.
- Be scoped to their authorized owner.
- Never appear in ordinary logs.
- Be revocable and replaceable.
- Be transmitted only to authorized provider integrations.

## 12. Storage and Media Architecture

The system should distinguish between structured application data
and large media assets.

### 12.1 Structured Data

Store transactional and relational application records in
the primary database.

### 12.2 Media Storage

Use an appropriate local or object-storage abstraction for:

- Uploaded source media.
- Generated audio.
- Images and video.
- Rendered outputs.
- Thumbnails and previews.
- Intermediate production assets.

### 12.3 Asset Security

- Enforce workspace authorization.
- Validate file types and sizes.
- Avoid trusting client-provided filenames.
- Use controlled download access.
- Define retention and deletion policies.
- Prevent public exposure of private assets.

## 13. Subscription, Usage and Billing Architecture

### 13.1 Entitlements

The entitlement layer determines which features and resources
a workspace is allowed to use.

Entitlements should be checked by backend services before
protected operations begin.

### 13.2 Usage Metering

Usage events should identify relevant ownership and execution context.

Potential dimensions include:

- Workspace.
- Project.
- Production job.
- Provider.
- Skill.
- Usage category.
- Quantity and unit.
- Timestamp.
- Cost information where available.

### 13.3 Quota Enforcement

Quota checks must be safe under concurrent requests.

The system should prevent race conditions that allow usage
to exceed configured limits unintentionally.

### 13.4 Billing Separation

Business logic should not depend directly on a specific
payment provider.

Billing integrations should use replaceable adapters.

Usage records, invoices, subscription states and payment
provider events should be reconciled safely.

## 14. Security Architecture

Security controls should cover every system boundary.

### 14.1 Identity

Use secure authentication and session-management mechanisms.

Password hashing, token handling, session expiry and account
recovery require dedicated security review.

### 14.2 Authorization

Enforce permissions on the backend for every protected operation.

Use least-privilege access for users, workers and integrations.

### 14.3 Secrets

- Never commit real secrets.
- Never log credentials.
- Encrypt sensitive integration credentials.
- Use environment or dedicated secret-management facilities.
- Rotate credentials when exposure is suspected.

### 14.4 Worker Security

Workers should receive only the credentials and task data
required for their assigned work.

Worker registration, authentication, revocation and communication
security require dedicated design.

### 14.5 Local Execution Security

Local execution must use explicit user permissions.

The platform should avoid unrestricted filesystem access,
unnecessary elevated privileges and unexpected background activity.

### 14.6 Auditability

Record important security and administrative events, including
permission changes, credential updates and sensitive operations.

## 15. Observability and Operations

The architecture should support:

- Structured application logs.
- Worker logs and health status.
- Job lifecycle monitoring.
- Queue depth and processing latency.
- Error and retry metrics.
- Resource utilization.
- Provider availability and failures.
- Usage and cost reporting.

Logs and telemetry must avoid unnecessary customer content,
secrets and sensitive personal information.

## 16. Failure Handling and Recovery

The system should expect failures at every external boundary.

Examples include:

- Database unavailability.
- Queue interruption.
- Worker disconnection.
- Provider timeout or rate limiting.
- Storage failure.
- Insufficient hardware resources.
- Network interruption.
- Invalid or incomplete media.
- Quota exhaustion.

Recovery strategies should include:

- Bounded retries with backoff.
- Timeouts and cancellation.
- Persistent job state.
- Idempotent operations.
- Dead-letter or manual recovery handling where appropriate.
- Clear user-facing failure states.
- Operational alerts for critical failures.

Retries must not duplicate external side effects such as publishing
content or charging customers.

## 17. Deployment and Environment Strategy

The architecture should distinguish development, testing and
production environments.

Environment-specific configuration must remain outside source code.

Deployment should support repeatable setup, database migrations,
health checks and controlled releases.

The initial deployment topology should remain simple.
Additional infrastructure should be introduced only when justified.

## 18. Testing Strategy

Architecture-related testing should include:

- Module-level unit tests.
- API and database integration tests.
- Workspace isolation tests.
- Authentication and authorization tests.
- Job lifecycle and recovery tests.
- Worker compatibility tests.
- Provider adapter contract tests.
- Usage and quota concurrency tests.
- Storage authorization tests.
- Local execution permission tests.
- Performance and reliability tests.

Tests must validate failure behavior as well as successful flows.

## 19. Current Implementation vs Proposed Architecture

The current repository is an early foundation.

The existing implementation includes a minimal FastAPI application,
health/root endpoints and initial backend tests.

The following remain proposed or require implementation verification:

- Authentication and authorization.
- Workspace and membership management.
- Database models and migrations.
- Production pipeline orchestration.
- Job queue and worker execution.
- AI provider adapters.
- Media storage.
- Hardware detection and scheduling.
- Desktop application.
- Subscription and billing systems.
- Usage metering.
- Production observability and security controls.

Documentation must not be used as evidence that these components
already exist or are operational.

## 20. Architecture Evolution

The initial modular monolith should preserve clear boundaries
so that components can evolve independently.

Possible future extraction candidates include:

- Worker execution services.
- Media processing services.
- Provider integration services.
- Scheduling services.
- Billing and metering services.

Extraction should be driven by measured needs such as independent
scaling, deployment frequency, fault isolation or security boundaries.

Microservices should not be introduced solely for architectural
fashion or speculative future scale.

## 21. Open Architecture Decisions

The following require further technical evaluation:

- Exact module and package boundaries.
- Database schema and migration conventions.
- Queue technology and delivery guarantees.
- Worker communication protocol.
- Worker authentication and registration.
- Object-storage provider and abstraction.
- Local worker packaging and supported operating systems.
- Desktop application framework.
- Hardware benchmarking methodology.
- Scheduling and resource-allocation algorithm.
- Model and provider selection policy.
- Secret-management implementation.
- Billing and payment-provider integration.
- Media retention and deletion strategy.
- Deployment and scaling topology.

Proposals should be reviewed and recorded in the architecture
decision log before becoming binding technical decisions.

## 22. Architecture Acceptance Criteria

This architecture is ready for implementation planning when:

- Component responsibilities are understood.
- Module boundaries are reviewed.
- Tenant isolation requirements are explicit.
- Job lifecycle and execution boundaries are defined.
- Local and cloud permissions are understood.
- Hardware-aware scheduling requirements are documented.
- Security and failure scenarios are considered.
- Open decisions are identified rather than silently assumed.
- Implementation status is kept separate from proposed design.

This document is an evolving architecture proposal and must be
updated as verified technical decisions are made.


## 23. Channel Production Profile Architecture

### 23.1 Domain Model

Treat Workspace (tenant boundary), Brand (reusable defaults), Channel (publishing destination/editorial identity), ChannelProfile (versioned channel configuration), PipelineTemplate (validated production graph), DesignPack, AssetCollection and ProductionRun (immutable resolved snapshot) as distinct entities.

A channel has one active profile and historical versions. Every production run references exact profile and pipeline versions for reproducibility.

### 23.2 Configuration Inheritance

Resolve defaults in order: platform-safe defaults -> workspace -> brand -> channel profile -> project/run overrides. Validate overrides. Credentials do not belong in creative profile JSON; keep them in the encrypted integration boundary and reference authorized identifiers.

### 23.3 Profile Domains

Use validated sections for editorial, research, script, visual, audio, assets/licensing, production pipeline and renderer, output, quality, publishing and autonomy. Not every channel uses every stage; profiles declare required capabilities.

### 23.4 Shared Runtime and Isolation

Scheduler, job state machine, worker registry, storage abstraction, provider adapters, audit trail and publishing are shared. Creative plan, profile versions, design packs, prompt sets, assets, pipeline selection and renderer configuration are channel-scoped. Enforce workspace/channel ownership in queries and worker payloads. Workers receive a minimal validated run snapshot.

### 23.5 Renderer Adapter Contract

Each adapter declares ID/version, capabilities, input/output schemas, OS/software dependencies, CPU/RAM/GPU/storage requirements, progress/cancellation/timeout behavior and retry-safe error categories. Profiles select compatible adapters. Do not duplicate orchestration per channel or permit arbitrary shell execution from profile data.

### 23.6 Persistent Local Publishing Buffer

A buffered publication stores workspace, channel, production run, local artifact reference/checksum, metadata, scheduled time/timezone, state, attempt count, next retry, last error and remote platform ID. Use idempotency keys and reconcile uncertain upload outcomes before retrying. Never delete the only completed artifact because upload failed. Preserve the queue while offline/shut down and resume when the local worker returns.

### 23.7 Retention Intelligence

Pre-publication scoring estimates likely performance with uncertainty; it is not actual audience retention. Actual retention, impressions, CTR and watch time are post-publication signals. Feedback is channel-specific and tied to profile/pipeline versions.

### 23.8 Local-First Constraints

Initial target: one owner-controlled Linux workstation, $0 incremental infrastructure spend and one heavy render at a time. Avoid mandatory cloud services, paid APIs and hosted object storage in the first local milestone. Keep future cloud/remote adapters disabled until explicitly approved.


## 24. AI Agent and Autonomous Operations Control Plane

The Agent, Project Ops, Policy/Approval layer and Supervisor are distinct logical modules. See [AI Agent and Operations Architecture](AI_AGENT_AND_OPERATIONS.md) for the full contracts.

### 24.1 AI Gateway and Agent
The AI Gateway provides replaceable hosted/local model adapters, schema validation, bounded retries, provider policy and usage metadata. The Agent interprets requests and generates content or explanations. It is not authoritative for operational state and cannot directly execute arbitrary operating-system commands.

### 24.2 Project Ops Tool Registry
Project Ops exposes typed, permission-scoped read and mutation tools. Read tools retrieve authoritative job/channel/worker/scheduler/asset/publishing state. Mutation tools require server-side authorization, validation, idempotency strategy, approval policy and audit records.

### 24.3 Policy and Execution Boundary
All actions pass through a deterministic policy layer before execution. LLM output is untrusted input. Raw shell execution is disabled by default for SaaS tenants; any owner-only local diagnostic capability must be allowlisted, elevated, bounded and audited.

### 24.4 Supervisor
An independent Supervisor monitors service/worker health, heartbeats, stale leases, resource pressure and restart recovery. It performs bounded recovery and emits audit/notification events. It does not own content cadence or creative decisions; those remain with the Scheduler and channel pipeline.

### 24.5 Dashboard and Remote Control
The dashboard is the secured control plane for chat, production, schedules, approvals, worker/system health, local publishing buffer, notifications and audit history. PWA and private remote access are optional future interfaces. Remote access must not expose worker execution or shell control publicly.

### 24.6 Linux-First Local Operations
Initial local execution targets Linux Mint. Process/service management and telemetry are implemented behind OS adapters. Windows-specific PowerShell, WMI and Task Scheduler assumptions from legacy software must not leak into shared domain logic.

### 24.7 AI and Operations Acceptance
- Operational answers use Project Ops evidence.
- Tool calls are authorized and tenant-scoped.
- Model output cannot bypass policy or invoke arbitrary commands.
- Mutations are audited and safe to retry.
- Supervisor recovery cannot duplicate publishing side effects or delete the only completed artifact.
- Provider fallback respects configured cost ceilings.
