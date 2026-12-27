"""python -m app --help"""
import argparse
import json
import logging
import os
from pathlib import Path
import signal
from threading import Event
import time

from app.bootstrap import resources
from app.core.config import Settings
from app.db.access import issue, revoke, authenticate
from app.db.database import Database
from app.db.schema import migrate


def main():
    parser = argparse.ArgumentParser(description="RAG service management")
    actions = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "migrate", "worker", "once", "purge", "openapi"):
        actions.add_parser(name)
    create = actions.add_parser("issue")
    create.add_argument("--tenant", required=True)
    create.add_argument("--role", choices=["admin", "reader"], default="reader")
    create.add_argument("--group", action="append", default=[])
    actions.add_parser("revoke").add_argument("key_id")
    args = parser.parse_args()
    if args.command == "openapi":
        from app.main import create_app
        print(json.dumps(create_app(Settings(_env_file=None, docs=True)).openapi(),
                         ensure_ascii=False, indent=2))
        return
    cfg = Settings()
    logging.basicConfig(level=cfg.log_level, format="%(message)s")
    db = Database(cfg)
    if args.command in {"migrate", "init"}:
        migrate(db)
        if args.command == "init":
            if db.pg:
                raise SystemExit("Use migrate and issue for PostgreSQL. No key created.")
            key = db.path.parent / "admin.key"
            if key.exists():
                principal = authenticate(db, key.read_text(encoding="utf-8").strip())
                print(f"Existing key ID {principal.key_id}")
            else:
                fd = os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    key_id, token = issue(db, "demo", "admin", [])
                    f.write(token)
                print(f"Local key ID {key_id}")
            print(f"Private key file: {key}. Never commit this file.")
        return
    db.check()
    if args.command == "issue":
        key_id, secret = issue(db, args.tenant, args.role, args.group)
        print(json.dumps({"key_id": key_id, "token": secret}))
    elif args.command == "revoke":
        if not revoke(db, args.key_id):
            raise SystemExit("Unknown key ID")
    elif args.command == "purge":
        with db.session(write=True) as s:
            for table in ("threads", "preferences"):
                s.execute(f"DELETE FROM {table} WHERE expires<=?", (time.time(),))
            s.execute("DELETE FROM responses WHERE created<?", (time.time()-30*86400,))
    else:
        stop = Event()
        signal.signal(signal.SIGINT, lambda *_: stop.set())
        signal.signal(signal.SIGTERM, lambda *_: stop.set())
        with resources(cfg) as rt:
            if args.command == "once":
                print("processed" if rt.worker.once() else "idle")
            else:
                rt.worker.run(stop)


if __name__ == "__main__":
    main()
