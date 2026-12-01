from datetime import datetime

from beanie import Document
from pymongo import ASCENDING, IndexModel


class Skip(Document):
    """Пропуск точки маршрута — отдельный документ MongoDB."""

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
    status: str = "skipped"
    idempotency_key: str

    class Settings:
        name = "skips"
        indexes = [
            IndexModel(
                [("skip_id", ASCENDING)],
                unique=True,
                name="uniq_skip_id",
            ),
            IndexModel(
                [("idempotency_key", ASCENDING)],
                unique=True,
                name="uniq_skip_idempotency_key",
            ),
        ]
