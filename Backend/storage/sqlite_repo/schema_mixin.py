from storage.sqlite_repo.schema_core_tables import create_core_tables
from storage.sqlite_repo.schema_directory_and_alters import (
    create_directory_tables_and_alters,
)
from storage.sqlite_repo.schema_feature_tables import create_feature_tables


class SQLiteSchemaMixin:
    def _initialize_schema(self):
        with self._connect() as connection:
            create_core_tables(connection)
            create_feature_tables(connection)
            create_directory_tables_and_alters(connection)
