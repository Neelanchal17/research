from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of read-ahead buffering to reduce syscall overhead for sequential reads."""
    code: str  # C code implementing br_init, br_read, br_get_read_count, br_reset functions
