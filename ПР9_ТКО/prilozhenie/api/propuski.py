from fastapi import APIRouter, HTTPException, Query, Response, status

from prilozhenie.servisy.propuski import (
    create_skip as create_skip_service,
    delete_skip as delete_skip_service,
    get_skip as get_skip_service,
    list_skips as list_skips_service,
)
from prilozhenie.skhemy.propusk import SkipCreate, SkipRead

router = APIRouter(prefix="/api/skips", tags=["Пропуски"])


@router.post(
    "",
    response_model=SkipRead,
    status_code=status.HTTP_201_CREATED,
    summary="Пропустить точку",
    description="Создаёт документ пропуска. Повтор с тем же idempotency_key возвращает уже созданный пропуск (код 200).",
)
async def create_skip(data: SkipCreate, response: Response):
    skip, created = await create_skip_service(data)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return skip


@router.get(
    "",
    response_model=list[SkipRead],
    summary="Список пропусков",
    description="Все пропуски, новые сверху. Можно отфильтровать по task_id.",
)
async def get_skips(task_id: str | None = Query(default=None, examples=["T-245"])):
    return await list_skips_service(task_id)


@router.get(
    "/{skip_id}",
    response_model=SkipRead,
    summary="Получить пропуск по ID",
)
async def get_skip(skip_id: str):
    skip = await get_skip_service(skip_id)
    if skip is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пропуск не найден",
        )
    return skip


@router.delete(
    "/{skip_id}",
    summary="Удалить пропуск",
    description="Удаляет документ из MongoDB. После удаления GET по этому ID возвращает 404.",
)
async def delete_skip(skip_id: str):
    deleted = await delete_skip_service(skip_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пропуск не найден",
        )
    return {"message": "Пропуск удалён", "skip_id": skip_id}
