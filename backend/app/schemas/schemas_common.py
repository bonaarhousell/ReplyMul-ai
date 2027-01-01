from typing import ClassVar, Generic, TypeVar
from pydantic import BaseModel, ConfigDict, Field, model_validator

T = TypeVar("T")


class PatchSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nullable_fields: ClassVar[set[str]] = set()

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_null(cls, data: object) -> object:
        if isinstance(data, dict):
            for name in cls.model_fields:
                if name in data and data[name] is None and name not in cls.nullable_fields:
                    raise ValueError(f"{name} cannot be null")
        return data


class PaginationParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class ListResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
