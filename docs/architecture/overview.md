# Architecture Overview

## Architecture Style
Modular monolith with independently organized application modules.

## Components
- Backend: API, authentication, workspace management and business logic.
- Frontend: User dashboard and application interface.
- Workers: Asynchronous and resource-intensive jobs.
- Integrations: External provider connectors.
- Infrastructure: Local development and deployment configuration.
- Desktop: Reserved for a future desktop client.

## Multi-Tenancy
Workspace-owned records will use workspace_id.
Global entities such as users will remain global.

## Security
- Password hashing with Argon2.
- Short-lived access tokens.
- Secure refresh-cookie handling with CSRF protection.
- Encryption of third-party OAuth tokens at rest.
- Workspace-level authorization.
- Secrets excluded from Git.
