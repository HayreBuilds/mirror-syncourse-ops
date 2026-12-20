# syncourse-ops

Public **workflow-only** wrapper for the private `Hayredin950/syncourse`
repository. Standard GitHub-hosted runners in public repositories are free, so
the heavy DB-ring sync/rotate jobs run here while the application source stays
private.

## What is here

- `.github/workflows/ring-sync.yml` — active → standby database sync.
- `.github/workflows/ring-rotate.yml` — quota guard, planned rotation and
  failover.

The workflows check out the private source with a read-only deploy key
(`SOURCE_READ_KEY`) and run the same `ops/db-ring/ring.mjs` used by the private
repository. No application source, `.env`, database dump, token, or other
secret is stored in this repository.

## Security rules

- No `pull_request` or `pull_request_target` triggers; only `schedule` and
  `workflow_dispatch`.
- Keep `main` protected with a ruleset and do not add collaborators.
- Actions are pinned by commit SHA; the default `GITHUB_TOKEN` is read-only.
- Workflows do not upload artifacts and must not print secret values.
- Rotate `SOURCE_READ_KEY` and the database/Render/Neon secrets periodically.
