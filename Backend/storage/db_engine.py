"""Campus Pulse — one database layer for SQLite and PostgreSQL.

The app was written against SQLite, and every service opens its database with
a *path* (one file per institution). This module keeps that interface:

    conn = db_engine.connect(path)

* With no ``DATABASE_URL`` (or a non-Postgres one) it returns a normal
  ``sqlite3`` connection, so local development and the test suite work as before.
* With ``DATABASE_URL=postgresql://...`` it returns a PostgreSQL connection
  that behaves like a ``sqlite3`` connection:

  - each database path maps to its own **schema** (schema-per-tenant), so
    institutions stay isolated exactly as they were with one file each;
  - SQLite SQL is translated to PostgreSQL (``?`` placeholders,
    ``INSERT OR IGNORE``, case-insensitive ``LIKE``, column types, integer casts,
    two-argument ``MAX``/``MIN``);
  - the SQLite date functions the app uses (``julianday``, ``date``,
    ``datetime``, ``strftime``) are provided as ``cp_*`` SQL functions;
  - rows can be read by index or by column name, like ``sqlite3.Row``;
  - database errors are re-raised as ``sqlite3.OperationalError`` /
    ``sqlite3.IntegrityError`` so existing ``except`` blocks keep working.
"""

from __future__ import annotations

import datetime as _dt
import decimal
import functools
import logging
import os
import re
import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BACKEND_DIR / "storage"


# Engine selection


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "").strip()


def is_postgres() -> bool:
    return database_url().startswith(("postgres://", "postgresql://"))


def engine_name() -> str:
    return "postgresql" if is_postgres() else "sqlite"


def schema_for_path(path: Any) -> str:
    """Map a SQLite file path to a stable PostgreSQL schema name.

    Paths under ``Backend/storage`` keep a readable name that does not depend
    on where the app is deployed (``storage/campus_pulse.db`` -> ``campus_pulse``,
    ``storage/institutes/INST_TIT.db`` -> ``institutes__inst_tit``). Paths
    elsewhere (for example pytest temp folders) get a short hash so two
    ``test.db`` files in different folders never share a schema.
    """
    raw = str(path)
    p = Path(raw)
    try:
        resolved = p.resolve()
    except OSError:
        resolved = p
    # Key on the part after the last "storage" folder, so a path saved on another
    # machine (e.g. an absolute tenant path in the platform DB) maps to the same schema.
    lowered = [part.lower() for part in resolved.parts]
    if "storage" in lowered:
        idx = len(lowered) - 1 - lowered[::-1].index("storage")
        rel_parts = list(resolved.parts[idx + 1 :])
        rel_parts[-1] = Path(rel_parts[-1]).stem
        name = "__".join(rel_parts)
    else:
        import hashlib

        digest = hashlib.sha1(str(resolved).lower().encode()).hexdigest()[:10]
        name = f"{resolved.stem}_{digest}"
    name = re.sub(r"[^a-z0-9_]", "_", name.lower()).strip("_") or "main"
    if name[0].isdigit():
        name = "s_" + name
    return name[:63]


def connect(database: Any, *args: Any, **kwargs: Any):
    """Drop-in replacement for ``sqlite3.connect``."""
    if not is_postgres() or str(database) == ":memory:":
        return sqlite3.connect(database, *args, **kwargs)
    return PgConnection(schema_for_path(database))


def database_exists(path: Any) -> bool:
    """True if the database for ``path`` exists (file, or schema with tables)."""
    if not is_postgres():
        return os.path.exists(str(path))
    schema = schema_for_path(path)
    conn = _pool().getconn()
    try:
        conn.autocommit = True
        row = conn.execute(
            "SELECT 1 FROM information_schema.tables WHERE table_schema = %s LIMIT 1",
            (schema,),
        ).fetchone()
        return row is not None
    finally:
        _pool().putconn(conn)


def drop_database(path: Any) -> None:
    """Delete the database for ``path`` (used by tests and tenant clean-up)."""
    if not is_postgres():
        try:
            os.remove(str(path))
        except FileNotFoundError:
            pass
        return
    schema = schema_for_path(path)
    conn = _pool().getconn()
    try:
        conn.autocommit = True
        conn.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        _known_schemas.discard(schema)
    finally:
        _pool().putconn(conn)


# PostgreSQL connection pool and per-process setup

_pool_lock = threading.Lock()
_pool_obj = None
_known_schemas: set[str] = set()
_functions_ready = False


def _normalise_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    return url


def _pool():
    global _pool_obj
    if _pool_obj is None:
        with _pool_lock:
            if _pool_obj is None:
                from psycopg_pool import ConnectionPool

                _pool_obj = ConnectionPool(
                    _normalise_url(database_url()),
                    min_size=1,
                    max_size=int(os.environ.get("DB_POOL_MAX", "10")),
                    kwargs={"options": "-c TimeZone=UTC"},
                    configure=_configure_new_connection,
                    open=True,
                )
    return _pool_obj


def close_pool() -> None:
    """Close the pool (tests and shutdown)."""
    global _pool_obj
    with _pool_lock:
        if _pool_obj is not None:
            _pool_obj.close()
            _pool_obj = None
            _known_schemas.clear()


def _configure_new_connection(conn) -> None:
    from psycopg import ClientCursor

    conn.cursor_factory = ClientCursor
    _register_dumpers(conn)
    conn.autocommit = True
    _ensure_functions(conn)


def _ensure_functions(conn) -> None:
    global _functions_ready
    if _functions_ready:
        return
    with _pool_lock:
        if _functions_ready:
            return
        # Several processes may start at once; serialise the CREATE OR REPLACE.
        conn.execute("SELECT pg_advisory_lock(727001)")
        try:
            conn.execute(_COMPAT_FUNCTIONS_SQL)
        finally:
            conn.execute("SELECT pg_advisory_unlock(727001)")
        _functions_ready = True


def _register_dumpers(conn) -> None:
    """Send numbers as untyped literals, like SQLite's loose typing.

    ``WHERE text_col = 5`` or ``LIMIT '5'`` then work the same on both engines,
    because PostgreSQL infers the type from the column or clause.
    """
    from psycopg.adapt import Dumper

    class _UntypedNumber(Dumper):
        oid = 0

        def dump(self, obj):
            if isinstance(obj, bool):
                obj = int(obj)
            return str(obj).encode()

        def quote(self, obj):
            return b"'" + self.dump(obj) + b"'"

    for t in (int, float, bool, decimal.Decimal):
        conn.adapters.register_dumper(t, _UntypedNumber)


# SQLite date/time behaviour the app relies on, implemented in PL/pgSQL.
# Timestamps are stored as TEXT (ISO strings) exactly as in SQLite.
_COMPAT_FUNCTIONS_SQL = r"""
CREATE OR REPLACE FUNCTION public.cp_ts(v text, mods text[] DEFAULT '{}')
RETURNS timestamp LANGUAGE plpgsql STABLE AS $$
DECLARE
    ts timestamp;
    m text;
BEGIN
    IF v IS NULL OR btrim(v) = '' THEN
        RETURN NULL;
    END IF;
    IF lower(btrim(v)) = 'now' THEN
        ts := now() AT TIME ZONE 'UTC';
    ELSE
        BEGIN
            ts := (v::timestamptz) AT TIME ZONE 'UTC';
        EXCEPTION WHEN others THEN
            RETURN NULL;
        END;
    END IF;
    FOREACH m IN ARRAY COALESCE(mods, '{}') LOOP
        m := lower(btrim(m));
        IF m IS NULL OR m = '' OR m IN ('utc', 'localtime', 'subsec') THEN
            CONTINUE;
        ELSIF m = 'start of day' THEN
            ts := date_trunc('day', ts);
        ELSIF m = 'start of month' THEN
            ts := date_trunc('month', ts);
        ELSIF m = 'start of year' THEN
            ts := date_trunc('year', ts);
        ELSE
            BEGIN
                ts := ts + m::interval;
            EXCEPTION WHEN others THEN
                RETURN NULL;
            END;
        END IF;
    END LOOP;
    RETURN ts;
END $$;

CREATE OR REPLACE FUNCTION public.cp_julianday(v text, VARIADIC mods text[] DEFAULT '{}')
RETURNS double precision LANGUAGE sql STABLE AS $$
    SELECT extract(epoch FROM public.cp_ts(v, mods)) / 86400.0 + 2440587.5
$$;

CREATE OR REPLACE FUNCTION public.cp_datetime(v text, VARIADIC mods text[] DEFAULT '{}')
RETURNS text LANGUAGE sql STABLE AS $$
    SELECT to_char(public.cp_ts(v, mods), 'YYYY-MM-DD HH24:MI:SS')
$$;

CREATE OR REPLACE FUNCTION public.cp_date(v text, VARIADIC mods text[] DEFAULT '{}')
RETURNS text LANGUAGE sql STABLE AS $$
    SELECT to_char(public.cp_ts(v, mods), 'YYYY-MM-DD')
$$;

CREATE OR REPLACE FUNCTION public.cp_strftime(fmt text, v text, VARIADIC mods text[] DEFAULT '{}')
RETURNS text LANGUAGE plpgsql STABLE AS $$
DECLARE
    ts timestamp := public.cp_ts(v, mods);
    out text := '';
    i int := 1;
    c text;
    dow int;
    doy int;
BEGIN
    IF ts IS NULL OR fmt IS NULL THEN
        RETURN NULL;
    END IF;
    dow := extract(dow FROM ts)::int;
    doy := extract(doy FROM ts)::int;
    WHILE i <= length(fmt) LOOP
        c := substr(fmt, i, 1);
        IF c = '%' AND i < length(fmt) THEN
            i := i + 1;
            c := substr(fmt, i, 1);
            out := out || CASE c
                WHEN 'Y' THEN to_char(ts, 'YYYY')
                WHEN 'm' THEN to_char(ts, 'MM')
                WHEN 'd' THEN to_char(ts, 'DD')
                WHEN 'H' THEN to_char(ts, 'HH24')
                WHEN 'M' THEN to_char(ts, 'MI')
                WHEN 'S' THEN to_char(ts, 'SS')
                WHEN 'f' THEN to_char(ts, 'SS.MS')
                WHEN 'j' THEN lpad(doy::text, 3, '0')
                WHEN 'w' THEN dow::text
                WHEN 'W' THEN lpad(((doy - 1 + 7 - ((dow + 6) % 7)) / 7)::text, 2, '0')
                WHEN 's' THEN floor(extract(epoch FROM ts))::bigint::text
                WHEN '%' THEN '%'
                ELSE '%' || c
            END;
        ELSE
            out := out || c;
        END IF;
        i := i + 1;
    END LOOP;
    RETURN out;
END $$;

CREATE OR REPLACE FUNCTION public.randomblob(n integer)
RETURNS bytea LANGUAGE sql VOLATILE AS $$
    SELECT decode(string_agg(lpad(to_hex(floor(random() * 256)::int), 2, '0'), ''), 'hex')
    FROM generate_series(1, greatest(n, 1))
$$;

CREATE OR REPLACE FUNCTION public.hex(b bytea)
RETURNS text LANGUAGE sql IMMUTABLE AS $$ SELECT upper(encode(b, 'hex')) $$;

CREATE OR REPLACE FUNCTION public.hex(t text)
RETURNS text LANGUAGE sql IMMUTABLE AS $$ SELECT upper(encode(convert_to(t, 'UTF8'), 'hex')) $$;

CREATE OR REPLACE FUNCTION public.round(x double precision, n integer)
RETURNS double precision LANGUAGE sql IMMUTABLE AS $$
    SELECT round(x::numeric, n)::double precision
$$;
"""


# SQL translation (SQLite dialect -> PostgreSQL)

_WRITE_RE = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE)\b", re.I)
_DDL_RE = re.compile(r"^\s*(CREATE|ALTER|DROP)\b", re.I)
_IF_NOT_EXISTS_RE = re.compile(r"\bIF\s+NOT\s+EXISTS\b", re.I)
# unique_violation, duplicate_schema, duplicate_table, duplicate_object
_DUPLICATE_STATES = {"23505", "42P06", "42P07", "42710"}


def _lost_create_race(error: Exception, sql: str) -> bool:
    """True when ``CREATE ... IF NOT EXISTS`` failed only because another
    connection created the same object at the same moment. PostgreSQL can
    report that as a duplicate error; the object exists, so it is success."""
    return (
        getattr(error, "sqlstate", None) in _DUPLICATE_STATES
        and bool(_DDL_RE.match(sql))
        and bool(_IF_NOT_EXISTS_RE.search(sql))
    )
_PRAGMA_RE = re.compile(r"^\s*PRAGMA\s+(\w+)\s*(?:\(\s*([\w\"']+)\s*\)|=\s*[\w']+)?\s*;?\s*$", re.I)
_BEGIN_RE = re.compile(r"^\s*BEGIN(\s+(DEFERRED|IMMEDIATE|EXCLUSIVE))?(\s+TRANSACTION)?\s*;?\s*$", re.I)
_REPLACE_RE = re.compile(r"^\s*(INSERT\s+OR\s+REPLACE\s+INTO|REPLACE\s+INTO)\s+(\"?\w+\"?)\s*\(([^)]*)\)", re.I)
_pk_cache: dict = {}
_referenced_cache: dict = {}
_DELETE_ALL_RE = re.compile(r"^\s*DELETE\s+FROM\s+(\"?\w+\"?)\s*;?\s*$", re.I)
_INSERT_COLS_RE = re.compile(r"^\s*INSERT\s+INTO\s+(\"?\w+\"?)\s*\(([^)]*)\)", re.I)
_FUNC_RENAMES = {"julianday": "cp_julianday", "datetime": "cp_datetime", "date": "cp_date", "strftime": "cp_strftime"}


def _split_code_and_strings(sql: str):
    """Yield (is_code, text) chunks, keeping quoted strings and identifiers intact."""
    out = []
    i, n, start = 0, len(sql), 0
    while i < n:
        ch = sql[i]
        if ch in ("'", '"'):
            if start < i:
                out.append((True, sql[start:i]))
            j = i + 1
            while j < n:
                if sql[j] == ch:
                    if j + 1 < n and sql[j + 1] == ch:  # escaped quote
                        j += 2
                        continue
                    break
                j += 1
            out.append((False, sql[i : j + 1]))
            i = start = j + 1
            continue
        if ch == "-" and sql.startswith("--", i):
            if start < i:
                out.append((True, sql[start:i]))
            j = sql.find("\n", i)
            j = n if j == -1 else j
            out.append((False, sql[i:j]))
            i = start = j
            continue
        i += 1
    if start < n:
        out.append((True, sql[start:]))
    return out


def _find_close(code: str, open_idx: int) -> int:
    """Index of the parenthesis that closes ``code[open_idx]`` ('(')."""
    depth = 0
    for k in range(open_idx, len(code)):
        if code[k] == "(":
            depth += 1
        elif code[k] == ")":
            depth -= 1
            if depth == 0:
                return k
    return -1


def _has_top_level_comma(inner: str) -> bool:
    depth = 0
    for ch in inner:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            return True
    return False


_PLACEHOLDER = "\x00"  # marks where string literals were, so code rewrites skip them


def _rewrite_functions(code: str) -> str:
    # julianday/date/datetime/strftime -> cp_* ; scalar MAX/MIN(a, b) -> GREATEST/LEAST ;
    # CAST(x AS INT) truncates like SQLite ; CAST(x AS REAL) -> double precision.
    out = []
    i = 0
    pat = re.compile(r"(?<![\w.])(julianday|datetime|date|strftime|max|min|cast)\s*\(", re.I)
    while True:
        m = pat.search(code, i)
        if not m:
            out.append(code[i:])
            break
        name = m.group(1).lower()
        open_idx = m.end() - 1
        close_idx = _find_close(code, open_idx)
        if close_idx == -1:
            out.append(code[i:])
            break
        inner = _rewrite_functions(code[open_idx + 1 : close_idx])
        out.append(code[i : m.start()])
        if name in _FUNC_RENAMES:
            out.append(f"{_FUNC_RENAMES[name]}({inner})")
        elif name in ("max", "min"):
            if _has_top_level_comma(inner):
                out.append(("GREATEST" if name == "max" else "LEAST") + f"({inner})")
            else:
                out.append(f"{m.group(1)}({inner})")
        else:  # cast
            cm = re.match(r"^(.*)\s+AS\s+(\w+)\s*$", inner, re.I | re.S)
            if cm and cm.group(2).upper() in ("INT", "INTEGER", "BIGINT"):
                out.append(f"CAST(TRUNC(({cm.group(1)})::numeric) AS BIGINT)")
            elif cm and cm.group(2).upper() in ("REAL", "FLOAT", "DOUBLE"):
                out.append(f"CAST(({cm.group(1)}) AS DOUBLE PRECISION)")
            elif cm and cm.group(2).upper() == "TEXT":
                out.append(f"CAST(({cm.group(1)}) AS TEXT)")
            else:
                out.append(f"CAST({inner})")
        i = close_idx + 1
    return "".join(out)


def _rewrite_ddl(code: str) -> str:
    code = re.sub(r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b", "BIGSERIAL PRIMARY KEY", code, flags=re.I)
    code = re.sub(r"\bAUTOINCREMENT\b", "", code, flags=re.I)
    code = re.sub(r"\bDEFAULT\s+CURRENT_TIMESTAMP\b", "DEFAULT (cp_datetime('now'))", code, flags=re.I)
    # Column types only: the word must follow a column name ("score REAL"), so a
    # column that is itself called "timestamp" or "date" is left alone.
    type_map = {"REAL": "DOUBLE PRECISION", "BLOB": "BYTEA", "BOOLEAN": "INTEGER", "BOOL": "INTEGER",
                "DATETIME": "TEXT", "TIMESTAMP": "TEXT", "DATE": "TEXT"}
    code = re.sub(
        r"(?<=\w)(\s+)(REAL|BLOB|BOOLEAN|BOOL|DATETIME|TIMESTAMP|DATE)\b(?!\s*\()",
        lambda m: m.group(1) + type_map[m.group(2).upper()],
        code,
        flags=re.I,
    )
    code = re.sub(r"\bADD\s+COLUMN\s+(?!IF\b)", "ADD COLUMN IF NOT EXISTS ", code, flags=re.I)
    code = re.sub(r"\bWITHOUT\s+ROWID\b", "", code, flags=re.I)
    # Deferrable foreign keys: still checked, but at commit when the app turns checks
    # "off" (PRAGMA foreign_keys = OFF) for a bulk save. See PgConnection._run.
    code = re.sub(
        r"(REFERENCES\s+\"?\w+\"?\s*(?:\([^)]*\))?"
        r"(?:\s+ON\s+(?:DELETE|UPDATE)\s+(?:SET\s+NULL|SET\s+DEFAULT|NO\s+ACTION|CASCADE|RESTRICT))*)"
        r"(?!\s+(?:NOT\s+)?DEFERRABLE)",
        r"\1 DEFERRABLE INITIALLY IMMEDIATE",
        code,
        flags=re.I,
    )
    return code


@functools.lru_cache(maxsize=4096)
def translate(sql: str) -> str:
    """Translate one SQLite statement to PostgreSQL."""
    chunks = _split_code_and_strings(sql)
    literals = [t for is_code, t in chunks if not is_code]
    code = "".join(t if is_code else _PLACEHOLDER for is_code, t in chunks)

    is_ddl = bool(_DDL_RE.match(code))
    ignore = False
    if re.search(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", code, re.I):
        code = re.sub(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT INTO", code, flags=re.I)
        ignore = True
    if is_ddl:
        code = _rewrite_ddl(code)
    code = _rewrite_functions(code)
    code = re.sub(r"\bLIKE\b", "ILIKE", code, flags=re.I)
    code = re.sub(r"\browid\b", "ctid", code, flags=re.I)  # physical row position
    code = code.replace("%", "%%").replace("?", "%s")
    if ignore:
        stripped = code.rstrip().rstrip(";")
        m = re.search(r"\bRETURNING\b", stripped, re.I)
        if m:
            code = stripped[: m.start()] + " ON CONFLICT DO NOTHING " + stripped[m.start() :]
        else:
            code = stripped + " ON CONFLICT DO NOTHING"

    # Put the string literals back (escaping % so psycopg leaves them alone).
    parts = code.split(_PLACEHOLDER)
    out = [parts[0]]
    for lit, rest in zip(literals, parts[1:]):
        if lit.startswith('"'):
            out.append(lit)  # identifier
        elif lit.startswith("--"):
            out.append(lit.replace("%", "%%").replace("?", ""))
        else:
            out.append(lit.replace("%", "%%"))
        out.append(rest)
    return "".join(out)


# Rows, cursors and connections that behave like sqlite3


class Row(tuple):
    """Tuple that can also be read by (case-insensitive) column name."""

    def __new__(cls, values, names, index):
        obj = super().__new__(cls, values)
        obj._names = names
        obj._index = index
        return obj

    def __getitem__(self, key):
        if isinstance(key, str):
            try:
                return tuple.__getitem__(self, self._index[key.lower()])
            except KeyError:
                raise IndexError(f"No item with that key: {key}") from None
        return tuple.__getitem__(self, key)

    def keys(self):
        return list(self._names)

    def get(self, key, default=None):
        try:
            return self[key]
        except (IndexError, KeyError):
            return default


def _convert_value(v):
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() and v.as_tuple().exponent >= 0 else float(v)
    if isinstance(v, memoryview):
        return bytes(v)
    if isinstance(v, _dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, _dt.date):
        return v.isoformat()
    return v


def _adapt_param(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, _dt.datetime):
        return str(v)  # same text sqlite3's default adapter stores
    if isinstance(v, _dt.date):
        return v.isoformat()
    if isinstance(v, (bytearray, memoryview)):
        return bytes(v)
    return v


def _adapt_params(params):
    if params is None:
        return ()
    if isinstance(params, dict):
        raise sqlite3.ProgrammingError("Named parameters are not supported on PostgreSQL")
    return tuple(_adapt_param(p) for p in params)


def _map_error(exc: Exception) -> Exception:
    import psycopg

    msg = str(exc).strip()
    if isinstance(exc, psycopg.errors.IntegrityError):
        new = sqlite3.IntegrityError(msg)
    elif isinstance(exc, (psycopg.errors.DataError, psycopg.errors.ProgrammingError, psycopg.OperationalError)):
        new = sqlite3.OperationalError(msg)
    else:
        new = sqlite3.DatabaseError(msg)
    new.__cause__ = exc
    return new


class PgCursor:
    """Subset of sqlite3.Cursor used by the app."""

    arraysize = 1

    def __init__(self, conn: "PgConnection"):
        self._conn = conn
        self._rows: list = []
        self._pos = 0
        self.description = None
        self.rowcount = -1
        self.lastrowid = None

    # -- execution ---------------------------------------------------------
    def execute(self, sql: str, params: Sequence[Any] = ()):
        self._conn._run(self, sql, params)
        return self

    def executemany(self, sql: str, seq: Iterable[Sequence[Any]]):
        total = 0
        for params in seq:
            self._conn._run(self, sql, params)
            total += max(self.rowcount, 0)
        self.rowcount = total
        return self

    def _set_result(self, rows, description, rowcount):
        self._rows = rows
        self._pos = 0
        self.description = description
        self.rowcount = rowcount

    # -- fetching ------------------------------------------------------------
    def fetchone(self):
        if self._pos >= len(self._rows):
            return None
        row = self._rows[self._pos]
        self._pos += 1
        return row

    def fetchmany(self, size: Optional[int] = None):
        size = size or self.arraysize
        rows = self._rows[self._pos : self._pos + size]
        self._pos += len(rows)
        return rows

    def fetchall(self):
        rows = self._rows[self._pos :]
        self._pos = len(self._rows)
        return rows

    def __iter__(self):
        while True:
            row = self.fetchone()
            if row is None:
                return
            yield row

    def close(self):
        self._rows = []


class PgConnection:
    """PostgreSQL connection with the sqlite3.Connection methods the app uses."""

    def __init__(self, schema: str):
        self.schema = schema
        self.row_factory = None  # accepted for compatibility; rows are always Row
        self._raw = None
        self._dirty = False  # a write has happened in the open transaction
        self._sp = 0
        self._fk_off = False  # PRAGMA foreign_keys = OFF is in effect
        self._replace_tables: dict = {}  # full-table saves waiting for commit

    # -- connection lifecycle -------------------------------------------------
    def _acquire(self):
        if self._raw is None:
            raw = _pool().getconn()
            try:
                raw.autocommit = True
                if self.schema not in _known_schemas:
                    create = f'CREATE SCHEMA IF NOT EXISTS "{self.schema}"'
                    try:
                        raw.execute(create)
                    except Exception as e:
                        if not _lost_create_race(e, create):
                            raise
                    _known_schemas.add(self.schema)
                raw.execute(f'SET search_path TO "{self.schema}", public')
            except Exception:
                _pool().putconn(raw)
                raise
            self._raw = raw
        return self._raw

    def _release(self):
        if self._raw is not None:
            raw, self._raw = self._raw, None
            try:
                if raw.info.transaction_status != 0:  # not idle
                    raw.rollback()
                raw.autocommit = True
                raw.execute("RESET search_path")
            except Exception:  # broken connection: let the pool discard it
                pass
            _pool().putconn(raw)
        self._dirty = False

    def close(self):
        self._release()

    def __del__(self):
        try:
            self._release()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        # sqlite3 semantics: commit on success, roll back on error. We also hand the
        # connection back to the pool; it is re-acquired if used again.
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()
        finally:
            self._release()
        return False

    # -- transactions ---------------------------------------------------------
    def commit(self):
        if self._replace_tables:
            self._flush_replacements()
        if self._raw is not None and self._dirty:
            try:
                self._raw.commit()
            except Exception as e:
                self._end_transaction(rollback=True)
                raise _map_error(e) from e
            self._end_transaction()
        self._dirty = False

    def rollback(self):
        self._replace_tables.clear()
        if self._raw is not None and self._dirty:
            self._end_transaction(rollback=True)
        self._dirty = False

    def _end_transaction(self, rollback: bool = False):
        raw = self._raw
        if raw is None:
            return
        try:
            if rollback and raw.info.transaction_status != 0:
                raw.rollback()
        finally:
            raw.autocommit = True  # back to "no open transaction", like sqlite3
            self._dirty = False

    def set_trace_callback(self, callback) -> None:
        """sqlite3 hook used by tests to count queries; calls it for each statement."""
        self._trace = callback

    @property
    def in_transaction(self) -> bool:
        return self._raw is not None and self._raw.info.transaction_status != 0

    # -- statements -------------------------------------------------------------
    def cursor(self):
        return PgCursor(self)

    def execute(self, sql: str, params: Sequence[Any] = ()):
        return self.cursor().execute(sql, params)

    def executemany(self, sql: str, seq):
        return self.cursor().executemany(sql, seq)

    def executescript(self, script: str):
        for stmt in _split_statements(script):
            self.execute(stmt)
        self.commit()
        return self.cursor()

    def _run(self, cur: PgCursor, sql: str, params):
        """Run one statement with Python sqlite3 transaction rules.

        Reads and DDL run outside a transaction (autocommit), so they never hold
        locks. The first INSERT/UPDATE/DELETE opens a transaction that lasts until
        commit() or rollback(). Inside it, each statement gets a savepoint so a
        caught error does not abort the rest of the transaction.
        """
        trace = getattr(self, "_trace", None)
        if trace is not None:
            trace(sql)
        if self._special(cur, sql):
            return
        raw = self._acquire()
        if self._fk_off and self._handle_bulk_save(raw, cur, sql, params):
            return
        sql = self._rewrite_replace(raw, sql)
        pg_sql = translate(sql)
        args = _adapt_params(params)
        is_write = bool(_WRITE_RE.match(sql))
        starting_tx = is_write and not self._dirty
        sp = None
        if starting_tx:
            raw.autocommit = False
            if self._fk_off:
                raw.execute("SET CONSTRAINTS ALL DEFERRED")
        elif self._dirty:
            self._sp += 1
            sp = f"cp_sp_{self._sp}"
            raw.execute(f"SAVEPOINT {sp}")
        try:
            pcur = raw.execute(pg_sql, args)
            rows = []
            description = pcur.description
            if description is not None:
                names = [d.name for d in description]
                index = {}
                for k, n in enumerate(names):
                    index.setdefault(n.lower(), k)
                rows = [Row(tuple(_convert_value(v) for v in r), names, index) for r in pcur.fetchall()]
            cur._set_result(rows, description, pcur.rowcount)
            if sp:
                raw.execute(f"RELEASE SAVEPOINT {sp}")
            if starting_tx:
                self._dirty = True
        except Exception as e:
            if not starting_tx and not sp and _lost_create_race(e, pg_sql):
                cur._set_result([], None, -1)
                return
            if starting_tx:
                self._end_transaction(rollback=True)
            elif sp:
                try:
                    raw.execute(f"ROLLBACK TO SAVEPOINT {sp}")
                except Exception:
                    self._end_transaction(rollback=True)
            raise _map_error(e) from e

    def _primary_key(self, raw, table: str) -> list:
        key = (self.schema, table.lower())
        pk = _pk_cache.get(key)
        if pk is None:
            pk = [
                r[0]
                for r in raw.execute(
                    """
                    SELECT k.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage k
                      ON k.constraint_name = tc.constraint_name AND k.table_schema = tc.table_schema
                    WHERE tc.constraint_type = 'PRIMARY KEY'
                      AND tc.table_schema = %s AND tc.table_name = %s
                    ORDER BY k.ordinal_position
                    """,
                    key,
                ).fetchall()
            ]
            _pk_cache[key] = pk
        return pk

    def _is_referenced(self, raw, table: str) -> bool:
        """True if any foreign key points at ``table`` (so a DELETE could cascade)."""
        key = (self.schema, table.lower())
        hit = _referenced_cache.get(key)
        if hit is None:
            hit = (
                raw.execute(
                    "SELECT 1 FROM pg_constraint WHERE contype = 'f' "
                    "AND confrelid = to_regclass(format('%%I.%%I', %s::text, %s::text)) LIMIT 1",
                    key,
                ).fetchone()
                is not None
            )
            _referenced_cache[key] = hit
        return hit

    def _begin_write(self, raw) -> None:
        if not self._dirty:
            raw.autocommit = False
            if self._fk_off:
                raw.execute("SET CONSTRAINTS ALL DEFERRED")
            self._dirty = True

    def _handle_bulk_save(self, raw, cur: PgCursor, sql: str, params) -> bool:
        """Full-table save with foreign keys "off": DELETE FROM t, then INSERT every row.

        SQLite skips foreign-key actions while checks are off. PostgreSQL would
        cascade the DELETE to child tables, so instead each INSERT becomes an
        upsert and, at commit, only rows that were not re-inserted are deleted.
        """
        m = _DELETE_ALL_RE.match(sql)
        if m:
            table = m.group(1).strip('"')
            pk = self._primary_key(raw, table)
            if not pk or not self._is_referenced(raw, table):
                return False  # nothing can cascade from this table: plain DELETE is exact
            self._replace_tables[table.lower()] = {"table": table, "pk": pk, "keys": set()}
            cur._set_result([], None, 0)
            return True
        m = _INSERT_COLS_RE.match(sql)
        if not m or m.group(1).strip('"').lower() not in self._replace_tables:
            return False
        entry = self._replace_tables[m.group(1).strip('"').lower()]
        cols = [c.strip().strip('"').lower() for c in m.group(2).split(",")]
        values = _adapt_params(params)
        try:
            entry["keys"].add(tuple(str(values[cols.index(p.lower())]) for p in entry["pk"]))
        except (ValueError, IndexError):
            return False
        upsert = re.sub(r"^\s*INSERT\s+INTO", "INSERT OR REPLACE INTO", sql, count=1, flags=re.I)
        self._begin_write(raw)
        self._run_sql(raw, cur, translate(self._rewrite_replace(raw, upsert)), values)
        return True

    def _run_sql(self, raw, cur: PgCursor, pg_sql: str, args) -> None:
        self._sp += 1
        sp = f"cp_sp_{self._sp}"
        raw.execute(f"SAVEPOINT {sp}")
        try:
            pcur = raw.execute(pg_sql, args)
            cur._set_result([], None, pcur.rowcount)
            raw.execute(f"RELEASE SAVEPOINT {sp}")
        except Exception as e:
            raw.execute(f"ROLLBACK TO SAVEPOINT {sp}")
            raise _map_error(e) from e

    def _flush_replacements(self) -> None:
        """Delete the rows a full-table save left out (see _handle_bulk_save)."""
        pending, self._replace_tables = self._replace_tables, {}
        raw = self._acquire()
        self._begin_write(raw)
        for entry in pending.values():
            table, pk, keys = entry["table"], entry["pk"], entry["keys"]
            if not keys:
                raw.execute(f'DELETE FROM "{table}"')
            elif len(pk) == 1:
                raw.execute(
                    f'DELETE FROM "{table}" WHERE NOT ("{pk[0]}"::text = ANY(%s))',
                    ([k[0] for k in keys],),
                )
            else:
                cols = ", ".join(f'"{c}"::text' for c in pk)
                rows = ", ".join("(" + ", ".join(["%s"] * len(pk)) + ")" for _ in keys)
                flat = [v for k in keys for v in k]
                raw.execute(f'DELETE FROM "{table}" WHERE ({cols}) NOT IN ({rows})', flat)

    def _rewrite_replace(self, raw, sql: str) -> str:
        """``INSERT OR REPLACE`` -> ``INSERT ... ON CONFLICT (primary key) DO UPDATE``."""
        m = _REPLACE_RE.match(sql)
        if not m:
            return sql
        table = m.group(2).strip('"')
        cols = [c.strip().strip('"') for c in m.group(3).split(",")]
        pk = self._primary_key(raw, table)
        body = "INSERT INTO" + sql[m.end(1) :].rstrip().rstrip(";")
        if not pk:
            return body + " ON CONFLICT DO NOTHING"
        updates = [c for c in cols if c.lower() not in {p.lower() for p in pk}]
        if not updates:
            return body + f" ON CONFLICT ({', '.join(pk)}) DO NOTHING"
        sets = ", ".join(f"{c} = excluded.{c}" for c in updates)
        return body + f" ON CONFLICT ({', '.join(pk)}) DO UPDATE SET {sets}"

    def _special(self, cur: PgCursor, sql: str) -> bool:
        """Emulate PRAGMA / BEGIN statements. Returns True if handled."""
        if _BEGIN_RE.match(sql):
            cur._set_result([], None, -1)
            return True
        m = _PRAGMA_RE.match(sql)
        if not m and not re.match(r"^\s*PRAGMA\b", sql, re.I):
            return False
        name = (m.group(1) if m else "").lower()
        if name == "table_info" and m.group(2):
            table = m.group(2).strip("\"'").lower()
            raw = self._acquire()
            rows = raw.execute(
                """
                SELECT c.ordinal_position - 1 AS cid, c.column_name AS name,
                       upper(c.data_type) AS type,
                       CASE WHEN c.is_nullable = 'NO' THEN 1 ELSE 0 END AS notnull,
                       c.column_default AS dflt_value,
                       CASE WHEN EXISTS (
                           SELECT 1 FROM information_schema.table_constraints tc
                           JOIN information_schema.key_column_usage k
                             ON k.constraint_name = tc.constraint_name
                            AND k.table_schema = tc.table_schema
                           WHERE tc.constraint_type = 'PRIMARY KEY'
                             AND tc.table_schema = c.table_schema
                             AND tc.table_name = c.table_name
                             AND k.column_name = c.column_name) THEN 1 ELSE 0 END AS pk
                FROM information_schema.columns c
                WHERE c.table_schema = %s AND c.table_name = %s
                ORDER BY c.ordinal_position
                """,
                (self.schema, table),
            ).fetchall()
            names = ["cid", "name", "type", "notnull", "dflt_value", "pk"]
            index = {n: k for k, n in enumerate(names)}
            cur._set_result([Row(r, names, index) for r in rows], None, -1)
            return True
        if name in ("integrity_check", "quick_check"):
            names = [name]
            cur._set_result([Row(("ok",), names, {name: 0})], None, -1)
            return True
        if name == "foreign_keys" and "=" in sql:
            value = sql.split("=", 1)[1].strip().rstrip(";").strip().strip("'\"").upper()
            if value in ("OFF", "0", "FALSE", "NO"):
                self._fk_off = True
                if self._dirty:
                    self._raw.execute("SET CONSTRAINTS ALL DEFERRED")
            elif value in ("ON", "1", "TRUE", "YES"):
                if self._replace_tables:
                    self._flush_replacements()
                if self._fk_off and self._dirty:
                    self._raw.execute("SET CONSTRAINTS ALL IMMEDIATE")
                self._fk_off = False
            cur._set_result([], None, -1)
            return True
        # journal_mode, busy_timeout, synchronous, ... : no-ops
        cur._set_result([], None, -1)
        return True


def _split_statements(script: str):
    buf = []
    for is_code, text in _split_code_and_strings(script):
        if not is_code:
            buf.append(text)
            continue
        parts = text.split(";")
        for k, part in enumerate(parts):
            buf.append(part)
            if k < len(parts) - 1:
                stmt = "".join(buf).strip()
                if stmt:
                    yield stmt
                buf = []
    stmt = "".join(buf).strip()
    if stmt:
        yield stmt


# Backup / restore: a backup is always a portable SQLite file


def _pg_tables(conn: "PgConnection") -> list[str]:
    rows = conn._acquire().execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = %s AND table_type = 'BASE TABLE' ORDER BY table_name",
        (conn.schema,),
    ).fetchall()
    return [r[0] for r in rows]


def export_database(path: Any, dest_file: Any) -> None:
    """Write a consistent snapshot of the database for ``path`` to a SQLite file."""
    dest_file = str(dest_file)
    if not is_postgres():
        with sqlite3.connect(str(path)) as src, sqlite3.connect(dest_file) as dst:
            src.backup(dst)
        return
    pg = PgConnection(schema_for_path(path))
    dst = sqlite3.connect(dest_file)
    try:
        raw = pg._acquire()
        raw.autocommit = False  # one consistent snapshot of every table
        raw.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        for table in _pg_tables(pg):
            cur = raw.execute(f'SELECT * FROM "{table}"')
            cols = [d.name for d in cur.description]
            col_sql = ", ".join(f'"{c}"' for c in cols)
            dst.execute(f'DROP TABLE IF EXISTS "{table}"')
            dst.execute(f'CREATE TABLE "{table}" ({col_sql})')
            marks = ", ".join("?" for _ in cols)
            dst.executemany(
                f'INSERT INTO "{table}" ({col_sql}) VALUES ({marks})',
                ([_convert_value(v) for v in r] for r in cur.fetchall()),
            )
        dst.commit()
    finally:
        dst.close()
        pg.close()


def import_database(path: Any, src_file: Any) -> None:
    """Replace the contents of the database for ``path`` with a SQLite backup file.

    SQLite: the file is copied into place (the caller does this while no
    connections are open). PostgreSQL: every table found in the backup is
    emptied and reloaded inside one transaction, so a failed restore changes nothing.
    """
    if not is_postgres():
        import shutil

        shutil.copy2(str(src_file), str(path))
        return
    src = sqlite3.connect(str(src_file))
    pg = PgConnection(schema_for_path(path))
    raw = None
    try:
        raw = pg._acquire()
        live = set(_pg_tables(pg))
        raw.autocommit = False  # all tables reload in one transaction
        tables = [
            r[0]
            for r in src.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            if r[0] in live
        ]
        if tables:
            raw.execute("TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " CASCADE")
        pending = list(tables)
        # Load parents before children: retry tables whose foreign keys are not satisfied yet.
        for _ in range(len(pending) + 1):
            if not pending:
                break
            retry = []
            for table in pending:
                live_cols = {
                    r[0]
                    for r in raw.execute(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = %s AND table_name = %s",
                        (pg.schema, table),
                    ).fetchall()
                }
                cur = src.execute(f'SELECT * FROM "{table}"')
                cols = [d[0] for d in cur.description if d[0] in live_cols]
                if not cols:
                    continue
                col_sql = ", ".join(f'"{c}"' for c in cols)
                sel = src.execute(f'SELECT {col_sql} FROM "{table}"').fetchall()
                raw.execute("SAVEPOINT cp_import")
                try:
                    if sel:
                        marks = ", ".join("%s" for _ in cols)
                        with raw.cursor() as c:
                            c.executemany(
                                f'INSERT INTO "{table}" ({col_sql}) VALUES ({marks})',
                                [tuple(_adapt_param(v) for v in row) for row in sel],
                            )
                    raw.execute("RELEASE SAVEPOINT cp_import")
                except Exception:
                    raw.execute("ROLLBACK TO SAVEPOINT cp_import")
                    retry.append(table)
            if len(retry) == len(pending):
                raise sqlite3.IntegrityError(f"Could not restore tables: {', '.join(retry)}")
            pending = retry
        raw.commit()
    except Exception:
        if raw is not None and raw.info.transaction_status != 0:
            raw.rollback()
        raise
    finally:
        src.close()
        pg.close()
