import bcrypt
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


VALID_ROLES = {"employee", "hr", "finance", "admin"}


@dataclass
class User:
    id: int
    username: str
    email: str
    role: str
    password_hash: str
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None

    def check_password(self, password: str) -> bool:
        return bcrypt.checkpw(password.encode(), self.password_hash.encode())

    def has_role(self, *roles: str) -> bool:
        return self.role in roles

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }


# In-memory user store for demo purposes (replace with DB in production)
_USER_STORE: dict[int, User] = {}
_USERNAME_INDEX: dict[str, int] = {}


def get_user_by_id(user_id: int) -> Optional[User]:
    return _USER_STORE.get(user_id)


def get_user_by_username(username: str) -> Optional[User]:
    uid = _USERNAME_INDEX.get(username)
    if uid is None:
        return None
    return _USER_STORE.get(uid)


def create_user(username: str, email: str, role: str, password: str) -> User:
    if role not in VALID_ROLES:
        raise ValueError(f"Invalid role: {role}")
    if username in _USERNAME_INDEX:
        raise ValueError(f"Username already exists: {username}")

    uid = len(_USER_STORE) + 1
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(id=uid, username=username, email=email, role=role, password_hash=pw_hash)
    _USER_STORE[uid] = user
    _USERNAME_INDEX[username] = uid
    return user
