from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an interrupt coalescing timer."""
    code: str  # C code implementing coalesce_init, coalesce_record_event, coalesce_check_timer, coalesce_get_pending_count, coalesce_reset, coalesce_get_interrupt_count functions
