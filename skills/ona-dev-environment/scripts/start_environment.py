#!/usr/bin/env python3
"""Start (resume) a stopped Ona environment.

Usage: start_environment.py <env-id>
"""

from __future__ import annotations

import argparse

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Start a stopped Ona environment.")
    parser.add_argument("env_id", help="Environment ID")
    args = parser.parse_args()

    client = get_client()
    try:
        client.start_environment(args.env_id)
    except OnaError as e:
        die(str(e))
    print(f"StartEnvironment requested for {args.env_id}.")
    print("Run get_environment.py to watch the phase transition to ENVIRONMENT_PHASE_RUNNING.")


if __name__ == "__main__":
    main()
