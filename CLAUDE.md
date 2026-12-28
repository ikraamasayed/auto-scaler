# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

There is no test suite and no linter. Verification is end-to-end through Docker Compose.

Podman on Windows (verified, Podman 6.2, Compose v5.8.1): use Docker's Compose v2 binary, not `podman-compose`. `podman-compose` mangles the `/var/run/docker.sock` mount path on Windows. Start the Podman machine, then `$env:DOCKER_HOST = "npipe:////./pipe/docker_engine"`, then run `docker-compose.exe up -d --build`. The steps are in the README's Quick Start, Option B.

```bash
cp .env.example .env                       # PowerShell: Copy-Item .env.example .env
docker compose up --build -d               # build images and start the stack
docker compose ps                          # confirm app-1, app-2, autoscale-nginx, autoscale-autoscaler are Up
docker compose logs -f autoscaler          # scaling decisions and events
docker compose logs -f nginx
docker ps --filter label=autoscale.role=app
docker compose build app-1                 # rebuild one service image (autoscaler also valid)
docker compose up --build -d autoscaler    # rebuild and restart one service
docker compose exec nginx nginx -t         # validate Nginx config after upstream changes
curl http://localhost:8080/proxy/          # traffic through the load balancer
curl http://localhost:8080/proxy/stats     # per-instance metrics (monitoring only)
docker compose down
```

- Dashboard: http://localhost:8080 (or `HOST_PORT` from `.env`).
- Scaling check: drive load from the dashboard, watch the event log and `docker ps`, then stop traffic and confirm scale-in.
- On Windows, use `type shared\upstream.conf` instead of `cat`.
- Docker Compose v2 and a running Docker Desktop (Linux containers) are required. Restart Compose after editing `.env`.

## Architecture

Five containers share the `autoscale-net` network. Only Nginx publishes a host port.

- **app (`app/app.py`)**: a Flask instance served by Gunicorn on port 5000. It keeps an in-memory deque of request timestamps for a rolling 60-second window. Normal requests count toward utilization. `/health` and `/stats` do not count. Requests over `CAPACITY_PER_MINUTE` return 429.
- **nginx (`nginx/nginx.conf`)**: serves `frontend/` at `/`, load-balances `/proxy/` (prefix stripped) to the `backend` upstream, and proxies `/api/` to the autoscaler. `/api/events` is unbuffered SSE. The upstream list is bind-mounted from `shared/upstream.conf`.
- **autoscaler (`autoscaler/`)**: two modules with one job each.
  - `autoscaler.py` runs a control loop in a daemon thread and serves Flask REST and SSE on port 9000. Each poll (`POLL_INTERVAL`) collects metrics, computes average utilization and total requests, then applies policy.
  - `docker_manager.py` is the only code that touches Docker or Nginx. It discovers apps by the `autoscale.role=app` label, creates and removes `app-N` containers, rewrites `upstream.conf` atomically, and reloads Nginx only after `nginx -t` passes.
- **frontend (`frontend/`)**: a static dashboard. `script.js` polls `/api/status` and `/api/instances` every 2 seconds and streams `/api/events`. Traffic buttons send requests to `/proxy/`.
- **Shared state (`shared/`)**: `upstream.conf` is runtime-owned. The autoscaler writes it and Nginx reads it. Don't hand-edit it while the autoscaler runs.

### Scaling flow

1. `monitor_loop` computes average utilization across discovered containers.
2. **Scale out** when average utilization is above `SCALE_OUT_THRESHOLD` and the cooldown has passed. `perform_scale_out` creates `app-N`, waits for health, adds it to Nginx, and removes it again if the reload fails.
3. **Scale in** happens on low utilization (below `SCALE_IN_THRESHOLD`) or when one fewer instance could absorb the current load under the scale-out threshold. The condition must persist for one cooldown before action. `perform_scale_in` removes the target from Nginx first, then stops the container, so no new traffic reaches it.
4. `pick_scale_in_target` removes the highest-numbered `app-N` above the minimum. Compose-declared `app-1` and `app-2` stay as long as possible.
5. `scale_lock` serializes scale operations. `DockerManager` also keeps a boolean lock flag. `config_lock` guards runtime min/max edits from `POST /api/config`.
6. Every decision is written with `log_event`. It goes to the in-memory history, to each SSE subscriber's queue, and to stdout. The dashboard log is built from these events.

### Configuration flow

Defaults live in `.env.example`. Compose passes them into the `autoscaler` service, and the autoscaler reads them at startup. Min and max can also be changed at runtime through the dashboard, which holds them in memory only. Dynamic `app-N` containers are created from the `autoscale-app:latest` image with `INSTANCE_NAME`, `INSTANCE_ID`, and `CAPACITY_PER_MINUTE` set.

## Contracts to preserve

- Docker network `autoscale-net` and container names `app-N` (`APP_NAME_PREFIX`). Discovery depends on the `autoscale.role=app` label, not names.
- Frontend-facing fields in `/api/status`, `/api/instances`, `/api/config`, and the SSE `{"message": ...}` JSON are consumed directly by `frontend/script.js`.
- `shared/upstream.conf` must keep the `upstream backend { server app-N:5000; }` format.
- The Docker socket mount is trusted local-development access only.
- Any scaling-policy change must update `.env.example`, Compose pass-through values, `/api/status` fields, event messages, and `README.md` together.

## Conventions

- Every Python function needs a concise docstring, including Flask handlers and private helpers.
- The DOX framework applies. Read the `AGENTS.md` chain for each path you touch (root, then the child doc) before editing, and do a DOX pass after meaningful changes. The child docs are in `app/`, `autoscaler/`, `docs/`, `frontend/`, `nginx/`, `shared/`, and `tutorial/`.
- `README.md` is the setup and troubleshooting guide. Keep it in step with any change to commands, ports, APIs, or scaling behavior.
- `.github/copilot-instructions.md` holds the same project rules for Copilot. Keep the two consistent.
