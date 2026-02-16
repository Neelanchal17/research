from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style fragment coalescing manager."""
    code: str  # C code implementing fm_init, fm_alloc_frags, fm_free_frags, fm_utilization functions
