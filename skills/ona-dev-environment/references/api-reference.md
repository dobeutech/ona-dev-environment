# Ona API reference

All requests are HTTPS POSTs to `https://app.gitpod.io/api/<service>/<method>` with `Content-Type: application/json` and `Authorization: Bearer $ONA_TOKEN`. The `app.ona.com` host is an alias and resolves to the same backend. Connect-RPC convention: every method takes a JSON request body (use `{}` when the method has no parameters) and returns a JSON response with a 200 status code on success.

Errors come back as 4xx/5xx with a JSON body `{"code": "<connect_code>", "message": "<reason>"}`. Common codes:

- `unauthenticated` (401) — token invalid, expired, or missing
- `permission_denied` (403) — token is read-only or lacks org access
- `invalid_argument` (400) — request body validation failed; the message names the offending field
- `not_found` (404) — the env, class, or runner ID does not exist for this token
- `failed_precondition` (412) — environment is in the wrong phase (e.g. Stop on an already stopped env)

## Identity

### `IdentityService/GetAuthenticatedIdentity`

No request fields. Returns the authenticated subject (`{"id", "principal"}`), organization, and roles. Use as a token-validity smoke test.

```bash
curl https://app.gitpod.io/api/gitpod.v1.IdentityService/GetAuthenticatedIdentity \
  -H "Authorization: Bearer $ONA_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

## Environments

### `EnvironmentService/CreateEnvironment`

Creates and starts a new environment.

Request body (only `spec.machine.class` and a content initializer are required in practice):

```json
{
  "name": "optional-human-readable-name",
  "spec": {
    "machine": { "class": "<environment-class-id>" },
    "content": {
      "initializer": {
        "specs": [
          { "contextUrl": { "url": "https://github.com/owner/repo" } }
        ]
      }
    },
    "timeout": { "disconnected": "7200s" },
    "ports": [
      { "port": 3000, "name": "Web", "admission": "ADMISSION_LEVEL_OWNER_ONLY" }
    ],
    "admission": "ADMISSION_LEVEL_OWNER_ONLY",
    "devcontainer": {
      "devcontainerFilePath": ".devcontainer/devcontainer.json"
    }
  }
}
```

Initializer alternatives:

```json
{ "git": {
    "remoteUri": "https://github.com/owner/repo",
    "cloneTarget": "main",
    "targetMode": "CLONE_TARGET_MODE_REMOTE_BRANCH"
} }
```

Enums:

- `targetMode`: `CLONE_TARGET_MODE_REMOTE_HEAD` (default branch), `CLONE_TARGET_MODE_REMOTE_BRANCH`, `CLONE_TARGET_MODE_REMOTE_COMMIT`, `CLONE_TARGET_MODE_REMOTE_TAG`, `CLONE_TARGET_MODE_LOCAL_BRANCH`.
- `admission`: `ADMISSION_LEVEL_OWNER_ONLY` (default), `ADMISSION_LEVEL_ORGANIZATION`, `ADMISSION_LEVEL_EVERYONE`, `ADMISSION_LEVEL_CREATOR_ONLY`.
- `protocol` (per port): `PROTOCOL_HTTP`, `PROTOCOL_HTTPS`, `PROTOCOL_UNSPECIFIED` (defaults to HTTP).
- `timeout.disconnected`: duration string. Allowed values: `"0s"` (disabled) or `>= 1800s`. Anything between is rejected.

Response (abridged):

```json
{
  "environment": {
    "id": "<uuid>",
    "metadata": {
      "name": "...",
      "organizationId": "<uuid>",
      "createdAt": "2026-04-30T00:00:00Z",
      "originalContextUrl": "https://github.com/owner/repo",
      "runnerId": "<uuid>"
    },
    "spec": { "...": "echo of request spec" },
    "status": {
      "phase": "ENVIRONMENT_PHASE_CREATING",
      "activitySignal": { "source": "...", "timestamp": "..." },
      "environmentUrls": {
        "ops": "https://<id>.app.gitpod.io/",
        "logs": "https://app.gitpod.io/environments/<id>/logs",
        "ssh": { "url": "ssh <id>@<id>.ssh.app.gitpod.io" },
        "ports": [ { "port": 3000, "url": "..." } ]
      }
    }
  }
}
```

Phases (`status.phase`): `CREATING → STARTING → RUNNING → STOPPING → STOPPED → DELETING → DELETED`. Always poll on `GetEnvironment` after `CreateEnvironment`; the create call returns as soon as the request is accepted, not when the env is ready.

### `EnvironmentService/CreateEnvironmentFromProject`

Bypasses spec construction by referencing a stored Project. Required body: `{ "projectId": "<uuid>" }`. Optional: `name`, `spec` (per-env overrides). Best when the same repo + devcontainer + class is used repeatedly; pair with prebuilds for fast starts.

### `EnvironmentService/GetEnvironment`

```json
{ "environmentId": "<uuid>" }
```

Returns the same `Environment` shape as `CreateEnvironment`. The `status.environmentUrls` block is only populated once the environment is RUNNING. The `status.activitySignal.timestamp` field is the basis for idle-cleanup logic (`scripts/cleanup_idle_envs.py`).

### `EnvironmentService/ListEnvironments`

```json
{ "organizationId": "<uuid-optional>" }
```

Returns `{ "environments": [Environment, ...], "pagination": {...} }`.

### `EnvironmentService/StartEnvironment` / `StopEnvironment`

```json
{ "environmentId": "<uuid>" }
```

Resume / stop. Idempotent on already-target-state environments.

### `EnvironmentService/DeleteEnvironment`

```json
{ "environmentId": "<uuid>", "force": true }
```

Permanent. `force: true` deletes even if the environment is currently running. Without `force`, a running env returns `failed_precondition`.

### `EnvironmentService/ListEnvironmentClasses`

```json
{ "filter": { "runnerIds": ["<runner-uuid>"] } }
```

The body is optional. Returns `{ "environmentClasses": [{ "id", "displayName", "description", "runnerId", "configuration": {...} }, ...] }`.

## Projects

### `ProjectService/ListProjects`

```json
{ "organizationId": "<uuid-optional>" }
```

Returns `{ "projects": [Project, ...] }`. Each Project bundles a Git remote, default branch, devcontainer config, default machine class, and (optionally) attached secrets. Reference one by ID in `CreateEnvironmentFromProject`.

### `ProjectService/GetProject`

```json
{ "projectId": "<uuid>" }
```

## Prebuilds

Prebuilds are pre-built environment snapshots keyed on `(projectId, environmentClass, gitRef)`. When a new environment is created with matching coordinates and a recent successful prebuild exists, Ona uses the prebuild instead of running the full devcontainer build, cutting startup from ~80 s to ~10 s.

### `PrebuildService/CreatePrebuild`

```json
{
  "projectId": "<uuid>",
  "environmentClass": "<env-class-uuid>",
  "ref": "main"
}
```

Returns `{ "prebuild": { "id": "<uuid>", "status": {"phase": "..."} } }`. Phases: `PHASE_PENDING → PHASE_BUILDING → PHASE_AVAILABLE → PHASE_FAILED`.

### `PrebuildService/ListPrebuilds`

```json
{ "filter": { "projectIds": ["<uuid>"], "environmentClasses": ["<uuid>"] } }
```

### `PrebuildService/DeletePrebuild`

```json
{ "prebuildId": "<uuid>" }
```

### `PrebuildService/CreateWarmPool`

```json
{ "projectId": "<uuid>", "environmentClass": "<uuid>", "size": 3 }
```

Keep N pre-warmed environments idling, ready to be claimed instantly by the next `CreateEnvironment` call. Costs idle compute hours; only worth it for high-frequency teams.

## Other useful services

| Service | Common methods |
|---------|----------------|
| `gitpod.v1.RunnerService` | `ListRunners`, `GetRunner`, `CreateRunnerToken` |
| `gitpod.v1.SecretService` | `CreateSecret`, `ListSecrets`, `UpdateSecretValue` |
| `gitpod.v1.EditorService` | `ListEditors`, `ResolveEditorURL` |
| `gitpod.v1.AccountService` | `GetAccount`, `ListJoinableOrganizations` |
| `gitpod.v1.OrganizationService` | `CreateOrganization`, `ListMembers` |

Full documentation: https://ona.com/docs/api-reference.

## Curl reference

```bash
# Verify token
curl -sS https://app.gitpod.io/api/gitpod.v1.IdentityService/GetAuthenticatedIdentity \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' -d '{}'

# List classes
curl -sS https://app.gitpod.io/api/gitpod.v1.EnvironmentService/ListEnvironmentClasses \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' -d '{}'

# Create env from a GitHub repo
curl -sS https://app.gitpod.io/api/gitpod.v1.EnvironmentService/CreateEnvironment \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' \
  -d '{
    "spec": {
      "machine": {"class": "<class-id>"},
      "content": {"initializer": {"specs": [
        {"contextUrl": {"url": "https://github.com/gitpod-io/gitpod"}}
      ]}}
    }
  }'

# Create env from project (preferred for repeated team setups)
curl -sS https://app.gitpod.io/api/gitpod.v1.EnvironmentService/CreateEnvironmentFromProject \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' \
  -d '{"projectId": "<uuid>"}'

# Trigger a prebuild
curl -sS https://app.gitpod.io/api/gitpod.v1.PrebuildService/CreatePrebuild \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' \
  -d '{"projectId": "<uuid>", "environmentClass": "<class-uuid>", "ref": "main"}'

# Stop / delete
curl -sS https://app.gitpod.io/api/gitpod.v1.EnvironmentService/StopEnvironment \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' \
  -d '{"environmentId": "<id>"}'

curl -sS https://app.gitpod.io/api/gitpod.v1.EnvironmentService/DeleteEnvironment \
  -H "Authorization: Bearer $ONA_TOKEN" -H 'Content-Type: application/json' \
  -d '{"environmentId": "<id>", "force": true}'
```
