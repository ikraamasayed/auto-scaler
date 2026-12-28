# shared

## Purpose

Own runtime files mounted into the autoscaler and Nginx containers for shared upstream state.

## Ownership

- `upstream.conf` contains the active Nginx `backend` upstream server list.
- `.gitkeep` preserves the directory when runtime files are absent.

## Local Contracts

- Write `upstream.conf` atomically and preserve the `upstream backend` Nginx format.
- Include only healthy, active application container names in normal scale operations.
- Keep paths and container names aligned with Compose and Docker manager settings.

## Work Guidance

- Treat this directory as runtime-owned state rather than source-only configuration.
- Avoid manual edits while the autoscaler is running unless intentionally recovering Nginx state.

## Verification

No automated tests are defined. Inspect `upstream.conf` after scaling and validate/reload Nginx.

## Child DOX Index

- No nested directory.
