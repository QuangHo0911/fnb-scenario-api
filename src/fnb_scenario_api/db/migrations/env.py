from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, event, pool

from fnb_scenario_api.config import get_settings
from fnb_scenario_api.db import models  # noqa: F401 — register ORM metadata
from fnb_scenario_api.db.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Allow runtime override via DATABASE_URL while respecting programmatic sqlalchemy.url overrides.
if config.get_main_option("sqlalchemy.url") == "sqlite:///./fnb_scenarios.db":
    config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))

target_metadata = Base.metadata


def _sqlite_on_connect(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    if connectable.dialect.name == "sqlite":
        event.listen(connectable, "connect", _sqlite_on_connect)
    with connectable.connect() as connection:
        is_sqlite = connection.dialect.name == "sqlite"
        if is_sqlite:
            # SQLite batch_alter_table drops/renames parent tables, so toggle foreign_keys outside tx,
            # then re-enable and run PRAGMA foreign_key_check immediately after migrations.
            raw_cur = connection.connection.dbapi_connection.cursor()
            raw_cur.execute("PRAGMA foreign_keys=OFF")
            raw_cur.close()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        if is_sqlite:
            raw_cur = connection.connection.dbapi_connection.cursor()
            raw_cur.execute("PRAGMA foreign_keys=ON")
            violations = raw_cur.execute("PRAGMA foreign_key_check").fetchall()
            raw_cur.close()
            if violations:
                raise RuntimeError(f"SQLite foreign_key_check failed after migration: {violations}")


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
