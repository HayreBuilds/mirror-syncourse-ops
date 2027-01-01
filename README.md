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
  failover, plus the 10-minute source-change watcher that dispatches `ci.yml`,
  `android-latest.yml` and (for `apps/api/**` or root build-input changes)
  `render-deploy.yml` once per new private `main` commit.
- `.github/workflows/render-deploy.yml` — triggers a Render deploy through the
  Render API; no source checkout.
- `.github/workflows/staging-render-deploy.yml` — manual Render control for the
  isolated staging service: sanitized inspect, optional one-time configure
  (point at this wrapper and install the read-only deploy key as a BuildKit
  secret file), and deploy with `SWAGGER_ENABLED=false`. The staging image uses
  `render/staging.Dockerfile` and the same baked application commit file.
- `.github/workflows/telegram-scan.yml`, `channel-sync.yml`, `qr-guard.yml` —
  scheduled API calls that wake the Telegram scan, channel publisher and media
  guard using `TELEGRAM_SCAN_SECRET`; no source checkout.
- `.github/workflows/premium-expiry.yml` — expires lapsed plans once a day.
- `.github/workflows/content-guard.yml`, `content-guard-large.yml`,
  `content-guard-bulk.yml`, `index-large.yml` — vault/scan, MTProto large-file
  guard and search indexing workers.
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
- Actions are pinned by commit SHA; the default `GITHUB_TOKEN` is read-only
  (raised only to `actions: write` where a job dispatches another wrapper).
- Workflows do not upload artifacts and must not print secret values.
- Shell steps talk to the Render API with `RENDER_SERVICE_ID` stored as an
  encrypted secret, never a plain variable.
- Rotate `SOURCE_READ_KEY` and the database/Render/Neon secrets periodically.
