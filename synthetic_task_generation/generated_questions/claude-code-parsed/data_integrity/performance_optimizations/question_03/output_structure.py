from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of checksum caching optimization."""
    code: str  # C code implementing cache_init, cache_put, cache_get, cache_invalidate functions
