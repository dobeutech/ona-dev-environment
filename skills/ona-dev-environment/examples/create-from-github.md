# Example: create an environment from a GitHub repository

End-to-end run, from a fresh shell with no token set, to a running browser-IDE workspace.

## Prerequisites

- Python 3.8+ on the path.
- Read & Write PAT created per `references/pat-setup.md`.
- `ONA_TOKEN` exported in the current shell.

## 1. Verify the token works

```bash
python scripts/whoami.py
```

Sample output:

```json
{
  "subject": {
    "id": "5b4c7d8e-1f2a-4b3c-9d0e-...",
    "principal": "PRINCIPAL_USER"
  },
  "organizationId": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
  "roles": ["ROLE_ORGANIZATION_MEMBER"]
}
```

## 2. Pick an environment class

```bash
python scripts/list_classes.py
```

Sample output:

```
ID                                        Display name                    Runner
------------------------------------------------------------------------------------------
d2c94c27-3b76-4a42-b88c-95a85e392c68      Standard (4 vCPU, 8 GB)         f7…
e83b18a6-90c7-4ab1-b46e-12340db9c876      Large    (8 vCPU, 16 GB)        f7…
```

Copy the ID of the class that matches the workload. If you skip this step, the create script picks the first listed class automatically.

## 3. Create the environment

```bash
python scripts/create_environment.py \
  https://github.com/octocat/Hello-World \
  --class-id d2c94c27-3b76-4a42-b88c-95a85e392c68 \
  --port 3000:Web \
  --timeout 7200s \
  --name "octocat-hello-world"
```

The script:

1. Sends `CreateEnvironment` with the spec built from the CLI args.
2. Reads back the environment ID.
3. Polls `GetEnvironment` every 5 s and prints each phase transition to stderr.
4. Once the phase is `ENVIRONMENT_PHASE_RUNNING`, prints the editor, SSH, and exposed-port URLs to stdout.

Sample output:

```
Using default environment class: Standard (4 vCPU, 8 GB) (d2c94c27-…)
Polling environment a1b2c3d4-… (timeout 600s)...
  [  0s] ENVIRONMENT_PHASE_CREATING
  [ 12s] ENVIRONMENT_PHASE_STARTING
  [ 84s] ENVIRONMENT_PHASE_RUNNING
Environment ID: a1b2c3d4-e5f6-7890-abcd-ef1234567890
Editor:  https://a1b2c3d4-….app.gitpod.io/
SSH:     ssh a1b2c3d4-…@a1b2c3d4-….ssh.app.gitpod.io
Logs:    https://app.gitpod.io/environments/a1b2c3d4-…/logs
Port 3000: https://3000-a1b2c3d4-….app.gitpod.io/
```

Open the editor URL in a browser and the workspace boots VS Code in the browser, attached to the container.

## 4. Tear down

```bash
python scripts/delete_environment.py a1b2c3d4-e5f6-7890-abcd-ef1234567890 --force
```

`--force` skips the interactive confirmation. Without it, the script reads `yes` from stdin before sending `DeleteEnvironment`.

## Common variations

- **Stop without deleting** to resume later: `stop_environment.py <id>` then `start_environment.py <id>`.
- **Specific branch**: `--branch feature/payments-v2`.
- **Multiple ports**: pass `--port` multiple times, e.g. `--port 3000:Web --port 5432:Postgres`.
- **Disable inactivity timeout**: `--timeout 0s` (note: `0s` is allowed; anything between 1s and 1799s is rejected by the API).
- **Skip polling** for batch scripts: `--no-wait` returns the env ID immediately.
- **Project-based** (preferred for repeat use): `python scripts/list_projects.py`, then `python scripts/create_from_project.py <project-id>`.
- **With prebuild speedup**: trigger one prebuild per (project, class), then env creation drops from ~80 s to ~10 s. See `examples/prebuild-cycle.md`.
