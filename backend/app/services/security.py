from datetime import datetime, timedelta, UTC
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
import jwt
from jwt import InvalidTokenError, ExpiredSignatureError
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.database.setup_db import get_db
from backend.app.models.core_model import User

oauth2_schema = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def _auth_config() -> tuple[str, str]:
    settings = get_settings()
    if not settings.secret_key:
        raise ValueError("JWT SECRET_KEY is MISSING!")
    return settings.secret_key, settings.algorithm


def create_access_token(id_user: int) -> str:
    secret_key, algorithm = _auth_config()
    expire = datetime.now(UTC) + timedelta(
        minutes=get_settings().access_token_expire_minutes
    )
    payload = {
        "id_user": id_user,
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload=payload, key=secret_key, algorithm=algorithm)


def verify_token(token: str) -> dict:
    secret_key, algorithm = _auth_config()
    try:
        return jwt.decode(
            token,
            key=secret_key,
            algorithms=[algorithm],
            options={"require": ["exp"]},
        )
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Expired Token Error")
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid Token Error")


def get_current_user(
    token: str = Depends(oauth2_schema),
    db: Session = Depends(get_db),
) -> User:
    payload = verify_token(token)
    id_user = payload.get("id_user")
    if id_user is None:
        raise HTTPException(status_code=401, detail="Access Denied")

    user = db.query(User).filter(User.id_user == id_user).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Access Denied")
    return user


def require_owner(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "OWNER":
        raise HTTPException(status_code=403, detail="Insufficient role")
    return current_user
