# syncourse-ops

Public **automation-only** wrapper for the private `Hayredin950/syncourse`
repository. Standard GitHub-hosted runners in public repositories are free, so
the heavy DB-ring sync/rotate jobs run here while the application source stays
private.

## What is here

- `.github/workflows/ci.yml` — API/web/Expo/Flutter typecheck, unit checks and
  Flutter tests (mirrors the private `CI` workflow).
- `.github/workflows/android-latest.yml` — signed Android APK + `version.json`
  published to the public `syncourse-downloads` release mirror.
- `.github/workflows/ring-sync.yml` — active → standby database sync.
- `.github/workflows/ring-rotate.yml` — quota guard, planned rotation and
  failover, plus the 10-minute source-change watcher that dispatches `ci.yml`
  and `android-latest.yml` once per new private `main` commit.
- `render/Dockerfile` — Render build recipe only.

The workflows check out the private source with a read-only deploy key
(`SOURCE_READ_KEY`) and run the same code as the private repository. Render
clones the private source at build time using a BuildKit secret mount, so no
application source, `.env`, database dump, token, or other secret is stored
here. CI/Android logs and build outputs are public by design: no source files
or database rows are uploaded as artifacts, and signing/DB tokens stay in
encrypted Actions secrets.

## Security rules

- No `pull_request` or `pull_request_target` triggers; only `schedule` and
  `workflow_dispatch`.
- Keep `main` protected with a ruleset and do not add collaborators.
- Actions are pinned by commit SHA; the default `GITHUB_TOKEN` is read-only.
- Workflows do not upload artifacts and must not print secret values.
- Rotate `SOURCE_READ_KEY` and the database/Render/Neon secrets periodically.
