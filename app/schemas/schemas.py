from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from .models import TaskStatus, TaskPriority

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.medium
    project_id: int
    author_id: int
    assignee_id: Optional[int] = None

class TaskCreate(TaskBase):
    pass

class TaskUpdateStatus(BaseModel):
    new_status: TaskStatus
    user_id: int

class StatusHistoryRead(BaseModel):
    old_status: Optional[TaskStatus]
    new_status: TaskStatus
    changed_by_id: int
    changed_at: datetime
    class Config:
        from_attributes = True

class TaskRead(TaskBase):
    id: int
    status: TaskStatus
    created_at: datetime
    class Config:
        from_attributes = True