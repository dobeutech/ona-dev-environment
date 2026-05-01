#!/usr/bin/env python3
"""Create a prebuild for a project + environment-class pair.

Usage: create_prebuild.py <project-id> <environment-class-id> [--ref REF]

Run this once per (project, class) you want fast-start, or as a CI step on
every push to main. New environments created from the same project + class
within ~1h pick up the prebuild automatically and skip the build step.
"""

from __future__ import annotations

import argparse

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an Ona prebuild.")
    parser.add_argument("project_id", help="Project ID (uuid)")
    parser.add_argument("environment_class", help="Environment class ID (uuid)")
    parser.add_argument("--ref", help="Git ref (branch, tag, or SHA). Default: project default.")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.create_prebuild(args.project_id, args.environment_class, ref=args.ref)
    except OnaError as e:
        die(str(e))
    pb = resp.get("prebuild") or {}
    pid = pb.get("id") or "?"
    print(f"Prebuild requested: {pid}")
    print("Watch progress with: list_prebuilds.py --project-id", args.project_id)


if __name__ == "__main__":
    main()
