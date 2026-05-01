#!/usr/bin/env python3
"""Stop a running Ona environment without deleting it.

Usage: stop_environment.py <env-id>
"""

from __future__ import annotations

import argparse

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Stop a running Ona environment.")
    parser.add_argument("env_id", help="Environment ID")
    args = parser.parse_args()

    client = get_client()
    try:
        client.stop_environment(args.env_id)
    except OnaError as e:
        die(str(e))
    print(f"StopEnvironment requested for {args.env_id}.")


if __name__ == "__main__":
    main()
