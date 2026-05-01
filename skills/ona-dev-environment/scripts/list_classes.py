#!/usr/bin/env python3
"""List Ona environment (machine) classes available to the current PAT.

Usage: list_classes.py [--runner-id ID] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="List available Ona environment classes.")
    parser.add_argument("--runner-id", help="Filter to a specific runner")
    parser.add_argument("--json", action="store_true", help="Print raw JSON only")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.list_environment_classes(runner_id=args.runner_id)
    except OnaError as e:
        die(str(e))

    if args.json:
        json.dump(resp, sys.stdout, indent=2)
        print()
        return

    classes = resp.get("environmentClasses") or resp.get("classes") or []
    if not classes:
        print("(no environment classes available — check your runners)")
        return

    print(f"{'ID':<40}  {'Display name':<30}  Runner")
    print("-" * 90)
    for cls in classes:
        cid = cls.get("id") or cls.get("classId") or "?"
        label = cls.get("displayName") or cls.get("name") or "(unnamed)"
        runner = cls.get("runnerId") or "?"
        print(f"{cid:<40}  {label:<30}  {runner}")


if __name__ == "__main__":
    main()
