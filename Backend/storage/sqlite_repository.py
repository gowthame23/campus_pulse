import sqlite3
from storage import db_engine
from pathlib import Path

from storage.migrations import run_migrations
from storage.sqlite_repo.mappers_mixin import SQLiteMappersMixin
from storage.sqlite_repo.persistence_mixin import SQLitePersistenceMixin
from storage.sqlite_repo.schema_mixin import SQLiteSchemaMixin
from storage.sqlite_repo.sla_config_mixin import SQLiteSlaConfigMixin


class SQLiteRepository(
    SQLiteSchemaMixin,
    SQLitePersistenceMixin,
    SQLiteMappersMixin,
    SQLiteSlaConfigMixin,
):
    def __init__(self, db_path, default_data):
        self.path = Path(db_path)
        self.default_data = default_data
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()
        run_migrations(str(self.path))
        if self._is_empty():
            self.save(default_data)

    def _connect(self):
        connection = db_engine.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def get_connection(self):
        return self._connect()
