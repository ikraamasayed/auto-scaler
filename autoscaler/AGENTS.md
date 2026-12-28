# autoscaler

## Purpose

Own autoscaling decisions, Docker container lifecycle operations, Nginx upstream updates, and autoscaler API/SSE output.

## Ownership

- `autoscaler.py` implements metric collection, scaling policy, REST endpoints, and server-sent events.
- `docker_manager.py` implements Docker discovery, container creation/removal, health checks, stats calls, and Nginx reload.
- `Dockerfile` and `requirements.txt` package the autoscaler runtime.

## Local Contracts

- Use Docker labels to discover application containers.
- Respect minimum and maximum instance configuration and the scaling cooldown.
- Update and validate Nginx upstream configuration before or with scale-in/out changes.
- Keep `/api/status`, `/api/instances`, `/api/config`, and `/api/events` compatible with the frontend.
- `/api/config` validates input: integers only, `max_instances` between 1 and `HARD_MAX_INSTANCES` (10). Invalid input returns 400 and changes no state.
- Preserve the Docker socket and shared-volume assumptions.

## Work Guidance

- Add scaling-policy changes consistently to configuration, state reporting, event output, and documentation.
- Keep Docker operations guarded from concurrent scale actions.
- Surface operational failures through event logs rather than silent success.

## Verification

No automated tests are defined. Exercise scale-out and scale-in from the dashboard and inspect `docker compose logs -f autoscaler` plus container state.

## Child DOX Index

- No nested directory.
