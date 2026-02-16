from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of path component cache with negative caching and prefix invalidation."""
    code: str  # C code implementing pc_init, pc_resolve, pc_insert, pc_insert_negative, pc_invalidate_prefix functions
