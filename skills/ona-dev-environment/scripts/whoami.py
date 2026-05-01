#!/usr/bin/env python3
"""Verify the PAT and print the authenticated identity.

Usage: whoami.py
"""

from __future__ import annotations

import json
import sys

from ona_client import OnaError, die, get_client


def main() -> None:
    client = get_client()
    try:
        resp = client.whoami()
    except OnaError as e:
        die(str(e))
    json.dump(resp, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
