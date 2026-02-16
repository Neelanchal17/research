from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of data block allocation functions."""
    code: str  # C code implementing block_alloc_init, block_alloc, block_free, block_alloc_contiguous, block_is_allocated, block_get_free_count functions
