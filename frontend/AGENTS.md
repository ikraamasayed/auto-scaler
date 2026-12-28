# frontend

## Purpose

Own the browser dashboard that displays autoscaling state and generates load for the project.

## Ownership

- `index.html` provides the dashboard structure.
- `style.css` provides the visual design and responsive layout.
- `script.js` polls APIs, consumes server-sent events, renders instance metrics, and controls traffic.

## Local Contracts

- Dashboard API calls use `/api/status`, `/api/instances`, `/api/config`, and `/api/events`.
- Traffic generation uses `/proxy/` through Nginx.
- Keep browser rendering compatible with the static files mounted at `/usr/share/nginx/html`.

## Work Guidance

- Preserve responsive behavior and escape dynamic instance data before rendering HTML.
- Keep traffic controls bounded and reconnect SSE safely.
- Update this contract and root documentation when dashboard endpoints or routes change.

## Verification

No automated frontend test suite is defined. Verify the dashboard through `http://localhost:8080` or the configured `HOST_PORT` and exercise traffic and configuration controls.

## Child DOX Index

- No nested directory.
