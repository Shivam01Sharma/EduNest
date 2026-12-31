"""Saved conversations. A chat of another user, even in the same school, does not exist here."""

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from app import scope
from app.models import Chat, ChatMessage
from app.security import Identity


def own_chats(user: Identity) -> Select:
    return select(Chat).where(Chat.school_id == user.school_id, Chat.user_id == user.user_id)


def get_chat(db: Session, user: Identity, chat_id: int) -> Chat:
    return scope.get_or_404(db, own_chats(user).where(Chat.id == chat_id))


def messages(db: Session, user: Identity, chat_id: int, last: int | None = None):
    chat = get_chat(db, user, chat_id)
    query = select(ChatMessage).where(
        ChatMessage.school_id == user.school_id, ChatMessage.chat_id == chat.id
    )
    if last is None:
        return db.scalars(query.order_by(ChatMessage.id)).all()
    return db.scalars(query.order_by(ChatMessage.id.desc()).limit(last)).all()[::-1]


def save(db: Session, user: Identity, chat_id: int | None, question: str, done: dict) -> int:
    if chat_id is None:
        chat = Chat(school_id=user.school_id, user_id=user.user_id)
        db.add(chat)
        db.flush()
        chat_id = chat.id
    else:
        get_chat(db, user, chat_id)  # it may have been deleted while the answer was made
    db.add(
        ChatMessage(
            school_id=user.school_id,
            chat_id=chat_id,
            question=question,
            understood=done["understood"],
            outcome=done["outcome"],
            answer=done["answer"],
        )
    )
    db.commit()
    return chat_id


def remove(db: Session, user: Identity, chat_id: int | None = None) -> None:
    """Delete one chat, or all chats of this user. Messages go with their chat."""
    query = delete(Chat).where(Chat.school_id == user.school_id, Chat.user_id == user.user_id)
    if chat_id is not None:
        query = query.where(Chat.id == get_chat(db, user, chat_id).id)
    db.execute(query)
    db.commit()
