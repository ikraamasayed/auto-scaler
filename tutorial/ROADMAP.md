# Learn This Project: A Guided Roadmap

This guide is for learning how the pieces fit together, not just how to start the stack. Read the stages in order, keep the app running when asked, and follow one request from the browser to the app before studying autoscaling.

## What the project does

A browser dashboard sends HTTP requests through Nginx. Nginx distributes app requests among Flask containers. The autoscaler regularly asks those app containers how busy they are, then asks Docker to start or stop app containers when its scaling rules say the pool should change.

```text
Browser -- /proxy/ --> Nginx --> one Flask app container
   |                    ^               |
   +-- /api/* --> Autoscaler -- /stats --+
                         |
                         +-- Docker Engine: start/stop app containers
                         +-- shared/upstream.conf: tell Nginx which apps exist
```

## A few words to learn first

| Term | In this project |
|---|---|
| **Docker image** | A packaged template containing an app and its runtime. The app image is named `autoscale-app:latest`. |
| **Container** | A running copy of an image. `app-1` and `app-2` are initial Flask containers; the autoscaler can create `app-3`, `app-4`, and more. |
| **Docker Compose** | The project's service recipe: it builds images, creates containers, connects their network, passes settings, and mounts files. |
| **Docker network** | A private network where containers can contact one another by container/service name. Here it is `autoscale-net`. |
| **Volume / mount** | A way to make a host file or directory available inside a container. The autoscaler and Nginx share the `shared` directory. |
| **Reverse proxy** | A server that receives a browser request and forwards it to another service. Nginx serves this role for app and API traffic. |
| **Load balancer** | A reverse proxy that distributes requests among app servers. Nginx uses the `backend` upstream list. |
| **Autoscaling** | Changing the number of running app instances as demand changes. Scale out adds instances; scale in removes extras. |
| **Health check** | A small check that says whether a container is ready to receive traffic. This app answers it at `/health`. |
| **API** | HTTP endpoints used by programs to exchange data. The dashboard and autoscaler use JSON APIs under `/api/`. |
| **SSE** | Server-Sent Events: one long-lived HTTP connection through which the autoscaler streams event-log messages to the browser. |

## Stage 1: Start the stack and identify the pieces

From the repository root, copy the example settings and start Compose:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

On Linux/macOS/Git Bash, use `cp .env.example .env` for the first command. Open `http://localhost:8080`. If that port is in use, change `HOST_PORT` in `.env`.

The host exposes only Nginx's port. Nginx, the app containers, and the autoscaler can reach each other over the private Compose network. Start by matching these service names in `docker-compose.yml` with the containers shown by `docker compose ps`.

Useful observations:

```powershell
docker compose logs -f autoscaler
docker compose logs -f nginx
docker ps --filter label=autoscale.role=app
```

## Stage 2: Read the service recipe

Read `docker-compose.yml` from top to bottom, then `.env.example`.

- `build` tells Compose which Dockerfile makes an image.
- `image` gives that image a name.
- `container_name` gives the initial containers stable names.
- `environment` passes settings into a container. `${NAME:-default}` means use the `.env` value or the default if it is absent.
- `networks` connects services privately.
- `ports` publishes a container port on your computer. Only Nginx publishes one.
- `volumes` shares the Docker socket or project files with a container.
- `labels` mark app containers so discovery does not depend on names alone.
- `depends_on` sets startup order; it does not by itself prove a service is ready.

Then read `app/Dockerfile` and `autoscaler/Dockerfile`. Each starts from a Python base image, installs its requirements, copies in source code, and defines the container command. The app Dockerfile starts Gunicorn, which serves Flask on port 5000; the autoscaler starts Python on port 9000.

## Stage 3: Follow one app request

Read `app/app.py` in this order:

1. The environment settings identify the instance and set its request capacity.
2. `request_times` stores timestamps in memory. `prune_old()` removes entries older than 60 seconds, giving the app a rolling window.
3. `@app.before_request` runs before each route. `/health` and `/stats` are excluded so monitoring does not count as user traffic. Other requests are recorded unless the instance is already at capacity, in which case Flask returns HTTP 429.
4. `/` returns a small JSON response with the instance's metrics; this is the route used by the project's traffic generator.
5. `/health` reports readiness, and `/stats` reports metrics for the autoscaler.

The count lives in the app process's memory; it is not shared between app containers or saved to a database. The sample app deliberately does little work beyond returning JSON, so the lesson is container coordination and routing.

## Stage 4: Trace the request through Nginx

Read `nginx/nginx.conf` alongside `shared/upstream.conf`:

- `/` serves the dashboard files.
- `/proxy/` forwards to the Nginx `backend` upstream. The trailing slash in `proxy_pass http://backend/;` strips the `/proxy/` prefix, so a browser request to `/proxy/` reaches an app as `/`.
- `shared/upstream.conf` lists the app container names and ports that belong to `backend`. Nginx distributes requests among those servers.
- `/api/` forwards dashboard API requests to the autoscaler service.
- `/api/events` is a more specific route for the event stream and disables response buffering so events appear promptly.

Try opening `http://localhost:8080/proxy/` several times and note the `instance_name` in the response. Then inspect `http://localhost:8080/proxy/stats`. `/stats` is monitoring-only and does not increase the app's load counter.

## Stage 5: Learn how the dashboard creates load

Read `frontend/index.html` to find the element IDs, then read `frontend/script.js`:

1. The page has controls for request rate and min/max instances.
2. `setRate()` bounds the selected rate; `restartTraffic()` starts or stops the timer.
3. `sendBurst()` sends requests to `/proxy/`, which means the traffic uses the same Nginx load balancer as a real visitor.
4. `refresh()` polls `/api/status` and `/api/instances` to update the visible metrics.
5. `connectEvents()` listens to `/api/events` and displays messages as the autoscaler streams them.
6. Applying configuration sends min/max values to `POST /api/config`.

The UI's traffic rate is in requests per second, while app capacity is configured in requests per minute. The app only counts requests it accepts; once at capacity, further requests return 429.

## Stage 6: Understand the autoscaler's decision loop

Read `autoscaler/autoscaler.py` in this order:

1. Environment variables initialize the scaling policy: minimum/maximum instances, per-instance capacity, utilization thresholds, cooldown, and polling interval.
2. `collect_metrics()` asks DockerManager for labeled app containers, then reads each app's `/stats`. It returns the instance metrics, average utilization, and total requests in the rolling 60-second windows.
3. `monitor_loop()` repeats at `POLL_INTERVAL`. When average utilization is above `SCALE_OUT_THRESHOLD`, it may scale out if the maximum and cooldown allow it.
4. It may scale in when average utilization is below `SCALE_IN_THRESHOLD`, or when the total load would fit below the scale-out threshold with one fewer instance. Scale-in never goes below `MIN_INSTANCES`; low-load conditions must persist through the cooldown.
5. `perform_scale_out()` and `perform_scale_in()` coordinate the container change with Nginx's upstream update. The scale lock prevents overlapping scaling operations.
6. `/api/status`, `/api/instances`, and `/api/config` serve dashboard data and settings. `/api/events` streams log lines using SSE.

The response field named `incoming_rpm` is currently the total request count in the last 60 seconds, rather than a separately calculated requests-per-minute rate. The default policy values are in `.env.example`; `README.md` explains the user-facing defaults.

## Stage 7: Follow how Docker and Nginx are controlled

Read `autoscaler/docker_manager.py` after `autoscaler.py`; it contains the operations the policy calls:

1. `docker.from_env()` connects to Docker Engine using the socket mounted by Compose.
2. `list_app_containers()` discovers containers by the `autoscale.role=app` label.
3. `create_app_container()` starts a new `app-N` from `autoscale-app:latest`, joins it to `autoscale-net`, and gives it the same identity and capacity settings as the initial apps.
4. `wait_healthy()` waits for the app's Docker health check or `/health` response.
5. `write_upstream()` writes the new list to a temporary file and atomically replaces `shared/upstream.conf`.
6. `reload_nginx()` runs `nginx -t` before reloading. A failed configuration test prevents the reload.
7. For scale-in, the app is removed from Nginx's upstream before Docker stops and removes its container, avoiding new traffic to an instance being shut down.

The Docker socket gives the autoscaler broad control over Docker on the machine. Treat this as a trusted local-development stack, not a production security boundary.

## Stage 8: Watch one scale-out and one scale-in

With the dashboard open and autoscaler logs visible:

1. Increase the dashboard traffic until average utilization passes the configured scale-out threshold.
2. Watch for `HIGH LOAD DETECTED`, a new instance-start event, and a successful Nginx reload.
3. Run `docker ps --filter label=autoscale.role=app` and inspect `shared/upstream.conf` to see the new container in both places.
4. Stop the generated traffic. The rolling request window takes up to 60 seconds to drain, and the cooldown also applies.
5. Watch for `LOW LOAD DETECTED` or `EXCESS CAPACITY DETECTED`, then confirm the extra container is gone and the configured minimum remains.

Useful checks:

```powershell
docker compose ps
docker compose logs --tail 100 autoscaler
docker ps --filter label=autoscale.role=app
Get-Content shared\upstream.conf
docker compose exec nginx nginx -t
```

## Suggested reading route and practice

For a quick, coherent pass through the repository, read:

1. `README.md` for setup and the project overview.
2. `docker-compose.yml`, `.env.example`, and both service Dockerfiles.
3. `app/app.py` to learn what each instance measures and serves.
4. `nginx/nginx.conf` and `shared/upstream.conf` to learn how requests get routed.
5. `frontend/index.html` and `frontend/script.js` to learn how traffic, metrics, and events appear in the browser.
6. `autoscaler/autoscaler.py` for policy and API; then `autoscaler/docker_manager.py` for Docker and Nginx operations.

Practice by changing one setting in `.env` (for example `MAX_INSTANCES`), applying it with `docker compose up --build -d`, and predicting what the dashboard should show. Then change traffic and compare your prediction with the event log, containers, and upstream file. Restore settings and stop the stack when finished with `docker compose down`.
