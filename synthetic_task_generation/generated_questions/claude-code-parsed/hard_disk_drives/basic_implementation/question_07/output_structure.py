from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for priority disk request queue implementation."""
    code: str  # C code implementing prio_queue_init, prio_queue_add_request, prio_queue_get_next_request, prio_queue_is_empty, prio_queue_size functions
