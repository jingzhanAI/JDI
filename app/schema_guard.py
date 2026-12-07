from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.migration import MigrationContext

from app.database import engine


def verify_database_revision():

    config = Config("alembic.ini")

    scripts = ScriptDirectory.from_config(config)

    expected = set(scripts.get_heads())

    with engine.connect() as connection:

        context = MigrationContext.configure(
            connection
        )

        actual = set(context.get_current_heads())

    if actual != expected:
        raise RuntimeError(
            "Database revision mismatch. "
            f"Expected: {sorted(expected)}; "
            f"Actual: {sorted(actual)}. "
            "Run Alembic migrations first."
        )

    return sorted(actual)
