import os

import yaml

from bot.config import (
    Config,
    Settings
)

# from bot.db.base import Base
# from bot.db.session import (
#     s,
#     eng,
#     session
# )


# @session
# async def init_db() -> None:
#     async with eng.begin() as conn:
#         await conn.run_sync(Base.metadata.drop_all)
#         await conn.run_sync(Base.metadata.create_all)
#


def init_config() -> None:
    config_path = os.environ.get('CONFIG')

    if not config_path:
        raise Exception('Config required')

    with open(config_path) as stream:
        config_content = yaml.safe_load(stream)

    Config.c = Settings.model_validate(config_content)

    assert Config is not None
