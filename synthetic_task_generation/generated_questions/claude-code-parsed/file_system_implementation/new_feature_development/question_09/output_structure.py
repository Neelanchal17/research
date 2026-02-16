from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of sparse file hole support functions."""
    code: str  # C code implementing sparse_init, sparse_write, sparse_is_hole, sparse_punch_hole, sparse_get_allocated, sparse_lookup functions
