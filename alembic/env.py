import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.db.base import Base
from app.db.engine import build_database_url
from app.modules.enquiries import models as _enquiry_models  # noqa: F401
from app.core.config import TestDatabaseSettings, settings


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

use_test_database = os.getenv("STRUMSPACE_ALEMBIC_TARGET", "development").lower() == "test"
if use_test_database:
    test_settings = TestDatabaseSettings()
    if (
        test_settings.database_name == settings.database_name
        or test_settings.database_user == settings.database_user
    ):
        raise RuntimeError("Alembic test target must differ from the development database and user")
    migration_settings = test_settings
else:
    migration_settings = settings

database_url = build_database_url(migration_settings).render_as_string(hide_password=False)
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without creating a database connection."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Configure Alembic and run migrations on an active connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Create an async engine and run migrations through its sync connection."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations using the asynchronous SQLAlchemy engine."""
    import asyncio

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
