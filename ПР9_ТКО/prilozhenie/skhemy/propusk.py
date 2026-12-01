from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SkipCreate(BaseModel):
    """Тело запроса POST /api/skips."""

    task_id: str = Field(min_length=1, examples=["T-245"])
    stop_seq: int = Field(ge=1, examples=[2])
    stops_total: int = Field(ge=1, examples=[10])
    container_id: str = Field(min_length=1, examples=["c11"])
    address: str = Field(min_length=1, examples=["ул. Аксакова, 7"])
    reason: str = Field(min_length=3, max_length=200, examples=["Контейнер отсутствует"])
    driver: str = Field(min_length=1, examples=["Петров А.С."])
    vehicle: str = Field(min_length=1, examples=["Мусоровоз №1"])
    idempotency_key: str = Field(min_length=1, examples=["T-245:skip:2"])
    created_at: datetime | None = None

    @model_validator(mode="after")
    def check_stop(self) -> "SkipCreate":
        if self.stop_seq > self.stops_total:
            raise ValueError("stop_seq не может быть больше stops_total")
        return self


class SkipRead(BaseModel):
    """Ответ API: поля документа skips."""

    model_config = ConfigDict(from_attributes=True)

    skip_id: str
    task_id: str
    stop_seq: int
    stops_total: int
    container_id: str
    address: str
    reason: str
    driver: str
    vehicle: str
    created_at: datetime
    status: str
    idempotency_key: str
