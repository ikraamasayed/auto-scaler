# app

## Purpose

Own the Flask application instance that runs behind Nginx and reports per-instance load.

## Ownership

- `app.py` implements health, request, and metrics endpoints.
- `Dockerfile` packages the service as a Gunicorn container.
- `requirements.txt` pins runtime dependencies.

## Local Contracts

- `/health` is used for container health checks and must not count toward load.
- `/stats` is monitoring-only and must not count toward load.
- Normal application requests contribute to a rolling 60-second window.
- Requests above `CAPACITY_PER_MINUTE` return HTTP 429.
- `INSTANCE_NAME`, `INSTANCE_ID`, and `CAPACITY_PER_MINUTE` are container environment inputs.

## Work Guidance

- Keep the endpoint payload compatible with the autoscaler metrics collector.
- Preserve container startup and health behavior in the Dockerfile.
- Update root documentation when public endpoints or capacity semantics change.

## Verification

No automated tests are defined. Build and start the Compose stack, then check `/health`, `/stats`, and `/proxy/` through Nginx.

## Child DOX Index

- No nested directory.
