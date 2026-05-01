#!/usr/bin/env python3
"""Permanently delete an Ona environment.

Usage: delete_environment.py <env-id> [--force]

Without --force, prompts on stdin for explicit "yes" confirmation.
"""

from __future__ import annotations

import argparse
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Delete an Ona environment (irreversible).")
    parser.add_argument("env_id", help="Environment ID")
    parser.add_argument("--force", action="store_true", help="Skip the confirmation prompt")
    args = parser.parse_args()

    if not args.force:
        sys.stderr.write(
            f"DeleteEnvironment is irreversible. Type 'yes' to delete {args.env_id}: "
        )
        sys.stderr.flush()
        confirm = sys.stdin.readline().strip().lower()
        if confirm != "yes":
            print("Aborted.", file=sys.stderr)
            sys.exit(1)

    client = get_client()
    try:
        client.delete_environment(args.env_id, force=True)
    except OnaError as e:
        die(str(e))
    print(f"DeleteEnvironment requested for {args.env_id}.")


if __name__ == "__main__":
    main()
