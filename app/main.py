from fastapi import FastAPI, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from .database import get_db
from .models.models import Task, StatusHistory, TaskStatus, TaskPriority
from .schemas import schemas
# Обновленный импорт: теперь сервис лежит в корне папки app
from .services import validate_status_transition

app = FastAPI(title="Task Tracker API")

@app.get("/")
async def root():
    return {"message": "Task Tracker is running"}

# 1. Создание задачи
@app.post("/tasks/", response_model=schemas.TaskRead)
async def create_task(task_data: schemas.TaskCreate, db: AsyncSession = Depends(get_db)):
    new_task = Task(**task_data.model_dump())
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task

# 2. Список задач с фильтрацией и пагинацией
@app.get("/tasks/", response_model=List[schemas.TaskRead])
async def list_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    # Добавили le=100 для защиты от слишком тяжелых запросов
    limit: int = Query(10, ge=1, le=100), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).offset(offset).limit(limit)
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    
    result = await db.execute(query)
    return result.scalars().all()

# 3. Получение одной задачи
@app.get("/tasks/{task_id}", response_model=schemas.TaskRead)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

# 4. Смена статуса (с защитой от Race Condition)
@app.patch("/tasks/{task_id}/status")
async def update_task_status(
    task_id: int, 
    data: schemas.TaskUpdateStatus, 
    db: AsyncSession = Depends(get_db)
):
    # Используем db.begin() для автоматического коммита/отката транзакции
    async with db.begin():
        # Блокируем строку (Pessimistic Locking), чтобы никто другой не изменил её одновременно
        result = await db.execute(
            select(Task).where(Task.id == task_id).with_for_update()
        )
        task = result.scalar_one_or_none()

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        # Проверка бизнес-логики переходов
        validate_status_transition(task.status, data.new_status)

        # Логируем изменение в историю
        history = StatusHistory(
            task_id=task.id,
            old_status=task.status,
            new_status=data.new_status,
            changed_by_id=data.user_id
        )
        
        task.status = data.new_status
        db.add(history)
    
    # После выхода из контекста async with db.begin() изменения уже в базе
    return {"status": "updated", "new_status": task.status}

# 5. История изменений
@app.get("/tasks/{task_id}/history", response_model=List[schemas.StatusHistoryRead])
async def get_task_history(task_id: int, db: AsyncSession = Depends(get_db)):
    query = (
        select(StatusHistory)
        .where(StatusHistory.task_id == task_id)
        .order_by(StatusHistory.changed_at.desc())
    )
    result = await db.execute(query)
    return result.scalars().all()