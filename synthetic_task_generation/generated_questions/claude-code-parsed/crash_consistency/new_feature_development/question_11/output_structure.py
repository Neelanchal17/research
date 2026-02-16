from pydantic import BaseModel

class Response_structure(BaseModel):
    """Structure for C code implementation of jbd2 crash injection testing framework."""
    code: str  # C code implementing ci_init, ci_add_crash_point, ci_set_active_crash, ci_write, ci_check_crash, ci_reset, ci_get_completed_writes functions
