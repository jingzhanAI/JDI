import os
import argparse

from sqlalchemy import make_url


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "action",
        choices=[
            "upgrade",
            "downgrade",
            "check",
            "current"
        ]
    )

    parser.add_argument(
        "revision",
        nargs="?",
        default="head"
    )

    args = parser.parse_args()

    url = make_url(os.environ["DATABASE_URL"])

    test_url = url.set(
        database="jdi_migration_test"
    )

    os.environ["DATABASE_URL"] = (
        test_url.render_as_string(
            hide_password=False
        )
    )

    from alembic.config import Config
    from alembic import command

    config = Config("alembic.ini")

    print(
        "Migration target:",
        test_url.render_as_string(
            hide_password=True
        )
    )

    if args.action == "upgrade":
        command.upgrade(config, args.revision)

    elif args.action == "downgrade":
        command.downgrade(config, args.revision)

    elif args.action == "check":
        command.check(config)

    elif args.action == "current":
        command.current(config)


if __name__ == "__main__":
    main()
