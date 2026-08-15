from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ServiceResponse(BaseModel):
    id: int
    name: str
    created_at: datetime


class ConfigCreate(BaseModel):
    payload: dict[str, Any]


class ConfigResponse(BaseModel):
    id: int
    service_id: int
    version_number: int
    payload: dict[str, Any]
    status: str
    created_at: datetime
    published_at: datetime | None

