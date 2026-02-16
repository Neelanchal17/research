from pydantic import BaseModel

class Response_structure(BaseModel):
    """Structure for C code implementation of metadata prefetching functions."""
    code: str  # C code implementing prefetch_init, prefetch_load, prefetch_get, prefetch_access functions
