from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS segment reservation for GC."""
    code: str  # C code implementing reserve_init, reserve_alloc, reserve_alloc_reserved, reserve_free, reserve_get_free, reserve_needs_cleaning, reserve_to_reserved functions
