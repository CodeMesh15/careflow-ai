"""Issue a short-lived CareFlow access token for local gateway testing."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from security import Actor, ROLES, create_access_token, validate_security_configuration


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--actor", required=True)
    parser.add_argument("--role", required=True, choices=sorted(ROLES))
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--expires-in", type=int, default=3600)
    args = parser.parse_args()
    validate_security_configuration()
    if args.expires_in < 60 or args.expires_in > 86400:
        parser.error("--expires-in must be between 60 and 86400 seconds")
    print(create_access_token(Actor(args.actor, args.role, args.tenant), args.expires_in))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
