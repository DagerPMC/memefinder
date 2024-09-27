from contextvars import ContextVar

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncSessionTransaction,
    async_sessionmaker,
    create_async_engine
)

_session = ContextVar[AsyncSession]('session',)
_session_transaction = ContextVar[AsyncSessionTransaction | None](
    '_session_transaction', default=None
)
eng = create_async_engine(
    'postgresql+asyncpg://admin:admin@memefinder-bot-postgres:5432/memes',
    echo=True,
    isolation_level='AUTOCOMMIT'
)
sesm = async_sessionmaker(eng)


class _Session:
    maker = sesm

    @property
    def session(self) -> AsyncSession:
        return _session.get()

    @session.setter
    def session(self, value: AsyncSession) -> None:
        _session.set(value)

    @property
    def session_transaction(self) -> AsyncSessionTransaction | None:
        return _session_transaction.get()

    @session_transaction.setter
    def session_transaction(self, value: AsyncSessionTransaction) -> None:
        _session_transaction.set(value)


s = _Session()
