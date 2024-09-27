import os
import typing as t
import asyncio
import logging
from functools import partial

import click

from bot.config import Config
from bot.utils.setup import init_config

CLI_CFG = {
    'context_settings': {
        'ignore_unknown_options': True,
        'allow_extra_args': True,
    }
}


@click.group(context_settings={'help_option_names': ['-h', '--help']})
def cli() -> None:
    init_config()


@cli.command(**CLI_CFG)
@click.argument('command', nargs=1, type=click.Choice(['upgrade', 'downgrade', 'check', 'generate', 'empty']))  # noqa: E501
@click.argument('args', nargs=-1)
@click.option('--db-url', default=None)
def alembic(command: str, db_url: str, args: list) -> None:
    import alembic.config
    alembic_config = alembic.config.Config(
        os.getenv('ALEMBIC_CONFIG', default='alembic.ini')
    )
    url = (
        db_url
        or os.environ.get('SQLALCHEMY.URL')
        or Config.c.database_dns
    )
    assert url, 'Database url undefined'
    alembic_config.set_main_option('sqlalchemy.url', url)

    logging.info(f'alembic {command}, {args} db: {url}')

    if command == 'upgrade':
        alembic.command.upgrade(alembic_config, *args)
    elif command == 'downgrade':
        alembic.command.downgrade(alembic_config, *args)
    elif command in ['generate', 'empty']:
        if not args:
            raise SystemExit('Message required')
        message = ' '.join(args)
        alembic.command.revision(
            alembic_config,
            autogenerate=(command == 'generate'),
            message=message
        )
    elif command == 'check':
        alembic.command.check(alembic_config)


alembic_upgrade = partial(alembic.callback, 'upgrade', None, ['head'])  # type: ignore[arg-type, misc]  # noqa: E501
alembic_downgrade = partial(alembic.callback, 'downgrade', None, ['base'])  # type: ignore[arg-type, misc]  # noqa: E501


def run_async(func: t.Coroutine) -> None:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(func)
