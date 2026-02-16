from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of delayed allocation functions."""
    code: str  # C code implementing delalloc_init, delalloc_reserve, delalloc_flush, delalloc_flush_all, delalloc_pending_blocks, delalloc_total_reserved functions
