#!/usr/bin/env python3
"""Stop or delete idle Ona environments.

Usage:
    cleanup_idle_envs.py [--idle-hours N] [--action stop|delete] [--dry-run]
                         [--organization-id ID] [--include-no-signal]

Walks every environment visible to the PAT, finds those whose
status.activitySignal.timestamp is older than --idle-hours (default 24),
and either stops them (default) or deletes them outright. Use as the
recurring cleanup pass behind a Cowork scheduled task.

Exit codes: 0 success (any cleanup actions performed), 0 success with no
idle envs, 1 partial failure.

Designed to be safe by default:
  • Skips environments already in non-RUNNING phases.
  • Skips environments with no activity signal at all (interpret as
    very-recently-created) unless --include-no-signal is passed.
  • --dry-run prints what it would do and changes nothing.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from typing import Optional

from ona_client import OnaError, die, get_client


def parse_iso(ts: str) -> Optional[dt.datetime]:
    if not ts:
        return None
    # Strip trailing Z, normalise to offset-aware UTC
    s = ts.replace("Z", "+00:00")
    try:
        return dt.datetime.fromisoformat(s)
    except ValueError:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Stop or delete idle Ona environments.")
    parser.add_argument("--idle-hours", type=float, default=24.0, help="Threshold in hours (default 24)")
    parser.add_argument(
        "--action", choices=("stop", "delete"), default="stop",
        help="What to do with idle envs (default: stop).",
    )
    parser.add_argument(
        "--include-no-signal", action="store_true",
        help="Also act on envs missing an activity signal (default: skip)",
    )
    parser.add_argument("--organization-id", help="Limit to a specific org")
    parser.add_argument("--dry-run", action="store_true", help="Print but do not act")
    args = parser.parse_args()

    client = get_client()
    try:
        resp = client.list_environments(organization_id=args.organization_id)
    except OnaError as e:
        die(str(e))
    envs = resp.get("environments") or []

    now = dt.datetime.now(dt.timezone.utc)
    threshold = now - dt.timedelta(hours=args.idle_hours)

    candidates, kept, errors = [], 0, 0
    for env in envs:
        env_id = env.get("id", "?")
        meta = env.get("metadata", {}) or {}
        status = env.get("status", {}) or {}
        phase = status.get("phase", "")
        name = meta.get("name") or "(unnamed)"

        if phase != "ENVIRONMENT_PHASE_RUNNING":
            continue
        signal = status.get("activitySignal", {}) or {}
        ts = parse_iso(signal.get("timestamp", ""))
        if ts is None:
            if args.include_no_signal:
                candidates.append((env_id, name, "no signal"))
            else:
                kept += 1
                print(f"  keep   {env_id}  {name}  (no activity signal — pass --include-no-signal to act)")
            continue
        if ts < threshold:
            age_h = (now - ts).total_seconds() / 3600
            candidates.append((env_id, name, f"idle {age_h:.1f}h"))
        else:
            kept += 1
            age_h = (now - ts).total_seconds() / 3600
            print(f"  keep   {env_id}  {name}  (active {age_h:.1f}h ago)")

    print()
    print(f"Found {len(candidates)} idle env(s); {kept} active env(s) kept.")
    if not candidates:
        sys.exit(0)

    for env_id, name, reason in candidates:
        verb = "DELETE" if args.action == "delete" else "STOP"
        prefix = "[dry-run] " if args.dry_run else ""
        print(f"  {prefix}{verb}  {env_id}  {name}  ({reason})")
        if args.dry_run:
            continue
        try:
            if args.action == "delete":
                client.delete_environment(env_id, force=True)
            else:
                client.stop_environment(env_id)
        except OnaError as e:
            errors += 1
            print(f"    error: {e}", file=sys.stderr)

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
