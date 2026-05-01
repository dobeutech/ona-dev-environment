#!/usr/bin/env python3
"""Print full status JSON + URLs for an Ona environment.

Usage: get_environment.py <env-id>
"""

from __future__ import annotations

import argparse
import json
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Get an Ona environment's status.")
    parser.add_argument("env_id", help="Environment ID")
    parser.add_argument("--json", action="store_true", help="Print raw JSON only")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.get_environment(args.env_id)
    except OnaError as e:
        die(str(e))

    if args.json:
        json.dump(resp, sys.stdout, indent=2)
        print()
        return

    env = resp.get("environment", {})
    meta = env.get("metadata", {}) or {}
    status = env.get("status", {}) or {}
    urls = status.get("environmentUrls", {}) or {}

    print(f"ID:       {env.get('id', '?')}")
    print(f"Name:     {meta.get('name') or '(unnamed)'}")
    print(f"Org:      {meta.get('organizationId', '?')}")
    print(f"Created:  {meta.get('createdAt', '?')}")
    print(f"Phase:    {status.get('phase', '?')}")
    if status.get("failureMessage"):
        print(f"Failure:  {status['failureMessage']}")
    if urls.get("ops"):
        print(f"Editor:   {urls['ops']}")
    if urls.get("logs"):
        print(f"Logs:     {urls['logs']}")
    ssh = (urls.get("ssh") or {}).get("url")
    if ssh:
        print(f"SSH:      {ssh}")
    for p in urls.get("ports") or []:
        print(f"Port {p.get('port')}: {p.get('url')}")


if __name__ == "__main__":
    main()
