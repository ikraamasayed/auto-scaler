import os
import re
import time
from typing import Any

import docker
import requests

APP_LABEL = "autoscale.role"
APP_LABEL_VALUE = "app"
APP_PORT = int(os.environ.get("APP_PORT", "5000"))
APP_IMAGE = os.environ.get("APP_IMAGE", "autoscale-app:latest")
DOCKER_NETWORK = os.environ.get("DOCKER_NETWORK", "autoscale-net")
NGINX_CONTAINER = os.environ.get("NGINX_CONTAINER", "autoscale-nginx")
UPSTREAM_PATH = os.environ.get("UPSTREAM_PATH", "/shared/upstream.conf")
CAPACITY_PER_MINUTE = os.environ.get("CAPACITY_PER_MINUTE", "20")
APP_NAME_PREFIX = os.environ.get("APP_NAME_PREFIX", "app-")


class DockerManager:
    def __init__(self) -> None:
        """Connect to Docker Engine and initialize the manager's scale state."""
        # docker.from_env() connects to the Docker Engine API (via the mounted
        # socket in Compose), allowing this service to manage app containers.
        self.client = docker.from_env()
        self._scale_lock = False

    def set_scale_lock(self, value: bool) -> None:
        """Record whether a scale operation is currently in progress."""
        self._scale_lock = value

    def is_scale_locked(self) -> bool:
        """Return whether a scale operation is marked as active."""
        return self._scale_lock

    def list_app_containers(self) -> list[Any]:
        """List running app-role containers in numeric instance-name order."""
        # Labels identify app roles reliably even as dynamic names are added.
        containers = self.client.containers.list(
            filters={"label": f"{APP_LABEL}={APP_LABEL_VALUE}"}
        )
        return sorted(containers, key=lambda c: self._sort_key(c.name))

    def _sort_key(self, name: str) -> tuple[int, str]:
        """Return a sorting key that places app-N names in numeric order."""
        m = re.match(r"app-(\d+)$", name)
        if m:
            return (int(m.group(1)), name)
        return (999999, name)

    def next_instance_name(self) -> str:
        """Find the next unused app-N name for a new container."""
        # Pick the next app-N name, checking Docker too in case a stopped
        # container already occupies that name.
        containers = self.list_app_containers()
        numbers = []
        for c in containers:
            m = re.match(r"app-(\d+)$", c.name)
            if m:
                numbers.append(int(m.group(1)))
        n = max(numbers) + 1 if numbers else 1
        while True:
            name = f"{APP_NAME_PREFIX}{n}"
            try:
                # Check Docker Engine for a container with this name; if found,
                # the name is taken, so try the next number.
                self.client.containers.get(name)
                n += 1
            except docker.errors.NotFound:
                return name

    def wait_healthy(self, container: Any, timeout: float = 60.0) -> bool:
        """Wait for Docker health or the app's /health response until timeout."""
        # Wait until Docker's healthcheck succeeds; use /health as a fallback
        # for containers that do not define a Docker healthcheck.
        deadline = time.time() + timeout
        while time.time() < deadline:
            container.reload()
            health = container.attrs.get("State", {}).get("Health", {}).get("Status")
            if health == "healthy":
                return True
            if health is None:
                try:
                    r = requests.get(
                        f"http://{container.name}:{APP_PORT}/health",
                        timeout=2,
                    )
                    if r.status_code == 200:
                        return True
                except requests.RequestException:
                    pass
            time.sleep(1)
        return False

    def fetch_stats(self, container: Any) -> dict[str, Any] | None:
        """Fetch app metrics with Docker metadata, or return None if unavailable."""
        # /stats is excluded from app load counting, so monitoring does not
        # inflate the utilization that the autoscaler is measuring.
        try:
            r = requests.get(
                f"http://{container.name}:{APP_PORT}/stats",
                timeout=3,
            )
            if r.status_code != 200:
                return None
            data = r.json()
            data["container_id"] = container.short_id
            data["container_name"] = container.name
            data["status"] = container.status
            return data
        except (requests.RequestException, ValueError):
            return None

    def create_app_container(self, name: str) -> Any:
        """Start a labeled app container with the shared image and runtime settings."""
        # Dynamic instances reuse the Compose-built image and join its network,
        # with the same identity and capacity settings as the initial instances.
        return self.client.containers.run(
            image=APP_IMAGE,
            name=name,
            network=DOCKER_NETWORK,
            detach=True,
            labels={APP_LABEL: APP_LABEL_VALUE},
            environment={
                "INSTANCE_NAME": name,
                "INSTANCE_ID": name,
                "CAPACITY_PER_MINUTE": CAPACITY_PER_MINUTE,
            },
        )

    def remove_app_container(self, container: Any) -> None:
        """Stop and remove an app container."""
        # Stop gracefully first; force removal is a fallback for an unresponsive app.
        try:
            container.stop(timeout=10)
        except docker.errors.APIError:
            pass
        try:
            container.remove(force=True)
        except docker.errors.APIError:
            pass

    def write_upstream(self, containers: list[Any]) -> None:
        """Atomically write the provided app containers into Nginx's backend list."""
        # Nginx reads this list as its load-balancing pool. Write a temporary
        # sibling file, then replace atomically so it never reads a partial file.
        lines = ["upstream backend {"]
        for c in containers:
            lines.append(f"    server {c.name}:{APP_PORT};")
        lines.append("}")
        lines.append("")
        content = "\n".join(lines)
        os.makedirs(os.path.dirname(UPSTREAM_PATH), exist_ok=True)
        tmp = UPSTREAM_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp, UPSTREAM_PATH)

    def reload_nginx(self) -> bool:
        """Validate Nginx's configuration and reload it if validation succeeds."""
        try:
            nginx = self.client.containers.get(NGINX_CONTAINER)
            # Test the new config before reloading; reject invalid upstream changes.
            code, _ = nginx.exec_run(["nginx", "-t"])
            if code != 0:
                return False
            code, _ = nginx.exec_run(["nginx", "-s", "reload"])
            return code == 0
        except docker.errors.APIError:
            return False

    def update_nginx(self, containers: list[Any]) -> bool:
        """Write an upstream list and reload Nginx, returning whether it succeeded."""
        self.write_upstream(containers)
        return self.reload_nginx()

    def pick_scale_in_target(self, containers: list[Any], min_instances: int) -> Any | None:
        """Choose the highest-numbered removable app without crossing the minimum."""
        # Prefer removing the highest-numbered dynamically added app, leaving
        # the initial Compose instances in place where possible.
        if len(containers) <= min_instances:
            return None
        scaled = []
        for c in containers:
            m = re.match(r"app-(\d+)$", c.name)
            if m and int(m.group(1)) > min_instances:
                scaled.append(c)
        if not scaled:
            extras = containers[min_instances:]
            if not extras:
                return None
            return sorted(extras, key=lambda c: self._sort_key(c.name), reverse=True)[0]
        return sorted(scaled, key=lambda c: self._sort_key(c.name), reverse=True)[0]