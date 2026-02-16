from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a priority-based I/O scheduler."""
    code: str  # C code implementing sched_init, sched_submit_request, sched_get_next_request, sched_cancel_request, sched_get_pending_count, sched_get_pending_by_priority functions
