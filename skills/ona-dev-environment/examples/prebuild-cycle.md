# Example: prebuild → fast environment start

Prebuilds reduce environment startup from ~80 s to ~10 s by pre-running the devcontainer build, dependency install, and post-create commands ahead of time. The control plane keeps recent prebuilds keyed on `(projectId, environmentClass, gitRef)` and serves them automatically when a matching `CreateEnvironment` call arrives.

## When to prebuild

- Repeated env creation off the same repo (team workspaces, PR review envs).
- CI / CD that spins up an env per pull request.
- Long devcontainer builds (>30 s) that hurt onboarding time.

Skip prebuilds for one-off explorations — the build itself takes longer than the time you save on a single create.

## Prerequisites

- A Project (not just a repo URL). Create one at https://app.ona.com/projects, or via `ProjectService/CreateProject`.
- An environment class ID (from `list_classes.py`).

## 1. List existing prebuilds for the project

```bash
python scripts/list_prebuilds.py --project-id <project-id>
```

Empty list = no prebuild cache yet. Even one stale prebuild is better than none for occasional creates, but for active branches you want a fresh prebuild on every commit to that branch.

## 2. Trigger a prebuild

```bash
python scripts/create_prebuild.py <project-id> <environment-class-id> --ref main
```

Output:

```
Prebuild requested: 7c1f9b88-...
Watch progress with: list_prebuilds.py --project-id <project-id>
```

Re-run `list_prebuilds.py` until the phase reaches `PHASE_AVAILABLE` (typically 60–120 s for medium devcontainers).

## 3. Create an environment that uses the prebuild

```bash
python scripts/create_from_project.py <project-id>
```

The control plane matches the project's default branch + class against available prebuilds and skips the build phase if one is found. The polling loop will show:

```
  [  0s] ENVIRONMENT_PHASE_CREATING
  [  7s] ENVIRONMENT_PHASE_STARTING
  [ 11s] ENVIRONMENT_PHASE_RUNNING
```

vs. the cold-start ~84 s.

## 4. CI integration

Add a GitHub Actions workflow that prebuilds on every push to main:

```yaml
name: Ona prebuild
on:
  push:
    branches: [main]
jobs:
  prebuild:
    runs-on: ubuntu-latest
    steps:
      - run: |
          curl -sS https://app.gitpod.io/api/gitpod.v1.PrebuildService/CreatePrebuild \
            -H "Authorization: Bearer ${{ secrets.ONA_PAT }}" \
            -H 'Content-Type: application/json' \
            -d '{
              "projectId": "${{ vars.ONA_PROJECT_ID }}",
              "environmentClass": "${{ vars.ONA_CLASS_ID }}",
              "ref": "${{ github.sha }}"
            }'
```

For very high-frequency teams, also set up a `WarmPool` (`PrebuildService/CreateWarmPool`) so N pre-warmed envs idle, ready to be claimed instantly. Costs idle compute hours; only worth it above ~10 envs/day.

## 5. Cleanup

Old prebuilds expire automatically (~1 hour for branch heads, longer for tags). Delete a specific one with:

```bash
python -c "from scripts.ona_client import OnaClient; OnaClient().delete_prebuild('<prebuild-id>')"
```
