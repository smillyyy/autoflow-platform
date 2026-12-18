# Autoflow — Project Overview

**Project:** Autoflow
**Product Type:** Modular AI Content Production and Automation Platform
**Status:** Early Development
**Architecture Direction:** Multi-tenant SaaS with optional desktop and local execution

## 1. Product Vision

Autoflow aims to provide a modular platform through which individuals,
creators, agencies and businesses can automate content production workflows.

The platform should support multiple content formats, production pipelines,
AI providers, publishing integrations and reusable creative assets.

Autoflow is intended to become a commercial, customer-facing product rather
than a system designed around one developer's computer or workflow.

## 2. Target Customers

- Individual content creators
- YouTube and social media operators
- Content production agencies
- Marketing teams
- Businesses managing multiple brands and channels
- Developers and teams building custom automation workflows

## 3. Core Product Capabilities

### 3.1 Workspace and Multi-Tenancy

- Multiple users and workspaces
- Workspace-level roles and permissions
- Strict tenant data isolation
- Multiple brands, channels and projects per workspace
- Workspace-specific settings and integrations

### 3.2 AI Content Production

- Research and fact gathering
- Script and content generation
- Script validation and quality checks
- Voice generation and audio processing
- Caption generation and synchronization
- Image, video and B-roll handling
- Video rendering and quality assurance
- Export and publishing workflows

### 3.3 Modular Production System

Production capabilities should be organized into reusable modules:

- Skills: individual capabilities
- Pipelines: sequences of production steps
- Templates: reusable content structures
- Design Packs: visual styles, scenes and creative assets
- Provider Connectors: external AI and media services

Modules should be independently testable and replaceable where practical.

### 3.4 Execution Environments

The platform should support a combination of:

- Cloud execution
- Customer-controlled local execution
- Desktop-assisted execution
- Remote workers where available

Execution location must respect customer permissions, security requirements,
provider availability and cost constraints.

### 3.5 Hardware-Aware Performance

The platform must adapt execution to available customer resources.

Relevant capabilities include:

- CPU and available processing capacity
- RAM availability
- GPU capability and available memory
- Storage capacity and performance
- Network connectivity
- Worker availability

Initial performance profiles:

- Low: constrained hardware and reduced resource usage
- Balanced: practical balance between performance and resource consumption
- High: greater resource availability and parallel processing

The system should support automatic fallback and graceful degradation.
Heavy tasks should be scheduled according to available resources.

Hardware detection and benchmarking must be transparent, permission-aware
and limited to information needed for execution planning.

### 3.6 Commercial Platform

The long-term product direction includes:

- Subscription plans
- Usage metering
- Feature entitlements
- Provider and rendering cost controls
- Workspace-level quotas
- Billing and payment integration
- Usage and performance reporting

Commercial rules must be enforced by the backend, not trusted to the frontend.

## 4. Platform Architecture Principles

1. Modular monolith as the initial backend architecture.
2. Clear boundaries between application modules.
3. PostgreSQL as the planned primary relational database.
4. Redis and background workers for asynchronous processing.
5. API requests should not perform long-running production jobs.
6. Frontend, backend, workers and integrations should remain separable.
7. Desktop functionality should integrate through documented interfaces.
8. External providers should be accessed through replaceable adapters.
9. Workspace-owned data must enforce tenant authorization.
10. Critical operations must be observable, testable and recoverable.

## 5. Security and Privacy Principles

- Never commit real secrets or private environment files.
- Hash passwords using a suitable password hashing algorithm.
- Encrypt sensitive third-party credentials at rest.
- Apply workspace-level authorization to every relevant operation.
- Validate user input and external provider responses.
- Keep audit records for important security-sensitive actions.
- Apply explicit permissions to local and cloud execution.
- Protect customer media, projects and generated content.
- Minimize collection and retention of hardware and usage data.

## 6. Legacy Project Strategy

Existing projects are valuable research and potential sources of reusable
components.

They must remain preserved as independent legacy sources.

No legacy project should be merged, overwritten, renamed or deleted merely
because a feature appears reusable.

Before reuse, each component requires:

- Source and dependency review
- License and attribution review
- Security review
- Interface and architecture assessment
- Automated testing
- Compatibility assessment

Reuse decisions must be documented.

## 7. Development Strategy

Development should proceed through controlled milestones:

1. Repository and legacy project preservation
2. Product requirements and architecture documentation
3. Backend foundations and automated quality checks
4. Authentication and workspace isolation
5. Production module architecture
6. Worker and execution infrastructure
7. Hardware-aware scheduling
8. Frontend dashboard
9. Provider integrations
10. Desktop execution capabilities
11. Usage metering and subscription foundations
12. Security, testing and deployment hardening

Roadmap priorities may change as technical investigations and product
requirements become clearer.

## 8. Collaboration

The project uses human-led decision making with AI-assisted research,
implementation support, code review and documentation.

Contributions and important decisions from ChatGPT, Claude and human
developers should be recorded in the project documentation.

No assistant should be assumed to communicate directly or maintain
synchronization with another assistant.

## 9. Definition of Progress

A milestone is considered complete only when its intended deliverables
have been reviewed and its relevant checks have passed.

Meaningful milestones should include:

- Documentation or implementation
- Relevant tests and quality checks
- Security review where applicable
- A clear Git commit
- GitHub synchronization

A commit must represent genuine project progress, not artificial activity.


## 9. Autonomous Operations and Control Plane

Autoflow preserves the operating concepts of the original local automation studio: an AI Agent for reasoning, deterministic Project Ops for factual state and controlled actions, a persistent Scheduler, an independent Supervisor/Watchdog, and a secure dashboard control plane. These are separate logical modules with explicit authorization and audit boundaries. The Agent is never the source of truth for system state and cannot execute unrestricted shell commands. See the [AI Agent and Operations Architecture](../architecture/AI_AGENT_AND_OPERATIONS.md).

## 10. Channel Independence

A shared production runtime serves multiple channels, while each channel owns a versioned creative profile and may select its own research, script, asset, design, voice, scene, renderer, quality and publishing workflow. Initial legacy identities to preserve are ISU THINKS (history/maps/trade) and In This Town (Roblox-inspired 3D skits). Their legacy integrations are not considered migrated until audited and tested. See the [Old-to-New Capability Matrix](../architecture/OLD_TO_NEW_CAPABILITY_MATRIX.md).

## 11. Local-First Operating Constraints

The initial deployment target is one owner-controlled Linux Mint workstation, a $0 incremental budget and one heavy render at a time. Paid/cloud integrations and remote workers remain optional and disabled without explicit approval. Local jobs resume after restart but cannot run while the computer is powered off.
