from services.auth.constants import is_demo_mode
from services.auth.seed_locations_depts import seed_locations_and_departments
from services.auth.seed_sqlite_sync import sync_seed_sqlite
from services.auth.seed_users import seed_default_users


class AuthSeedMixin:
    def ensure_seed_data(self):
        data = self.repository.load()
        changed = seed_locations_and_departments(data)
        seed_default_users(self, data, changed=changed)
        demo_mode = is_demo_mode()
        with self._connect() as conn:
            sync_seed_sqlite(conn, data, demo_mode)
