# Autoflow — Integration Catalog

## 1. Purpose

This document is the central inventory of external tools, APIs,
services and local engines that Autoflow may integrate.

It prevents duplicate development, makes existing capabilities visible,
and provides a consistent evaluation process for new integrations.

**Important:** A provider listed as a candidate is not implemented,
approved, or verified. Actual integration requires an adapter,
security review, licensing review, and automated tests.

## 2. Integration Status

Every integration must use one of these statuses:

- Candidate — identified for possible evaluation.
- Evaluating — API, pricing, terms or technical compatibility under review.
- Approved — selected for implementation, subject to documented conditions.
- Implemented — adapter and application integration exist.
- Verified — integration has passed documented tests.
- Deprecated — no longer recommended for new workflows.

Never mark a provider Implemented or Verified based only on documentation.

## 3. AI Model and Inference Providers

Autoflow must not depend on a single AI company or model.

### 3.1 Commercial and Hosted Model APIs

| Provider | Purpose | Initial Status |
|---|---|---|
| OpenAI | Text, reasoning, multimodal and other model APIs | Candidate |
| Anthropic | Claude models and text/reasoning APIs | Candidate |
| Google Gemini | Multimodal and generative model APIs | Candidate |
| Mistral AI | Hosted language models | Candidate |
| Groq | Hosted inference | Candidate |
| Together AI | Hosted open-model inference | Candidate |
| Fireworks AI | Hosted model inference | Candidate |
| DeepSeek | Hosted model APIs | Candidate |

### 3.2 Aggregators and Model Gateways

| Provider | Purpose | Initial Status |
|---|---|---|
| OpenRouter | Multi-provider model API aggregation | Candidate |
| LiteLLM | Unified model gateway and routing | Candidate |
| Portkey | AI gateway and observability | Candidate |

### 3.3 Open-Weight and Local Models

| Technology | Purpose | Initial Status |
|---|---|---|
| Ollama | Local model runtime | Candidate |
| vLLM | Self-hosted model inference | Candidate |
| llama.cpp | Local CPU/GPU model inference | Candidate |
| Llama model family | Open-weight model options | Candidate |
| Qwen model family | Open-weight model options | Candidate |
| DeepSeek model family | Open-weight model options | Candidate |
| Gemma model family | Open-weight model options | Candidate |

Model availability, license, commercial usage rights, hardware needs and
redistribution conditions must be checked for each model and version.

### 3.4 Required AI Adapter Capabilities

- Provider and model registry.
- Capability metadata and supported modalities.
- Customer-supplied API keys where supported.
- Platform-managed credentials where explicitly authorized.
- Free-tier and paid-tier metadata where applicable.
- Workspace-level provider permissions and preferences.
- Cost estimation and actual usage metering where available.
- Rate-limit handling and retry policies.
- Provider health and availability tracking.
- Configurable routing and fallback.
- Data residency, retention and privacy restrictions.
- Model and provider version tracking.

Free tiers must never be treated as unlimited or automatically suitable
for commercial use.

### 3.5 In-GUI AI Assistant / Copilot

Autoflow may include an embedded AI assistant inside the web and desktop
GUI to help users configure pipelines, diagnose failed jobs, generate
prompts, and navigate workspace settings.

- Must operate through the same backend RBAC and workspace permissions
  as the signed-in user.
- Must never expose raw provider secrets or cross-tenant data.
- Destructive or paid actions triggered via the assistant must respect
  explicit confirmation and workspace spending policies.

## 4. Voice, Speech and Audio Providers

Voice generation and speech recognition are separate capabilities.
Text-to-speech (TTS) must not be confused with speech-to-text (STT).

### 4.1 Hosted Text-to-Speech

| Provider | Purpose | Initial Status |
|---|---|---|
| ElevenLabs | Expressive voice generation | Candidate |
| Google Cloud Text-to-Speech | Hosted speech synthesis | Candidate |
| Azure AI Speech | Speech synthesis and speech services | Candidate |
| Amazon Polly | Hosted speech synthesis | Candidate |
| Cartesia | Low-latency speech generation | Candidate |
| Deepgram | Speech and audio APIs; verify exact TTS capabilities | Candidate |
| Inworld | Voice and speech generation | Candidate |
| Fish Audio | Voice generation | Candidate |
| Rime | Speech generation | Candidate |

### 4.2 Local and Self-Hosted Speech

| Technology | Purpose | Initial Status |
|---|---|---|
| Kokoro ONNX | Local TTS inference | Candidate |
| Piper | Local TTS inference | Candidate |
| Other compatible local TTS models | Offline speech generation | Candidate |

### 4.3 Speech Recognition and Alignment

| Technology | Purpose | Initial Status |
|---|---|---|
| Whisper | Speech-to-text transcription | Candidate |
| Whisper-compatible runtimes | Local or hosted transcription | Candidate |
| Forced-alignment engines | Word and subtitle timing alignment | Candidate |

### 4.4 Existing Legacy Voice Tools

The legacy project inventory identifies:

- ElevenLabs — hosted voice generation.
- Kokoro ONNX — local voice generation.
- Whisper — speech recognition/transcription.
- Edge-TTS — speech generation through an external service.

These are legacy findings, not proof of current compatibility or approval.
Their versions, usage, dependencies, licenses and API availability must
be audited before migration.

### 4.5 Voice Evaluation Requirements

Evaluate providers using the same test corpus and comparable settings:

- Naturalness and expressiveness.
- Pronunciation and word accuracy.
- Language, accent and voice availability.
- Voice consistency across long scripts.
- Commercial usage and voice-cloning rights.
- Consent requirements for cloned voices.
- Streaming and batch generation.
- Latency and reliability.
- Pricing unit, free credits and usage limits.
- Privacy, retention and data handling.
- Local execution options and hardware requirements.
- Fallback compatibility.

No final voice provider is selected until comparative tests are complete.

## 5. Media and Asset Acquisition

Media providers must be evaluated separately by asset type.

### 5.1 Stock Video and B-Roll

| Provider | Initial Status |
|---|---|
| Pixabay | Candidate |
| Pexels | Candidate |
| Storyblocks | Candidate |
| Shutterstock | Candidate |
| Adobe Stock | Candidate |
| Pond5 | Candidate |

### 5.2 Images and Illustrations

| Provider | Initial Status |
|---|---|
| Pixabay | Candidate |
| Pexels | Candidate |
| Unsplash | Candidate |
| Wikimedia Commons | Candidate |
| Shutterstock | Candidate |
| Adobe Stock | Candidate |

### 5.3 Music

| Provider | Initial Status |
|---|---|
| Pixabay Music | Candidate |
| Jamendo | Candidate |
| Artlist | Candidate |
| Epidemic Sound | Candidate |
| AudioJungle | Candidate |

### 5.4 Sound Effects

| Provider | Initial Status |
|---|---|
| Freesound | Candidate |
| Pixabay | Candidate |
| Soundly | Candidate |
| Sonniss | Candidate |

### 5.5 GIFs and Short Animations

| Provider | Initial Status |
|---|---|
| GIPHY | Candidate |
| Tenor | Candidate |

### 5.6 Customer-Owned Assets

The platform should also support:

- Direct customer uploads.
- Workspace asset libraries.
- Reusable brand assets.
- Customer-controlled local folders.
- Authorized cloud storage connections.
- Asset metadata, tags and search.
- Source and license evidence tracking.

### 5.7 Media Licensing Requirements

For every asset provider, verify:

- API availability and access conditions.
- Commercial usage rights.
- Attribution requirements.
- Download and redistribution restrictions.
- Hotlinking and caching restrictions.
- Account and subscription requirements.
- Rate limits and download limits.
- Asset-specific license terms.
- License evidence and acquisition timestamps.

A free download does not automatically grant unrestricted commercial
usage or redistribution rights.

## 6. Media Processing and Rendering

| Tool | Purpose | Initial Status |
|---|---|---|
| FFmpeg | Audio/video processing, encoding and transcoding | Candidate |
| FFprobe | Media metadata and stream inspection | Candidate |
| Remotion | Programmatic video composition | Candidate |
| ImageMagick | Image processing | Candidate |
| Pillow | Python image processing | Candidate |
| OpenCV | Computer vision and frame processing | Candidate |

### FFmpeg Requirements

FFmpeg should be accessed through a controlled media-processing adapter.

The adapter must support:

- Safe process invocation without shell command interpolation.
- Timeouts and cancellation.
- Resource and concurrency limits.
- Input and output validation.
- Temporary-file management.
- Structured logs and error reporting.
- FFprobe-based media inspection.
- Hardware encoder capability detection.
- Software encoding fallback.
- Deployment and binary licensing review.

FFmpeg and FFprobe are installed on the current development Linux
environment, but this does not mean Autoflow has integrated them.

## 7. Publishing and Distribution

| Platform or Technology | Purpose | Initial Status |
|---|---|---|
| YouTube Data API | YouTube channel and publishing workflows | Candidate |
| Other video platform APIs | Future publishing integrations | Candidate |
| Cloud storage APIs | Authorized media transfer and storage | Candidate |

Publishing integrations must account for OAuth permissions, user consent,
platform quotas, upload limits, content policies and token revocation.

## 8. Storage, Infrastructure and Supporting Services

| Technology | Purpose | Initial Status |
|---|---|---|
| PostgreSQL | Application database | Candidate |
| Redis | Queue and caching infrastructure | Candidate |
| S3-compatible storage | Media object storage | Candidate |
| Docker | Reproducible service environments | Candidate |
| OpenTelemetry | Metrics, traces and observability | Candidate |

These technologies are architectural candidates until implementation
and verification are recorded.

### 8.1 Scheduling and Autonomous Trigger Engines

For zero-touch, scheduled content production without manual runs:

| Technology | Purpose | Initial Status |
|---|---|---|
| APScheduler | In-process/DB-backed cron and interval scheduling | Candidate |
| RQ Scheduler | Redis-backed delayed and recurring RQ jobs | Candidate |
| Temporal | Durable workflow and cron orchestration (future scale) | Candidate |
| Webhook & Event Triggers | External event-driven pipeline runs | Candidate |

Schedulers must store authoritative schedule definitions in the database,
prevent duplicate overlapping runs (idempotency), and respect workspace
quotas before dispatching jobs.

### 8.2 Email and Progress Notification Providers

For automated job progress, review requests, completion digests, and failure alerts:

| Provider or Protocol | Purpose | Initial Status |
|---|---|---|
| Standard SMTP | Transactional and self-hosted email delivery | Candidate |
| Resend | Developer-friendly transactional email API | Candidate |
| Postmark | High-deliverability transactional email | Candidate |
| Amazon SES | High-volume cloud email delivery | Candidate |
| SendGrid | Hosted transactional email API | Candidate |
| Outbound Webhooks / Slack / Discord / Telegram | Real-time progress and failure alerts | Candidate |

Notification dispatch must be asynchronous, support per-workspace and
per-user preferences, and never expose secrets or private content in
unencrypted alert payloads.

### 8.3 Remote Access and Private Mesh Networking

For secure remote access to local workers, desktop nodes, and self-hosted GUIs without exposing public ports:

| Technology | Purpose | Initial Status |
|---|---|---|
| Tailscale | Zero-config WireGuard mesh VPN and private node access | Candidate |
| WireGuard | Self-managed private encrypted tunnels | Candidate |
| Cloudflare Tunnel | Authenticated outbound-only HTTPS ingress | Candidate |

Remote access tools must require explicit user opt-in, enforce backend
authentication even over private tunnels, and avoid opening unauthenticated
local ports to the public internet.

## 9. Integration Registry Requirements

Each provider record should eventually include:

- Provider name and category.
- Supported capabilities.
- Official documentation URL.
- API and account requirements.
- Authentication method and permissions.
- Pricing and billing unit.
- Free-tier conditions, if any.
- Commercial-use and licensing conditions.
- Rate limits and quotas.
- Data retention and privacy policy.
- Supported regions and availability.
- Adapter implementation version.
- Integration status.
- Test and verification evidence.
- Known limitations and alternatives.
- Last review date.

## 10. Customer Choice and Platform Governance

Customers should be able to select providers where supported and permitted.

The platform must enforce:

- Workspace-level provider permissions.
- Customer-owned or platform-managed credential boundaries.
- Explicit spending and usage limits.
- Approved provider and model policies.
- Privacy and data handling restrictions.
- Configurable fallback behavior.
- Audit records for provider usage.
- Secure credential revocation and replacement.

A fallback must never silently use an unapproved provider, expose private
data to a new provider, or exceed the customer's spending permissions.

## 11. $0-First Policy and External Cost Disclosure

Autoflow's initial deployment targets a **$0 incremental budget** on the owner's local Linux workstation.

Before enabling any external provider adapter, the registry must document:
- Whether an API key or OAuth app is required.
- Whether a credit card or billing account is required.
- Free-tier limits and whether automatic paid overages can occur.
- The local open-source or zero-cost fallback (e.g., `Ollama`/`llama.cpp` for text, `Kokoro ONNX`/`Piper` for TTS, `Whisper` for STT, `FFmpeg`/`Blender`/`Remotion` + local disk for media/rendering).

No paid external call may run without explicit user configuration and workspace cost-cap approval (`autonomy.max_cost_usd`).

## 12. Implementation Rule

This catalog is an inventory and evaluation plan, not an implementation
claim.

Before implementation, review the provider's official documentation,
API access, commercial terms, licensing, security and operational limits.

Before marking an integration Verified, add automated tests and record
the tested provider capabilities and limitations.

## 13. Related Documents

- [System Architecture](SYSTEM_ARCHITECTURE.md)
- Provider Adapter Architecture (Planned: `PROVIDER_ADAPTER_ARCHITECTURE.md`)
- Voice Provider Strategy (Planned: `VOICE_PROVIDER_STRATEGY.md`)
- Media Asset Provider Strategy (Planned: `MEDIA_ASSET_PROVIDER_STRATEGY.md`)
- Credentials and OAuth (Planned: `CREDENTIALS_AND_OAUTH.md`)
- Legacy Capability Matrix (Planned: `LEGACY_CAPABILITY_MATRIX.md`)
