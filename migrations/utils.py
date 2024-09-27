from alembic import op
from sqlalchemy import (
    orm,
    text
)


class Session:
    def __init__(self):
        self.session = orm.Session(bind=op.get_bind())

    def execute_raw(self, raw: str):
        return self.session.execute(text(raw))

