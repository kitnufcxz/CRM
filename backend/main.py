import random
from datetime import datetime, timedelta

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, schemas
from .config import settings
from .database import get_session, init_db

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
    await init_db()


@app.get("/")
async def healthcheck() -> dict:
    return {"status": "ok"}


@app.post(f"{settings.api_prefix}/auth/telegram", response_model=schemas.TelegramAuthOut)
async def auth_telegram(
    payload: schemas.TelegramAuthIn,
    session: AsyncSession = Depends(get_session),
) -> schemas.TelegramAuthOut:
    result = await session.execute(
        select(models.User).where(models.User.telegram_id == payload.telegram_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        role = models.UserRole.admin if payload.telegram_id in map(str, settings.admin_telegram_ids) else models.UserRole.user
        user = models.User(
            telegram_id=payload.telegram_id,
            username=payload.username,
            role=role,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    else:
        if payload.username and user.username != payload.username:
            user.username = payload.username
            await session.commit()
            await session.refresh(user)

    return schemas.TelegramAuthOut(
        user=user,
        is_admin=user.role == models.UserRole.admin,
    )


@app.post(f"{settings.api_prefix}/items", response_model=schemas.ItemOut)
async def create_item(
    item_in: schemas.ItemCreate,
    session: AsyncSession = Depends(get_session),
) -> schemas.ItemOut:
    item = models.Item(
        title=item_in.title,
        description=item_in.description,
        price=item_in.price,
    )
    session.add(item)
    await session.flush()
    for img in item_in.images:
        session.add(models.ItemImage(item_id=item.id, image_url=img.image_url))
    await session.commit()
    await session.refresh(item)
    return item


@app.get(f"{settings.api_prefix}/items", response_model=list[schemas.ItemOut])
async def list_items(session: AsyncSession = Depends(get_session)) -> list[schemas.ItemOut]:
    result = await session.execute(select(models.Item).order_by(models.Item.id.desc()))
    items = result.scalars().unique().all()
    return items


@app.post(f"{settings.api_prefix}/tasks/random", response_model=schemas.TaskOut)
async def assign_random_task(session: AsyncSession = Depends(get_session)) -> schemas.TaskOut:
    users_result = await session.execute(
        select(models.User).where(models.User.role == models.UserRole.user)
    )
    users = users_result.scalars().all()
    if not users:
        raise HTTPException(status_code=400, detail="No users available")

    items_result = await session.execute(select(models.Item))
    items = items_result.scalars().all()
    if not items:
        raise HTTPException(status_code=400, detail="No items available")

    user = random.choice(users)
    item = random.choice(items)

    task = models.Task(item_id=item.id, user_id=user.id)
    session.add(task)
    await session.commit()
    await session.refresh(task)
    await session.refresh(task.item)
    return task


@app.post(f"{settings.api_prefix}/tasks", response_model=schemas.TaskOut)
async def assign_task(
    task_in: schemas.TaskCreate,
    session: AsyncSession = Depends(get_session),
) -> schemas.TaskOut:
    item = await session.get(models.Item, task_in.item_id)
    user = await session.get(models.User, task_in.user_id)
    if not item or not user:
        raise HTTPException(status_code=404, detail="Item or user not found")

    task = models.Task(item_id=item.id, user_id=user.id)
    session.add(task)
    await session.commit()
    await session.refresh(task)
    await session.refresh(task.item)
    return task


@app.get(f"{settings.api_prefix}/tasks/me", response_model=list[schemas.TaskOut])
async def my_tasks(
    telegram_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[schemas.TaskOut]:
    user_result = await session.execute(
        select(models.User).where(models.User.telegram_id == telegram_id)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        return []

    result = await session.execute(
        select(models.Task)
        .where(models.Task.user_id == user.id)
        .order_by(models.Task.assigned_at.desc())
    )
    tasks = result.scalars().unique().all()
    return tasks


@app.post(f"{settings.api_prefix}/tasks/{{task_id}}/status", response_model=schemas.TaskOut)
async def update_task_status(
    task_id: int,
    status: schemas.TaskStatus,
    session: AsyncSession = Depends(get_session),
) -> schemas.TaskOut:
    task = await session.get(models.Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = models.TaskStatus(status.value)
    if status in (schemas.TaskStatus.completed, schemas.TaskStatus.failed):
        task.completed_at = datetime.utcnow()
    await session.commit()
    await session.refresh(task)
    await session.refresh(task.item)
    return task


@app.post(f"{settings.api_prefix}/sales", response_model=schemas.SaleOut)
async def register_sale(
    sale_in: schemas.SaleCreate,
    session: AsyncSession = Depends(get_session),
) -> schemas.SaleOut:
    sale = models.Sale(
        user_id=sale_in.user_id,
        item_title=sale_in.item_title,
        price=sale_in.price,
    )
    session.add(sale)
    await session.commit()
    await session.refresh(sale)
    return sale


@app.get(f"{settings.api_prefix}/sales/me", response_model=list[schemas.SaleOut])
async def my_sales(
    telegram_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[schemas.SaleOut]:
    user_result = await session.execute(
        select(models.User).where(models.User.telegram_id == telegram_id)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        return []
    result = await session.execute(
        select(models.Sale)
        .where(models.Sale.user_id == user.id)
        .order_by(models.Sale.sold_at.desc())
    )
    sales = result.scalars().all()
    return sales


@app.get(f"{settings.api_prefix}/admin/users/stats", response_model=list[schemas.UserStatsOut])
async def users_stats(session: AsyncSession = Depends(get_session)) -> list[schemas.UserStatsOut]:
    profiles_subq = (
        select(models.VintedProfile.user_id, func.count().label("profiles_count"))
        .group_by(models.VintedProfile.user_id)
        .subquery()
    )
    completed_tasks_subq = (
        select(models.Task.user_id, func.count().label("completed_count"))
        .where(models.Task.status == models.TaskStatus.completed)
        .group_by(models.Task.user_id)
        .subquery()
    )
    failed_tasks_subq = (
        select(models.Task.user_id, func.count().label("failed_count"))
        .where(models.Task.status == models.TaskStatus.failed)
        .group_by(models.Task.user_id)
        .subquery()
    )
    sales_subq = (
        select(models.Sale.user_id, func.count().label("sales_count"))
        .group_by(models.Sale.user_id)
        .subquery()
    )

    result = await session.execute(
        select(
            models.User.id,
            models.User.username,
            func.coalesce(profiles_subq.c.profiles_count, 0),
            func.coalesce(completed_tasks_subq.c.completed_count, 0),
            func.coalesce(failed_tasks_subq.c.failed_count, 0),
            func.coalesce(sales_subq.c.sales_count, 0),
        )
        .outerjoin(profiles_subq, profiles_subq.c.user_id == models.User.id)
        .outerjoin(completed_tasks_subq, completed_tasks_subq.c.user_id == models.User.id)
        .outerjoin(failed_tasks_subq, failed_tasks_subq.c.user_id == models.User.id)
        .outerjoin(sales_subq, sales_subq.c.user_id == models.User.id)
        .order_by(models.User.id)
    )

    stats: list[schemas.UserStatsOut] = []
    for row in result.all():
        stats.append(
            schemas.UserStatsOut(
                user_id=row[0],
                username=row[1],
                vinted_profiles_count=row[2],
                completed_tasks=row[3],
                failed_tasks=row[4],
                sales_count=row[5],
            )
        )
    return stats


@app.post(f"{settings.api_prefix}/tasks/auto-every-12h")
async def auto_assign_periodic(
    session: AsyncSession = Depends(get_session),
) -> dict:
    twelve_hours_ago = datetime.utcnow() - timedelta(hours=12)
    result = await session.execute(
        select(models.Task).where(models.Task.assigned_at >= twelve_hours_ago)
    )
    recent_tasks = result.scalars().first()
    if recent_tasks:
        return {"created": False}
    await assign_random_task(session=session)
    return {"created": True}

