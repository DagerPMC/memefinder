from bot.db.models import (
    User,
    MemeGroup
)
from bot.db.session import s


async def create_or_update_user(
    id: int,
    username: str | None,
    first_name: str,
    last_name: str | None,
) -> User:
    if not (user := await s.session.get(User, id)):
        user = User(id=id)
        memegroup = MemeGroup(
            name=f"{first_name} {last_name or ''} default pack"
        )
        user.memegroups = [memegroup]
        s.session.add(user)

    user.username = username
    user.first_name = first_name
    user.last_name = last_name

    await s.session.flush()

    return user
