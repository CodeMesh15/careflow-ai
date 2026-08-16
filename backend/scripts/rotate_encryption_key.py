"""Rewrap one tenant's audit data keys under a new local master key."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from persistence.database import session_scope
from services.audit_log import verify_audit_chain
from services.key_management import LocalAesKeyProvider
from services.key_rotation import rewrap_audit_keys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--old-key-id", required=True)
    parser.add_argument("--new-key-id", required=True)
    args = parser.parse_args()
    if args.old_key_id == args.new_key_id:
        parser.error("The new key id must differ from the old key id.")

    old_key = os.getenv("OLD_ENCRYPTION_MASTER_KEY_B64", "")
    new_key = os.getenv("NEW_ENCRYPTION_MASTER_KEY_B64", "")
    if not old_key or not new_key:
        parser.error("OLD_ENCRYPTION_MASTER_KEY_B64 and NEW_ENCRYPTION_MASTER_KEY_B64 are required")
    old_provider = LocalAesKeyProvider.from_base64(old_key, args.old_key_id)
    new_provider = LocalAesKeyProvider.from_base64(new_key, args.new_key_id)
    with session_scope() as session:
        result = rewrap_audit_keys(
            session,
            tenant_id=args.tenant,
            old_provider=old_provider,
            new_provider=new_provider,
        )
        verification = verify_audit_chain(session, args.tenant, key_provider=new_provider)
        if not verification["valid"]:
            raise RuntimeError(f"Post-rotation audit verification failed: {verification['failures']}")
    print(f"Rotated {result['rotated_events']} events for {args.tenant} to {args.new_key_id}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
