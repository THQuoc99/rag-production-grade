"""One short transaction per unit of work. No DB connection is held during inference."""
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import json
import math
import sqlite3
import struct

from app.core.config import Settings


def encode_vector(vector: list[float], postgres: bool):
    if postgres:
        return json.dumps(vector, separators=(",", ":"), allow_nan=False)
    return struct.pack(f"<{len(vector)}f", *vector)


def dot(a: bytes, b: bytes) -> float:
    if len(a) != len(b):
        raise ValueError("embedding profile mismatch")
    fmt = f"<{len(a) // 4}f"
    return math.sumprod(struct.unpack(fmt, a), struct.unpack(fmt, b))


class Session:
    def __init__(self, conn, pg: bool, scoped=False):
        self.scoped = pg and scoped
        self.conn, self.pg = conn, pg

    def execute(self, sql, params=()):
        # All queries in this repository use ? for parameters only.
        return self.conn.execute(sql.replace("?", "%s") if self.pg else sql, tuple(params))

    def one(self, sql, params=()):
        return self.execute(sql, params).fetchone()

    def all(self, sql, params=()):
        return self.execute(sql, params).fetchall()

    @property
    def lock(self):
        return " FOR UPDATE" if self.pg else ""


class Database:
    def __init__(self, cfg: Settings):
        self.cfg = cfg
        self.url = cfg.database.get_secret_value()
        self.pg = self.url.startswith(("postgresql://", "postgres://"))
        if not self.pg:
            if not self.url.startswith("sqlite:///") or self.url.endswith(":memory:"):
                raise ValueError("Use a file-backed sqlite:/// path or postgresql:// URL")
            self.path = Path(self.url[len("sqlite:///"):]).expanduser()
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self):
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            return psycopg.connect(self.url, row_factory=dict_row, connect_timeout=5)
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.create_function("vec_dot", 2, dot, deterministic=True)
        return conn

    @contextmanager
    def session(self, *, write=False) -> Iterator[Session]:
        conn = self.connect()
        try:
            if self.pg:
                if not write:
                    conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '15s'")
            else:
                conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield Session(conn, self.pg, self.cfg.pg_read_role)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def check(self):
        with self.session() as s:
            row = s.one("SELECT version, profile FROM schema_meta WHERE id=1")
            if not row or row["version"] != 1 or row["profile"] != self.cfg.profile:
                raise RuntimeError("Schema/embedding profile mismatch. Migrate or rebuild in a new database.")
