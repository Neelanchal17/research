from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of async I/O request batching to reduce syscall overhead."""
    code: str  # C code implementing batch_init, batch_add, batch_submit, batch_wait, batch_get_completed functions
