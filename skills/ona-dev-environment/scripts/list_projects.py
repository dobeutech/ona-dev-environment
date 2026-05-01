#!/usr/bin/env python3
"""List Ona projects visible to the current PAT.

Usage: list_projects.py [--organization-id ID] [--json]

Projects are reusable repo+devcontainer recipes that an org admin defines
once. Use them with create_from_project.py to skip per-call spec building.
"""

from __future__ import annotations

import argparse
import json
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="List Ona projects.")
    parser.add_argument("--organization-id", help="Filter to a specific org")
    parser.add_argument("--json", action="store_true", help="Print raw JSON only")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.list_projects(organization_id=args.organization_id)
    except OnaError as e:
        die(str(e))

    if args.json:
        json.dump(resp, sys.stdout, indent=2)
        print()
        return

    projects = resp.get("projects") or []
    if not projects:
        print("(no projects — create one at https://app.ona.com/projects)")
        return

    print(f"{'ID':<38}  {'Name':<28}  Repo")
    print("-" * 90)
    for p in projects:
        pid = p.get("id", "?")
        name = p.get("metadata", {}).get("name") or p.get("name") or "(unnamed)"
        repo = p.get("initializer", {}).get("specs", [{}])[0].get("contextUrl", {}).get("url", "")
        if not repo:
            repo = p.get("metadata", {}).get("originalContextUrl") or ""
        print(f"{pid:<38}  {name:<28}  {repo}")


if __name__ == "__main__":
    main()
