# Personal access token (PAT) setup

The Ona PAT authenticates the skill's HTTPS calls to the control plane on behalf of one user. It carries that user's full permissions and is the only credential the skill uses.

## Create a token

1. Open https://app.ona.com/settings/personal-access-tokens.
2. Click **New Token**.
3. Description: a short label like `cowork-skill`.
4. Expiration: 30, 60, or 90 days. Pick the shortest that fits the use case.
5. Access level:
   - **Read & Write** — required for `CreateEnvironment`, `Start`, `Stop`, `Delete`, prebuilds. This is the level the skill assumes.
   - **Read-only** — fine for `Get`, `List`, `whoami`. The skill returns a clear `permission_denied` error if you try a write op with a read-only token.
6. Click **Create**. Copy the token immediately — it is shown only once.

## Store the token

Pick exactly one of these. Do not commit the PAT to git, paste it into the chat, or write it inside this skill folder.

| OS / shell | Command |
|------------|---------|
| Linux / macOS (bash, zsh) | Add `export ONA_TOKEN=<token>` to `~/.bashrc` or `~/.zshrc`, then `source` it. |
| Windows PowerShell | `setx ONA_TOKEN "<token>"`, then close and reopen the shell. |
| Windows CMD | `setx ONA_TOKEN "<token>"`, then close and reopen the shell. |
| Per-session only | `export ONA_TOKEN=<token>` in the current shell — token is gone when the shell closes. |
| OS keychain | macOS: `security add-generic-password -a $USER -s ONA_TOKEN -w '<token>'` then a wrapper script that reads it. |

The skill scripts read `os.environ["ONA_TOKEN"]` only.

## Verify the token

```bash
python scripts/whoami.py
```

A valid token prints the authenticated identity JSON. An invalid or missing token fails with a pointer back to https://app.ona.com/settings/personal-access-tokens.

## Rotate or revoke

- Rotate: create the new token, update `ONA_TOKEN`, run `whoami.py` to confirm, then revoke the old token at https://app.ona.com/settings/personal-access-tokens.
- Revoke (suspected leak): open the same URL, locate the token by description, click **Revoke**. The token stops working within seconds. Audit logs at https://app.ona.com record every API call by token ID, so you can trace what the leaked token did.

## Scope notes

- Tokens cannot be scoped to a subset of the user's permissions — they always inherit the full account.
- The access-level choice (read-only vs. read & write) is fixed at creation. To change levels, revoke and recreate.
- Service-to-service work that must outlive the user account should use a runner-scoped token (see `gitpod.v1.RunnerService/CreateRunnerToken`) rather than a user PAT.
