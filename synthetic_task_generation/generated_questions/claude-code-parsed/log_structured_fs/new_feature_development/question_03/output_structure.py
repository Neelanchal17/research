from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS background GC state machine."""
    code: str  # C code implementing gc_init, gc_start, gc_step, gc_is_active, gc_get_state, gc_yield, gc_resume, gc_get_cleaned functions
