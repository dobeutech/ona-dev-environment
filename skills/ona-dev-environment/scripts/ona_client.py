"""Shared Ona (Gitpod) Connect-RPC client.

Uses only the Python 3 standard library — no pip install required.

Auth: reads bearer token from the ONA_TOKEN env var. ONA_HOST overrides the
default app.gitpod.io control plane. The host is unchanged after the
Gitpod → Ona rebrand; app.ona.com is also accepted by the same backend.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


DEFAULT_HOST = "https://app.gitpod.io"
USER_AGENT = "cowork-ona-skill/1.1"


class OnaError(Exception):
    """Raised for any non-2xx response or transport failure."""

    def __init__(self, message: str, status: Optional[int] = None, body: Optional[str] = None):
        super().__init__(message)
        self.status = status
        self.body = body


class OnaClient:
    """Thin wrapper around Ona's Connect-RPC HTTP+JSON transport."""

    def __init__(self, token: Optional[str] = None, host: Optional[str] = None):
        self.token = token or os.environ.get("ONA_TOKEN", "").strip()
        if not self.token:
            raise OnaError(
                "ONA_TOKEN is not set. Create a PAT at "
                "https://app.ona.com/settings/personal-access-tokens "
                "and export ONA_TOKEN=<token> before running."
            )
        self.host = (host or os.environ.get("ONA_HOST") or DEFAULT_HOST).rstrip("/")

    # -- Low-level RPC ---------------------------------------------------

    def call(self, service: str, method: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.host}/api/{service}/{method}"
        payload = json.dumps(body if body is not None else {}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8") or "{}"
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            hint = ""
            if e.code == 401:
                hint = " (token invalid or expired — re-issue at https://app.ona.com/settings/personal-access-tokens)"
            elif e.code == 403:
                hint = " (token may be read-only; this operation needs Read & Write)"
            raise OnaError(
                f"HTTP {e.code} from {service}/{method}{hint}: {err_body[:500]}",
                status=e.code,
                body=err_body,
            )
        except urllib.error.URLError as e:
            raise OnaError(f"Network error calling {service}/{method}: {e}")

    # -- Identity --------------------------------------------------------

    def whoami(self) -> Dict[str, Any]:
        return self.call("gitpod.v1.IdentityService", "GetAuthenticatedIdentity")

    # -- Environments ----------------------------------------------------

    def list_environment_classes(self, runner_id: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if runner_id:
            body["filter"] = {"runnerIds": [runner_id]}
        return self.call("gitpod.v1.EnvironmentService", "ListEnvironmentClasses", body)

    def create_environment(self, spec: Dict[str, Any], name: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {"spec": spec}
        if name:
            body["name"] = name
        return self.call("gitpod.v1.EnvironmentService", "CreateEnvironment", body)

    def create_environment_from_project(
        self, project_id: str, name: Optional[str] = None, spec_overrides: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {"projectId": project_id}
        if name:
            body["name"] = name
        if spec_overrides:
            body["spec"] = spec_overrides
        return self.call("gitpod.v1.EnvironmentService", "CreateEnvironmentFromProject", body)

    def get_environment(self, env_id: str) -> Dict[str, Any]:
        return self.call(
            "gitpod.v1.EnvironmentService", "GetEnvironment", {"environmentId": env_id}
        )

    def list_environments(self, organization_id: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if organization_id:
            body["organizationId"] = organization_id
        return self.call("gitpod.v1.EnvironmentService", "ListEnvironments", body)

    def start_environment(self, env_id: str) -> Dict[str, Any]:
        return self.call(
            "gitpod.v1.EnvironmentService", "StartEnvironment", {"environmentId": env_id}
        )

    def stop_environment(self, env_id: str) -> Dict[str, Any]:
        return self.call(
            "gitpod.v1.EnvironmentService", "StopEnvironment", {"environmentId": env_id}
        )

    def delete_environment(self, env_id: str, force: bool = False) -> Dict[str, Any]:
        return self.call(
            "gitpod.v1.EnvironmentService",
            "DeleteEnvironment",
            {"environmentId": env_id, "force": bool(force)},
        )

    # -- Projects --------------------------------------------------------

    def list_projects(self, organization_id: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if organization_id:
            body["organizationId"] = organization_id
        return self.call("gitpod.v1.ProjectService", "ListProjects", body)

    def get_project(self, project_id: str) -> Dict[str, Any]:
        return self.call(
            "gitpod.v1.ProjectService", "GetProject", {"projectId": project_id}
        )

    # -- Prebuilds -------------------------------------------------------

    def list_prebuilds(self, project_id: Optional[str] = None, environment_class: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if project_id or environment_class:
            body["filter"] = {}
            if project_id:
                body["filter"]["projectIds"] = [project_id]
            if environment_class:
                body["filter"]["environmentClasses"] = [environment_class]
        return self.call("gitpod.v1.PrebuildService", "ListPrebuilds", body)

    def create_prebuild(self, project_id: str, environment_class: str, ref: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "projectId": project_id,
            "environmentClass": environment_class,
        }
        if ref:
            body["ref"] = ref
        return self.call("gitpod.v1.PrebuildService", "CreatePrebuild", body)

    def delete_prebuild(self, prebuild_id: str) -> Dict[str, Any]:
        return self.call(
            "gitpod.v1.PrebuildService", "DeletePrebuild", {"prebuildId": prebuild_id}
        )


# -- ona CLI fallback ----------------------------------------------------


def find_ona_cli() -> Optional[str]:
    """Locate the `ona` binary on PATH, return None if absent."""
    return shutil.which("ona")


def run_ona_cli(args: List[str], check: bool = True) -> subprocess.CompletedProcess:
    """Invoke the local `ona` CLI; raises OnaError if not installed.

    The CLI handles its own auth via `ona login --token` or ONA_TOKEN env var
    (same env var this client reads). Useful for richer terminal UX, native
    SSH config setup, and operations the API does not yet expose.
    """
    binary = find_ona_cli()
    if not binary:
        raise OnaError(
            "ona CLI is not installed. Install from https://ona.com/docs/ona/integrations/cli "
            "or use the Python client functions instead."
        )
    return subprocess.run(
        [binary] + args, capture_output=True, text=True, check=check
    )


# -- Helpers shared by the CLI scripts -----------------------------------


def die(msg: str, code: int = 1) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def get_client() -> OnaClient:
    try:
        return OnaClient()
    except OnaError as e:
        die(str(e), code=2)
