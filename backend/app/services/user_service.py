import hashlib
import hmac
import secrets
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.core_model import User
from backend.app.schemas.schemas_user import UserCreate, UserProfileUpdate, UserRoleUpdate

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SCRYPT_SALT_LEN = 16
SCRYPT_MAX_N = 2**18
SCRYPT_MAX_R = 16
SCRYPT_MAX_P = 8
SCRYPT_MAX_DKLEN = 128


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SCRYPT_SALT_LEN)
    derived = hashlib.scrypt(
        password.encode(),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    params = f"n={SCRYPT_N},r={SCRYPT_R},p={SCRYPT_P},dklen={SCRYPT_DKLEN}"
    return f"scrypt${params}${salt.hex()}${derived.hex()}"


def _parse_scrypt_params(text: str) -> dict[str, int] | None:
    parsed = {}
    for item in text.split(","):
        key, sep, value = item.partition("=")
        if not sep or key not in ("n", "r", "p", "dklen"):
            return None
        try:
            parsed[key] = int(value)
        except ValueError:
            return None
    if set(parsed) != {"n", "r", "p", "dklen"}:
        return None
    if (
        parsed["n"] < 2
        or (parsed["n"] & (parsed["n"] - 1)) != 0
        or parsed["n"] > SCRYPT_MAX_N
    ):
        return None
    if not (1 <= parsed["r"] <= SCRYPT_MAX_R):
        return None
    if not (1 <= parsed["p"] <= SCRYPT_MAX_P):
        return None
    if not (1 <= parsed["dklen"] <= SCRYPT_MAX_DKLEN):
        return None
    return parsed


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    parts = password_hash.split("$")
    if len(parts) != 4 or parts[0] != "scrypt":
        return False
    params = _parse_scrypt_params(parts[1])
    if not params:
        return False
    try:
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except ValueError:
        return False
    if len(salt) != SCRYPT_SALT_LEN or len(expected) != params["dklen"]:
        return False
    try:
        derived = hashlib.scrypt(
            password.encode(),
            salt=salt,
            n=params["n"],
            r=params["r"],
            p=params["p"],
            dklen=params["dklen"],
        )
    except ValueError:
        return False
    return hmac.compare_digest(derived, expected)


def create_user(
    db: Session, id_tenant: int, payload: UserCreate, role: str = "STAFF"
) -> User:
    exists = db.query(User).filter(User.email == payload.email).first()
    if exists:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        id_tenant=id_tenant,
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def get_user(db: Session, id_user: int, id_tenant: int) -> User | None:
    return (
        db.query(User)
        .filter(User.id_user == id_user, User.id_tenant == id_tenant)
        .first()
    )


def list_users(
    db: Session, id_tenant: int, limit: int = 20, offset: int = 0
) -> list[User]:
    return (
        db.query(User)
        .filter(User.id_tenant == id_tenant)
        .order_by(User.id_user)
        .offset(offset)
        .limit(limit)
        .all()
    )


def count_users(db: Session, id_tenant: int) -> int:
    return (
        db.query(func.count(User.id_user))
        .filter(User.id_tenant == id_tenant)
        .scalar()
    )


def _get_user_or_404(db: Session, id_user: int, id_tenant: int) -> User:
    user = get_user(db, id_user, id_tenant)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def update_user_profile(
    db: Session, id_user: int, id_tenant: int, payload: UserProfileUpdate
) -> User:
    user = _get_user_or_404(db, id_user, id_tenant)
    data = payload.model_dump(exclude_unset=True)

    if "email" in data:
        exists = (
            db.query(User)
            .filter(User.email == data["email"], User.id_user != id_user)
            .first()
        )
        if exists:
            raise HTTPException(status_code=409, detail="Email already registered")

    for field, value in data.items():
        setattr(user, field, value)
    db.flush()
    return user


def update_user_role(
    db: Session,
    id_user: int,
    id_tenant: int,
    payload: UserRoleUpdate,
    actor_id_user: int | None = None,
) -> User:
    if actor_id_user is not None and actor_id_user == id_user:
        raise HTTPException(status_code=409, detail="Owner cannot change own role")
    user = _get_user_or_404(db, id_user, id_tenant)
    user.role = payload.role
    db.flush()
    return user
