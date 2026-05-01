#!/usr/bin/env python3
"""List Ona prebuilds for a project.

Usage: list_prebuilds.py [--project-id ID] [--class-id ID] [--json]

Prebuilds are pre-warmed environment snapshots that cut env startup time
from ~80 s to ~10 s. They are produced by CreatePrebuild and consumed
implicitly by CreateEnvironment when a matching prebuild exists.
"""

from __future__ import annotations

import argparse
import json
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="List Ona prebuilds.")
    parser.add_argument("--project-id", help="Filter to a specific project")
    parser.add_argument("--class-id", help="Filter to a specific environment class")
    parser.add_argument("--json", action="store_true", help="Print raw JSON only")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.list_prebuilds(
            project_id=args.project_id, environment_class=args.class_id
        )
    except OnaError as e:
        die(str(e))

    if args.json:
        json.dump(resp, sys.stdout, indent=2)
        print()
        return

    pbs = resp.get("prebuilds") or []
    if not pbs:
        print("(no prebuilds)")
        return

    print(f"{'ID':<38}  {'Phase':<24}  {'Project':<38}  Ref")
    print("-" * 120)
    for pb in pbs:
        pid = pb.get("id", "?")
        phase = pb.get("status", {}).get("phase", "?")
        proj = pb.get("projectId", "?")
        ref = pb.get("ref") or pb.get("commitRef") or ""
        print(f"{pid:<38}  {phase:<24}  {proj:<38}  {ref}")


if __name__ == "__main__":
    main()
