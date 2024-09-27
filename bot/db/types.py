from typing import Annotated

from sqlalchemy import (
    BIGINT,
    ForeignKey
)
from sqlalchemy.orm import mapped_column

str50 = Annotated[str, 50]

int_pk = Annotated[int, mapped_column(primary_key=True)]

user_fk = Annotated[
    int, mapped_column(BIGINT, ForeignKey('users.id', ondelete='CASCADE'))
]
chat_fk = Annotated[
    int, mapped_column(BIGINT, ForeignKey('chat.id', ondelete='CASCADE'))
]
memegroup_fk = Annotated[
    int, mapped_column(ForeignKey('memegroup.id', ondelete='CASCADE'))
]
meme_fk = Annotated[
    int, mapped_column(ForeignKey('meme.id', ondelete='CASCADE'))
]
