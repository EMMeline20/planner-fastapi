from datetime import datetime, timezone
from uuid import uuid4

from pymongo.errors import DuplicateKeyError

from prilozhenie.modeli.propusk import Skip
from prilozhenie.skhemy.propusk import SkipCreate


def _utc_now_ms() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(microsecond=(now.microsecond // 1000) * 1000)


async def create_skip(data: SkipCreate) -> tuple[Skip, bool]:
    """Создать пропуск. Повтор по idempotency_key возвращает старый."""

    existing = await Skip.find_one(Skip.idempotency_key == data.idempotency_key)
    if existing is not None:
        return existing, False

    created_at = data.created_at or _utc_now_ms()
    created_at = created_at.replace(microsecond=(created_at.microsecond // 1000) * 1000)

    skip = Skip(
        skip_id="S-" + uuid4().hex[:8].upper(),
        task_id=data.task_id,
        stop_seq=data.stop_seq,
        stops_total=data.stops_total,
        container_id=data.container_id,
        address=data.address,
        reason=data.reason,
        driver=data.driver,
        vehicle=data.vehicle,
        created_at=created_at,
        status="skipped",
        idempotency_key=data.idempotency_key,
    )

    try:
        await skip.insert()
    except DuplicateKeyError:
        existing = await Skip.find_one(Skip.idempotency_key == data.idempotency_key)
        if existing is not None:
            return existing, False
        raise

    return skip, True


async def get_skip(skip_id: str) -> Skip | None:
    return await Skip.find_one(Skip.skip_id == skip_id)


async def list_skips(task_id: str | None = None) -> list[Skip]:
    query = Skip.find(Skip.task_id == task_id) if task_id else Skip.find()
    return await query.sort(-Skip.created_at).to_list()


async def delete_skip(skip_id: str) -> bool:
    skip = await get_skip(skip_id)
    if skip is None:
        return False
    await skip.delete()
    return True
