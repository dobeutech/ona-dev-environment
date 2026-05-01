#!/usr/bin/env python3
"""Create an Ona environment from an existing Project (skip per-call spec).

Usage: create_from_project.py <project-id> [--name NAME] [--no-wait]

Projects bundle a Git remote, devcontainer config, default machine class,
and secrets so the create call collapses to a single ID. Set up projects
once at https://app.ona.com/projects and reference them here.
"""

from __future__ import annotations

import argparse
import sys
import time

from ona_client import OnaError, die, get_client

# Reuse the running-loop helpers from create_environment.py
sys.path.insert(0, sys.path[0])
from create_environment import poll_until_running, print_running  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an Ona env from a Project ID.")
    parser.add_argument("project_id", help="Project ID (uuid) — see list_projects.py")
    parser.add_argument("--name", help="Human-readable environment name.")
    parser.add_argument(
        "--no-wait", action="store_true",
        help="Print the environment ID immediately and exit (don't poll).",
    )
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.create_environment_from_project(args.project_id, name=args.name)
    except OnaError as e:
        die(str(e))
    env = resp.get("environment", {})
    env_id = env.get("id")
    if not env_id:
        die(f"CreateEnvironmentFromProject returned no env id: {resp!r}")

    if args.no_wait:
        print(env_id)
        return

    final = poll_until_running(client, env_id)
    print_running(final)


if __name__ == "__main__":
    main()
