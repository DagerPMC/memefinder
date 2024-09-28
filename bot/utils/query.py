import typing as t

from sqlalchemy import (
    ColumnElement,
    select
)
from sqlalchemy.sql.base import ExecutableOption

from bot.db.base import Base
from bot.db.session import s

DBEntity = t.TypeVar('DBEntity', bound=Base)


class NotFoundEntities(Exception):
    pass


async def fetch_entities_by_ids(
    ids: t.Collection[int],
    entity: t.Type[DBEntity],
    *,
    options: t.Sequence[ExecutableOption] | None = None,
    execution_options: dict[str, t.Any] | None = None,
    for_share: bool = False,
    for_update: bool = False,
    clause: ColumnElement | None = None
) -> t.Sequence[DBEntity]:
    return await fetch_entities_by(
        ids, entity,
        entity.id.key,  # type: ignore[attr-defined]
        options=options,
        execution_options=execution_options,
        for_share=for_share,
        for_update=for_update,
        clause=clause,
        exact=True,
    )


async def fetch_entities_by(
    values: t.Collection[t.Any],
    entity: t.Type[DBEntity],
    key: str,
    *,
    options: t.Sequence[ExecutableOption] | None = None,
    execution_options: dict[str, t.Any] | None = None,
    for_share: bool = False,
    for_update: bool = False,
    clause: ColumnElement | None = None,
    exact: bool = False,
) -> t.Sequence[DBEntity]:
    if not values:
        return []

    query = (
        select(entity)
        .where(getattr(entity, key).in_(values))
    )
    if clause:
        query = query.where(clause)
    if options:
        query = query.options(*options)
    if execution_options:
        query = query.execution_options(**execution_options)
    if for_update or for_share:
        query = query.with_for_update(read=for_share)
    entities = (await s.session.scalars(query)).all()
    if exact and len(entities) != len(set(values)):
        raise NotFoundEntities

    return entities
