# Integration Catalog

**Status:** Inventory and design reference. Presence here does not prove a credential exists or an integration currently works.

## Provider and tool inventory

| Integration | Intended role | Execution class | Cost/security notes | Verification needed |
|---|---|---|---|---|
| Google Gemini API | LLM reasoning and content generation | Cloud API | Quotas/pricing can change; enforce provider budget and explicit enablement | Adapter, quota behavior, structured output, errors |
| OpenRouter | Alternate/fallback LLM routing | Cloud API | Model routes/free availability are not guaranteed; never silently select paid models | Model allowlist, spend policy, fallback tests |
| Local LLM runtime | Optional private inference | Local | CPU/RAM constraints; optional, not required for first milestone | Linux compatibility and resource benchmark |
| ElevenLabs | Narration/TTS | Cloud API | Paid usage may apply; disabled unless approved | Voice handling, cost accounting, retries |
| Kokoro | Local TTS fallback | Local | No per-request cloud API cost; local compute and model licensing need review | Install, license, quality and performance |
| Pixabay API | Stock media discovery | Cloud API | Review API terms, attribution and usage limits | Search, download, attribution and license metadata |
| Remotion | React-based video rendering | Local worker | Node/toolchain compatibility and resource use | Linux render smoke test and output comparison |
| Blender | 3D scene rendering | Local worker | Hardware/software rendering compatibility and memory limits | Headless render test on target workstation |
| FFmpeg | Media processing/final assembly | Local worker | Validate arguments and input files; avoid shell injection | Codec availability, bounded process and output QA |
| YouTube Data API v3 | Upload and publication scheduling | Cloud API | OAuth scopes, quotas and YouTube scheduling constraints | OAuth consent, upload retry/idempotency and publishAt test |
| Google OAuth 2.0 | YouTube authorization | Cloud identity | Encrypt refresh/access tokens; reauthorize rather than copying legacy token files | Refresh, revocation, per-channel isolation |
| YouTube Analytics API | Post-publication analytics | Cloud API | Requires suitable authorization and reporting availability | Metric retrieval and video/channel attribution |
| SMTP | Email notifications | External service | Provider/app-password setup; protect credentials | Delivery, retry, bounce/failure handling |
| Webhook providers | Operational notifications | External service | Signed requests, endpoint validation and secret rotation | Delivery retries and signature verification |
| Tailscale | Optional private remote access | Network service | Free-plan terms/limits may change; not required for local operation | Device authorization, HTTPS and access policy |
| Linux systemd/process APIs | Local worker and Supervisor lifecycle | Local OS | Linux-first; no privileged control exposed to tenants | Restart, signal handling, process ownership |
| Linux telemetry | CPU/RAM/disk/network health | Local OS | Collect only necessary data and define retention | Accuracy and low overhead |

## Provider policy

1. No provider is mandatory for local platform boot unless its feature is explicitly enabled.
2. Cloud providers are disabled by default when credentials are absent.
3. Fallback routing obeys explicit provider/model allowlists and budget ceilings.
4. A free-tier label is not a guarantee of free, unlimited or permanent access.
5. No paid API, subscription, hosted storage, VPS or cloud worker without explicit owner approval.
6. Credentials belong in the encrypted integration boundary, not channel profiles, prompts, logs or Git.
7. Connectors expose timeouts, bounded retries, error classification and usage/cost metadata where available.
8. Record provider/model/version for reproducibility without logging secrets.

## Legacy environment-variable names (names only)

The owner-provided legacy inventory mentioned:
- GEMINI_API_KEY
- OPENROUTER_API_KEY
- OPENROUTER_MODEL
- ELEVENLABS_API_KEY
- PIXABAY_API_KEY
- SMTP_USER
- SMTP_APP_PASSWORD
- NOTIFY_EMAIL

These names are a reference inventory only. Do not assume values exist, print values, request that they be pasted into chat, or copy legacy environment files. New Autoflow configuration must use documented placeholders and an encrypted credential flow.

## Verification status

All external providers and legacy integrations remain unverified until dedicated integration tests demonstrate the relevant behavior using authorized credentials. Local tools also require installation, license and Linux compatibility checks.
