from contextlib import contextmanager
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


@contextmanager
def transaction(db: Session):
    try:
        yield db
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Conflicting data state")
    except Exception:
        db.rollback()
        raise
