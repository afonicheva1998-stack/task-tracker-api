from fastapi import HTTPException
# Изменили .. на . так как теперь services.py и папка models на одном уровне
from .models.models import TaskStatus 

ALLOWED_TRANSITIONS = {
    TaskStatus.created: [TaskStatus.in_progress, TaskStatus.cancelled],
    TaskStatus.in_progress: [TaskStatus.review, TaskStatus.created],
    TaskStatus.review: [TaskStatus.done, TaskStatus.in_progress],
    TaskStatus.done: [],
    TaskStatus.cancelled: []
}

def validate_status_transition(current_status: TaskStatus, new_status: TaskStatus):
    """
    Валидирует возможность перехода задачи из текущего статуса в новый.
    Выбрасывает 400 ошибку, если переход запрещен бизнес-логикой.
    """
    if new_status not in ALLOWED_TRANSITIONS.get(current_status, []):
        raise HTTPException(
            status_code=400,
            detail=f"Transition from {current_status} to {new_status} is not allowed"
        )