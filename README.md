# Local Auto Scaling Stack

Run a **real** auto-scaling stack on your laptop: Flask app instances in Docker, **Nginx** load balancing, and a Python **autoscaler** that creates and stops containers based on load. Includes a web **dashboard** with live metrics and an event log.

## Video Walkthrough
https://github.com/user-attachments/assets/5f882e87-6960-4d5b-97d5-ce4d70188926


## Quick Start

This section is for beginners. Follow the steps in order. Each step has a **You should see** line so you can check your work.

**Words used here**

- **Container**: a small running copy of an app.
- **Image**: the template a container is made from.
- **Port**: a numbered door on your computer. Here, `8080` is the dashboard.
- **Load balancer (Nginx)**: spreads your requests across the app containers.
- **Autoscaler**: adds containers when load is high and removes them when load is low.

### What you need

| You need | Check it with |
|----------|---------------|
| Docker Desktop **or** Podman | `docker --version` or `podman --version` |
| Docker Compose v2 | `docker compose version` |
| Git | `git --version` |
| A web browser | (none) |

The first start downloads images, so it can take several minutes.

### Option A: Docker

1. Start Docker Desktop. Wait until it says it is running.
   **You should see:** Docker Desktop shows "Engine running".

2. Open a terminal. Download the project and go into its folder. Replace `<REPO_URL>` with the link to this project's GitHub page (click **Code**, then copy the link). If you already have the folder, skip the `git clone` line and only run `cd`.
   ```bash
   git clone <REPO_URL> auto-scaling-demo
   cd auto-scaling-demo
   ```
   **You should see:** running `dir` (PowerShell) or `ls` (Git Bash) lists `docker-compose.yml`.

3. Make your settings file. Pick the command for your terminal:
   ```powershell
   Copy-Item .env.example .env
   ```
   ```bash
   cp .env.example .env
   ```
   **You should see:** a file named `.env` in the folder.

4. Build and start everything:
   ```bash
   docker compose up --build -d
   ```
   **You should see:** lines ending in `Started` for `app-1`, `app-2`, `autoscale-autoscaler`, and `autoscale-nginx`.

5. Check that all four are running:
   ```bash
   docker compose ps
   ```
   **You should see:** all four services with status `Up`.

6. Open **http://localhost:8080** in your browser.
   **You should see:** the dashboard, showing 2 instances.

To watch the logs in the terminal instead, use `docker compose up --build` (stop with `Ctrl+C`).

### Option B: Podman on Windows

Tested on Windows 11 with Podman 6.2 and Docker Compose v5.8.1. Podman's own `podman-compose` tool does not work with this project on Windows, so this option uses Docker's Compose v2 program instead.

1. Start the Podman machine. In PowerShell:
   ```powershell
   $env:PATH = "$env:LOCALAPPDATA\Programs\Podman;" + $env:PATH
   podman machine start
   ```
   **You should see:** `Machine "podman-machine-default" started successfully`. If you see `already running`, that is fine. Keep going.

   If the first line says `not recognized`, Podman is installed somewhere else. Run `where.exe podman` to find its folder, and use that folder in the first line.

2. Download Docker Compose v2 into `C:\tools`:
   ```powershell
   New-Item -ItemType Directory -Force C:\tools | Out-Null
   Invoke-WebRequest -Uri https://github.com/docker/compose/releases/download/v5.8.1/docker-compose-windows-x86_64.exe -OutFile C:\tools\docker-compose.exe
   C:\tools\docker-compose.exe version
   ```
   **You should see:** `Docker Compose version v5.8.1`.

3. Tell Compose to use Podman. Run this in the same PowerShell window every time:
   ```powershell
   $env:DOCKER_HOST = "npipe:////./pipe/docker_engine"
   ```
   **You should see:** nothing. No output is normal. Keep this window open for steps 4 and the stop step.

4. Go into the project folder (the one with `docker-compose.yml`). Replace the path with your own folder, then build and start:
   ```powershell
   cd E:\path\to\auto-scaling-demo
   C:\tools\docker-compose.exe up -d --build
   ```
   **You should see:** lines ending in `Started` for all four services.
   **You should see:** lines ending in `Started` for all four services.

5. Check the containers:
   ```powershell
   podman ps
   ```
   **You should see:** `app-1`, `app-2`, `autoscale-autoscaler`, and `autoscale-nginx`, all running.

6. Open **http://localhost:8080** in your browser.
   **You should see:** the dashboard, showing 2 instances.

### See it scale (about 2 minutes)

1. Open **http://localhost:8080**.
2. Press **Increase load** (or move the slider up).
3. Watch the **event log**. You should see `HIGH LOAD DETECTED`, then `app-3` starting.
4. Press **Stop traffic**. After about a minute, you should see `LOW LOAD DETECTED` or `EXCESS CAPACITY DETECTED`, and the extra container is removed.

To send traffic from a terminal, use Git Bash (not PowerShell):
```bash
seq 1 400 | xargs -P 10 -I{} curl -s -o /dev/null localhost:8080/proxy/
```

### Stop the project

- Docker: `docker compose down`
  **You should see:** each service says `Removed`.
- Podman: first run step 3 of Option B in this window (so `DOCKER_HOST` is set), then `C:\tools\docker-compose.exe down`.
  **You should see:** `Removed` lines for the four services.

`down` stops the four services from `docker-compose.yml`. It does **not** remove extra containers the autoscaler made (`app-3`, `app-4`, and so on). Remove them by hand:

- Docker: `docker rm -f app-3 app-4 app-5`
- Podman: `podman rm -f app-3 app-4 app-5`

Errors about a missing container are fine. They mean that container was never created.

### Stuck? Check this table first

| What you see | Fix |
|--------------|-----|
| `docker compose` is not found | Install Docker Desktop, then open a new terminal. |
| Port 8080 is already in use | In `.env`, set `HOST_PORT=8081`. Then run the start command again. |
| The dashboard is empty | Run `docker compose logs autoscaler` and check that all services are `Up`. |
| `looking up compose provider failed` (Podman) | Use `C:\tools\docker-compose.exe` as shown in Option B. |
| Autoscaler log says `Connection refused` (Podman) | Do not use `podman-compose`. Use Option B. |
| `container name "app-1" is already in use` | Run `docker compose down` (or the Podman `down` command), then start again. |
| `host not found in upstream "autoscaler"` | The autoscaler crashed. Run `docker compose logs autoscaler` and read the first error. |
| The dashboard does not open from another device | This is on purpose. The dashboard only accepts connections from this computer. |

---

## What is auto scaling?

**Auto scaling** changes how many application copies run based on demand.

| Term | Meaning |
|------|---------|
| **Scale out** | Start more containers when load is high |
| **Scale in** | Remove extra containers when load drops or the cluster has **excess capacity** (never below **minimum**) |

This project uses **real** Docker containers and HTTP traffic—not a UI-only simulation.

## Architecture

```mermaid
flowchart TB
    User[Browser dashboard]
    TG[Traffic generator JS]
    Nginx[Nginx load balancer]
    A1[app-1 Flask]
    A2[app-2 Flask]
    AN[app-N Flask dynamic]
    AS[Autoscaler service]
    DE[(Docker Engine)]

    User --> Nginx
    TG -->|GET /proxy/| Nginx
    Nginx --> A1
    Nginx --> A2
    Nginx --> AN
    User -->|/api/* SSE| AS
    AS -->|HTTP /stats| A1
    AS -->|HTTP /stats| A2
    AS -->|HTTP /stats| AN
    AS -->|write upstream.conf| Nginx
    AS -->|create/stop containers| DE
    DE --> A1
    DE --> A2
    DE --> AN
```

### Components

1. **Flask (`app/`)** — Rolling **60s** request window; default **20 req/min** per instance (configurable); **429** when overloaded. `/stats` is excluded from load (monitoring only).
2. **Nginx (`nginx/`)** — Port **8080** on localhost only: static dashboard, `/proxy/` → apps, `/api/` → autoscaler. Upstream list in `shared/upstream.conf`.
3. **Autoscaler (`autoscaler/`)** — Scales on utilization and **cluster headroom**, rewrites upstream, reloads Nginx. REST + SSE for the dashboard.
4. **Frontend (`frontend/`)** — Dashboard UI.

### Default scaling policy

| Setting | Default |
|---------|---------|
| Minimum instances | 2 |
| Maximum instances | 5 |
| Capacity per instance | 20 req/min |
| Scale-out | Average utilization **> 80%** |
| Scale-in | Average **< 20%**, **or** total load fits on one fewer instance (≤ 80% of each remaining instance’s capacity) |
| Cooldown | **10 seconds** between scaling actions |

The autoscaler mounts **`/var/run/docker.sock`** (local dev only—see [Security](#security-local-dev-only)).

## Using the dashboard

- **Overview** — Instance count, capacity, requests in last 60s, scaling status (`steady`, `at max`, etc.).
- **Traffic controls** — Slider / buttons send requests to **`/proxy/`** through Nginx.
- **Configuration** — Set min/max instances → **Apply configuration**.
- **Event log** — Live autoscaler messages (SSE).

Example log lines:

```
[23:11:05] HIGH LOAD DETECTED.
[23:11:08] Instance app-3 started.
[23:11:09] Nginx reloaded successfully.
[23:12:30] EXCESS CAPACITY DETECTED.
[23:12:45] Terminating scaled instance app-5.
```

## Environment variables

Created from `.env.example` → `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST_PORT` | 8080 | Published Nginx port |
| `MIN_INSTANCES` | 2 | Minimum app containers |
| `MAX_INSTANCES` | 5 | Maximum app containers |
| `CAPACITY_PER_MINUTE` | 20 | Per-instance capacity |
| `SCALE_OUT_THRESHOLD` | 80 | Scale-out utilization % |
| `SCALE_IN_THRESHOLD` | 20 | Low-utilization scale-in % |
| `SCALING_COOLDOWN` | 10 | Cooldown (seconds) |
| `POLL_INTERVAL` | 2 | Autoscaler poll interval |

The values in your `.env` file override these defaults. This project's `.env` may use different numbers than the table, so check your file before comparing results with the experiments below.

After editing `.env`, run `docker compose up --build -d` again (or the Podman command from Option B).

## Detailed experiments

### Experiment 1 — Initial state

`docker compose up --build -d` → dashboard shows **2** instances; `docker ps` shows **app-1**, **app-2**.

### Experiment 2 — Scale out

Increase traffic until utilization > 80% → **app-3** (and more) appear; `curl http://localhost:8080/proxy/` shows different `instance_name` values.

### Experiment 3 — Max instances

Keep increasing load → stops at **max**; event log may show **Maximum instance limit reached**.

### Experiment 4 — Scale in

Lower or stop traffic → wait for cooldown → `LOW LOAD DETECTED` or `EXCESS CAPACITY DETECTED` → extra instances removed; **minimum** count kept.

## API reference

**Per instance** (via `/proxy/` or internal network): `GET /`, `GET /health`, `GET /stats`, **429** when overloaded.

**Via Nginx:** `GET /api/status`, `GET /api/instances`, `POST /api/config`, `GET /api/events` (SSE).

`POST /api/config` takes JSON `{"min_instances": int, "max_instances": int}`. Values must be integers; `max_instances` must be between 1 and 10 (`HARD_MAX_INSTANCES` in `autoscaler/autoscaler.py`). Invalid input returns **400** with an `error` message.

## Useful commands

```bash
docker compose ps
docker compose logs -f autoscaler
docker compose logs -f nginx
docker ps --filter label=autoscale.role=app
cat shared/upstream.conf
```

**Windows:** use `type shared\upstream.conf` instead of `cat`.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `docker compose` not found | Install Docker Desktop / Engine; use `docker compose`, not only `docker-compose` |
| Port 8080 in use | Set `HOST_PORT=8081` in `.env`, restart compose |
| Dashboard empty | `docker compose logs autoscaler`; ensure all services are `Up` |
| No scale-out | Raise traffic; need ~80% utilization per instance (depends on `CAPACITY_PER_MINUTE`) |
| Won’t scale in after lowering traffic | Wait **60s** for rolling window + **10s** cooldown; or check **EXCESS CAPACITY** logic with your capacity settings |
| Stuck at 3+ instances with 0 traffic | `docker compose up --build -d` (old builds counted `/stats` as load—fixed in current `app.py`) |
| Nginx 502 | `docker compose logs nginx`; check `shared/upstream.conf` matches running `app-*` containers |

## Stop and clean up

```bash
docker compose down
```

Remove scaled instances if needed:

```bash
docker rm -f app-3 app-4 app-5
```

Full local image cleanup:

```bash
docker compose down --rmi local
```

## Security (local dev only)

The autoscaler needs the Docker socket to create/remove containers. Use only on a **trusted** development machine.

- The dashboard and API are published on **127.0.0.1** only, so other devices on your network cannot reach them.
- The control API has **no authentication**. Anyone with access to the local machine can change min/max instances.
- App and autoscaler containers run as root.

## Project layout

```
├── docker-compose.yml
├── app/
├── autoscaler/
├── nginx/
├── frontend/
├── shared/upstream.conf
├── .env.example
└── README.md
```
