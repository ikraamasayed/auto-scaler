# Copilot Instructions

## Repository purpose

This repository runs a local Docker Compose auto-scaling stack. It combines a Flask application pool, Nginx routing, a Python/Docker autoscaler, and a browser dashboard.

For a beginner-friendly project walkthrough and reading order, see [tutorial/ROADMAP.md](../tutorial/ROADMAP.md).

Add a concise docstring to every Python function, including route handlers and private helpers.

## Build and run

- Create local configuration: `Copy-Item .env.example .env` on Windows PowerShell, or `cp .env.example .env` on Linux/macOS/Git Bash.
- Start the full stack: `docker compose up --build -d`
- Start with foreground logs: `docker compose up --build`
- Stop the stack: `docker compose down`
- Inspect service health: `docker compose ps`
- Inspect autoscaler or Nginx logs: `docker compose logs -f autoscaler` or `docker compose logs -f nginx`
- Build a single service image: `docker compose build app-1` or `docker compose build autoscaler`
- Rebuild and start a single service: `docker compose up --build -d app-1` or `docker compose up --build -d autoscaler`

Docker Compose v2 is required. Docker Desktop must be running, with Linux containers enabled.

On Windows with Podman, use Docker's Compose v2 binary with `DOCKER_HOST=npipe:////./pipe/docker_engine`, not `podman-compose` (see CLAUDE.md).

## Verification

There is no automated test suite or configured linter.

- Verify the dashboard at `http://localhost:8080`, or the `HOST_PORT` value in `.env`.
- Verify traffic routing with `curl http://localhost:8080/proxy/`.
- Verify an instance directly through `docker compose exec app-1 curl http://localhost:5000/health` if curl is available in the container, or use the published Nginx routes.
- Check metrics with `curl http://localhost:8080/proxy/stats`; `/stats` must remain monitoring-only and excluded from app load counting.
- List app containers with `docker ps --filter label=autoscale.role=app`.
- Exercise scale-out and scale-in from the dashboard, then inspect `shared/upstream.conf`, `docker compose ps`, and autoscaler logs.
- Validate Nginx configuration after upstream changes: `docker compose exec nginx nginx -t`.

## Architecture

- `docker-compose.yml` defines `app-1`, `app-2`, the autoscaler, Nginx, the shared network `autoscale-net`, and the Docker socket/shared-volume mounts.
- `app/app.py` is the Flask instance implementation. It maintains a 60-second rolling in-memory request deque; `/health` and `/stats` do not count toward utilization, while normal requests do.
- `app/Dockerfile` runs Gunicorn on port 5000 and performs an HTTP health check against `/health`.
- `autoscaler/autoscaler.py` polls Docker-discovered app containers, calculates utilization and cluster headroom, applies scale-out/scale-in policy and cooldown, and serves REST plus SSE APIs on port 9000.
- `autoscaler/docker_manager.py` discovers containers by `autoscale.role=app`, creates/removes `app-N` containers, fetches per-instance stats, atomically rewrites `shared/upstream.conf`, and reloads Nginx only after `nginx -t` succeeds.
- `nginx/nginx.conf` serves the frontend, routes `/proxy/` to the `backend` upstream, and proxies `/api/` to the autoscaler. `/api/events` is an unbuffered SSE route.
- `frontend/script.js` polls autoscaler APIs every 2 seconds and connects to `/api/events`; traffic from the dashboard goes through `/proxy/`.
- `shared/upstream.conf` is runtime state shared with Nginx and rewritten by the autoscaler.

## Scaling contracts

- Preserve the Docker network name `autoscale-net` and container naming convention `app-N` unless Compose, discovery, selection, docs, and upstream logic are updated together.
- Discover app containers with the `autoscale.role=app` label, not container names alone.
- Dynamic app containers use `autoscale-app:latest` and must receive `INSTANCE_NAME`, `INSTANCE_ID`, and `CAPACITY_PER_MINUTE`.
- Respect minimum and maximum instance limits and the cooldown. Scale-in must never remove the configured minimum.
- When changing scaling policy, update environment defaults in `.env.example`, Compose pass-through values, runtime state reporting, event messages, and `README.md` together.
- Scale operations are serialized through the autoscaler scale lock. Keep Docker lifecycle and Nginx upstream changes coordinated and surface failures as events.

## Route and API contracts

- App endpoints: `/`, `/health`, `/stats`. `/stats` returns instance name, rolling request count, capacity, and utilization.
- Dashboard routes: `/api/status`, `/api/instances`, `POST /api/config`, and `/api/events` through Nginx.
- Frontend traffic uses `/proxy/`, which strips the `/proxy` prefix before forwarding through Nginx.
- Preserve the autoscaler response fields and SSE JSON shape because `frontend/script.js` consumes them directly.

## Environment and runtime state

- `.env.example` defines `HOST_PORT`, instance limits, capacity, thresholds, cooldown, and poll interval.
- Restart or rebuild Compose after changing `.env`.
- The autoscaler mounts `/var/run/docker.sock` and is trusted local-development access only.
- Treat `shared/upstream.conf` as runtime-owned state. Write it atomically and preserve `upstream backend { server app-N:5000; }` syntax.
