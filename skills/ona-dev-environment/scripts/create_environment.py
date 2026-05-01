#!/usr/bin/env python3
"""Create an Ona dev environment from a Git repository URL.

Usage:
    create_environment.py <git-url> [--class-id ID] [--branch BRANCH]
                          [--port PORT[:NAME]] [--timeout 7200s]
                          [--name NAME] [--no-wait]

Reads ONA_TOKEN from the environment. Polls until the environment reaches
ENVIRONMENT_PHASE_RUNNING (or fails) unless --no-wait is set.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from typing import Any, Dict, List, Optional

from ona_client import OnaError, die, get_client


POLL_INTERVAL_S = 5
POLL_TIMEOUT_S = 600  # 10 minutes


def parse_port(spec: str) -> Dict[str, Any]:
    """Parse `3000` or `3000:Web App` into a port spec object."""
    m = re.match(r"^(\d{1,5})(?::(.+))?$", spec.strip())
    if not m:
        raise ValueError(f"invalid --port value: {spec!r} (use NUMBER or NUMBER:NAME)")
    number = int(m.group(1))
    if not (1 <= number <= 65535):
        raise ValueError(f"port out of range: {number}")
    out: Dict[str, Any] = {"port": number, "admission": "ADMISSION_LEVEL_OWNER_ONLY"}
    if m.group(2):
        out["name"] = m.group(2).strip()
    return out


def pick_default_class(client) -> str:
    resp = client.list_environment_classes()
    classes = resp.get("environmentClasses") or resp.get("classes") or []
    if not classes:
        die(
            "No environment classes available. Pick a class ID from "
            "https://app.ona.com/settings/runners and pass --class-id <id>."
        )
    cls = classes[0]
    cid = cls.get("id") or cls.get("classId")
    if not cid:
        die(f"Could not read class ID from response: {cls!r}")
    label = cls.get("displayName") or cls.get("name") or cid
    print(f"Using default environment class: {label} ({cid})", file=sys.stderr)
    return cid


def build_spec(args, class_id: str) -> Dict[str, Any]:
    initializer_spec: Dict[str, Any]
    if args.branch:
        initializer_spec = {
            "git": {
                "remoteUri": args.git_url,
                "cloneTarget": args.branch,
                "targetMode": "CLONE_TARGET_MODE_REMOTE_BRANCH",
            }
        }
    else:
        initializer_spec = {"contextUrl": {"url": args.git_url}}

    spec: Dict[str, Any] = {
        "machine": {"class": class_id},
        "content": {"initializer": {"specs": [initializer_spec]}},
    }
    if args.timeout:
        spec["timeout"] = {"disconnected": args.timeout}
    if args.port:
        spec["ports"] = [parse_port(p) for p in args.port]
    return spec


def poll_until_running(client, env_id: str) -> Dict[str, Any]:
    start = time.time()
    last_phase = None
    print(f"Polling environment {env_id} (timeout {POLL_TIMEOUT_S}s)...", file=sys.stderr)
    while True:
        if time.time() - start > POLL_TIMEOUT_S:
            die(f"Environment {env_id} did not reach RUNNING within {POLL_TIMEOUT_S}s.")
        try:
            env = client.get_environment(env_id).get("environment", {})
        except OnaError as e:
            die(f"GetEnvironment failed: {e}")
        phase = env.get("status", {}).get("phase", "ENVIRONMENT_PHASE_UNSPECIFIED")
        if phase != last_phase:
            elapsed = int(time.time() - start)
            print(f"  [{elapsed:>3}s] {phase}", file=sys.stderr)
            last_phase = phase
        if phase == "ENVIRONMENT_PHASE_RUNNING":
            return env
        if phase in ("ENVIRONMENT_PHASE_STOPPED", "ENVIRONMENT_PHASE_DELETED"):
            failure = env.get("status", {}).get("failureMessage") or []
            die(f"Environment terminated in phase {phase}. Failure: {failure}")
        time.sleep(POLL_INTERVAL_S)


def print_running(env: Dict[str, Any]) -> None:
    env_id = env.get("id", "?")
    urls = env.get("status", {}).get("environmentUrls", {}) or {}
    editor = urls.get("ops") or urls.get("logs") or ""
    ssh = (urls.get("ssh") or {}).get("url") or ""
    ports = urls.get("ports") or []
    logs = urls.get("logs") or ""
    print(f"Environment ID: {env_id}")
    if editor:
        print(f"Editor:  {editor}")
    if ssh:
        print(f"SSH:     {ssh}")
    if logs:
        print(f"Logs:    {logs}")
    for p in ports:
        print(f"Port {p.get('port')}: {p.get('url')}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create and start an Ona dev environment.")
    parser.add_argument("git_url", help="Git repository URL (HTTPS clone URL)")
    parser.add_argument("--class-id", help="Environment class ID (default: first available)")
    parser.add_argument("--branch", help="Branch to check out (default: repo HEAD)")
    parser.add_argument(
        "--port",
        action="append",
        default=[],
        help="Expose port; format NUMBER or NUMBER:NAME. May be passed multiple times.",
    )
    parser.add_argument(
        "--timeout",
        help="Inactivity timeout (e.g. 7200s, 0s to disable, min 1800s).",
    )
    parser.add_argument("--name", help="Human-readable environment name.")
    parser.add_argument(
        "--no-wait",
        action="store_true",
        help="Print the environment ID immediately and exit (don't poll).",
    )
    args = parser.parse_args()

    client = get_client()

    class_id = args.class_id or pick_default_class(client)
    spec = build_spec(args, class_id)

    try:
        resp = client.create_environment(spec, name=args.name)
    except OnaError as e:
        die(str(e))
    env = resp.get("environment", {})
    env_id = env.get("id")
    if not env_id:
        die(f"CreateEnvironment returned no environment id: {resp!r}")

    if args.no_wait:
        print(env_id)
        return

    final = poll_until_running(client, env_id)
    print_running(final)


if __name__ == "__main__":
    main()
