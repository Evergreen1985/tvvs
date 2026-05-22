"""Queue management API — monitor and control the async processing queue."""
from fastapi import APIRouter, Depends
from app.auth import get_current_user
from app.models.db_models import User

router = APIRouter(prefix="/api/queue", tags=["Processing Queue"])


@router.get("/status")
def queue_status(_: User = Depends(get_current_user)):
    """Return real-time processing queue statistics."""
    from app.modules.processing_queue import queue_manager
    return queue_manager.status()
