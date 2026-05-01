#!/usr/bin/env python3
"""List Ona environments visible to the current PAT.

Usage: list_environments.py [--organization-id ID] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="List Ona environments.")
    parser.add_argument("--organization-id", help="Filter to a specific org")
    parser.add_argument("--json", action="store_true", help="Print raw JSON only")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.list_environments(organization_id=args.organization_id)
    except OnaError as e:
        die(str(e))

    if args.json:
        json.dump(resp, sys.stdout, indent=2)
        print()
        return

    envs = resp.get("environments") or []
    if not envs:
        print("(no environments)")
        return

    print(f"{'ID':<38}  {'Phase':<32}  Name")
    print("-" * 90)
    for env in envs:
        env_id = env.get("id", "?")
        phase = (env.get("status") or {}).get("phase", "?")
        name = (env.get("metadata") or {}).get("name") or "(unnamed)"
        print(f"{env_id:<38}  {phase:<32}  {name}")


if __name__ == "__main__":
    main()
