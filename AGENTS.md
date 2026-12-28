# DOX framework

- DOX is highly performant AGENTS.md hierarchy installed here
- Agent must follow DOX instructions across any edits

## Core Contract

- AGENTS.md files are binding work contracts for their subtrees
- Work products, source materials, instructions, records, assets, and durable docs must stay understandable from the nearest applicable AGENTS.md plus every parent AGENTS.md above it

## Read Before Editing

1. Read the root AGENTS.md
2. Identify every file or folder you expect to touch
3. Walk from the repository root to each target path
4. Read every AGENTS.md found along each route
5. If a parent AGENTS.md lists a child AGENTS.md whose scope contains the path, read that child and continue from there
6. Use the nearest AGENTS.md as the local contract and parent docs for repo-wide rules
7. If docs conflict, the closer doc controls local work details, but no child doc may weaken DOX

Do not rely on memory. Re-read the applicable DOX chain in the current session before editing.

## Update After Editing

Every meaningful change requires a DOX pass before the task is done.

Update the closest owning AGENTS.md when a change affects:

- purpose, scope, ownership, or responsibilities
- durable structure, contracts, workflows, or operating rules
- required inputs, outputs, permissions, constraints, side effects, or artifacts
- user preferences about behavior, communication, process, organization, or quality
- AGENTS.md creation, deletion, move, rename, or index contents

Update parent docs when parent-level structure, ownership, workflow, or child index changes. Update child docs when parent changes alter local rules. Remove stale or contradictory text immediately. Small edits that do not change behavior or contracts may leave docs unchanged, but the DOX pass still must happen.

## Hierarchy

- Root AGENTS.md is the DOX rail: project-wide instructions, global preferences, durable workflow rules, and the top-level Child DOX Index
- Child AGENTS.md files own domain-specific instructions and their own Child DOX Index
- Each parent explains what its direct children cover and what stays owned by the parent
- The closer a doc is to the work, the more specific and practical it must be

## Child Doc Shape

- Create a child AGENTS.md when a folder becomes a durable boundary with its own purpose, rules, responsibilities, workflow, materials, or quality standards
- Work Guidance must reflect the current standards of the project or user instructions; if there are no specific standards or instructions yet, leave it empty
- Verification must reflect an existing check; if no verification framework exists yet, leave it empty and update it when one exists

Default section order:
- Purpose
- Ownership
- Local Contracts
- Work Guidance
- Verification
- Child DOX Index

## Style

- Keep docs concise, current, and operational
- Document stable contracts, not diary entries
- Put broad rules in parent docs and concrete details in child docs
- Prefer direct bullets with explicit names
- Do not duplicate rules across many files unless each scope needs a local version
- Delete stale notes instead of explaining history
- Trim obvious statements, repeated rules, misplaced detail, and warnings for risks that no longer exist

## Closeout

1. Re-check changed paths against the DOX chain
2. Update nearest owning docs and any affected parents or children
3. Refresh every affected Child DOX Index
4. Remove stale or contradictory text
5. Run existing verification when relevant
6. Report any docs intentionally left unchanged and why

## User Preferences

When the user requests a durable behavior change, record it here or in the relevant child AGENTS.md

## Child DOX Index

- [app/AGENTS.md](app/AGENTS.md) - Flask application instances and container image.
- [autoscaler/AGENTS.md](autoscaler/AGENTS.md) - Autoscaling service and Docker/Nginx control logic.
- [docs/AGENTS.md](docs/AGENTS.md) - Walkthrough media and documentation assets.
- [frontend/AGENTS.md](frontend/AGENTS.md) - Browser dashboard served by Nginx.
- [nginx/AGENTS.md](nginx/AGENTS.md) - Nginx routing configuration.
- [shared/AGENTS.md](shared/AGENTS.md) - Runtime configuration shared with Nginx.
- [tutorial/AGENTS.md](tutorial/AGENTS.md) - Beginner learning roadmap for the project.

## Project Ownership

- Owns the complete local Docker Compose stack.
- `docker-compose.yml` defines service wiring, ports, networks, volumes, and environment defaults.
- `.env.example` documents user-overridable host port and scaling settings.
- [README.md](README.md) is the setup, usage, architecture, and troubleshooting guide.
- [.github/copilot-instructions.md](.github/copilot-instructions.md) gives repository-specific guidance to GitHub Copilot sessions.
- [CLAUDE.md](CLAUDE.md) gives guidance to Claude Code sessions: commands, architecture, and contracts.
- [tutorial/ROADMAP.md](tutorial/ROADMAP.md) guides new developers through the project concepts and request/scaling flows.

## Local Contracts

- Keep the app, autoscaler, Nginx, frontend, and shared runtime state compatible with `docker-compose.yml`.
- Preserve the app's 60-second rolling request window and `/health` and `/stats` behavior unless the scaling contract is intentionally changed.
- Preserve the Docker network name `autoscale-net` and container naming convention `app-N` unless all dependent code and docs are updated together.
- Treat the Docker socket mounted by Compose as trusted local-development access only.

## Work Guidance

- Make focused changes and validate the smallest Docker/Compose surface that exercises the change.
- Add a concise docstring to every Python function, including handlers and private helpers.
- Update [README.md](README.md) and relevant child documentation when commands, APIs, ports, scaling behavior, or architecture change.

## Verification

No automated test suite is currently defined. Use `docker compose up --build -d`, `docker compose ps`, and the documented dashboard and scaling experiment in [README.md](README.md) for end-to-end verification.
