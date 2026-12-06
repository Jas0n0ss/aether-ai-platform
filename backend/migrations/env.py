import asyncio
import os
import re

from alembic import context
from sqlalchemy import Connection, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool


def migrate(connection: Connection) -> None:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


def configure_runtime(connection: Connection) -> None:
    password = os.environ.get("AETHER_RUNTIME_DB_PASSWORD")
    if password is None:
        return
    if not re.fullmatch(r"[0-9a-f]{48}", password):
        raise ValueError("AETHER_RUNTIME_DB_PASSWORD must contain 48 lowercase hex digits")
    exists = connection.execute(
        text("SELECT 1 FROM pg_roles WHERE rolname = 'aether_runtime'")
    ).scalar()
    if not exists:
        connection.execute(text("CREATE ROLE aether_runtime"))
    # Restrict interpolation to the validated hex format. PostgreSQL role DDL
    # does not accept a bind parameter for the password.
    connection.execute(text(
        "ALTER ROLE aether_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
        f"NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD '{password}'"
    ))


async def run() -> None:
    engine = create_async_engine(os.environ["AETHER_DATABASE_URL"], poolclass=NullPool)
    try:
        if os.environ.get("AETHER_RUNTIME_DB_PASSWORD") is not None:
            async with engine.begin() as connection:
                await connection.run_sync(configure_runtime)
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    context.configure(dialect_name="postgresql", literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(run())
