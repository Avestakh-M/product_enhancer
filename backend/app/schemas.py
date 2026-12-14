from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel


class UploadResponse(BaseModel):
    task_id: str
    status: str = "queued"


class TaskStatus(BaseModel):
    task_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ReviewAction(BaseModel):
    action: Literal["approve", "reject"]
