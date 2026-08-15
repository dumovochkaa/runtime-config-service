import pytest
from pydantic import ValidationError

from app.schemas import ServiceCreate


def test_service_name_cannot_be_empty() -> None:
    with pytest.raises(ValidationError):
        ServiceCreate(name="")


def test_service_name_cannot_exceed_limit() -> None:
    with pytest.raises(ValidationError):
        ServiceCreate(name="x" * 101)
