# nginx

## Purpose

Own Nginx routing for the static dashboard, load-balanced application pool, and autoscaler API.

## Ownership

- `nginx.conf` defines global HTTP settings and route mappings.

## Local Contracts

- `/` serves the frontend static files.
- `/proxy/` load-balances to the `backend` upstream.
- `/api/` proxies autoscaler REST endpoints.
- `/api/events` proxies the server-sent event stream without buffering.
- Runtime upstream membership is supplied by `../shared/upstream.conf`.

## Work Guidance

- Keep route paths aligned with the frontend and autoscaler endpoints.
- Preserve upstream reload compatibility when container membership changes.
- Update the root compose and documentation if published ports or routes change.

## Verification

No automated configuration tests are defined. Validate with `nginx -t` inside the container and reload it after upstream changes.

## Child DOX Index

- No nested directory.
